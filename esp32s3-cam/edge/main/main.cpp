#include <cstdio>
#include <cstring>
#include <cstdlib>
#include <atomic>
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "esp_camera.h"
#include "esp_http_server.h"
#include "esp_heap_caps.h"
#include "esp_netif.h"
#include "esp_timer.h"
#include "esp_wifi.h"
#include "esp_log.h"
#include "mdns.h"
#include "nvs_flash.h"
#include "dl_image_jpeg.hpp"
#include "coco_detect.hpp"
#include "secrets.h"
#include "page.h"
#include <memory>
#include <span>
struct ShapeEdit { uint32_t offset; uint16_t before, after; };
#include "small64.h"
#include "small96.h"
#include "small128.h"
#include "small160.h"
static_assert(modelBytes64 == modelBytes96 && modelBytes96 == modelBytes128 && modelBytes128 == modelBytes160);
constexpr size_t modelBytes = modelBytes96;

extern const uint8_t packStart[] asm("_binary_coco_detect_espdl_start");
extern const uint8_t packEnd[] asm("_binary_coco_detect_espdl_end");
extern const uint8_t testStart[] asm("_binary_test_outside_jpeg_start");
extern const uint8_t testEnd[] asm("_binary_test_outside_jpeg_end");

namespace {
constexpr char tag[] = "YOLO11n";
constexpr char host[] = "s3cam";
constexpr size_t capacity = 192 * 1024;
struct Frame {
    uint8_t *jpeg;
    size_t bytes;
    uint32_t id;
    char meta[640];
};
Frame slots[2] = {};
Frame *latest = &slots[0];
SemaphoreHandle_t lock;
SemaphoreHandle_t cameraLock;
esp_netif_t *net;
std::atomic<int> requestedWidth{96};

// CPU1 owns a single PSRAM copy, reused after destroying the previous graph.
class FastYolo final : public dl::detect::DetectImpl {
public:
    FastYolo(uint8_t *buf, int width) {
        std::span<const ShapeEdit> edits;
        switch (width) {
            case 64: edits = edits64; break;
            case 96: edits = edits96; break;
            case 128: edits = edits128; break;
            case 160: edits = edits160; break;
            default: abort();
        }
        uint32_t offset;
        memcpy(&offset, packStart + 60, sizeof(offset));
        if (memcmp(packStart, "PDL3", 4) || offset + modelBytes != size_t(packEnd - packStart)
            || memcmp(packStart + offset,"EDL2",4)) abort();
        memcpy(buf, packStart + offset, modelBytes);
        for (auto edit : edits) {
            int64_t value;
            memcpy(&value, buf + edit.offset, sizeof(value));
            if (value != edit.before) abort();
            value = edit.after;
            memcpy(buf + edit.offset, &value, sizeof(value));
        }
        m_model = new dl::Model((const char *)buf, fbs::MODEL_LOCATION_IN_FLASH_RODATA,
                                0, dl::MEMORY_MANAGER_GREEDY, nullptr, false);
        if (!m_model->is_built()) abort();
        m_model->minimize();
        m_image_preprocessor = new dl::image::ImagePreprocessor(m_model, {0,0,0}, {255,255,255});
        m_image_preprocessor->enable_letterbox({114,114,114});
        m_postprocessor = new dl::detect::yolo11PostProcessor(
            m_model, m_image_preprocessor, 0.2f, 0.7f, 10, {{8,8,4,4},{16,16,8,8},{32,32,16,16}});
    }
};

void camera() {
    camera_config_t c = {};
    c.pin_pwdn = c.pin_reset = -1;
    c.pin_xclk = 15;
    c.pin_sccb_sda = 4; c.pin_sccb_scl = 5;
    c.pin_d0 = 11; c.pin_d1 = 9; c.pin_d2 = 8; c.pin_d3 = 10;
    c.pin_d4 = 12; c.pin_d5 = 18; c.pin_d6 = 17; c.pin_d7 = 16;
    c.pin_vsync = 6; c.pin_href = 7; c.pin_pclk = 13;
    c.xclk_freq_hz = 20000000;
    c.ledc_channel = LEDC_CHANNEL_0;
    c.ledc_timer = LEDC_TIMER_0;
    c.pixel_format = PIXFORMAT_JPEG;
    c.frame_size = FRAMESIZE_SVGA;
    c.jpeg_quality = 12;
    c.fb_location = CAMERA_FB_IN_PSRAM;
    c.fb_count = 2;
    c.jpeg_buffer_size = capacity;
    c.grab_mode = CAMERA_GRAB_LATEST;
    ESP_ERROR_CHECK(esp_camera_init(&c));
    sensor_t *s = esp_camera_sensor_get();
    if (s->id.PID == OV3660_PID) {
        s->set_vflip(s, 1);
        s->set_brightness(s, 1);
        s->set_saturation(s, -2);
    }
    ESP_LOGI(tag, "camera pid=0x%x", s->id.PID);
}

// Allocate for SVGA once, then switch the JPEG sensor without reallocating
// DMA buffers. Discard frames queued before the sensor changed dimensions.
bool changeSize(framesize_t size) {
    xSemaphoreTake(cameraLock, portMAX_DELAY);
    auto sensor = esp_camera_sensor_get();
    bool ok = true;
    if (sensor->status.framesize != size) {
        ok = sensor->set_framesize(sensor, size) == 0;
        for (int i = 0; ok && i < 3; i++) {
            auto fb = esp_camera_fb_get();
            if (!fb) { ok = false; break; }
            esp_camera_fb_return(fb);
        }
    }
    xSemaphoreGive(cameraLock);
    return ok;
}

void networkEvent(void *, esp_event_base_t base, int32_t id, void *data) {
    if (base == WIFI_EVENT && (id == WIFI_EVENT_STA_START || id == WIFI_EVENT_STA_DISCONNECTED)) {
        esp_wifi_connect();
    } else if (base == IP_EVENT && id == IP_EVENT_STA_GOT_IP) {
        auto event = static_cast<ip_event_got_ip_t *>(data);
        ESP_LOGI(tag, "http://" IPSTR "/ http://%s.local/", IP2STR(&event->ip_info.ip), host);
    }
}

void connectWifi() {
    ESP_ERROR_CHECK(nvs_flash_init());
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    net = esp_netif_create_default_wifi_sta();
    ESP_ERROR_CHECK(esp_netif_set_hostname(net, host));
    wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&init));
    ESP_ERROR_CHECK(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, networkEvent, nullptr));
    ESP_ERROR_CHECK(esp_event_handler_register(IP_EVENT, IP_EVENT_STA_GOT_IP, networkEvent, nullptr));
    wifi_config_t cfg = {};
    memcpy(cfg.sta.ssid, WIFI_NAME, sizeof(WIFI_NAME)-1);
    memcpy(cfg.sta.password, WIFI_PASS, sizeof(WIFI_PASS)-1);
    cfg.sta.threshold.authmode = WIFI_AUTH_WPA2_PSK;
    ESP_ERROR_CHECK(esp_wifi_set_storage(WIFI_STORAGE_RAM));
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_STA, &cfg));
    ESP_ERROR_CHECK(esp_wifi_start());
    ESP_ERROR_CHECK(esp_wifi_set_ps(WIFI_PS_NONE));
}

