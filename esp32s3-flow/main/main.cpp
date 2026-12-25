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
#include "flow.hpp"
#include "img_converters.h"
#include "lwip/sockets.h"
#include <cstddef>
#include "page.h"
#include "secrets.h"
#include "esp_ota_ops.h"

namespace {
using namespace flow;
constexpr char tag[]="Flow";
constexpr char host[]="s3flow";
esp_netif_t *net;
std::atomic<int> desired{3};
struct Packet {
    uint32_t magic, seq, timestamp, dt, compute, fps100, mode, mean;
    Field field;
    uint8_t gray[N];
};
static_assert(sizeof(Packet)==19624);
Packet *front,*back;
SemaphoreHandle_t guard;
Image *prev,*next;
std::atomic<int> streamCount{0};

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
    c.pixel_format = PIXFORMAT_GRAYSCALE;
    c.frame_size = FRAMESIZE_QQVGA;
    c.jpeg_quality = 12;
    c.fb_location = CAMERA_FB_IN_PSRAM;
    c.fb_count = 3;
    c.grab_mode = CAMERA_GRAB_LATEST;
    ESP_ERROR_CHECK(esp_camera_init(&c));
    sensor_t *s = esp_camera_sensor_get();
    if (s->id.PID == OV3660_PID) {
        s->set_vflip(s, 1);
        s->set_brightness(s, 1);
    }
    ESP_LOGI(tag, "camera pid=0x%x", s->id.PID);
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

// Same 50 MHz system clock and 10 MHz PCLK as the driver's JPEG preset.
// Shrink the sensor readout window, keeping 2x binning and Y8 scaling.
bool configure(int m){
    auto s=esp_camera_sensor_get();
    if(s->id.PID!=OV3660_PID)return false;
    int width=m==3?768:m==2?896:m==1?1280:2048, height=width*3/4;
    int x=(2048-width)/2,y=(1536-height)/2;
    int hts=m==3?1060:m==2?1120:m==1?1560:2300, vts=m==3?320:m==2?374:m==1?510:783;
    if(s->set_pll(s,0,30,1,0,3,0,1,10) ||
       s->set_res_raw(s,x,y,x+width+31,y+height+11,8,2,hts,vts,W,H,true,true)) return false;
    int step50=500000/hts,step60=416667/hts;
    if(s->set_reg(s,0x3a08,65535,step50) || s->set_reg(s,0x3a0a,65535,step60) ||
       s->set_reg(s,0x3a0e,255,std::max(1,(vts-5)/step50)) ||
       s->set_reg(s,0x3a0d,255,std::max(1,(vts-5)/step60)))return false;
    ESP_LOGI(tag,"mode=%d window=%dx%d",m,width,height);
    return true;
}

uint32_t snapshot(Packet *dest,uint32_t last){
    xSemaphoreTake(guard,portMAX_DELAY);
    uint32_t n=front->seq;
    if(n!=last)memcpy(dest,front,sizeof(Packet));
    xSemaphoreGive(guard);
    return n;
}
constexpr size_t head=offsetof(Packet,gray);
struct Encoded {
    uint32_t size;
    uint8_t data[head+N*2];
};
size_t writeJpeg(void *arg,size_t index,const void *bytes,size_t n){
    auto enc=(Encoded*)arg;
    if(index+n>N*2)return 0;
    if(n)memcpy(enc->data+head+index,bytes,n);
    enc->size=head+index+n;
    return n;
}
SemaphoreHandle_t encodeLock;
void sender(void* arg){
    auto r=(httpd_req_t*)arg;
    auto p=(Packet*)heap_caps_malloc(sizeof(Packet),MALLOC_CAP_SPIRAM);
    uint32_t last=0;
    auto enc=(Encoded*)heap_caps_malloc(sizeof(Encoded),MALLOC_CAP_SPIRAM);
    int on=1;
    setsockopt(httpd_req_to_sockfd(r),IPPROTO_TCP,TCP_NODELAY,&on,sizeof(on));
    if(p&&enc){
        while(true){
            uint32_t n=snapshot(p,last);
            if(n==last){vTaskDelay(2);continue;}
            last=n;
            memcpy(enc->data,p,head);
            enc->size=0;
            xSemaphoreTake(encodeLock,portMAX_DELAY);
            bool ok=fmt2jpg_cb(p->gray,N,W,H,PIXFORMAT_GRAYSCALE,64,writeJpeg,enc);
            xSemaphoreGive(encodeLock);
            if(!ok||enc->size<=head)break;
            if(httpd_resp_send_chunk(r,(const char*)enc,4+enc->size)!=ESP_OK)break;
        }
    }
    free(p);free(enc);
    int sock=httpd_req_to_sockfd(r);
    auto server=r->handle;
    httpd_req_async_handler_complete(r);
    httpd_sess_trigger_close(server,sock);
    streamCount--;
    vTaskDelete(nullptr);
}
esp_err_t data(httpd_req_t *r){
    char auth[64]={};
    if(httpd_req_get_hdr_value_str(r,"Authorization",auth,sizeof(auth))!=ESP_OK ||
       strcmp(auth,"Bearer " VIEW_KEY))
        return httpd_resp_send_err(r,HTTPD_403_FORBIDDEN,"Key required");
    if(r->method==HTTP_POST){
        char v[4]={};
        if(httpd_req_get_hdr_value_str(r,"X-Mode",v,sizeof(v))!=ESP_OK ||
           v[0]<'0'||v[0]>'3'||v[1]||r->content_len)
            return httpd_resp_send_err(r,HTTPD_400_BAD_REQUEST,"Invalid mode");
        desired.store(v[0]-'0');
        return httpd_resp_sendstr(r,"OK");
    }
    httpd_resp_set_hdr(r,"Cache-Control","no-store");
    httpd_resp_set_type(r,"application/octet-stream");
    if(!strcmp(r->uri,"/stream")){
        if(streamCount.load()>=2){httpd_resp_set_status(r,"503 Service Unavailable");return httpd_resp_sendstr(r,"Busy");}
        httpd_req_t *copy=nullptr;
        if(httpd_req_async_handler_begin(r,&copy)!=ESP_OK)return ESP_FAIL;
        streamCount++;
        if(xTaskCreatePinnedToCore(sender,"stream",8192,copy,4,nullptr,0)!=pdPASS){
            streamCount--;
            httpd_req_async_handler_complete(copy);
            return ESP_FAIL;
        }
        return ESP_OK;
    }
    auto p=(Packet*)heap_caps_malloc(sizeof(Packet),MALLOC_CAP_SPIRAM);
    if(!p)return ESP_FAIL;
    auto n=snapshot(p,0);
    if(!n)httpd_resp_set_status(r,"204 No Content");
    auto res=httpd_resp_send(r,(const char*)p,n?sizeof(Packet):0);
    free(p);
    return res;
}
void serve(){
    httpd_config_t cfg=HTTPD_DEFAULT_CONFIG();
    cfg.stack_size=6144;
    cfg.core_id=0;
    cfg.lru_purge_enable=true;
    cfg.send_wait_timeout=2;
    cfg.recv_wait_timeout=3;
    httpd_handle_t server=nullptr;
    ESP_ERROR_CHECK(httpd_start(&server,&cfg));
    httpd_uri_t route={};
    route.uri="/";route.method=HTTP_GET;route.handler=page;
    ESP_ERROR_CHECK(httpd_register_uri_handler(server,&route));
    route.handler=data;
    for(auto path:{"/frame","/stream","/mode"}){
        route.uri=path;
        route.method=!strcmp(path,"/mode")?HTTP_POST:HTTP_GET;
        ESP_ERROR_CHECK(httpd_register_uri_handler(server,&route));
    }
}
void run(){
    int mode=-1,discard=0;
    uint32_t last=0,seq=0,started=0,num=0,fps=0;
    uint64_t cost=0;
    while(true){
        int m=desired.load();
        if(m!=mode){
            if(!configure(m)){ESP_LOGE(tag,"window setup failed");desired=0;vTaskDelay(100);continue;}
            mode=m; discard=6;last=num=fps=0;cost=0;
        }
        auto fb=esp_camera_fb_get();
        if(!fb||fb->len!=N){
            if(fb)esp_camera_fb_return(fb);
            ESP_LOGW(tag,"bad frame, falling back");
            if(mode>0)desired=mode-1;
            continue;
        }
        if(discard>0){esp_camera_fb_return(fb);discard--;continue;}
        uint32_t t=esp_timer_get_time(), ts=uint32_t(fb->timestamp.tv_sec)*1000000u+fb->timestamp.tv_usec;
        next->load(fb->buf);
        esp_camera_fb_return(fb);
        uint32_t dt=ts-last;
        if(!last || dt>150000){
            last=ts; started=t; num=0;cost=0;
            std::swap(prev,next);continue;
        }
        last=ts;
        compute(*prev,*next,back->field);
        uint32_t us=uint32_t(esp_timer_get_time())-t;
        num++;cost+=us;
        uint32_t elapsed=t-started;
        int mean=0;
        for(int k=0;k<N;k+=64) mean+=next->y[k];
        mean/=N/64;
        if(elapsed>=1000000u){
            fps=uint64_t(num)*100000000/elapsed;
            ESP_LOGI(tag,"mode=%d fps100=%lu avg_us=%lu valid=%u moving=%u mean=%d dt=%lu seq=%lu",mode,
                (unsigned long)fps,(unsigned long)(cost/num),back->field.valid,back->field.moving,mean,(unsigned long)dt,(unsigned long)seq);
            started=t;num=0;cost=0;
        }
        back->magic=0x31574c46;back->seq=++seq;back->timestamp=ts;back->dt=dt;
        back->compute=us;back->fps100=fps;back->mode=mode;back->mean=mean;
        memcpy(back->gray,next->y,N);
        xSemaphoreTake(guard,portMAX_DELAY);
        std::swap(front,back);
        xSemaphoreGive(guard);
        std::swap(prev,next);
    }
}
}
extern "C" void app_main(){
    guard=xSemaphoreCreateMutex();
    encodeLock=xSemaphoreCreateMutex();
    prev=(Image*)heap_caps_malloc(sizeof(Image),MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT);
    next=(Image*)heap_caps_malloc(sizeof(Image),MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT);
    front=(Packet*)heap_caps_calloc(1,sizeof(Packet),MALLOC_CAP_SPIRAM);
    back=(Packet*)heap_caps_calloc(1,sizeof(Packet),MALLOC_CAP_SPIRAM);
    if(!encodeLock||!guard||!prev||!next||!front||!back)abort();
    camera();connectWifi();announceCamera();
    int64_t start=esp_timer_get_time();
    bool ok=flow::selftest(*prev,*next,back->field,[](const Image& a,const Image& b,Field& v,int shift){
        int64_t t=esp_timer_get_time();
        compute(a,b,v);
        ESP_LOGI(tag,"texture shift=%d dx16=%d dy16=%d valid=%u us=%lld",shift,v.dx,v.dy,v.valid,esp_timer_get_time()-t);
    });
    ESP_LOGI(tag,"active=%s synthetic shift test=%s",esp_ota_get_running_partition()->label,ok?"PASS":"FAIL");
    ESP_LOGI(tag,"selftest_us=%lld final dx16=%d dy16=%d valid=%u moving=%u",esp_timer_get_time()-start,
        back->field.dx,back->field.dy,back->field.valid,back->field.moving);
    serve();run();
}
