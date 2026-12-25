// S3 Vision P2. Native MicroPython bindings for the ESP32-S3 camera.
// The camera component owns DMA buffers. Each Image owns its pixels on the GC heap.
#include <string.h>
#include "py/runtime.h"
#include "py/mphal.h"
#include "py/mperrno.h"
#include "shared/tinyusb/mp_usbd_cdc.h"
#include "esp_camera.h"

extern const mp_obj_module_t camera_module;
#include "vision_image.h"

enum { BAR, GAIN, EXPOSURE, WHITEBAL, HMIRROR, VFLIP, BRIGHTNESS, CONTRAST, SATURATION };
static const qstr properties[] = {
    [BAR]=MP_QSTR_colorbar, [GAIN]=MP_QSTR_gain_ctrl, [EXPOSURE]=MP_QSTR_exposure_ctrl,
    [WHITEBAL]=MP_QSTR_whitebal, [HMIRROR]=MP_QSTR_hmirror, [VFLIP]=MP_QSTR_vflip,
    [BRIGHTNESS]=MP_QSTR_brightness, [CONTRAST]=MP_QSTR_contrast, [SATURATION]=MP_QSTR_saturation,
};

typedef struct {
    int settings[MP_ARRAY_SIZE(properties)];
    unsigned changed;
    mp_obj_t cam, last;
    int fs, fmt, quality, fps, exposure_us;
    int x, y, w, h;
    bool live, fast;
} state_t;

MP_REGISTER_ROOT_POINTER(void *s3_sensor_state);

static void full_frame(state_t *s) {
    s->x = s->y = 0;
    s->w = resolution[s->fs].width;
    s->h = resolution[s->fs].height;
}

static void defaults(state_t *s) {
    bool live = s->live;
    *s = (state_t){.live=live, .fs=FRAMESIZE_QVGA, .fmt=PIXFORMAT_JPEG, .quality=82};
    full_frame(s);
}

static state_t *state(void) {
    state_t *s = MP_STATE_VM(s3_sensor_state);
    if (!s) {
        s = m_new0(state_t, 1);
        MP_STATE_VM(s3_sensor_state) = s;
        defaults(s);
    }
    return s;
}

static mp_obj_t call0(mp_obj_t obj, qstr method) {
    mp_obj_t args[2];
    mp_load_method(obj, method, args);
    return mp_call_method_n_kw(0, 0, args);
}

static void close_camera(state_t *s) {
    if (s->cam) {
        call0(s->cam, MP_QSTR_deinit);
        s->cam = MP_OBJ_NULL;
    }
    s->last = MP_OBJ_NULL;
}

static void apply_setting(mp_obj_t cam, int index, int value) {
    mp_store_attr(cam, properties[index], mp_obj_new_int(value));
    // The OV3660 driver enables rolling bars (0xC0). Clear only the
    // rolling bit to provide a stationary reference across snapshots.
    if (properties[index] == MP_QSTR_colorbar && value) {
        sensor_t *dev = esp_camera_sensor_get();
        if (dev && dev->id.PID == OV3660_PID && dev->set_reg(dev, 0x503d, 0x40, 0)) {
            mp_raise_OSError(MP_EIO);
        }
    }
}

// OV3660, 20 MHz XCLK. Units are MHz for SYSCLK, clocks for HTS,
// lines for VTS. Raw modes transmit two bytes/pixel even for grayscale.
typedef struct {
    int width, hts, min_vts, mhz, pdiv;
} timing_t;

static timing_t profile(state_t *s) {
    bool jpeg = s->fmt == PIXFORMAT_JPEG;
    if (!s->fast) {
        if (jpeg) return (timing_t){2048,2300,783,50,10};
        if (s->fs == FRAMESIZE_VGA) return (timing_t){2048,2300,783,20,2};
        return (timing_t){2048,2300,783,50,5};
    }
    if (s->fs == FRAMESIZE_QQVGA) {
        // The 768-wide window with HTS 1060 gave green flashes even at
        // 30 fps. Use a half-width crop and allow a full 10 ms exposure.
        return (timing_t){1024,1300,416,50,jpeg ? 10 : 5};
    }
    if (s->fs == FRAMESIZE_QVGA) {
        return (timing_t){1280,1560,510,jpeg ? 50 : 40,jpeg ? 10 : 4};
    }
    return (timing_t){1536,1800,600,jpeg ? 50 : 20,jpeg ? 10 : 2};
}

