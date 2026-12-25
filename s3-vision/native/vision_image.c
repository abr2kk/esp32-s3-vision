// S3 Vision native image operations. Each pixel allocation starts at a GC block.
#include <string.h>
#include <strings.h>
#include <stdio.h>
#include "extmod/vfs.h"
#include "py/stream.h"
#include "py/mperrno.h"
#include "img_converters.h"
#include <math.h>
#include "jpeg_decoder.h"
#include "vision_image.h"

static void valid_shape(int w, int h) {
    if (w < 1 || h < 1 || w > 2048 || h > 2048 || w*h > 640*480) {
        mp_raise_ValueError(MP_ERROR_TEXT("invalid dimensions (max 307200 pixels)"));
    }
}

frame_t *vision_alloc(int w, int h, int fmt, size_t length) {
    valid_shape(w,h);
    frame_t *f = mp_obj_malloc(frame_t, &frame_type);
    f->w = w;
    f->h = h;
    f->fmt = fmt;
    f->sent = false;
    f->length = length;
    f->pixels = m_new(uint8_t,length);
    return f;
}

static frame_t *new_raw(int w, int h, int fmt) {
    valid_shape(w,h);
    if (fmt != PIXFORMAT_GRAYSCALE && fmt != PIXFORMAT_RGB565) {
        mp_raise_ValueError(MP_ERROR_TEXT("expected GRAYSCALE or RGB565"));
    }
    return vision_alloc(w,h,fmt,w*h*(fmt==PIXFORMAT_RGB565 ? 2 : 1));
}

static mp_obj_t image_new(const mp_obj_type_t *type, size_t n, size_t nk, const mp_obj_t *args) {
    static const mp_arg_t fields[] = {
        {MP_QSTR_arg, MP_ARG_REQUIRED|MP_ARG_OBJ, {0}},
        {MP_QSTR_height, MP_ARG_INT, {.u_int=-1}},
        {MP_QSTR_pixformat, MP_ARG_INT, {.u_int=-1}},
        {MP_QSTR_buffer, MP_ARG_KW_ONLY|MP_ARG_OBJ, {.u_obj=mp_const_none}},
        {MP_QSTR_copy_to_fb, MP_ARG_KW_ONLY|MP_ARG_BOOL, {.u_bool=false}},
    };
    mp_arg_val_t v[MP_ARRAY_SIZE(fields)];
    mp_arg_parse_all_kw_array(n,nk,args,MP_ARRAY_SIZE(fields),fields,v);
    if (v[4].u_bool) mp_raise_ValueError(MP_ERROR_TEXT("no shared framebuffer"));
    frame_t *f = new_raw(mp_obj_get_int(v[0].u_obj), v[1].u_int, v[2].u_int);
    if (v[3].u_obj == mp_const_none) {
        memset(f->pixels,0,f->length);
    } else {
        mp_buffer_info_t b;
        mp_get_buffer_raise(v[3].u_obj,&b,MP_BUFFER_READ);
        if (b.len != f->length) mp_raise_ValueError(MP_ERROR_TEXT("buffer length"));
        memcpy(f->pixels,b.buf,b.len);
    }
    return MP_OBJ_FROM_PTR(f);
}

#include "vision_pixels.h"