void announceCamera() {
    if (mdns_init() == ESP_OK) {
        mdns_hostname_set(host);
        mdns_service_add(nullptr, "_http", "_tcp", 80, nullptr, 0);
    }
}

esp_err_t page(httpd_req_t *r) {
    httpd_resp_set_hdr(r, "Cache-Control", "no-store");
    httpd_resp_set_hdr(r, "Referrer-Policy", "no-referrer");
    httpd_resp_set_hdr(r, "X-Frame-Options", "DENY");
    httpd_resp_set_type(r, "text/html; charset=utf-8");
    return httpd_resp_send(r, PAGE, sizeof(PAGE)-1);
}

esp_err_t image(httpd_req_t *r) {
    char auth[64] = {};
    if (httpd_req_get_hdr_value_str(r, "Authorization", auth, sizeof(auth)) != ESP_OK ||
        strcmp(auth, "Bearer " VIEW_KEY)) {
        return httpd_resp_send_err(r, HTTPD_403_FORBIDDEN, "Key required");
    }
    httpd_resp_set_hdr(r, "Cache-Control", "no-store");
    if (r->method == HTTP_POST) {
        char width[8] = {};
        httpd_req_get_hdr_value_str(r, "X-Width", width, sizeof(width));
        if (!strcmp(r->uri, "/model")) {
            if (r->content_len || (strcmp(width,"64") && strcmp(width,"96") && strcmp(width,"128") &&
                                   strcmp(width,"160") && strcmp(width,"320")))
                return httpd_resp_send_err(r, HTTPD_400_BAD_REQUEST, "Invalid model");
            requestedWidth.store(atoi(width));
            return httpd_resp_sendstr(r, "OK");
        }
        if (r->content_len || (strcmp(width, "160") && strcmp(width, "320") && strcmp(width, "800"))) {
            return httpd_resp_send_err(r, HTTPD_400_BAD_REQUEST, "Invalid width");
        }
        if (!changeSize(width[0] == '1' ? FRAMESIZE_QQVGA : width[0] == '3' ? FRAMESIZE_QVGA : FRAMESIZE_SVGA)) {
            return httpd_resp_send_err(r, HTTPD_500_INTERNAL_SERVER_ERROR, "Camera configuration failed");
        }
        return httpd_resp_sendstr(r, "OK");
    }
    httpd_resp_set_type(r, "image/jpeg");
    if (!strcmp(r->uri, "/capture")) {
        camera_fb_t *fb = esp_camera_fb_get();
        if (!fb) return httpd_resp_send_err(r, HTTPD_500_INTERNAL_SERVER_ERROR, "Camera timeout");
        esp_err_t rc = httpd_resp_send(r, (const char *)fb->buf, fb->len);
        esp_camera_fb_return(fb);
        return rc;
    }
    char after[16] = {};
    httpd_req_get_hdr_value_str(r, "X-After", after, sizeof(after));
    xSemaphoreTake(lock, portMAX_DELAY);
    esp_err_t rc;
    if (!latest->id || latest->id == strtoul(after, nullptr, 10)) {
        httpd_resp_set_status(r, "204 No Content");
        rc = httpd_resp_send(r, nullptr, 0);
    } else {
        httpd_resp_set_hdr(r, "X-Yolo", latest->meta);
        rc = httpd_resp_send(r, (const char *)latest->jpeg, latest->bytes);
    }
    xSemaphoreGive(lock);
    return rc;
}