static timing_t timing(state_t *s) {
    timing_t t = profile(s);
    // OV3660 stops extending the frame at 32768 lines. Increase horizontal
    // blanking for 1 fps on the smallest window, keeping the same PLL.
    if (s->fps == 1 && t.hts < 1600) t.hts = 2000;
    return t;
}

static int total_lines(timing_t t, int fps) {
    if (!fps || fps >= 1000) return t.min_vts;
    int divisor = t.hts * fps;
    int vts = (t.mhz * 1000000 + divisor - 1) / divisor;
    return MAX(vts, t.min_vts);
}

static int write_exposure(sensor_t *dev, timing_t t, int vts, int us) {
    int lines = ((int64_t)us * t.mhz + t.hts/2) / t.hts;
    return dev->set_aec_value(dev, MAX(1, MIN(lines,vts-4)));
}

static void configure_readout(state_t *s, bool init) {
    sensor_t *dev = esp_camera_sensor_get();
    timing_t t = timing(s);
    int w = t.width, h = w*3/4, x = (2048-w)/2, y = (1536-h)/2;
    int vts = total_lines(t, s->fps);
    int step50 = t.mhz*10000/t.hts, step60 = t.mhz*1000000/(120*t.hts);
    int mult = t.mhz*3/5;
    if (!dev || dev->id.PID != OV3660_PID || dev->xclk_freq_hz != 20000000 ||
        (init && (dev->set_pll(dev,0,mult,1,0,3,0,1,t.pdiv) ||
            dev->set_res_raw(dev,x,y,x+w+31,y+h+11,8,2,t.hts,vts,
                resolution[s->fs].width,resolution[s->fs].height,true,true))) ||
        (!init && (dev->set_reg(dev,0x380c,65535,t.hts) || dev->set_reg(dev,0x380e,65535,vts))) ||
        dev->set_reg(dev,0x3a02,65535,vts-4) || dev->set_reg(dev,0x3a14,65535,vts-4) ||
        dev->set_reg(dev,0x3a08,65535,step50) || dev->set_reg(dev,0x3a0a,65535,step60) ||
        dev->set_reg(dev,0x3a0e,255,MIN(63,MAX(1,(vts-5)/step50))) ||
        dev->set_reg(dev,0x3a0d,255,MIN(63,MAX(1,(vts-5)/step60))) ||
        (s->exposure_us && (dev->set_exposure_ctrl(dev,0) ||
            write_exposure(dev,t,vts,s->exposure_us)))) {
        close_camera(s);
        mp_raise_OSError(MP_EIO);
    }
    // Drain stale buffers after PLL/geometry changes.
    if (init) {
        for (int i=0; i<3; i++) {
            if (call0(s->cam, MP_QSTR_capture) == mp_const_none) {
                close_camera(s);
                mp_raise_OSError(MP_ETIMEDOUT);
            }
        }
    }
}

