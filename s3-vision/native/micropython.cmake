include(${CMAKE_CURRENT_LIST_DIR}/work/micropython-camera-API-0.8.0/micropython.cmake)
add_library(usermod_s3_sensor INTERFACE)
target_sources(usermod_s3_sensor INTERFACE ${CMAKE_CURRENT_LIST_DIR}/sensor.c ${CMAKE_CURRENT_LIST_DIR}/vision_image.c)
target_link_libraries(usermod INTERFACE usermod_s3_sensor)
