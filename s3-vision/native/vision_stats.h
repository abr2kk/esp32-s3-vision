// P4. Keep the conversion table in flash. Channels are signed to allow negative a,b.
static const int8_t cie_lab[65536][3]={
#include "work/lab.inc"
};
typedef struct {int lo[3],hi[3];} limits_t;
typedef struct {int n; limits_t *t;} thresholds_t;
static thresholds_t ranges(frame_t *f,mp_obj_t o,bool required){
    if(o==mp_const_none && !required)return (thresholds_t){0};
    size_t n;mp_obj_t *items;mp_obj_get_array(o,&n,&items);
    require_op(n<=30 && (!required||n));
    thresholds_t r={n,m_new(limits_t,n)};
    for(int i=0;i<n;i++){
        mp_obj_t *p;int nc=gray_frame(f)?1:3;
        mp_obj_get_array_fixed_n(items[i],2*nc,&p);
        for(int c=0;c<nc;c++){
            int lo=c?-128:0,hi=c?127:gray_frame(f)?255:100;
            int x=checked(mp_obj_get_int(p[c*2]),lo,hi),y=checked(mp_obj_get_int(p[c*2+1]),lo,hi);
            r.t[i].lo[c]=MIN(x,y);r.t[i].hi[c]=MAX(x,y);
        }
    }
    return r;
}
static inline bool within(limits_t *t,int p,bool gray){
    if(gray)return p>=t->lo[0] && p<=t->hi[0];
    const int8_t *lab=cie_lab[p];
    for(int j=0;j<3;j++)if(lab[j]<t->lo[j] || lab[j]>t->hi[j])return false;
    return true;
}
static inline bool selected(thresholds_t r,int p,bool gray,bool inv){
    for(int i=0;i<r.n;i++)if(within(r.t+i,p,gray))return !inv;
    return !r.n||inv;
}
static int combine(int x,int y,int op,bool gray){
    if(op>=3)return op==3?x&y:op==4?x|y:x^y;
    int c[3];
    for(int j=0;j<(gray?1:3);j++){
        int a=gray?x:channel8(x,j),b=gray?y:channel8(y,j);
        c[j]=op==0?abs(a-b):op==1?MIN(255,a+b):MAX(0,a-b);
    }
    return gray?c[0]:rgb8(c);
}
static mp_obj_t arithmetic(PARAMS){
    frame_t *f=raw_frame(a[0]);bool gray=gray_frame(f);
    if(op==6){
        mp_arg_check_num(n,k->used,1,1,false);
        for(int i=0;i<f->length;i++)f->pixels[i]^=255;
    }else if(op==7){
        static const mp_arg_t fields[]={AR(thresholds),AB(invert,false),AB(zero,false),AO(mask),AB(to_bitmap,false),AB(copy,false)};
        PARSE();
        thresholds_t t=ranges(f,O(0),true);
        frame_t *m=matching(f,O(3),true);
        require_op(!B(4));
        if(B(5))f=duplicate(f);
        for(int i=0;i<f->w*f->h;i++)if(allowed(m,i)){
            bool hit=selected(t,read_pixel(f,i),gray,B(1));
            if(!B(2)||hit)write_pixel(f,i,B(2)||!hit?0:white(f));
        }
    }else{
        static const mp_arg_t fields[]={AR(image),AO(mask)};
        PARSE();
        frame_t *m=matching(f,O(1),true);
        frame_t *g=mp_obj_is_type(O(0),&frame_type)?matching(f,O(0),false):NULL;
        int col=g?0:parse_color(O(0),gray);
        for(int i=0;i<f->w*f->h;i++)if(allowed(m,i))
            write_pixel(f,i,combine(read_pixel(f,i),g?read_pixel(g,i):col,op,gray));
    }
    return MP_OBJ_FROM_PTR(f);
}
DEF_OP(difference,arithmetic,0);
DEF_OP(add,arithmetic,1);
DEF_OP(sub,arithmetic,2);
DEF_OP(b_and,arithmetic,3);
DEF_OP(b_or,arithmetic,4);
DEF_OP(b_xor,arithmetic,5);
DEF_OP(invert,arithmetic,6);
DEF_OP(binary,arithmetic,7);