static mp_obj_t set_fast_mode(mp_obj_t value) {
    state_t *s = state();
    bool enable = mp_obj_is_true(value);
    if (enable != s->fast) {
        close_camera(s);
        s->fast = enable;
    }
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_1(set_fast_mode_obj, set_fast_mode);

static mp_obj_t set_framerate(mp_obj_t value) {
    state_t *s = state();
    int fps = value == mp_const_none ? 0 : mp_obj_get_int(value);
    if (fps < 0) mp_raise_ValueError(MP_ERROR_TEXT("negative fps"));
    if (fps != s->fps) {
        s->fps = fps;
        if (s->cam) configure_readout(s,false);
    }
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_1(set_framerate_obj, set_framerate);

static mp_obj_t get_framerate(void) {
    state_t *s = state();
    timing_t t = timing(s);
    return mp_obj_new_float(t.mhz*1000000.0f/(t.hts*total_lines(t,s->fps)));
}
static MP_DEFINE_CONST_FUN_OBJ_0(get_framerate_obj, get_framerate);

static mp_obj_t set_fast_grayscale(mp_obj_t value) {
    state_t *s = state();
    bool enable = mp_obj_is_true(value);
    if (enable && (s->fmt != PIXFORMAT_GRAYSCALE || s->fs != FRAMESIZE_QQVGA)) {
        mp_raise_ValueError(MP_ERROR_TEXT("fast mode requires GRAYSCALE QQVGA"));
    }
    return set_fast_mode(value);
}
static MP_DEFINE_CONST_FUN_OBJ_1(set_fast_grayscale_obj, set_fast_grayscale);

static mp_obj_t open_camera(state_t *s) {
    if (!s->cam) {
        mp_obj_t ctor = mp_load_attr(MP_OBJ_FROM_PTR(&camera_module), MP_QSTR_Camera);
        mp_obj_t args[] = {
            MP_OBJ_NEW_QSTR(MP_QSTR_pixel_format), MP_OBJ_NEW_SMALL_INT(s->fmt),
            MP_OBJ_NEW_QSTR(MP_QSTR_frame_size), MP_OBJ_NEW_SMALL_INT(s->fs),
            MP_OBJ_NEW_QSTR(MP_QSTR_jpeg_quality), MP_OBJ_NEW_SMALL_INT(s->quality),
            MP_OBJ_NEW_QSTR(MP_QSTR_fb_count), MP_OBJ_NEW_SMALL_INT(2),
            MP_OBJ_NEW_QSTR(MP_QSTR_grab_mode), MP_OBJ_NEW_SMALL_INT(CAMERA_GRAB_LATEST),
        };
        s->cam = mp_call_function_n_kw(ctor, 0, MP_ARRAY_SIZE(args)/2, args);
        mp_store_attr(s->cam, MP_QSTR_vflip, mp_const_true);
        configure_readout(s,true);
        for (unsigned i = 0; i < MP_ARRAY_SIZE(properties); i++) {
            if (s->changed & (1u << i)) {
                apply_setting(s->cam, i, s->settings[i]);
            }
        }
    }
    return s->cam;
}

static mp_obj_t reset(void) {
    state_t *s = state();
    close_camera(s);
    defaults(s);
    open_camera(s);
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_0(reset_obj, reset);

static mp_obj_t shutdown(void) {
    close_camera(state());
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_0(shutdown_obj, shutdown);

static mp_obj_t set_framesize(mp_obj_t value) {
    state_t *s = state();
    int fs = mp_obj_get_int(value);
    if (fs != FRAMESIZE_QQVGA && fs != FRAMESIZE_QVGA && fs != FRAMESIZE_VGA) {
        mp_raise_ValueError(MP_ERROR_TEXT("expected QQVGA, QVGA or VGA"));
    }
    if (s->fs != fs) {
        close_camera(s);
        s->fast = false;
        s->fs = fs;
    }
    full_frame(s);
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_1(set_framesize_obj, set_framesize);

static mp_obj_t set_pixformat(mp_obj_t value) {
    state_t *s = state();
    int fmt = mp_obj_get_int(value);
    if (fmt != PIXFORMAT_JPEG && fmt != PIXFORMAT_GRAYSCALE && fmt != PIXFORMAT_RGB565) {
        mp_raise_ValueError(MP_ERROR_TEXT("expected JPEG, GRAYSCALE or RGB565"));
    }
    if (fmt != s->fmt) {
        close_camera(s);
        s->fast = false;
        s->fmt = fmt;
        full_frame(s);
    }
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_1(set_pixformat_obj, set_pixformat);

static mp_obj_t stream(mp_obj_t enable) {
    state_t *s = state();
    s->live = mp_obj_is_true(enable);
    s->last = MP_OBJ_NULL;
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_1(stream_obj, stream);

static void usb_write(const void *data, size_t len) {
    if (mp_usbd_cdc_tx_strn(data, len) != len) {
        mp_raise_OSError(MP_ETIMEDOUT);
    }
}

static mp_obj_t show(mp_obj_t self) {
    frame_t *f = MP_OBJ_TO_PTR(self);
    if (state()->live) {
        if (f->w>640 || f->h>480 || f->length>640*480*2) {
            mp_raise_ValueError(MP_ERROR_TEXT("preview exceeds Studio limits"));
        }
        char header[64];
        char fmt = f->fmt == PIXFORMAT_JPEG ? 'J' : f->fmt == PIXFORMAT_RGB565 ? 'R' : 'G';
        int n = snprintf(header, sizeof(header), "\x1eSV1[\"%c\",%u,%u,%u,[]]\n",
            fmt, (unsigned)f->w, (unsigned)f->h, (unsigned)f->length);
        usb_write(header, n);
        usb_write(f->pixels, f->length);
        f->sent = true;
    }
    return self;
}
MP_DEFINE_CONST_FUN_OBJ_1(show_obj, show);

static mp_obj_t capture(state_t *s) {
    mp_obj_t data = call0(open_camera(s), MP_QSTR_capture);
    if (data == mp_const_none) {
        mp_raise_OSError(MP_ETIMEDOUT);
    }
    return data;
}

static mp_obj_t snapshot(void) {
    state_t *s = state();
    if (s->last && !((frame_t *)MP_OBJ_TO_PTR(s->last))->sent) {
        show(s->last);
    }
    s->last = MP_OBJ_NULL;
    mp_buffer_info_t b;
    mp_get_buffer_raise(capture(s), &b, MP_BUFFER_READ);
    int bpp = s->fmt == PIXFORMAT_RGB565 ? 2 : 1;
    int stride = bpp * resolution[s->fs].width;
    bool jpeg = s->fmt == PIXFORMAT_JPEG;
    if (!b.len || (!jpeg && b.len != stride * resolution[s->fs].height)) {
        mp_raise_OSError(MP_EIO);
    }
    size_t n = jpeg ? b.len : s->w * s->h * bpp;
    frame_t *f = vision_alloc(s->w, s->h, s->fmt, n);
    if (n == b.len) {
        memcpy(f->pixels, b.buf, n);
    } else {
        const uint8_t *src = (const uint8_t *)b.buf + s->y * stride + s->x * bpp;
        size_t row = s->w * bpp;
        for (int y = 0; y < s->h; y++) {
            memcpy(f->pixels + y * row, src + y * stride, row);
        }
    }
    if (s->live) {
        s->last = MP_OBJ_FROM_PTR(f);
    }
    return MP_OBJ_FROM_PTR(f);
}
static MP_DEFINE_CONST_FUN_OBJ_0(snapshot_obj, snapshot);

static mp_obj_t skip_frames(size_t n, const mp_obj_t *args, mp_map_t *kw) {
    static const mp_arg_t allowed[] = {
        {MP_QSTR_n, MP_ARG_OBJ, {.u_obj=mp_const_none}},
        {MP_QSTR_time, MP_ARG_OBJ, {.u_obj=mp_const_none}},
    };
    mp_arg_val_t v[2];
    mp_arg_parse_all(n, args, kw, 2, allowed, v);
    bool count = v[0].u_obj != mp_const_none;
    bool timed = v[1].u_obj != mp_const_none || !count;
    int left = count ? mp_obj_get_int(v[0].u_obj) : 0;
    int ms = v[1].u_obj == mp_const_none ? 300 : mp_obj_get_int(v[1].u_obj);
    if (left < 0 || ms < 0) {
        mp_raise_ValueError(MP_ERROR_TEXT("negative n or time"));
    }
    state_t *s = state();
    uint32_t start = mp_hal_ticks_ms();
    while ((!count || left) && (!timed || (uint32_t)(mp_hal_ticks_ms()-start) < (uint32_t)ms)) {
        capture(s);
        if (count) { left--; }
        mp_handle_pending(true);
    }
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_KW(skip_frames_obj, 0, skip_frames);

static mp_obj_t set_windowing(size_t n, const mp_obj_t *a) {
    state_t *s = state();
    int fw = resolution[s->fs].width, fh = resolution[s->fs].height;
    if (n == 1) {
        mp_obj_t *items;
        mp_obj_get_array(a[0], &n, &items);
        a = items;
    }
    if (n != 2 && n != 4) {
        mp_raise_ValueError(MP_ERROR_TEXT("expected w,h or x,y,w,h"));
    }
    int64_t w = mp_obj_get_int(a[n-2]), h = mp_obj_get_int(a[n-1]);
    int64_t x = n == 4 ? mp_obj_get_int(a[0]) : (fw-w)/2;
    int64_t y = n == 4 ? mp_obj_get_int(a[1]) : (fh-h)/2;
    int64_t right = MIN(fw, x+w), bottom = MIN(fh, y+h);
    x = MAX(x, 0);
    y = MAX(y, 0);
    if (right <= x || bottom <= y) {
        mp_raise_ValueError(MP_ERROR_TEXT("empty ROI"));
    }
    if (s->fmt == PIXFORMAT_JPEG && (x || y || right != fw || bottom != fh)) {
        mp_raise_msg(&mp_type_NotImplementedError, MP_ERROR_TEXT("crop requires RGB565 or GRAYSCALE"));
    }
    s->x = x; s->y = y; s->w = right-x; s->h = bottom-y;
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(set_windowing_obj, 1, 4, set_windowing);

static mp_obj_t get_windowing(void) {
    state_t *s = state();
    mp_obj_t values[] = {MP_OBJ_NEW_SMALL_INT(s->x), MP_OBJ_NEW_SMALL_INT(s->y),
        MP_OBJ_NEW_SMALL_INT(s->w), MP_OBJ_NEW_SMALL_INT(s->h)};
    return mp_obj_new_tuple(4, values);
}
static MP_DEFINE_CONST_FUN_OBJ_0(get_windowing_obj, get_windowing);

static mp_obj_t set_quality(mp_obj_t value) {
    state_t *s = state();
    int q = mp_obj_get_int(value);
    if (q < 0 || q > 100) {
        mp_raise_ValueError(MP_ERROR_TEXT("quality must be 0..100"));
    }
    if (s->cam && s->fmt == PIXFORMAT_JPEG) {
        mp_store_attr(s->cam, MP_QSTR_quality, value);
    }
    s->quality = q;
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_1(set_quality_obj, set_quality);

static mp_obj_t control(int i, int value) {
    state_t *s = state();
    apply_setting(open_camera(s), i, value);
    s->settings[i] = value;
    s->changed |= 1u << i;
    return mp_const_none;
}
// Read the device, independently of the camera driver's cached status.
static mp_obj_t read_reg(mp_obj_t address) {
    int reg = mp_obj_get_int(address);
    if (reg < 0 || reg > 65535) {
        mp_raise_ValueError(MP_ERROR_TEXT("register out of range"));
    }
    open_camera(state());
    sensor_t *dev = esp_camera_sensor_get();
    int v = dev && dev->get_reg ? dev->get_reg(dev, reg, 0xff) : -1;
    if (v < 0) {
        mp_raise_OSError(MP_EIO);
    }
    return MP_OBJ_NEW_SMALL_INT(v);
}
static MP_DEFINE_CONST_FUN_OBJ_1(read_reg_obj, read_reg);

static mp_obj_t get_exposure_us(void) {
    state_t *s = state();
    open_camera(s);
    timing_t t = timing(s);
    sensor_t *dev = esp_camera_sensor_get();
    int units = dev ? dev->get_reg(dev,0x3500,0xfffff) : -1;
    if (units < 0) mp_raise_OSError(MP_EIO);
    return mp_obj_new_int(((int64_t)units*t.hts + 8*t.mhz)/(16*t.mhz));
}
static MP_DEFINE_CONST_FUN_OBJ_0(get_exposure_us_obj, get_exposure_us);

static mp_obj_t sensor_setting(unsigned i, size_t n, const mp_obj_t *a, mp_map_t *kw) {
    static const mp_arg_t options[] = {
        {MP_QSTR_enable, MP_ARG_REQUIRED|MP_ARG_BOOL, {.u_bool=false}},
        {MP_QSTR_gain_db, MP_ARG_OBJ, {.u_obj=MP_OBJ_NEW_SMALL_INT(-1)}},
        {MP_QSTR_gain_db_ceiling, MP_ARG_OBJ, {.u_obj=mp_const_none}},
    };
    mp_arg_t allowed[3];
    memcpy(allowed, options, sizeof(options));
    int count = 1;
    if (i == GAIN) {
        count = 3;
    } else if (i == EXPOSURE || i == WHITEBAL) {
        count = 2;
        allowed[1].qst = i == EXPOSURE ? MP_QSTR_exposure_us : MP_QSTR_rgb_gain_db;
        allowed[1].defval.u_obj = mp_const_none;
    } else if (i >= BRIGHTNESS) {
        allowed[0].qst = properties[i];
        allowed[0].flags = MP_ARG_REQUIRED|MP_ARG_INT;
    }
    mp_arg_val_t v[3];
    mp_arg_parse_all(n, a, kw, count, allowed, v);
    if (i == EXPOSURE) {
        bool automatic = v[0].u_bool;
        int us = 0;
        if (v[1].u_obj != mp_const_none) {
            us = mp_obj_get_int(v[1].u_obj);
            if (automatic || us <= 0) mp_raise_ValueError(MP_ERROR_TEXT("use False and positive exposure_us"));
        }
        state_t *s = state();
        control(EXPOSURE,automatic);
        s->exposure_us = us;
        if (us && write_exposure(esp_camera_sensor_get(), timing(s), total_lines(timing(s),s->fps), us)) {
            close_camera(s);
            mp_raise_OSError(MP_EIO);
        }
        return mp_const_none;
    }
    if ((count == 3 && (!mp_obj_equal(v[1].u_obj, MP_OBJ_NEW_SMALL_INT(-1)) || v[2].u_obj != mp_const_none))
        || (count == 2 && v[1].u_obj != mp_const_none)) {
        mp_raise_msg(&mp_type_NotImplementedError, MP_ERROR_TEXT("OV3660: automatic on/off only"));
    }
    if (i >= BRIGHTNESS) {
        int value = v[0].u_int;
        if (value < -3 || value > 3) {
            mp_raise_ValueError(MP_ERROR_TEXT("expected -3..3"));
        }
        return control(i, value);
    }
    return control(i, v[0].u_bool);
}
#define SETTER(name,index) \
    static mp_obj_t name(size_t n, const mp_obj_t *a, mp_map_t *kw) { \
        return sensor_setting(index, n, a, kw); \
    } \
    static MP_DEFINE_CONST_FUN_OBJ_KW(name##_obj, 0, name)
SETTER(set_colorbar, BAR);
SETTER(set_auto_gain, GAIN);
SETTER(set_auto_exposure, EXPOSURE);
SETTER(set_auto_whitebal, WHITEBAL);
SETTER(set_hmirror, HMIRROR);
SETTER(set_vflip, VFLIP);
SETTER(set_brightness, BRIGHTNESS);
SETTER(set_contrast, CONTRAST);
SETTER(set_saturation, SATURATION);

#define GETTER(name,expr) \
    static mp_obj_t name(void) { return (expr); } \
    static MP_DEFINE_CONST_FUN_OBJ_0(name##_obj, name)
GETTER(get_hmirror, mp_load_attr(open_camera(state()), MP_QSTR_hmirror));
GETTER(get_vflip, mp_load_attr(open_camera(state()), MP_QSTR_vflip));
GETTER(get_fast_mode, mp_obj_new_bool(state()->fast));
GETTER(width, MP_OBJ_NEW_SMALL_INT(state()->w));
GETTER(height, MP_OBJ_NEW_SMALL_INT(state()->h));
GETTER(get_framesize, MP_OBJ_NEW_SMALL_INT(state()->fs));
GETTER(get_pixformat, MP_OBJ_NEW_SMALL_INT(state()->fmt));

#define FN(name) {MP_ROM_QSTR(MP_QSTR_##name), MP_ROM_PTR(&name##_obj)}
static const mp_rom_map_elem_t sensor_globals[] = {
    {MP_ROM_QSTR(MP_QSTR___name__), MP_ROM_QSTR(MP_QSTR_sensor)},
    {MP_ROM_QSTR(MP_QSTR__stream), MP_ROM_PTR(&stream_obj)},
    {MP_ROM_QSTR(MP_QSTR_QQVGA), MP_ROM_INT(FRAMESIZE_QQVGA)},
    {MP_ROM_QSTR(MP_QSTR_QVGA), MP_ROM_INT(FRAMESIZE_QVGA)},
    {MP_ROM_QSTR(MP_QSTR_VGA), MP_ROM_INT(FRAMESIZE_VGA)},
    {MP_ROM_QSTR(MP_QSTR_JPEG), MP_ROM_INT(PIXFORMAT_JPEG)},
    {MP_ROM_QSTR(MP_QSTR_RGB565), MP_ROM_INT(PIXFORMAT_RGB565)},
    {MP_ROM_QSTR(MP_QSTR_GRAYSCALE), MP_ROM_INT(PIXFORMAT_GRAYSCALE)},
    {MP_ROM_QSTR(MP_QSTR___read_reg), MP_ROM_PTR(&read_reg_obj)},
    FN(set_auto_gain), FN(set_auto_exposure), FN(set_auto_whitebal),
    FN(set_hmirror), FN(set_vflip), FN(get_hmirror), FN(get_vflip),
    FN(set_brightness), FN(set_contrast), FN(set_saturation),
    FN(set_fast_mode), FN(get_fast_mode), FN(set_framerate), FN(get_framerate), FN(get_exposure_us),
    FN(set_fast_grayscale), FN(width), FN(height), FN(get_pixformat), FN(get_framesize),
    FN(skip_frames), FN(set_quality), FN(set_colorbar), FN(set_windowing), FN(get_windowing),
    FN(reset), FN(shutdown), FN(snapshot), FN(set_framesize), FN(set_pixformat),
};
static MP_DEFINE_CONST_DICT(sensor_dict, sensor_globals);
const mp_obj_module_t sensor_module = {
    .base = {&mp_type_module}, .globals = (mp_obj_dict_t *)&sensor_dict,
};
MP_REGISTER_MODULE(MP_QSTR_sensor, sensor_module);