static int component(mp_obj_t obj,int max) {
    int c=mp_obj_get_int(obj);
    if ((unsigned)c > (unsigned)max) mp_raise_ValueError(MP_ERROR_TEXT("pixel out of range"));
    return c;
}
static int parse_color(mp_obj_t obj,bool gray) {
    if (mp_obj_is_int(obj)) return component(obj,gray?255:65535);
    mp_obj_t *items;
    mp_obj_get_array_fixed_n(obj,3,&items);
    int r=component(items[0],255),g=component(items[1],255),b=component(items[2],255);
    return gray?luma(r,g,b):pack_rgb(r,g,b);
}
static mp_obj_t pixel_access(size_t n,const mp_obj_t *args,mp_map_t *kw,bool write) {
    frame_t *f=MP_OBJ_TO_PTR(args[0]);
    if (f->fmt==PIXFORMAT_JPEG) mp_raise_ValueError(MP_ERROR_TEXT("compressed image"));
    bool gray=f->fmt==PIXFORMAT_GRAYSCALE;
    mp_arg_t fields[] = {
        {MP_QSTR_x,MP_ARG_REQUIRED|MP_ARG_OBJ,{0}},
        {MP_QSTR_y,MP_ARG_OBJ,{.u_obj=MP_OBJ_NULL}},
        {write?MP_QSTR_pixel:MP_QSTR_rgbtuple,MP_ARG_OBJ,{.u_obj=MP_OBJ_NULL}},
    };
    mp_arg_val_t v[3];
    mp_arg_parse_all(n-1,args+1,kw,3,fields,v);
    mp_obj_t xobj=v[0].u_obj,yobj=v[1].u_obj,opt=v[2].u_obj;
    if (mp_obj_is_type(xobj,&mp_type_tuple) || mp_obj_is_type(xobj,&mp_type_list)) {
        mp_obj_t *xy;
        mp_obj_get_array_fixed_n(xobj,2,&xy);
        xobj=xy[0];
        if (yobj) {
            if (opt) mp_raise_TypeError(MP_ERROR_TEXT("duplicate argument"));
            opt=yobj;
        }
        yobj=xy[1];
    }
    if (!yobj || (write&&!opt)) mp_raise_TypeError(MP_ERROR_TEXT("missing argument"));
    int x=mp_obj_get_int(xobj),y=mp_obj_get_int(yobj);
    if ((unsigned)x>=f->w || (unsigned)y>=f->h) return write?args[0]:mp_const_none;
    int i=y*f->w+x;
    if (write) {
        write_pixel(f,i,parse_color(opt,gray));
        return args[0];
    }
    int p=read_pixel(f,i);
    bool tuple=(!opt || opt==mp_const_none) ? !gray : mp_obj_is_true(opt);
    if (!tuple) return MP_OBJ_NEW_SMALL_INT(p);
    mp_obj_t out[]={MP_OBJ_NEW_SMALL_INT(gray?p:red(p)),MP_OBJ_NEW_SMALL_INT(gray?p:green(p)),
        MP_OBJ_NEW_SMALL_INT(gray?p:blue(p))};
    return mp_obj_new_tuple(3,out);
}
static mp_obj_t vision_get_pixel(size_t n,const mp_obj_t *a,mp_map_t *k) {return pixel_access(n,a,k,false);}
static mp_obj_t vision_set_pixel(size_t n,const mp_obj_t *a,mp_map_t *k) {return pixel_access(n,a,k,true);}
static MP_DEFINE_CONST_FUN_OBJ_KW(vision_get_pixel_obj,1,vision_get_pixel);
static MP_DEFINE_CONST_FUN_OBJ_KW(vision_set_pixel_obj,1,vision_set_pixel);

static frame_t *decode(frame_t *src) {
    frame_t *out=new_raw(src->w,src->h,PIXFORMAT_RGB565);
    esp_jpeg_image_cfg_t cfg={
        .indata=src->pixels,.indata_size=src->length,
        .outbuf=out->pixels,.outbuf_size=out->length,
        .out_format=JPEG_IMAGE_FORMAT_RGB565,.out_scale=JPEG_IMAGE_SCALE_0,
        .advanced.working_buffer=m_new(uint8_t,8192),.advanced.working_buffer_size=8192,
        .flags.swap_color_bytes=1
    };
    esp_jpeg_image_output_t info={0};
    if (esp_jpeg_decode(&cfg,&info)!=ESP_OK || info.width!=src->w || info.height!=src->h) {
        mp_raise_ValueError(MP_ERROR_TEXT("unsupported JPEG"));
    }
    return out;
}

typedef struct {int x,y,w,h;} rect_t;
static rect_t clip_roi(frame_t *src,mp_obj_t roi) {
    if (roi==mp_const_none) return (rect_t){0,0,src->w,src->h};
    mp_obj_t *v;
    mp_obj_get_array_fixed_n(roi,4,&v);
    int64_t x=mp_obj_get_int(v[0]),y=mp_obj_get_int(v[1]);
    int64_t right=x+mp_obj_get_int(v[2]),bottom=y+mp_obj_get_int(v[3]);
    x=MAX(0,x); y=MAX(0,y);
    right=MIN(src->w,right); bottom=MIN(src->h,bottom);
    if (x>=right || y>=bottom) mp_raise_ValueError(MP_ERROR_TEXT("empty ROI"));
    return (rect_t){x,y,right-x,bottom-y};
}

