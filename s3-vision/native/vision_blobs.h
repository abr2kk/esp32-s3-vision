// P5. Flood fill on a greyscale/LAB predicate. No recursion on the MCU stack.
typedef struct {
    int x0,y0,x1,y1,n,code,count;
    int64_t sx,sy,xx,xy,yy;
} component_t;
static bool nearby(component_t *a,component_t *b,int margin){
    return a->x0<=b->x1+margin && b->x0<=a->x1+margin &&
           a->y0<=b->y1+margin && b->y0<=a->y1+margin;
}
static void unite(component_t *a,component_t *b){
    a->x0=MIN(a->x0,b->x0);a->y0=MIN(a->y0,b->y0);
    a->x1=MAX(a->x1,b->x1);a->y1=MAX(a->y1,b->y1);
    a->n+=b->n;a->code|=b->code;a->count+=b->count;
    a->sx+=b->sx;a->sy+=b->sy;a->xx+=b->xx;a->xy+=b->xy;a->yy+=b->yy;
}
static mp_obj_t blob_result(component_t *b){
    int w=b->x1-b->x0+1,h=b->y1-b->y0+1;
    float cx=(float)b->sx/b->n,cy=(float)b->sy/b->n;
    float xx=b->xx*b->n-b->sx*b->sx,yy=b->yy*b->n-b->sy*b->sy,xy=b->xy*b->n-b->sx*b->sy;
    float rot=(xx==yy && xy==0)?0:atan2f(2*xy,xx-yy)*.5f;
    if(rot<0)rot+=3.14159265f;
    float delta=hypotf(xx-yy,2*xy);
    float roundness=xx+yy>0?MAX(0.f,(xx+yy-delta)/(xx+yy+delta)):1;
    static const qstr keys[]={MP_QSTR_x,MP_QSTR_y,MP_QSTR_w,MP_QSTR_h,MP_QSTR_pixels,MP_QSTR_cx,MP_QSTR_cy,
        MP_QSTR_rotation,MP_QSTR_code,MP_QSTR_count,MP_QSTR_rect,MP_QSTR_area,MP_QSTR_density,MP_QSTR_roundness,
        MP_QSTR_cxf,MP_QSTR_cyf,MP_QSTR_rotation_deg,MP_QSTR_rotation_rad,MP_QSTR_elongation};
    mp_obj_t v[]={mp_obj_new_int(b->x0),mp_obj_new_int(b->y0),mp_obj_new_int(w),mp_obj_new_int(h),
        mp_obj_new_int(b->n),mp_obj_new_int(lroundf(cx)),mp_obj_new_int(lroundf(cy)),
        mp_obj_new_float(rot),mp_obj_new_int(b->code),mp_obj_new_int(b->count),MP_OBJ_NULL,
        mp_obj_new_int(w*h),mp_obj_new_float(b->n/(float)(w*h)),mp_obj_new_float(roundness),
        mp_obj_new_float(cx),mp_obj_new_float(cy),mp_obj_new_float(rot*57.29578f),mp_obj_new_float(rot),
        mp_obj_new_float(1-roundness)};
    v[10]=mp_obj_new_tuple(4,v);
    return result(keys,MP_ARRAY_SIZE(keys),v);
}
static mp_obj_t blobs(PARAMS){
    static const mp_arg_t fields[]={AR(thresholds),AB(invert,false),AO(roi),AI(x_stride,2),AI(y_stride,1),
        AI(area_threshold,10),AI(pixels_threshold,10),AB(merge,false),AI(margin,0)};
    PARSE();
    frame_t *f=raw_frame(a[0]);
    thresholds_t th=ranges(f,O(0),true);
    rect_t r=clip_roi(f,O(2));
    int xs=checked(I(3),1,2048),ys=checked(I(4),1,2048),margin=checked(I(8),-2048,2048);
    require_op(I(5)>=0 && I(6)>=0);
    int len=r.w*r.h;
    uint8_t *state=m_new0(uint8_t,len);
    int *queue=m_new(int,len);
    int capacity=16,used=0;
    component_t *kept=m_new(component_t,capacity);
    bool gray=gray_frame(f);
    // Label by first matching range, reserving 255 for visited pixels.
    for(int y=0;y<r.h;y++)for(int x=0;x<r.w;x++){
        int p=read_pixel(f,(y+r.y)*f->w+x+r.x);
        int j=0;
        while(j<th.n && !within(th.t+j,p,gray))j++;
        if(B(1))state[y*r.w+x]=j==th.n?1:0;
        else if(j<th.n)state[y*r.w+x]=j+1;
    }
    for(int y=0;y<r.h;y+=ys)for(int x=y%xs;x<r.w;x+=xs){
        int seed=y*r.w+x,id=state[seed];
        if(!id || id==255)continue;
        component_t b={.x0=f->w,.y0=f->h,.count=1,.code=1<<(id-1)};
        int tail=1;queue[0]=seed;state[seed]=255;
        for(int head=0;head<tail;head++){
            int pos=queue[head],i=pos%r.w,j=pos/r.w,u=i+r.x,z=j+r.y;
            b.x0=MIN(b.x0,u);b.y0=MIN(b.y0,z);b.x1=MAX(b.x1,u);b.y1=MAX(b.y1,z);
            b.sx+=u;b.sy+=z;b.xx+=u*u;b.xy+=u*z;b.yy+=z*z;
            int around[]={i?pos-1:-1,i+1<r.w?pos+1:-1,j?pos-r.w:-1,j+1<r.h?pos+r.w:-1};
            for(int dir=0;dir<4;dir++){
                int idx=around[dir];
                if(idx>=0 && state[idx]==id){state[idx]=255;queue[tail++]=idx;}
            }
        }
        b.n=tail;
        if(tail<I(6)||(b.x1-b.x0+1)*(b.y1-b.y0+1)<I(5))continue;
        if(B(7)){
            for(int j=0;j<used;){
                if(!nearby(&b,&kept[j],margin)){j++;continue;}
                unite(&b,&kept[j]);kept[j]=kept[--used];j=0;
            }
        }
        if(used==capacity){
            if(capacity>=4096)mp_raise_ValueError(MP_ERROR_TEXT("too many blobs"));
            kept=m_renew(component_t,kept,capacity,capacity*2);capacity*=2;
        }
        kept[used++]=b;
    }
    m_del(int,queue,len);m_del(uint8_t,state,len);
    mp_obj_t out=mp_obj_new_list(0,NULL);
    for(int j=0;j<used;j++)mp_obj_list_append(out,blob_result(&kept[j]));
    return out;
}
DEF_OP(find_blobs,blobs,0);
