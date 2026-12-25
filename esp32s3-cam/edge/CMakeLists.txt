cmake_minimum_required(VERSION 3.22)
set(EXTRA_COMPONENT_DIRS "${CMAKE_CURRENT_LIST_DIR}/../private/components")
set(COMPONENTS main esp_jpeg)
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
project(s3yolo)
# esp32-camera normally receives this dependency from the component manager.
target_link_libraries(__idf_esp32-camera PUBLIC idf::esp_jpeg)