static mp_obj_t finish_image(frame_t *src,frame_t *dst,bool copy) {
    if (copy) return MP_OBJ_FROM_PTR(dst);
    *src=*dst;
    return MP_OBJ_FROM_PTR(src);
}
static int scaled(int n,float scale) {
    float size=n*fabsf(scale);
    if (!isfinite(size) || size<0.5f || size>=2048.5f) mp_raise_ValueError(MP_ERROR_TEXT("invalid scale"));
    return (int)(size+0.5f);
}

static mp_obj_t transform(size_t n,const mp_obj_t *a,mp_map_t *k,int op) {
    frame_t *src=MP_OBJ_TO_PTR(a[0]);
    rect_t r={0,0,src->w,src->h};
    bool fx=false,fy=false,copy=false;
    int w,h,channel=-1;
    if (op==MP_QSTR_resize) {
        static const mp_arg_t fields[]={
            {MP_QSTR_width,MP_ARG_REQUIRED|MP_ARG_INT,{0}},
            {MP_QSTR_height,MP_ARG_REQUIRED|MP_ARG_INT,{0}},
            {MP_QSTR_copy,MP_ARG_BOOL,{.u_bool=false}},
        };
        mp_arg_val_t v[3];
        mp_arg_parse_all(n-1,a+1,k,3,fields,v);
        w=v[0].u_int; h=v[1].u_int; copy=v[2].u_bool;
    } else {
        static const mp_arg_t fields[]={
            {MP_QSTR_x_scale,MP_ARG_OBJ,{.u_obj=mp_const_none}},
            {MP_QSTR_y_scale,MP_ARG_OBJ,{.u_obj=mp_const_none}},
            {MP_QSTR_roi,MP_ARG_OBJ,{.u_obj=mp_const_none}},
            {MP_QSTR_rgb_channel,MP_ARG_INT,{.u_int=-1}},
            {MP_QSTR_copy,MP_ARG_KW_ONLY|MP_ARG_BOOL,{.u_bool=false}},
        };
        mp_arg_val_t v[5];
        mp_arg_parse_all(n-1,a+1,k,op==MP_QSTR_copy?4:5,fields,v);
        copy=op==MP_QSTR_copy || v[4].u_bool;
        r=clip_roi(src,v[2].u_obj);
        channel=v[3].u_int;
        if (channel < -1 || channel > 2) mp_raise_ValueError(MP_ERROR_TEXT("rgb_channel"));
        float xs=v[0].u_obj==mp_const_none?1:mp_obj_get_float(v[0].u_obj);
        float ys=v[1].u_obj==mp_const_none?xs:mp_obj_get_float(v[1].u_obj);
        if (v[0].u_obj==mp_const_none) xs=ys;
        fx=xs<0; fy=ys<0;
        w=scaled(r.w,xs); h=scaled(r.h,ys);
    }
    valid_shape(w,h);
    frame_t *input=src;
    if (src->fmt==PIXFORMAT_JPEG) {
        if (op==MP_QSTR_copy && w==src->w && h==src->h && r.w==w && r.h==h && !fx && !fy && channel==-1) {
            frame_t *dst=vision_alloc(w,h,src->fmt,src->length);
            memcpy(dst->pixels,src->pixels,src->length);
            return MP_OBJ_FROM_PTR(dst);
        }
        if (op!=MP_QSTR_to_rgb565 && op!=MP_QSTR_to_grayscale)
            mp_raise_ValueError(MP_ERROR_TEXT("decode JPEG first"));
        input=decode(src);
        if (op==MP_QSTR_to_rgb565 && w==src->w && h==src->h && r.w==w && r.h==h && !fx && !fy && channel==-1)
            return finish_image(src,input,copy);
    }
    int fmt=op==MP_QSTR_to_grayscale?PIXFORMAT_GRAYSCALE:op==MP_QSTR_to_rgb565?PIXFORMAT_RGB565:input->fmt;
    frame_t *out=new_raw(w,h,fmt);
    resample(input,out,r.x,r.y,r.w,r.h,fx,fy,channel);
    return finish_image(src,out,copy);
}
static mp_obj_t vision_copy(size_t n,const mp_obj_t *a,mp_map_t *k) {
    return transform(n,a,k,MP_QSTR_copy);
}
static MP_DEFINE_CONST_FUN_OBJ_KW(vision_copy_obj,1,vision_copy);
static mp_obj_t vision_crop(size_t n,const mp_obj_t *a,mp_map_t *k) {
    return transform(n,a,k,MP_QSTR_crop);
}
static MP_DEFINE_CONST_FUN_OBJ_KW(vision_crop_obj,1,vision_crop);
static mp_obj_t vision_scale(size_t n,const mp_obj_t *a,mp_map_t *k) {
    return transform(n,a,k,MP_QSTR_scale);
}
static MP_DEFINE_CONST_FUN_OBJ_KW(vision_scale_obj,1,vision_scale);
static mp_obj_t vision_resize(size_t n,const mp_obj_t *a,mp_map_t *k) {
    return transform(n,a,k,MP_QSTR_resize);
}
static MP_DEFINE_CONST_FUN_OBJ_KW(vision_resize_obj,1,vision_resize);
static mp_obj_t vision_to_grayscale(size_t n,const mp_obj_t *a,mp_map_t *k) {
    return transform(n,a,k,MP_QSTR_to_grayscale);
}
static MP_DEFINE_CONST_FUN_OBJ_KW(vision_to_grayscale_obj,1,vision_to_grayscale);
static mp_obj_t vision_to_rgb565(size_t n,const mp_obj_t *a,mp_map_t *k) {
    return transform(n,a,k,MP_QSTR_to_rgb565);
}
static MP_DEFINE_CONST_FUN_OBJ_KW(vision_to_rgb565_obj,1,vision_to_rgb565);

