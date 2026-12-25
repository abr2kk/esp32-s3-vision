#pragma once
#include <cstdint>
#include <cstdlib>
#include <algorithm>
#include <cstring>
#include <cmath>

namespace flow {
constexpr int W=160,H=120,N=W*H,C=12,R=8,Count=C*R;
struct Image {
    alignas(16) uint8_t y[N], half[N/4];
    uint8_t quarter[N/16];
    void load(const uint8_t* src) {
        if(src!=y)memcpy(y,src,N);
        for(int row=0;row<H;row+=2){
            const auto p=y+row*W;
            auto q=half+row*W/4;
            for(int x=0;x<W;x+=2)
                q[x/2]=(p[x]+p[x+1]+p[x+W]+p[x+W+1]+2)>>2;
        }
        for(int r=0;r<H/2;r+=2)for(int x=0;x<W/2;x+=2){
            const auto p=half+r*(W/2)+x;
            quarter[r*W/8+x/2]=(p[0]+p[1]+p[W/2]+p[W/2+1]+2)/4;
        }
    }
};
struct Vector { int8_t dx,dy; uint8_t quality,error; }; // Q4 pixels
struct Field { Vector v[Count]; int16_t dx,dy; uint16_t valid,moving; };
static_assert(sizeof(Field)==392);

template<int Stride,int Step> inline int sad(const uint8_t* a,const uint8_t* b,int bias) {
    int sum=0;
    for(int y=-2;y<=1;y++){
        int i=y*Stride*Step;
        sum+=abs(int(a[i-2*Step])+bias-b[i-2*Step])+abs(int(a[i-Step])+bias-b[i-Step])
           + abs(int(a[i])+bias-b[i])+abs(int(a[i+Step])+bias-b[i+Step]);
    }
    return sum;
}
inline int sub(int l,int m,int r){
    int d=l+r-2*m;
    return d>8 ? std::clamp(8*(l-r)/d,-8,8) : 0;
}
inline int median(int* hist,int n){
    for(int i=0;i<241;i++) if((n-=2*hist[i])<=0) return i-120;
    return 0;
}
// Low-contrast regions use a wider 20x20 Lucas-Kanade window on
// averaged 4x4 samples. Reject ill-conditioned and inconsistent fits.
inline bool wide(const Image& prev,const Image& now,int x,int y,int bias,Vector& v){
    constexpr int S=W/4;
    auto a=prev.quarter+y/4*S+x/4;
    auto b=now.quarter+y/4*S+x/4;
    int xx=0,yy=0,xy=0,xt=0,yt=0,tt=0;
    for(int j=-2;j<=2;j++)for(int i=-2;i<=2;i++){
        int k=j*S+i;
        int u=a[k+1]-a[k-1]+b[k+1]-b[k-1];
        int w=a[k+S]-a[k-S]+b[k+S]-b[k-S];
        int t=a[k]-b[k]+bias;
        xx+=u*u; yy+=w*w; xy+=u*w; xt+=u*t;yt+=w*t;tt+=t*t;
    }
    float det=float(xx)*yy-float(xy)*xy;
    if(det<100.f*(xx+yy) || xx+yy<700 || tt>5500)return false;
    float dx=(float(xt)*yy-float(yt)*xy)/det;
    float dy=(float(yt)*xx-float(xt)*xy)/det;
    float fit=dx*xt+dy*yt;
    if(tt-fit>120 || fabsf(dx)>.46f || fabsf(dy)>.46f)return false;
    if(fit<5 || fit<tt*.33f)dx=dy=0;
    v={int8_t(roundf(dx*256)),int8_t(roundf(dy*256)),uint8_t(std::min(254,(xx+yy)/32)),uint8_t(tt/25)};
    return true;
}
// Two-resolution sparse optical flow. Each vector maps previous to current.
// A 4x4 block of 2x2 averages supplies a coarse match. Refine on original Y8.
inline void compute(const Image& prev,const Image& now,Field& out){
    memset(&out,0,sizeof(out));
    int hx[241]={},hy[241]={};
    int bias=0;
    for(int i=0;i<N/4;i+=15) bias+=int(now.half[i])-prev.half[i];
    bias=std::clamp((bias+(bias<0?-160:160))/(N/4/15),-12,12);
    for(int j=0;j<R;j++)for(int i=0;i<C;i++){
        int x=14+12*i, y=18+12*j;
        auto& v=out.v[j*C+i];
        const uint8_t *a=prev.half+(y/2)*(W/2)+x/2, *b=now.half+(y/2)*(W/2)+x/2;
        int gx=0,gy=0;
        for(int r=-2;r<2;r++)for(int c=-2;c<2;c++){
            int k=r*(W/2)+c;
            gx+=abs(a[k]-a[k+1]); gy+=abs(a[k]-a[k+W/2]);
        }
        int texture=std::min(gx,gy);
        if(texture<42 || gx+gy<130){
            if(wide(prev,now,x,y,bias,v)){
                hx[v.dx+120]++;hy[v.dy+120]++;out.valid++;
                if(v.dx*v.dx+v.dy*v.dy>=64)out.moving++;
            }
            continue;
        }
        int bx=0,by=0,best=sad<W/2,1>(a,b,bias);
        if(best>20){
            for(int dy=-3;dy<=3;dy++)for(int dx=-3;dx<=3;dx++){
                int s=sad<W/2,1>(a,b+dy*(W/2)+dx,bias)+2*(abs(dx)+abs(dy));
                if(s<best){best=s;bx=dx*2;by=dy*2;}
            }
        }
        a=prev.y+y*W+x; b=now.y+y*W+x;
        int u=0,w=0,score=sad<W,2>(a,b,bias);
        for(int dy=by-1;dy<=by+1;dy++)for(int dx=bx-1;dx<=bx+1;dx++){
            int s=sad<W,2>(a,b+dy*W+dx,bias);
            if(s+4<score){score=s;u=dx;w=dy;}
        }
        if(score>300 || (score*2>gx+gy && score>65))continue;
        const uint8_t* p=b+w*W+u;
        int dx=16*u+sub(sad<W,2>(a,p-1,bias),score,sad<W,2>(a,p+1,bias));
        int dy=16*w+sub(sad<W,2>(a,p-W,bias),score,sad<W,2>(a,p+W,bias));
        if(abs(dx)<3)dx=0;
        if(abs(dy)<3)dy=0;
        v={int8_t(dx),int8_t(dy),uint8_t(std::min(texture,255)),uint8_t(score/16)};
        hx[dx+120]++;hy[dy+120]++;out.valid++;
        if(dx*dx+dy*dy>=64)out.moving++;
    }
    if(out.valid>=4){out.dx=median(hx,out.valid);out.dy=median(hy,out.valid);}
}
template<class Timer> inline bool selftest(Image& a,Image& b,Field& result,Timer measure){
    uint32_t z=12345;
    for(auto& v:b.y){z=z*1664525u+1013904223u; v=z>>24;}
    // Smooth synthetic texture, then impose known integer motion.
    for(int k=0;k<N-W-1;k++) b.y[k]=(b.y[k]+b.y[k+1]+b.y[k+W]+b.y[k+W+1])/4;
    a.load(b.y);
    for(int s : {0,1,-1}){
        for(int i=0;i<N;i++) b.y[i]=a.y[(i-s*(4-2*W)+N)%N];
        b.load(b.y);
        measure(a,b,result,s);
        if(result.valid<80 || abs(result.dx-s*64)>3 || abs(result.dy+s*32)>3)return false;
    }
    // A dark, textureless scene must not generate vectors.
    memset(a.y,18,N);memset(b.y,20,N);
    a.load(a.y);b.load(b.y);compute(a,b,result);
    if(result.valid || result.moving)return false;
    // Smooth low-contrast pattern, shifted 2 pixels right and 2 up.
    // Its gradients are deliberately below the block matching threshold.
    for(int y=0;y<H;y++)for(int x=0;x<W;x++){
        auto pattern=[](int u,int v){return uint8_t(90+9*sinf(u*.16f)+8*cosf(v*.19f)+4*sinf((u+v)*.13f));};
        a.y[y*W+x]=pattern(x,y);b.y[y*W+x]=pattern(x-2,y+2);
    }
    a.load(a.y);b.load(b.y);compute(a,b,result);
    return result.valid>=75 && abs(result.dx-32)<=5 && abs(result.dy+32)<=5;
}
}
