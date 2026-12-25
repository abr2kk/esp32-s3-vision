// Standalone C test for the exact pixel kernels used on the board.
#include <stdint.h>
#include <stdio.h>
#include <assert.h>
#include <string.h>
#include <stdbool.h>
enum { PIXFORMAT_RGB565, PIXFORMAT_GRAYSCALE };
typedef struct {
    int w,h,fmt;
    uint8_t *pixels;
} frame_t;
#include "vision_pixels.h"

int main(void) {
    uint8_t p[6];
    frame_t f={3,1,PIXFORMAT_RGB565,p};
    assert(luma(255,0,0)==76 && luma(0,255,0)==149 && luma(0,0,255)==28);
    write_pixel(&f,0,pack_rgb(255,0,0));
    write_pixel(&f,1,pack_rgb(0,255,0));
    write_pixel(&f,2,pack_rgb(0,0,255));
    assert(memcmp(p,"\xf8\x00\x07\xe0\x00\x1f",6)==0);
    for (int i=0;i<65536;i++) {
        write_pixel(&f,1,i);
        assert(read_pixel(&f,1)==i && pack_rgb(red(i),green(i),blue(i))==i);
        assert(p[0]==248 && p[1]==0 && p[4]==0 && p[5]==31);
    }
    f.fmt=PIXFORMAT_GRAYSCALE;
    for (int i=0;i<256;i++) {
        write_pixel(&f,2,i);
        assert(read_pixel(&f,2)==i && luma(i,i,i)==i);
    }
    puts("PASS 65536 RGB565 values and 256 gray levels");
    uint8_t input[255],output[255];
    for (int i=0;i<255;i++) input[i]=i;
    for (int w=1;w<=255;w++) for (int m=1;m<=255;m++) {
        frame_t src={w,1,PIXFORMAT_GRAYSCALE,input},dst={m,1,PIXFORMAT_GRAYSCALE,output};
        resample(&src,&dst,0,0,w,1,false,false,-1);
        for (int i=0;i<m;i++) assert(output[i]==(2*i+1)*w/(2*m));
    }
    puts("PASS 65025 nearest-neighbour size pairs");
    return 0;
}