typedef struct {
    size_t used;
    frame_t *dst;
} jpg_sink_t;

// The encoder ignores short writes. Count every chunk and retry with exact
// capacity on overflow. No exceptions or GC allocations inside the callback.
static size_t jpg_write(void *arg,size_t offset,const void *buf,size_t len) {
    jpg_sink_t *s=arg;
    if (len && offset+len<=s->dst->length) memcpy(s->dst->pixels+offset,buf,len);
    s->used=offset+len;
    return len;
}
static int quality_arg(int q) {
    if (q<1 || q>100) mp_raise_ValueError(MP_ERROR_TEXT("quality must be 1..100"));
    return q;
}
static frame_t *encode(frame_t *src,int quality) {
    size_t cap=1024+src->w*src->h/2;
    frame_t *dst=vision_alloc(src->w,src->h,PIXFORMAT_JPEG,cap);
    for (int pass=0;pass<2;pass++) {
        jpg_sink_t sink={0,dst};
        if (!fmt2jpg_cb(src->pixels,src->length,src->w,src->h,src->fmt,quality,jpg_write,&sink)
            || sink.used<4) break;
        bool complete=sink.used<=dst->length;
        dst->pixels=m_renew(uint8_t,dst->pixels,dst->length,sink.used);
        dst->length=sink.used;
        if (complete && dst->pixels[0]==255 && dst->pixels[1]==216 &&
            dst->pixels[sink.used-2]==255 && dst->pixels[sink.used-1]==217) return dst;
    }
    mp_raise_msg(&mp_type_RuntimeError,MP_ERROR_TEXT("JPEG encode failed"));
}

