// P6. All neighbourhood operations read a stable source. Clamp edges to the nearest pixel.
static int byte_round(float x){return x<=0?0:x>=255?255:(int)(x+.5f);}
static mp_obj_t tone(PARAMS){
    frame_t *f=raw_frame(a[0]),*mask=NULL;
    int nc=gray_frame(f)?1:3;
    uint8_t *lut=m_new(uint8_t,256*nc);
    if(op==0){
        static const mp_arg_t fields[]={AO(gamma),AO(contrast),AO(brightness)};
        PARSE();
        float g=real_arg(O(0),1),contrast=real_arg(O(1),1),offset=real_arg(O(2),0);
        require_op(g>0);
        for(int j=0;j<256;j++)lut[j]=byte_round(255*(powf(j/255.f,1/g)*contrast+offset));
        for(int c=1;c<nc;c++)memcpy(lut+256*c,lut,256);
    }else{
        static const mp_arg_t fields[]={AB(adaptive,false),AO(clip_limit),AO(mask)};
        PARSE();
        require_op(!B(0) && real_arg(O(1),-1)==-1);
        mask=matching(f,O(2),true);
        int *h=m_new0(int,256*nc),total=0;
        for(int i=0;i<f->w*f->h;i++)if(allowed(mask,i)){
            int p=read_pixel(f,i);
            for(int c=0;c<nc;c++)h[c*256+(nc==1?p:channel8(p,c))]++;
            total++;
        }
        for(int c=0;c<nc;c++){
            int sum=0,min_count=0;
            for(int j=0;j<256;j++){
                sum+=h[c*256+j];
                if(!min_count)min_count=sum;
                lut[c*256+j]=total==min_count?j:((sum-min_count)*255+(total-min_count)/2)/(total-min_count);
            }
        }
    }
    for(int i=0;i<f->w*f->h;i++)if(allowed(mask,i)){
        int p=read_pixel(f,i);
        write_pixel(f,i,nc==1?lut[p]:pack_rgb(lut[red(p)],lut[256+green(p)],lut[512+blue(p)]));
    }
    return a[0];
}
DEF_OP(gamma_corr,tone,0);
DEF_OP(histeq,tone,1);
static int sample_near(frame_t *f,int x,int y){
    return read_pixel(f,bound(y,0,f->h-1)*f->w+bound(x,0,f->w-1));
}
// 3x3 grayscale kernels. Load the three rows once per output row, replicate borders.
static void gray3(frame_t *f,frame_t *out,int kind){
    for(int y=0;y<f->h;y++){
        int w=f->w;
        const uint8_t *p=f->pixels+MAX(0,y-1)*w,*q=f->pixels+y*w,*s=f->pixels+MIN(f->h-1,y+1)*w;
        uint8_t *dst=out->pixels+y*w;
        if(kind==0 || kind==1){
            int mid=p[0]+(q[0]<<kind)+s[0],left=mid;
            for(int x=0;x<w;x++){
                int j=MIN(w-1,x+1);
                int right=p[j]+(q[j]<<kind)+s[j];
                dst[x]=kind?((left+2*mid+right+8)>>4):((left+mid+right+4)/9);
                left=mid;mid=right;
            }
        }else{
            int mid=kind==2?MIN(p[0],MIN(q[0],s[0])):MAX(p[0],MAX(q[0],s[0])),left=mid;
            for(int x=0;x<w;x++){
                int j=MIN(w-1,x+1);
                int right=kind==2?MIN(p[j],MIN(q[j],s[j])):MAX(p[j],MAX(q[j],s[j]));
                dst[x]=kind==2?MIN(left,MIN(mid,right)):MAX(left,MAX(mid,right));
                left=mid;mid=right;
            }
        }
    }
}
#include "vision_smooth.h"
enum {BOX,MED,GAUSS,BILAT,LAPLACE,KERNEL};
static mp_obj_t filtering(PARAMS){
    frame_t *f=raw_frame(a[0]);
    mp_arg_t fields[10]={AR(size)};
    int d=1;
    if(op==MED)fields[d++]=(mp_arg_t)AO(percentile);
    if(op==BILAT){
        fields[d++]=(mp_arg_t)AO(color_sigma);fields[d++]=(mp_arg_t)AO(space_sigma);
    }
    if(op==KERNEL||op==GAUSS||op==LAPLACE){
        if(op==KERNEL)fields[d++]=(mp_arg_t)AR(kernel);
        if(op==GAUSS)fields[d++]=(mp_arg_t)AB(unsharp,false);
        if(op==LAPLACE)fields[d++]=(mp_arg_t)AB(sharpen,false);
        fields[d++]=(mp_arg_t)AO(mul);fields[d++]=(mp_arg_t)AO(add);
    }
    fields[d]=(mp_arg_t)AB(threshold,false);
    fields[d+1]=(mp_arg_t)AI(offset,0);
    fields[d+2]=(mp_arg_t)AB(invert,false);
    fields[d+3]=(mp_arg_t)AO(mask);
    mp_arg_val_t v[10];
    mp_arg_parse_all(n-1,a+1,k,d+4,fields,v);
    int r=checked(mp_obj_get_int(O(0)),1,5),side=r*2+1,len=side*side;
    int offset=checked(I(d+1),-65535,65535),nc=gray_frame(f)?1:3;
    frame_t *mask=matching(f,O(d+3),true);
    float *colors=NULL;
    float mul=1,add=0,cs=1,ss=1;
    int rank=0;
    if(op==MED){
        float q=real_arg(O(1),.5f);require_op(q>=0 && q<=1);
        rank=lroundf(q*(len-1));
    }
    if(op==BILAT){
        cs=real_arg(O(1),.1f)*255;ss=real_arg(O(2),1)*r;
        require_op(cs>.00001f&&ss>.00001f);
        colors=m_new(float,256);
        for(int i=0;i<256;i++)colors[i]=expf(-i*i/(2*cs*cs));
    }
    if(d==4){mul=real_arg(O(2),1);add=real_arg(O(3),0);}
    if(nc==1 && !B(d) && !mask && (op==BOX || (op==GAUSS && !B(1) && mul==1 && add==0))){
        smooth_gray(f->pixels,f->w,f->h,r,op==GAUSS);
        return a[0];
    }
    float *kernel=m_new(float,len);
    if(op==KERNEL){
        mp_obj_t *items;mp_obj_get_array_fixed_n(O(1),len,&items);
        for(int i=0;i<len;i++)kernel[i]=mp_obj_get_float(items[i]);
        for(int i=0;i<len;i++)require_op(isfinite(kernel[i])&&fabsf(kernel[i])<=65535);
    }else{
        int row[11]={1};
        for(int j=1;j<side;j++)row[j]=row[j-1]*(side-j)/j;
        for(int i=0;i<len;i++){
            int x=i%side-r,y=i/side-r;
            kernel[i]=op==GAUSS?row[x+r]*row[y+r]/(float)(1<<(4*r)):
                op==LAPLACE?(i==len/2?len-1:-1):op==BILAT?expf(-(x*x+y*y)/(2*ss*ss)):1.f/len;
        }
    }
    frame_t *out=duplicate(f);
    uint8_t *sort=op==MED?m_new(uint8_t,3*len):NULL;
    for(int y=0;y<f->h;y++)for(int x=0;x<f->w;x++){
        int idx=y*f->w+x;
        if(!allowed(mask,idx))continue;
        int p=read_pixel(f,idx),gray=intensity(f,p),res[3],j=0;
        float sum[3]={0},weights=0;
        for(int yy=y-r;yy<=y+r;yy++)for(int xx=x-r;xx<=x+r;xx++,j++){
            int q=sample_near(f,xx,yy);
            float w=kernel[j];
            if(op==BILAT){w*=colors[abs(intensity(f,q)-gray)];weights+=w;}
            for(int c=0;c<nc;c++){
                int val=nc==1?q:channel8(q,c);
                if(op==MED){
                    uint8_t *s=sort+c*len;int b=j;
                    while(b>0 && s[b-1]>val){s[b]=s[b-1];b--;}
                    s[b]=val;
                }else sum[c]+=val*w;
            }
        }
        for(int c=0;c<nc;c++){
            float val=op==MED?sort[c*len+rank]:op==BILAT?sum[c]/weights:sum[c];
            int center=nc==1?p:channel8(p,c);
            if(op==GAUSS && B(1))val=2*center-val;
            if(op==LAPLACE && B(1))val+=center;
            res[c]=byte_round(val*mul+add);
        }
        int q=nc==1?res[0]:rgb8(res);
        if(B(d))q=((intensity(f,q)-offset<gray)!=B(d+2))?white(f):0;
        write_pixel(out,idx,q);
    }
    memcpy(f->pixels,out->pixels,f->length);return a[0];
}
DEF_OP(mean,filtering,BOX);
DEF_OP(median,filtering,MED);
DEF_OP(gaussian,filtering,GAUSS);
DEF_OP(bilateral,filtering,BILAT);
DEF_OP(laplacian,filtering,LAPLACE);
DEF_OP(morph,filtering,KERNEL);
static void extrema(frame_t *f,frame_t *out,frame_t *mask,int r,bool dilate,int threshold){
    int nc=gray_frame(f)?1:3;
    if(nc==1 && r==1 && !mask && threshold<0){
        gray3(f,out,dilate?3:2);
        return;
    }
    for(int y=0;y<f->h;y++)for(int x=0;x<f->w;x++){
        int idx=y*f->w+x;
        if(!allowed(mask,idx))continue;
        int p=read_pixel(f,idx),res[3]={0},hits=0;
        for(int c=0;c<nc;c++)res[c]=nc==1?p:channel8(p,c);
        for(int j=y-r;j<=y+r;j++)for(int i=x-r;i<=x+r;i++){
            if(j==y && i==x)continue;
            int q=sample_near(f,i,j);
            if(threshold>=0){hits+=((intensity(f,q)>=128)==dilate);continue;}
            for(int c=0;c<nc;c++){
                int val=nc==1?q:channel8(q,c);
                res[c]=dilate?MAX(val,res[c]):MIN(val,res[c]);
            }
        }
        int val=nc==1?res[0]:rgb8(res);
        if(threshold>=0)val=hits>threshold?(dilate?white(f):0):p;
        write_pixel(out,idx,val);
    }
}
static mp_obj_t morphology(PARAMS){
    static const mp_arg_t fields[]={AR(size),AO(threshold),AO(mask)};
    PARSE();
    frame_t *f=raw_frame(a[0]),*m=matching(f,O(2),true);
    int r=checked(mp_obj_get_int(O(0)),1,7);
    int t=O(1)==mp_const_none?-1:checked(mp_obj_get_int(O(1)),0,(2*r+1)*(2*r+1)-1);
    frame_t *tmp=duplicate(f),*out=tmp;
    extrema(f,tmp,m,r,op&1,t);
    if(op>=2){
        out=duplicate(f);extrema(tmp,out,m,r,!(op&1),t);
    }
    if(op>=4){
        for(int i=0;i<f->w*f->h;i++)if(allowed(m,i))
            write_pixel(out,i,combine(read_pixel(f,i),read_pixel(out,i),0,gray_frame(f)));
    }
    memcpy(f->pixels,out->pixels,f->length);return a[0];
}
DEF_OP(erode,morphology,0);
DEF_OP(dilate,morphology,1);
DEF_OP(open,morphology,2);
DEF_OP(close,morphology,3);
DEF_OP(top_hat,morphology,4);
DEF_OP(black_hat,morphology,5);
// Back-project destination pixels into the source. R = Rz Ry Rx.
static mp_obj_t correct(PARAMS){
    frame_t *f=raw_frame(a[0]);
    float cx=(f->w-1)*.5f,cy=(f->h-1)*.5f,diag=hypotf(f->w,f->h);
    float zoom,tx=0,ty=0,dist=1,st=0,ax=0,ay=0,az=0;
    const float rad=.017453293f;
    if(op==0){
        static const mp_arg_t fields[]={AO(strength),AO(zoom),AO(x_corr),AO(y_corr)};
        PARSE();
        st=real_arg(O(0),1.8f)/diag;zoom=real_arg(O(1),1);
        cx+=real_arg(O(2),0);cy+=real_arg(O(3),0);
        require_op(st>=0);
    }else{
        static const mp_arg_t fields[]={AO(x_rotation),AO(y_rotation),AO(z_rotation),AO(x_translation),AO(y_translation),AO(zoom),AO(fov)};
        PARSE();
        ax=real_arg(O(0),0)*rad;ay=real_arg(O(1),0)*rad;az=real_arg(O(2),0)*rad;
        tx=real_arg(O(3),0);ty=real_arg(O(4),0);zoom=real_arg(O(5),1);
        float fov=real_arg(O(6),60);require_op(fov>0.01f && fov<179.99f);
        dist=.5f*diag/tanf(.5f*fov*rad);
    }
    require_op(zoom>=.001f);
    float x=cosf(ax),u=sinf(ax),y=cosf(ay),v=sinf(ay),z=cosf(az),w=sinf(az);
    float nx=z*v*x+w*u,ny=w*v*x-z*u,nz=y*x;
    require_op(fabsf(nz)>.00001f);
    frame_t *out=new_raw(f->w,f->h,f->fmt);
    for(int j=0;j<f->h;j++)for(int i=0;i<f->w;i++){
        float a1=(i-cx-tx)/zoom,b1=(j-cy-ty)/zoom,sx,sy;
        if(!op){
            float radius=sqrtf(a1*a1+b1*b1)*st;
            float scale=radius>0?atanf(radius)/radius:1;
            sx=cx+a1*scale;sy=cy+b1*scale;
        }else{
            float den=a1*nx+b1*ny+dist*nz;
            float t=(fabsf(den)>.00001f)?dist*nz/den:-1;
            if(t<=0){write_pixel(out,j*f->w+i,0);continue;}
            float h=(t-1)*dist;
            sx=cx+t*(a1*z*y+b1*w*y)-v*h;
            sy=cy+t*(a1*(z*v*u-w*x)+b1*(w*v*u+z*x))+y*u*h;
        }
        int p=0;
        if(sx>=-.5f && sy>=-.5f && sx<f->w-.5f && sy<f->h-.5f)
            p=read_pixel(f,(int)(sy+.5f)*f->w+(int)(sx+.5f));
        write_pixel(out,j*f->w+i,p);
    }
    memcpy(f->pixels,out->pixels,f->length);return a[0];
}
DEF_OP(lens_corr,correct,0);
DEF_OP(rotation_corr,correct,1);
