// Compile with a desktop C compiler, e.g. cc -O2 test_smooth.c -o test_smooth
#include <assert.h>
#include <stdint.h>
#include <stdlib.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>

#define m_new(t,n) ((t*)malloc(sizeof(t)*(n)))
#define m_del(t,p,n) free(p)
static int bound(int x,int lo,int hi){return x<lo?lo:x>hi?hi:x;}
#include "vision_smooth.h"

// Reference intentionally uses the entire two-dimensional kernel.
static void check(int w,int h,int r,bool gaussian){
    const int side=2*r+1,n=w*h;
    uint8_t *image=malloc(n+32), *src=malloc(n);
    assert(image && src);
    memset(image,0x5a,n+32);
    for(int i=0;i<n;i++)src[i]=(uint8_t)(rand()>>4);
    memcpy(image+16,src,n);
    smooth_gray(image+16,w,h,r,gaussian);
    int k[11]={1};
    for(int i=1;i<side;i++)k[i]=gaussian?k[i-1]*(side-i)/i:1;
    int den=gaussian?(1<<(4*r)):side*side;
    for(int y=0;y<h;y++)for(int x=0;x<w;x++){
        int total=0;
        for(int j=0;j<side;j++)for(int i=0;i<side;i++)
            total+=src[bound(y+j-r,0,h-1)*w+bound(x+i-r,0,w-1)]*k[j]*k[i];
        assert(image[16+y*w+x]==(total+den/2)/den);
    }
    for(int i=0;i<16;i++)assert(image[i]==0x5a && image[n+16+i]==0x5a);
    free(image);
    free(src);
}

int main(void){
    int shapes[][2]={{1,1},{1,9},{12,1},{2,3},{4,5},{7,8},{17,13},{33,27},
                     {160,120},{320,240},{640,480},{2048,1},{1,2048}};
    int count=0;
    for(unsigned int i=0;i<sizeof(shapes)/sizeof(*shapes);i++)
        for(int r=1;r<=5;r++)for(int mode=0;mode<2;mode++){
            check(shapes[i][0],shapes[i][1],r,mode);count++;
        }
    printf("PASS %d exact grayscale filter comparisons and guards\n",count);
    return 0;
}