static mp_obj_t vision_compress(size_t n,const mp_obj_t *a,mp_map_t *k) {
    static const mp_arg_t fields[]={
        {MP_QSTR_quality,MP_ARG_INT,{.u_int=90}},
        {MP_QSTR_copy,MP_ARG_KW_ONLY|MP_ARG_BOOL,{.u_bool=false}},
    };
    mp_arg_val_t v[2];
    mp_arg_parse_all(n-1,a+1,k,2,fields,v);
    frame_t *src=MP_OBJ_TO_PTR(a[0]);
    int q=quality_arg(v[0].u_int);
    if (src->fmt==PIXFORMAT_JPEG) return v[1].u_bool?vision_copy(1,a,(mp_map_t *)&mp_const_empty_map):a[0];
    return finish_image(src,encode(src,q),v[1].u_bool);
}
static MP_DEFINE_CONST_FUN_OBJ_KW(vision_compress_obj,1,vision_compress);

static void write_chunk(mp_obj_t file,const void *data,size_t len,int *err) {
    if (!*err && mp_stream_write_exactly(file,data,len,err)!=len && !*err) *err=MP_EIO;
}
static mp_obj_t vision_save(size_t n,const mp_obj_t *a,mp_map_t *k) {
    static const mp_arg_t fields[]={
        {MP_QSTR_path,MP_ARG_REQUIRED|MP_ARG_OBJ,{0}},
        {MP_QSTR_roi,MP_ARG_OBJ,{.u_obj=mp_const_none}},
        {MP_QSTR_quality,MP_ARG_INT,{.u_int=50}},
    };
    mp_arg_val_t v[3];
    mp_arg_parse_all(n-1,a+1,k,3,fields,v);
    int q=quality_arg(v[2].u_int);
    frame_t *src=MP_OBJ_TO_PTR(a[0]);
    size_t len;
    const char *path=mp_obj_str_get_data(v[0].u_obj,&len);
    if (strlen(path)!=len) mp_raise_ValueError(MP_ERROR_TEXT("invalid path"));
    const char *ext=strrchr(path,'.');
    bool jpeg=ext && (!strcasecmp(ext,".jpg") || !strcasecmp(ext,".jpeg"));
    bool ppm=ext && !strcasecmp(ext,".ppm") && src->fmt==PIXFORMAT_RGB565;
    bool pgm=ext && !strcasecmp(ext,".pgm") && src->fmt==PIXFORMAT_GRAYSCALE;
    if (!(jpeg || ppm || pgm)) mp_raise_ValueError(MP_ERROR_TEXT("file format"));
    if (v[1].u_obj!=mp_const_none) {
        rect_t r=clip_roi(src,v[1].u_obj);
        if (src->fmt==PIXFORMAT_JPEG) mp_raise_ValueError(MP_ERROR_TEXT("decode JPEG first"));
        frame_t *out=new_raw(r.w,r.h,src->fmt);
        resample(src,out,r.x,r.y,r.w,r.h,false,false,-1);
        src=out;
    }
    if (jpeg && src->fmt!=PIXFORMAT_JPEG) src=encode(src,q);
    // Validate and allocate before opening (and potentially truncating) a file.
    uint8_t *row=ppm?m_new(uint8_t,3*src->w):NULL;
    mp_obj_t args[]={v[0].u_obj,MP_OBJ_NEW_QSTR(MP_QSTR_wb)};
    mp_obj_t file=mp_vfs_open(2,args,(mp_map_t *)&mp_const_empty_map);
    int err=0;
    if (!jpeg) {
        char header[32];
        int count=snprintf(header,sizeof(header),"P%d\n%d %d\n255\n",ppm?6:5,src->w,src->h);
        write_chunk(file,header,count,&err);
    }
    if (ppm) {
        for (int y=0;y<src->h && !err;y++) {
            for (int x=0;x<src->w;x++) {
                int p=read_pixel(src,y*src->w+x);
                row[x*3]=red(p); row[x*3+1]=green(p); row[x*3+2]=blue(p);
            }
            write_chunk(file,row,src->w*3,&err);
        }
    } else write_chunk(file,src->pixels,src->length,&err);
    mp_stream_close(file);
    if (err) mp_raise_OSError(err);
    return a[0];
}
static MP_DEFINE_CONST_FUN_OBJ_KW(vision_save_obj,1,vision_save);

