// Separable grayscale filters, replicated borders. Inputs and output can alias:
// keep each result until the last row needing its source has been read.
// Pascal weights sum to 2^(2*r). Max two-pass total is 255*2^20.
#pragma GCC push_options
#pragma GCC optimize ("O3")
static inline __attribute__((always_inline)) int binomial_sum(
    int r,int center,int a,int b,int c,int d,int e){
    switch(r){
        case 1:return 2*center+a;
        case 2:return 6*center+4*a+b;
        case 3:return 20*center+15*a+6*b+c;
        case 4:return 70*center+56*a+28*b+8*c+d;
        default:return 252*center+210*a+120*b+45*c+10*d+e;
    }
}

static inline __attribute__((always_inline)) void smooth_row(
    const uint8_t *const *rows,int *v,uint8_t *dst,int w,int r,bool gaussian){
    if(gaussian){
        const uint8_t *const *p=rows+r;
        for(int x=0;x<w;x++){
            #define ROW_PAIR(j) (r<(j)?0:p[-(j)][x]+p[j][x])
            v[x]=binomial_sum(r,p[0][x],ROW_PAIR(1),ROW_PAIR(2),ROW_PAIR(3),ROW_PAIR(4),ROW_PAIR(5));
            #undef ROW_PAIR
        }
    }else{
        for(int x=0;x<w;x++){
            int s=rows[0][x];
            for(int i=1;i<=2*r;i++)s+=rows[i][x];
            v[x]=s;
        }
    }
    for(int i=1;i<=r;i++){
        v[-i]=v[0];
        v[w-1+i]=v[w-1];
    }
    if(gaussian){
        for(int x=0;x<w;x++){
            #define COL_PAIR(j) (r<(j)?0:v[x-(j)]+v[x+(j)])
            int s=binomial_sum(r,v[x],COL_PAIR(1),COL_PAIR(2),COL_PAIR(3),COL_PAIR(4),COL_PAIR(5));
            #undef COL_PAIR
            dst[x]=(s+(1<<(4*r-1)))>>(4*r);
        }
    }else{
        int area=(2*r+1)*(2*r+1),s=area/2;
        for(int i=-r;i<r;i++)s+=v[i];
        for(int x=0;x<w;x++){
            s+=v[x+r];
            dst[x]=s/area;
            s-=v[x-r];
        }
    }
}
static void smooth_gray(uint8_t *buf,int w,int h,int r,bool gaussian){
    size_t bytes=(w+2*r)*sizeof(int)+(r+1)*w;
    uint8_t *scratch=m_new(uint8_t,bytes);
    int *v=(int *)scratch+r;
    uint8_t *ring=(uint8_t *)(v+w+r);
    const uint8_t *rows[11];
    for(int y=0;y<h;y++){
        for(int j=0;j<=2*r;j++)rows[j]=buf+w*bound(y-r+j,0,h-1);
        uint8_t *dst=ring+(y%(r+1))*w;
        if(!gaussian)smooth_row(rows,v,dst,w,r,false);
        else switch(r){
            case 1:smooth_row(rows,v,dst,w,1,true);break;
            case 2:smooth_row(rows,v,dst,w,2,true);break;
            case 3:smooth_row(rows,v,dst,w,3,true);break;
            case 4:smooth_row(rows,v,dst,w,4,true);break;
            default:smooth_row(rows,v,dst,w,5,true);break;
        }
        if(y>=r)memcpy(buf+(y-r)*w,ring+((y-r)%(r+1))*w,w);
    }
    for(int y=h>r?h-r:0;y<h;y++)memcpy(buf+y*w,ring+(y%(r+1))*w,w);
    m_del(uint8_t,scratch,bytes);
}
#pragma GCC pop_options
