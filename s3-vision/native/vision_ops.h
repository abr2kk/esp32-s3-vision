// Shared native bindings. Included after the image allocator and ROI helpers.
#include <stdlib.h>
#include "py/objtuple.h"
#define AI(key,val) {MP_QSTR_##key,MP_ARG_INT,{.u_int=val}}
#define AB(key,val) {MP_QSTR_##key,MP_ARG_BOOL,{.u_bool=val}}
#define AO(key) {MP_QSTR_##key,MP_ARG_OBJ,{.u_obj=mp_const_none}}
#define AR(key) {MP_QSTR_##key,MP_ARG_OBJ|MP_ARG_REQUIRED,{0}}
#define PARSE() mp_arg_val_t v[MP_ARRAY_SIZE(fields)]; mp_arg_parse_all(n-1,a+1,k,MP_ARRAY_SIZE(fields),fields,v)
#define I(i) (v[i].u_int)
#define O(i) (v[i].u_obj)
#define B(i) (v[i].u_bool)
#define DEF_OP(name,func,op) \
    static mp_obj_t do_##name(size_t n,const mp_obj_t *a,mp_map_t *k){return func(n,a,k,op);} \
    static MP_DEFINE_CONST_FUN_OBJ_KW(op_##name,1,do_##name)
#define PARAMS size_t n,const mp_obj_t *a,mp_map_t *k,int op
static void require_op(bool ok){
    if(!ok) mp_raise_ValueError(MP_ERROR_TEXT("invalid image operation argument"));
}
static int bound(int p,int l,int h){return p<l?l:p>h?h:p;}
static int checked(int p,int l,int h){require_op(p>=l && p<=h); return p;}
static float real_arg(mp_obj_t o,float def){
    float x=o==mp_const_none?def:mp_obj_get_float(o);
    require_op(isfinite(x) && fabsf(x)<=65535);return x;
}
static frame_t *raw_frame(mp_obj_t obj){
    if(!mp_obj_is_type(obj,&frame_type))mp_raise_TypeError(MP_ERROR_TEXT("expected image"));
    frame_t *f=MP_OBJ_TO_PTR(obj);
    require_op(f->fmt!=PIXFORMAT_JPEG);return f;
}
static bool gray_frame(frame_t *f){return f->fmt==PIXFORMAT_GRAYSCALE;}
static frame_t *matching(frame_t *f,mp_obj_t o,bool mask){
    if(mask && o==mp_const_none)return NULL;
    frame_t *b=raw_frame(o);
    require_op(f->w==b->w && f->h==b->h && (mask||f->fmt==b->fmt));return b;
}
static frame_t *duplicate(frame_t *f){
    frame_t *g=new_raw(f->w,f->h,f->fmt); memcpy(g->pixels,f->pixels,f->length);return g;
}
static int intensity(frame_t *f,int p){return gray_frame(f)?p:luma(red(p),green(p),blue(p));}
static int white(frame_t *f){return gray_frame(f)?255:65535;}
static int channel8(int p,int c){return c==0?red(p):c==1?green(p):blue(p);}
static int rgb8(int *c){return pack_rgb(c[0],c[1],c[2]);}
static bool allowed(frame_t *m,int i){return !m || read_pixel(m,i)!=0;}

#include "vision_draw.h"
#include "vision_stats.h"
#include "vision_blobs.h"
#include "vision_filters.h"