// Immutable indexed results with OpenMV-style zero-argument accessors.
typedef struct {
    mp_obj_base_t base;
    const qstr *keys;
    int count;
    mp_obj_t values;
} record_t;
static mp_obj_t accessor(mp_obj_t x){return x;}
static MP_DEFINE_CONST_FUN_OBJ_1(accessor_obj,accessor);
static mp_obj_t hist_calc(mp_obj_t obj,float pct,int what);
static mp_obj_t percentile_call(mp_obj_t self,mp_obj_t p){
    float q=mp_obj_get_float(p);require_op(q>=0 && q<=1);return hist_calc(self,q,0);
}
static mp_obj_t threshold_call(mp_obj_t self){return hist_calc(self,0,1);}
static mp_obj_t statistics_call(mp_obj_t self){return hist_calc(self,0,2);}
static MP_DEFINE_CONST_FUN_OBJ_2(pct_obj,percentile_call);
static MP_DEFINE_CONST_FUN_OBJ_1(thr_obj,threshold_call);
static MP_DEFINE_CONST_FUN_OBJ_1(stat_obj,statistics_call);
static const qstr hist_keys[]={MP_QSTR_bins,MP_QSTR_l_bins,MP_QSTR_a_bins,MP_QSTR_b_bins};
static void record_attr(mp_obj_t self,qstr q,mp_obj_t *dst){
    if(dst[0]!=MP_OBJ_NULL)return;
    record_t *o=MP_OBJ_TO_PTR(self);
    mp_obj_tuple_t *t=MP_OBJ_TO_PTR(o->values);
    for(int i=0;i<o->count;i++)if(q==o->keys[i]){
        dst[0]=MP_OBJ_FROM_PTR(&accessor_obj);dst[1]=t->items[i];return;
    }
    if(o->keys==hist_keys || o->keys==hist_keys+1){
        if(q==MP_QSTR_get_percentile)dst[0]=MP_OBJ_FROM_PTR(&pct_obj);
        if(q==MP_QSTR_get_statistics)dst[0]=MP_OBJ_FROM_PTR(&stat_obj);
        if(q==MP_QSTR_get_threshold)dst[0]=MP_OBJ_FROM_PTR(&thr_obj);
        if(dst[0])dst[1]=self;
    }
}
static mp_obj_t record_subscr(mp_obj_t self,mp_obj_t index,mp_obj_t value){
    record_t *o=MP_OBJ_TO_PTR(self);
    return mp_obj_subscr(o->values,index,value);
}
static void record_print(const mp_print_t *p,mp_obj_t self,mp_print_kind_t kind){
    record_t *o=MP_OBJ_TO_PTR(self);
    mp_obj_print_helper(p,o->values,PRINT_REPR);
}
static MP_DEFINE_CONST_OBJ_TYPE(result_type,MP_QSTR_ImageResult,MP_TYPE_FLAG_NONE,
    print,record_print,subscr,record_subscr,attr,record_attr);
