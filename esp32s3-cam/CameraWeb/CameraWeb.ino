#include <Arduino.h>
#include <atomic>
#include <lwip/sockets.h>
#include <WiFi.h>
#include <ESPmDNS.h>
#include <esp_camera.h>
#include <esp_http_server.h>
#include "secrets.h"
#include "viewer.h"

struct Packet;
static const char HOST[] = "s3cam";
static httpd_handle_t server;
static esp_err_t cameraError;
static uint16_t sensorId;

static esp_err_t startCamera() {
  // Freenove ESP32-S3-WROOM, D0..D7 correspond to Y2..Y9.
  camera_config_t c = {};
  c.ledc_channel = LEDC_CHANNEL_0;
  c.ledc_timer = LEDC_TIMER_0;
  c.pin_pwdn = c.pin_reset = -1;
  c.pin_xclk = 15;
  c.pin_sccb_sda = 4;
  c.pin_sccb_scl = 5;
  c.pin_d0 = 11; c.pin_d1 = 9;  c.pin_d2 = 8;  c.pin_d3 = 10;
  c.pin_d4 = 12; c.pin_d5 = 18; c.pin_d6 = 17; c.pin_d7 = 16;
  c.pin_vsync = 6;
  c.pin_href = 7;
  c.pin_pclk = 13;
  c.xclk_freq_hz = 20000000;
  c.pixel_format = PIXFORMAT_JPEG;
  bool ram = psramFound();
  c.frame_size = FRAMESIZE_QVGA;  // 320 x 240
  c.jpeg_quality = ram ? 14 : 17;
  c.fb_count = ram ? 3 : 1;
  c.fb_location = ram ? CAMERA_FB_IN_PSRAM : CAMERA_FB_IN_DRAM;
  c.grab_mode = ram ? CAMERA_GRAB_LATEST : CAMERA_GRAB_WHEN_EMPTY;
  esp_err_t err = esp_camera_init(&c);
  if (err != ESP_OK) return err;
  sensor_t *sensor = esp_camera_sensor_get();
  sensorId = sensor->id.PID;
  if (sensorId == OV3660_PID) {
    sensor->set_vflip(sensor, 1);
    sensor->set_brightness(sensor, 1);
    sensor->set_saturation(sensor, -2);
  }
  return ESP_OK;
}

static esp_err_t indexPage(httpd_req_t *req) {
  httpd_resp_set_type(req, "text/html; charset=utf-8");
  httpd_resp_set_hdr(req, "Cache-Control", "no-store");
  httpd_resp_set_hdr(req, "Referrer-Policy", "no-referrer");
  httpd_resp_set_hdr(req, "X-Frame-Options", "DENY");
  return httpd_resp_send(req, PAGE, sizeof(PAGE) - 1);
}

// Latest complete JPEG. Never hold a camera buffer or lock during a Wi-Fi send.
static constexpr size_t maxJpeg = 96 * 1024;
struct Packet {
  uint32_t size, seq, fps100, fast;
  uint8_t jpeg[maxJpeg];
};
static_assert(offsetof(Packet, jpeg)==16);
static Packet *latest;
static SemaphoreHandle_t guard;
static std::atomic<int> streams{0};
static std::atomic<bool> wantFast{true};

static bool windowMode(bool fast) {
  sensor_t *s = esp_camera_sensor_get();
  if (sensorId != OV3660_PID) return !fast;
  // Retain the JPEG preset's PLL. Smaller centered readout, same QVGA output.
  int x=fast?384:0, y=fast?288:0;
  int ht=fast?1560:2300, vt=fast?510:783;
  int step50=500000/ht, step60=416667/ht;
  return !s->set_res_raw(s,x,y,2079-x,1547-y,8,2,ht,vt,320,240,true,true) &&
         !s->set_reg(s,0x3a08,65535,step50) && !s->set_reg(s,0x3a0a,65535,step60) &&
         !s->set_reg(s,0x3a0e,255,(vt-5)/step50) && !s->set_reg(s,0x3a0d,255,(vt-5)/step60);
}

