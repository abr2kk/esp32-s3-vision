idf_component_register(SRCS "main.cpp" INCLUDE_DIRS "." "../../CameraWeb"
    REQUIRES esp_wifi esp_event esp_netif nvs_flash esp_http_server esp32-camera
             coco_detect esp-dl esp_timer mdns esp_psram)
if(NOT CMAKE_BUILD_EARLY_EXPANSION)
    set(generator "${CMAKE_CURRENT_LIST_DIR}/../small_model.py")
    set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${generator}")
    foreach(width 64 96 128 160)
        execute_process(COMMAND "${PYTHON}" "${generator}" "${BUILD_DIR}/small${width}.h" "${width}"
                        COMMAND_ERROR_IS_FATAL ANY)
    endforeach()
    target_include_directories(${COMPONENT_LIB} PRIVATE "${BUILD_DIR}")
    target_add_binary_data(${COMPONENT_LIB} "${CMAKE_CURRENT_LIST_DIR}/../../private/components/esp32-camera/test/pictures/test_outside.jpeg" BINARY)
endif()
