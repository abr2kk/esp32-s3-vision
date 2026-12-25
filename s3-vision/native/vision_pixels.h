#pragma once
// Shared by the device and the host reference harness.
static inline int pack_rgb(int r,int g,int b) {
    return ((r&248)<<8) | ((g&252)<<3) | (b>>3);
}
static inline int red(int p) { return (p>>8&248) | (p>>13); }
static inline int green(int p) { return (p>>3&252) | (p>>9&3); }
static inline int blue(int p) { return ((p&31)<<3) | (p>>2&7); }
static inline int luma(int r,int g,int b) { return (r*77+g*150+b*29)>>8; }
static inline int read_pixel(frame_t *f,int i) {
    return f->fmt==PIXFORMAT_GRAYSCALE ? f->pixels[i] : f->pixels[i*2]*256+f->pixels[i*2+1];
}
static inline void write_pixel(frame_t *f,int i,int p) {
    if (f->fmt==PIXFORMAT_GRAYSCALE) {
        f->pixels[i]=p;
    } else {
        f->pixels[i*2]=p>>8;
        f->pixels[i*2+1]=p;
    }
}
#include <string.h>
// Incremental nearest neighbour, sampling at destination pixel centres.
static inline void resample(frame_t *src,frame_t *dst,int x,int y,int w,int h,bool fx,bool fy,int channel) {
    int bytes=src->fmt==PIXFORMAT_GRAYSCALE?1:2;
    bool direct=src->fmt==dst->fmt && channel<0;
    // Common full-frame conversions avoid general scaling and per-pixel format tests.
    if (!fx && !fy && channel<0 && !x && !y && w==src->w && h==src->h && w==dst->w && h==dst->h) {
        if (direct) {
            memcpy(dst->pixels,src->pixels,w*h*bytes);
        } else if (bytes==2) {
            for (int i=0;i<w*h;i++) {
                int p=src->pixels[i*2]*256+src->pixels[i*2+1];
                dst->pixels[i]=luma(red(p),green(p),blue(p));
            }
        } else {
            for (int i=0;i<w*h;i++) {
                int g=src->pixels[i],p=pack_rgb(g,g,g);
                dst->pixels[i*2]=p>>8;
                dst->pixels[i*2+1]=p;
            }
        }
        return;
    }
    for (int j=0;j<dst->h;j++) {
        int sy=((2*j+1)*h)/(2*dst->h);
        int base=(y+(fy?h-1-sy:sy))*src->w+x;
        int out=j*dst->w;
        if (direct && !fx && w==dst->w) {
            memcpy(dst->pixels+out*bytes,src->pixels+base*bytes,w*bytes);
            continue;
        }
        int sx=0,rem=w/2;
        for (int i=0;i<dst->w;i++) {
            while (rem>=dst->w) {rem-=dst->w; sx++;}
            rem+=w;
            int p=read_pixel(src,base+(fx?w-1-sx:sx));
            if (!direct) {
                if (bytes==2) {
                    p=channel==0?red(p):channel==1?green(p):channel==2?blue(p):luma(red(p),green(p),blue(p));
                }
                if (dst->fmt==PIXFORMAT_RGB565) p=pack_rgb(p,p,p);
            }
            write_pixel(dst,out+i,p);
        }
    }
}