static mp_int_t image_buffer(mp_obj_t self, mp_buffer_info_t *buf, mp_uint_t flags) {
    frame_t *f = MP_OBJ_TO_PTR(self);
    if (flags & MP_BUFFER_WRITE) {
        return 1;
    }
    buf->buf = f->pixels;
    buf->len = f->length;
    buf->typecode = 'B';
    return 0;
}
#define FIELD(name,field) \
    static mp_obj_t name(mp_obj_t self) { \
        frame_t *f = MP_OBJ_TO_PTR(self); \
        return MP_OBJ_NEW_SMALL_INT(f->field); \
    } \
    static MP_DEFINE_CONST_FUN_OBJ_1(name##_obj, name)
FIELD(frame_width,w);
FIELD(frame_height,h);
FIELD(frame_size,length);
FIELD(frame_format,fmt);

#include "vision_ops.h"
static const mp_rom_map_elem_t image_methods[] = {
    {MP_ROM_QSTR(MP_QSTR_draw_line), MP_ROM_PTR(&op_draw_line)},
    {MP_ROM_QSTR(MP_QSTR_draw_rectangle), MP_ROM_PTR(&op_draw_rectangle)},
    {MP_ROM_QSTR(MP_QSTR_draw_circle), MP_ROM_PTR(&op_draw_circle)},
    {MP_ROM_QSTR(MP_QSTR_draw_ellipse), MP_ROM_PTR(&op_draw_ellipse)},
    {MP_ROM_QSTR(MP_QSTR_draw_cross), MP_ROM_PTR(&op_draw_cross)},
    {MP_ROM_QSTR(MP_QSTR_draw_arrow), MP_ROM_PTR(&op_draw_arrow)},
    {MP_ROM_QSTR(MP_QSTR_draw_string), MP_ROM_PTR(&op_draw_string)},
    {MP_ROM_QSTR(MP_QSTR_draw_image), MP_ROM_PTR(&op_draw_image)},
    {MP_ROM_QSTR(MP_QSTR_get_histogram), MP_ROM_PTR(&op_get_histogram)},
    {MP_ROM_QSTR(MP_QSTR_get_statistics), MP_ROM_PTR(&op_get_statistics)},
    {MP_ROM_QSTR(MP_QSTR_binary), MP_ROM_PTR(&op_binary)},
    {MP_ROM_QSTR(MP_QSTR_invert), MP_ROM_PTR(&op_invert)},
    {MP_ROM_QSTR(MP_QSTR_difference), MP_ROM_PTR(&op_difference)},
    {MP_ROM_QSTR(MP_QSTR_add), MP_ROM_PTR(&op_add)},
    {MP_ROM_QSTR(MP_QSTR_sub), MP_ROM_PTR(&op_sub)},
    {MP_ROM_QSTR(MP_QSTR_b_and), MP_ROM_PTR(&op_b_and)},
    {MP_ROM_QSTR(MP_QSTR_b_or), MP_ROM_PTR(&op_b_or)},
    {MP_ROM_QSTR(MP_QSTR_b_xor), MP_ROM_PTR(&op_b_xor)},
    {MP_ROM_QSTR(MP_QSTR_get_similarity), MP_ROM_PTR(&op_get_similarity)},
    {MP_ROM_QSTR(MP_QSTR_find_blobs), MP_ROM_PTR(&op_find_blobs)},
    {MP_ROM_QSTR(MP_QSTR_gamma_corr), MP_ROM_PTR(&op_gamma_corr)},
    {MP_ROM_QSTR(MP_QSTR_histeq), MP_ROM_PTR(&op_histeq)},
    {MP_ROM_QSTR(MP_QSTR_mean), MP_ROM_PTR(&op_mean)},
    {MP_ROM_QSTR(MP_QSTR_median), MP_ROM_PTR(&op_median)},
    {MP_ROM_QSTR(MP_QSTR_gaussian), MP_ROM_PTR(&op_gaussian)},
    {MP_ROM_QSTR(MP_QSTR_bilateral), MP_ROM_PTR(&op_bilateral)},
    {MP_ROM_QSTR(MP_QSTR_laplacian), MP_ROM_PTR(&op_laplacian)},
    {MP_ROM_QSTR(MP_QSTR_morph), MP_ROM_PTR(&op_morph)},
    {MP_ROM_QSTR(MP_QSTR_erode), MP_ROM_PTR(&op_erode)},
    {MP_ROM_QSTR(MP_QSTR_dilate), MP_ROM_PTR(&op_dilate)},
    {MP_ROM_QSTR(MP_QSTR_open), MP_ROM_PTR(&op_open)},
    {MP_ROM_QSTR(MP_QSTR_close), MP_ROM_PTR(&op_close)},
    {MP_ROM_QSTR(MP_QSTR_top_hat), MP_ROM_PTR(&op_top_hat)},
    {MP_ROM_QSTR(MP_QSTR_black_hat), MP_ROM_PTR(&op_black_hat)},
    {MP_ROM_QSTR(MP_QSTR_lens_corr), MP_ROM_PTR(&op_lens_corr)},
    {MP_ROM_QSTR(MP_QSTR_rotation_corr), MP_ROM_PTR(&op_rotation_corr)},
    {MP_ROM_QSTR(MP_QSTR_width), MP_ROM_PTR(&frame_width_obj)},
    {MP_ROM_QSTR(MP_QSTR_height), MP_ROM_PTR(&frame_height_obj)},
    {MP_ROM_QSTR(MP_QSTR_format), MP_ROM_PTR(&frame_format_obj)},
    {MP_ROM_QSTR(MP_QSTR_size), MP_ROM_PTR(&frame_size_obj)},
    {MP_ROM_QSTR(MP_QSTR_get_pixel), MP_ROM_PTR(&vision_get_pixel_obj)},
    {MP_ROM_QSTR(MP_QSTR_set_pixel), MP_ROM_PTR(&vision_set_pixel_obj)},
    {MP_ROM_QSTR(MP_QSTR_copy), MP_ROM_PTR(&vision_copy_obj)},
    {MP_ROM_QSTR(MP_QSTR_crop), MP_ROM_PTR(&vision_crop_obj)},
    {MP_ROM_QSTR(MP_QSTR_scale), MP_ROM_PTR(&vision_scale_obj)},
    {MP_ROM_QSTR(MP_QSTR_resize), MP_ROM_PTR(&vision_resize_obj)},
    {MP_ROM_QSTR(MP_QSTR_to_grayscale), MP_ROM_PTR(&vision_to_grayscale_obj)},
    {MP_ROM_QSTR(MP_QSTR_to_rgb565), MP_ROM_PTR(&vision_to_rgb565_obj)},
    {MP_ROM_QSTR(MP_QSTR_compress), MP_ROM_PTR(&vision_compress_obj)},
    {MP_ROM_QSTR(MP_QSTR_save), MP_ROM_PTR(&vision_save_obj)},
    {MP_ROM_QSTR(MP_QSTR_show), MP_ROM_PTR(&show_obj)},
};
static MP_DEFINE_CONST_DICT(image_dict, image_methods);
MP_DEFINE_CONST_OBJ_TYPE(frame_type, MP_QSTR_Image, MP_TYPE_FLAG_NONE,
    make_new, image_new, buffer, image_buffer, locals_dict, &image_dict);


static const mp_rom_map_elem_t image_globals[] = {
    {MP_ROM_QSTR(MP_QSTR___name__), MP_ROM_QSTR(MP_QSTR_image)},
    {MP_ROM_QSTR(MP_QSTR_Image), MP_ROM_PTR(&frame_type)},
    {MP_ROM_QSTR(MP_QSTR_GRAYSCALE), MP_ROM_INT(PIXFORMAT_GRAYSCALE)},
    {MP_ROM_QSTR(MP_QSTR_RGB565), MP_ROM_INT(PIXFORMAT_RGB565)},
    {MP_ROM_QSTR(MP_QSTR_JPEG), MP_ROM_INT(PIXFORMAT_JPEG)},
};
static MP_DEFINE_CONST_DICT(image_globals_dict,image_globals);
const mp_obj_module_t vision_image_module={.base={&mp_type_module},.globals=(mp_obj_dict_t *)&image_globals_dict};
MP_REGISTER_MODULE(MP_QSTR_image,vision_image_module);