static void grabFrames(void *) {
  int active=-1, discard=0;
  uint32_t start=0, count=0, rate=0;
  for (;;) {
    bool fast=wantFast.load();
    if (active!=int(fast)) {
      if (!windowMode(fast)) {
        wantFast=false;
        if (!fast) esp_camera_sensor_get()->set_framesize(esp_camera_sensor_get(),FRAMESIZE_QVGA);
        else {active=-1; continue;}
      }
      active=fast; discard=5; count=rate=0;
    }
    camera_fb_t *f=esp_camera_fb_get();
    if (!f) { wantFast=false; vTaskDelay(2); continue; }
    if (discard || f->len<4 || f->len>maxJpeg || f->buf[0]!=255 || f->buf[1]!=216) {
      if(discard) --discard;
      esp_camera_fb_return(f);
      start=micros();
      continue;
    }
    uint32_t t=micros();
    ++count;
    if(t-start>=1000000u) {
      rate=uint64_t(count)*100000000u/(t-start);
      count=0; start=t;
    }
    xSemaphoreTake(guard,portMAX_DELAY);
    latest->size=f->len; latest->fps100=rate; latest->fast=fast;
    if(!++latest->seq) ++latest->seq;
    memcpy(latest->jpeg,f->buf,f->len);
    xSemaphoreGive(guard);
    esp_camera_fb_return(f);
  }
}

static bool copyLatest(Packet *p,uint32_t after) {
  xSemaphoreTake(guard,portMAX_DELAY);
  bool fresh=latest->seq && latest->seq!=after;
  if(fresh) memcpy(p,latest,16+latest->size);
  xSemaphoreGive(guard);
  return fresh;
}

static bool sendAll(int sock, const void *data, size_t len) {
  auto src=static_cast<const uint8_t *>(data);
  while(len) {
    int n=send(sock,src,len,0);
    if(n<=0) return false;
    src+=n; len-=n;
  }
  return true;
}

static void videoTask(void *arg) {
  auto r=(httpd_req_t *)arg;
  int sock=httpd_req_to_sockfd(r),on=1;
  setsockopt(sock,IPPROTO_TCP,TCP_NODELAY,&on,sizeof(on));
  auto p=(Packet *)ps_malloc(sizeof(Packet));
  uint32_t sent=0, last=millis();
  // Use a close-delimited HTTP response. No tiny chunk header/trailer writes.
  static constexpr char header[] =
    "HTTP/1.1 200 OK\r\nContent-Type: application/octet-stream\r\n"
    "Cache-Control: no-store\r\nX-Content-Type-Options: nosniff\r\nConnection: close\r\n\r\n";
  bool connected=p && sendAll(sock,header,sizeof(header)-1);
  while(connected && millis()-last<4000) {
    if(!copyLatest(p,sent)) {vTaskDelay(2);continue;}
    sent=p->seq;
    if(!sendAll(sock,p,16+p->size)) break;
    last=millis();
  }
  free(p);
  auto handle=r->handle;
  httpd_req_async_handler_complete(r);
  httpd_sess_trigger_close(handle,sock);
  --streams;
  vTaskDelete(nullptr);
}