static mp_obj_t result(const qstr *keys,int count,mp_obj_t *items){
    record_t *o=mp_obj_malloc(record_t,&result_type);
    o->keys=keys;o->count=count;o->values=mp_obj_new_tuple(count,items);
    return MP_OBJ_FROM_PTR(o);
}
static int quantile(float *h,int n,float q){
    if(q==1){for(int i=n-1;i>=0;i--)if(h[i]>0)return i;return 0;}
    float total=0;
    int last=0;
    for(int i=0;i<n;i++)if(h[i]>0){
        total+=h[i];last=i;if(total>=q)return i;
    }
    return last;
}
static int otsu(float *h,int n){
    float sum=0,m=0,w=0,best=-1;
    int pos=quantile(h,n,0);
    for(int i=0;i<n;i++)sum+=h[i]*i;
    for(int i=0;i<n-1;i++){
        w+=h[i];m+=h[i]*i;
        if(w<=0||w>=1)continue;
        float d=sum*w-m,v=d*d/(w*(1-w));
        if(v>best){best=v;pos=i;}
    }
    return pos;
}
static mp_obj_t hist_calc(mp_obj_t obj,float pct,int what){
    static const qstr one[]={MP_QSTR_value,MP_QSTR_l_value,MP_QSTR_a_value,MP_QSTR_b_value};
    static const qstr keys[]={
        MP_QSTR_mean,MP_QSTR_median,MP_QSTR_mode,MP_QSTR_stdev,MP_QSTR_min,MP_QSTR_max,MP_QSTR_lq,MP_QSTR_uq,
        MP_QSTR_l_mean,MP_QSTR_l_median,MP_QSTR_l_mode,MP_QSTR_l_stdev,MP_QSTR_l_min,MP_QSTR_l_max,MP_QSTR_l_lq,MP_QSTR_l_uq,
        MP_QSTR_a_mean,MP_QSTR_a_median,MP_QSTR_a_mode,MP_QSTR_a_stdev,MP_QSTR_a_min,MP_QSTR_a_max,MP_QSTR_a_lq,MP_QSTR_a_uq,
        MP_QSTR_b_mean,MP_QSTR_b_median,MP_QSTR_b_mode,MP_QSTR_b_stdev,MP_QSTR_b_min,MP_QSTR_b_max,MP_QSTR_b_lq,MP_QSTR_b_uq
    };
    record_t *o=MP_OBJ_TO_PTR(obj);
    mp_obj_tuple_t *t=MP_OBJ_TO_PTR(o->values);
    mp_obj_t out[24];
    float *h=m_new(float,256);
    for(int c=0;c<o->count;c++){
        size_t n;mp_obj_t *bins;
        mp_obj_get_array(t->items[c],&n,&bins);
        require_op(n>=2 && n<=256);
        int low=c?-128:0;
        float scale=(c||o->count==1?255.f:100.f)/(n-1),sum=0,m=0,s=0;
        int mode=0;
        for(int i=0;i<n;i++){
            h[i]=mp_obj_get_float(bins[i]);require_op(h[i]>=0 && h[i]<=1);
            sum+=h[i];if(h[i]>h[mode])mode=i;
        }
        for(int i=0;i<n;i++){
            if(sum>0)h[i]/=sum;
            float x=low+i*scale;m+=h[i]*x;
        }
        if(what!=2){
            int j=what==1?otsu(h,n):quantile(h,n,pct);
            out[c]=mp_obj_new_int(sum?low+lroundf(scale*j):0);
        }else{
            for(int i=0;i<n;i++){float d=low+i*scale-m;s+=h[i]*d*d;}
            int v[]={0,quantile(h,n,.5f),mode,0,quantile(h,n,0),quantile(h,n,1),quantile(h,n,.25f),quantile(h,n,.75f)};
            for(int i=0;i<8;i++)out[c*8+i]=mp_obj_new_int(!sum?0:i==0?lroundf(m):i==3?lroundf(sqrtf(s)):low+lroundf(scale*v[i]));
        }
    }
    return what==2?result(keys+(o->count==1?0:8),8*o->count,out):result(one+(o->count==1?0:1),o->count,out);
}
static mp_obj_t histogram(PARAMS){
    static const mp_arg_t fields[]={AO(thresholds),AB(invert,false),AO(roi),AI(bins,-1),AI(l_bins,-1),AI(a_bins,-1),AI(b_bins,-1),AO(difference)};
    PARSE();
    frame_t *f=raw_frame(a[0]),*g=O(7)==mp_const_none?NULL:matching(f,O(7),false);
    rect_t r=clip_roi(f,O(2));
    bool gray=gray_frame(f);
    thresholds_t t=ranges(f,O(0),false);
    int nc=gray?1:3,nb[3],count=0;
    uint32_t *h=m_new0(uint32_t,256*nc);
    for(int c=0;c<nc;c++){
        int b=I(4+c)==-1?I(3):I(4+c);
        nb[c]=b==-1?(gray||c?256:101):checked(b,2,256);
    }
    for(int y=r.y;y<r.y+r.h;y++)for(int x=r.x;x<r.x+r.w;x++){
        int i=y*f->w+x,p=read_pixel(f,i);
        if(g)p=combine(p,read_pixel(g,i),0,gray);
        if(!selected(t,p,gray,B(1)))continue;
        count++;
        for(int c=0;c<nc;c++){
            int val=gray?p:cie_lab[p][c]+(c?128:0),max=gray||c?255:100;
            h[256*c+(val*(nb[c]-1)+max/2)/max]++;
        }
    }
    mp_obj_t lists[3];
    for(int c=0;c<nc;c++){
        lists[c]=mp_obj_new_list(0,NULL);
        for(int j=0;j<nb[c];j++)mp_obj_list_append(lists[c],mp_obj_new_float(count?h[256*c+j]/(float)count:0));
    }
    mp_obj_t hist=result(hist_keys+(gray?0:1),nc,lists);
    return op?statistics_call(hist):hist;
}
DEF_OP(get_histogram,histogram,0);
DEF_OP(get_statistics,histogram,1);
static mp_obj_t similarity(PARAMS){
    static const mp_arg_t fields[]={AR(image),AB(dssim,false)};
    PARSE();
    frame_t *f=raw_frame(a[0]),*g=matching(f,O(0),false);
    float sum=0,sq=0,mn=1,mx=-1;
    int count=0;
    for(int y=0;y<f->h;y+=8)for(int x=0;x<f->w;x+=8){
        int sx=0,sy=0,xx=0,yy=0,xy=0,num=0;
        for(int j=y;j<MIN(y+8,f->h);j++)for(int i=x;i<MIN(x+8,f->w);i++){
            int idx=j*f->w+i,u=intensity(f,read_pixel(f,idx)),z=intensity(g,read_pixel(g,idx));
            sx+=u;sy+=z;xx+=u*u;yy+=z*z;xy+=u*z;num++;
        }
        float a1=sx/(float)num,b1=sy/(float)num;
        float sim=((2*a1*b1+6.5025f)*(2*(xy/(float)num-a1*b1)+58.5225f))/
            ((a1*a1+b1*b1+6.5025f)*((xx+yy)/(float)num-a1*a1-b1*b1+58.5225f));
        if(B(1))sim=(1-sim)/2;
        sum+=sim;sq+=sim*sim;mn=MIN(mn,sim);mx=MAX(mx,sim);count++;
    }
    float avg=sum/count;
    static const qstr keys[]={MP_QSTR_mean,MP_QSTR_stdev,MP_QSTR_min,MP_QSTR_max};
    mp_obj_t vals[]={mp_obj_new_float(avg),mp_obj_new_float(sqrtf(MAX(0.f,sq/count-avg*avg))),mp_obj_new_float(mn),mp_obj_new_float(mx)};
    return result(keys,4,vals);
}
DEF_OP(get_similarity,similarity,0);