void startServer() {
    httpd_config_t cfg = HTTPD_DEFAULT_CONFIG();
    cfg.stack_size = 6144;
    cfg.core_id = 0;
    cfg.lru_purge_enable = true;
    cfg.send_wait_timeout = 2;
    cfg.recv_wait_timeout = 3;
    httpd_handle_t server = nullptr;
    ESP_ERROR_CHECK(httpd_start(&server, &cfg));
    httpd_uri_t route = {};
    route.method = HTTP_GET;
    route.handler = page;
    route.uri = "/";
    ESP_ERROR_CHECK(httpd_register_uri_handler(server, &route));
    route.handler = image;
    route.uri = "/capture";
    ESP_ERROR_CHECK(httpd_register_uri_handler(server, &route));
    route.uri = "/detect";
    ESP_ERROR_CHECK(httpd_register_uri_handler(server, &route));
    route.uri = "/size";
    route.method = HTTP_POST;
    ESP_ERROR_CHECK(httpd_register_uri_handler(server, &route));
    route.uri = "/model";
    ESP_ERROR_CHECK(httpd_register_uri_handler(server, &route));
}

// CPU1 owns the model and the back buffer. The HTTP task can only see a
// complete JPEG and the matching result, never a partially updated pair.
void detect() {
    COCODetect normal(COCODetect::YOLO11N_320_S8_V1, false);
    normal.set_score_thr(0.20f);
    auto buf = (uint8_t*)heap_caps_aligned_alloc(16, modelBytes, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
    if (!buf) abort();
    std::unique_ptr<FastYolo> fast;
    int active = 0;
    auto selectModel = [&](int width) {
        if (width != 320 && width != active) {
            fast.reset();
            fast = std::make_unique<FastYolo>(buf, width);
            active = width;
        }
    };
    // Run the driver's reference photo once. It never enters the HTTP buffers.
    auto sample = dl::image::sw_decode_jpeg({(void*)testStart, size_t(testEnd-testStart)},
                                           dl::image::DL_IMAGE_PIX_TYPE_RGB888);
    if (sample.data) {
        // Test only the two smallest graphs at boot. One crop buffer is enough
        // for both the medium-distance and close-up views of the pedestrian.
        auto crop = sample;
        crop.data = heap_caps_malloc(192*144*3, MALLOC_CAP_SPIRAM);
        if (crop.data && sample.width >= 291 && sample.height >= 314) {
            for (int width : {64,96}) {
                selectModel(width);
                for (int w : {192,128,96}) {
                    crop.width = w;
                    crop.height = w == 192 ? 144 : 96;
                    int x0 = 195 - w/2, y0 = w == 192 ? 170 : 216;
                    for (int y = 0; y < crop.height; ++y)
                        memcpy((uint8_t*)crop.data + y*w*3,
                               (uint8_t*)sample.data + ((y0+y)*sample.width+x0)*3, w*3);
                    auto &hits = fast->run(crop);
                    ESP_LOGI(tag, "test_outside width=%d source=%dx%d hits=%u", width,
                             crop.width, crop.height, (unsigned)hits.size());
                    for (const auto &b : hits)
                        ESP_LOGI(tag, "class=%d confidence=%d%% rect=%d,%d,%d,%d", b.category,
                            (int)(b.score*100+.5f), b.box[0], b.box[1], b.box[2], b.box[3]);
                }
            }
        }
        heap_caps_free(crop.data);
        heap_caps_free(sample.data);
    }
    selectModel(requestedWidth.load());
    announceCamera();
    startServer();
    Frame *back = &slots[1];
    uint32_t seq = 0;
    for (;;) {
        int width = requestedWidth.load();
        selectModel(width);
        vTaskDelay(1);
        xSemaphoreTake(cameraLock, portMAX_DELAY);
        camera_fb_t *fb = esp_camera_fb_get();
        xSemaphoreGive(cameraLock);
        if (!fb) { ESP_LOGW(tag, "camera timeout"); continue; }
        if (!fb->len || fb->len > capacity) {
            esp_camera_fb_return(fb);
            continue;
        }
        back->bytes = fb->len;
        memcpy(back->jpeg, fb->buf, fb->len);
        esp_camera_fb_return(fb);
        int64_t t = esp_timer_get_time();
        auto rgb = dl::image::sw_decode_jpeg({back->jpeg, back->bytes}, dl::image::DL_IMAGE_PIX_TYPE_RGB888);
        if (!rgb.data) { ESP_LOGW(tag, "bad JPEG"); continue; }
        int decodeMs = (esp_timer_get_time() - t) / 1000;
        auto &boxes = width == 320 ? normal.run(rgb) : fast->run(rgb);
        heap_caps_free(rgb.data);
        int ms = (esp_timer_get_time() - t) / 1000;
        back->id = ++seq;
        int n = snprintf(back->meta, sizeof(back->meta), "{\"id\":%lu,\"ms\":%d,\"decode\":%d,\"model\":%d,\"boxes\":[",
                         (unsigned long)seq, ms, decodeMs, width);
        int count = 0;
        for (auto &b : boxes) {
            if (b.box.size() < 4 || b.category < 0 || b.category >= 80) continue;
            if (count >= 10 || n + 56 >= (int)sizeof(back->meta)) break;
            n += snprintf(back->meta+n, sizeof(back->meta)-n, "%s[%d,%d,%d,%d,%d,%d]",
                          count ? "," : "", b.category, (int)(b.score*100+0.5f),
                          b.box[0], b.box[1], b.box[2], b.box[3]);
            count++;
        }
        strcpy(back->meta+n, "]}");
        xSemaphoreTake(lock, portMAX_DELAY);
        Frame *previous = latest;
        latest = back;
        back = previous;
        xSemaphoreGive(lock);
        if (seq <= 3 || seq % 5 == 0) {
            esp_netif_ip_info_t ip = {};
            esp_netif_get_ip_info(net, &ip);
            ESP_LOGI(tag, "http://" IPSTR "/ frame=%lu %d ms found=%d free_psram=%u free_dram=%u",
                     IP2STR(&ip.ip), (unsigned long)seq, ms, count,
                     (unsigned)heap_caps_get_free_size(MALLOC_CAP_SPIRAM),
                     (unsigned)heap_caps_get_free_size(MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT));
        }
    }
}
}

extern "C" void app_main() {
    lock = xSemaphoreCreateMutex();
    cameraLock = xSemaphoreCreateMutex();
    if (!lock || !cameraLock) abort();
    for (auto &slot : slots) {
        slot.jpeg = (uint8_t *)heap_caps_aligned_alloc(16, capacity, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
        if (!slot.jpeg) abort();
    }
    camera();
    if (!changeSize(FRAMESIZE_QQVGA)) ESP_LOGW(tag, "QQVGA unavailable");
    connectWifi();
    detect();
}