static esp_err_t capture(httpd_req_t *req) {
  char auth[64] = {};
  if (httpd_req_get_hdr_value_str(req, "Authorization", auth, sizeof(auth)) != ESP_OK ||
      strcmp(auth, "Bearer " VIEW_KEY) != 0)
    return httpd_resp_send_err(req, HTTPD_403_FORBIDDEN, "Key required");
  httpd_resp_set_hdr(req,"Cache-Control","no-store");
  if(cameraError!=ESP_OK) {
    httpd_resp_set_status(req,"503 Service Unavailable");
    return httpd_resp_sendstr(req,esp_err_to_name(cameraError));
  }
  if(req->method==HTTP_POST) {
    char value[4]={};
    if(req->content_len || httpd_req_get_hdr_value_str(req,"X-Fast",value,sizeof(value))!=ESP_OK ||
       (strcmp(value,"0") && strcmp(value,"1")))
      return httpd_resp_send_err(req,HTTPD_400_BAD_REQUEST,"Bad mode");
    wantFast=value[0]=='1';
    return httpd_resp_sendstr(req,"OK");
  }
  if(!strcmp(req->uri,"/stream")) {
    if(streams>=3) {
      httpd_resp_set_status(req,"503 Service Unavailable");
      return httpd_resp_sendstr(req,"Busy");
    }
    httpd_req_t *copy=nullptr;
    if(httpd_req_async_handler_begin(req,&copy)!=ESP_OK)return ESP_FAIL;
    ++streams;
    if(xTaskCreatePinnedToCore(videoTask,"jpeg",5120,copy,4,nullptr,0)!=pdPASS) {
      --streams;httpd_req_async_handler_complete(copy);return ESP_FAIL;
    }
    return ESP_OK;
  }
  auto p=(Packet *)ps_malloc(sizeof(Packet));
  if(!p) return httpd_resp_send_err(req,HTTPD_500_INTERNAL_SERVER_ERROR,"Frame memory");
  httpd_resp_set_type(req,"image/jpeg");
  bool ready=copyLatest(p,0);
  if(!ready)httpd_resp_set_status(req,"503 Service Unavailable");
  esp_err_t rc=httpd_resp_send(req,(const char*)p->jpeg,ready?p->size:0);
  free(p);
  return rc;
}

static void startHttp() {
  httpd_config_t cfg = HTTPD_DEFAULT_CONFIG();
  cfg.lru_purge_enable = true;
  cfg.send_wait_timeout = 3;
  cfg.recv_wait_timeout = 3;
  if (httpd_start(&server, &cfg) != ESP_OK) return;
  httpd_uri_t uri = {};
  uri.method = HTTP_GET;
  uri.uri = "/";
  uri.handler = indexPage;
  httpd_register_uri_handler(server, &uri);
  uri.uri = "/capture";
  uri.handler = capture;
  httpd_register_uri_handler(server, &uri);
  uri.uri = "/stream";
  httpd_register_uri_handler(server, &uri);
  uri.uri = "/mode";
  uri.method = HTTP_POST;
  httpd_register_uri_handler(server, &uri);
}

static void report() {
  Serial.printf("Camera=%s PID=0x%04X PSRAM=%u WiFi=%d\n",
                esp_err_to_name(cameraError), sensorId, ESP.getPsramSize(), WiFi.status());
  if (WiFi.isConnected()) {
    Serial.printf("HTTP=%s http://%s/ http://%s.local/ RSSI=%d\n",
                  server ? "OK" : "ERROR", WiFi.localIP().toString().c_str(), HOST, WiFi.RSSI());
  }
}

void setup() {
  Serial.begin(115200);
  cameraError = startCamera();
  if (cameraError==ESP_OK) {
    guard=xSemaphoreCreateMutex();
    latest=(Packet*)ps_calloc(1,sizeof(Packet));
    if(!guard || !latest || xTaskCreatePinnedToCore(grabFrames,"frames",5120,nullptr,5,nullptr,1)!=pdPASS)
      cameraError=ESP_ERR_NO_MEM;
  }
  WiFi.persistent(false);
  WiFi.mode(WIFI_STA);
  WiFi.setHostname(HOST);
  WiFi.setAutoReconnect(true);
  WiFi.setSleep(false);
  WiFi.begin(WIFI_NAME, WIFI_PASS);
  report();
}

void loop() {
  static bool online = false;
  static uint32_t retryAt = millis(), lastReport = 0;
  uint32_t now = millis();
  if (WiFi.isConnected()) {
    if (!online) {
      online = true;
      if (MDNS.begin(HOST)) MDNS.addService("http", "tcp", 80);
      lastReport = 0;
    }
    if (!server) startHttp();
  } else {
    if (online) {
      online = false;
      MDNS.end();
      retryAt = now;
    }
    if (now - retryAt > 20000) {
      WiFi.reconnect();
      retryAt = now;
    }
  }
  if (!lastReport || now - lastReport >= 5000) {
    report();
    lastReport = now;
  }
  delay(250);
}
