#pragma once
#include "py/runtime.h"
#include "esp_camera.h"

typedef struct {
    mp_obj_base_t base;
    uint16_t w, h;
    uint8_t fmt;
    bool sent;
    size_t length;
    uint8_t *pixels;
} frame_t;

extern const mp_obj_type_t frame_type;
MP_DECLARE_CONST_FUN_OBJ_1(show_obj);
frame_t *vision_alloc(int w, int h, int fmt, size_t length);
