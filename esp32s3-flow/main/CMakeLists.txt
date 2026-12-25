idf_component_register(SRCS "main.cpp" INCLUDE_DIRS "." "../private"
 REQUIRES esp_wifi esp_event esp_netif nvs_flash esp_http_server esp32-camera
           esp_timer mdns esp_psram app_update)
