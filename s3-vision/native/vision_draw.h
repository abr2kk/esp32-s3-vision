// P3. Integer endpoints; clipped writes. A square brush gives exact horizontal widths.
static void paint_box(frame_t *f,int x,int y,int w,int h,int p){
    int x1=MIN(f->w,x+w),y1=MIN(f->h,y+h);
    for(int j=MAX(0,y);j<y1;j++)
        for(int i=MAX(0,x);i<x1;i++)write_pixel(f,j*f->w+i,p);
}
static void stroke(frame_t *f,int x,int y,int u,int v,int t,int p){
    int dx=abs(u-x),dy=-abs(v-y),sx=x<u?1:-1,sy=y<v?1:-1,err=dx+dy;
    for(;;){
        paint_box(f,x-t/2,y-t/2,t,t,p);
        if(x==u && y==v)break;
        int e=2*err;
        if(e>=dy){err+=dy;x+=sx;}
        if(e<=dx){err+=dx;y+=sy;}
    }
}
static void oval(frame_t *f,int x,int y,int rx,int ry,int deg,int t,bool fill,int p){
    int r=MAX(rx,ry);
    float ang=deg*0.017453293f,c=cosf(ang),s=sinf(ang);
    float ax=1/((rx+.5f)*(rx+.5f)),ay=1/((ry+.5f)*(ry+.5f));
    float bx=1/((rx-t+.5f)*(rx-t+.5f)),by=1/((ry-t+.5f)*(ry-t+.5f));
    for(int j=MAX(0,y-r);j<=MIN(f->h-1,y+r);j++){
        for(int i=MAX(0,x-r);i<=MIN(f->w-1,x+r);i++){
            float a=(i-x)*c+(j-y)*s,b=(j-y)*c-(i-x)*s;
            if(a*a*ax+b*b*ay<=1 && (fill||rx<t||ry<t||a*a*bx+b*b*by>=1))
                write_pixel(f,j*f->w+i,p);
        }
    }
}
// Original five-column glyphs, encoded as seven row masks, top first.
static const uint8_t glyphs[][7]={
    {14,17,19,21,25,17,14},{4,12,4,4,4,4,14},{14,17,1,2,4,8,31},
    {30,1,1,14,1,1,30},{2,6,10,18,31,2,2},{31,16,30,1,1,17,14},
    {6,8,16,30,17,17,14},{31,1,2,4,8,8,8},{14,17,17,14,17,17,14},{14,17,17,15,1,2,12},
    {14,17,17,31,17,17,17},{30,17,17,30,17,17,30},{15,16,16,16,16,16,15},
    {28,18,17,17,17,18,28},{31,16,16,30,16,16,31},{31,16,16,30,16,16,16},
    {15,16,16,23,17,17,15},{17,17,17,31,17,17,17},{14,4,4,4,4,4,14},
    {7,2,2,2,2,18,12},{17,18,20,24,20,18,17},{16,16,16,16,16,16,31},
    {17,27,21,21,17,17,17},{17,25,21,19,17,17,17},{14,17,17,17,17,17,14},
    {30,17,17,30,16,16,16},{14,17,17,17,21,18,13},{30,17,17,30,20,18,17},
    {15,16,16,14,1,1,30},{31,4,4,4,4,4,4},{17,17,17,17,17,17,14},
    {17,17,17,17,10,10,4},{17,17,17,21,21,27,17},{17,17,10,4,10,17,17},
    {17,17,10,4,4,4,4},{31,1,2,4,8,16,31},
    {0},{0,0,0,0,0,0,4},{0,4,4,0,4,4,0},{0,0,0,31,0,0,0},{0,4,4,31,4,4,0},
    {1,1,2,4,8,16,16},{0,0,0,0,0,4,8},{17,2,2,4,8,8,17},{0,0,0,0,0,0,31},
    {0,0,31,0,31,0,0},{4,4,4,4,4,0,4},{14,17,1,2,4,0,4}
};
static void lettering(frame_t *f,int x,int y,const char *s,int p,int scale,int dx,int dy){
    const char *set="0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ .:-+/,%_=!?";
    int start=x;
    for(;*s;s++){
        unsigned char ch=*s;
        if(ch=='\n'){x=start;y+=8*scale+dy;continue;}
        if((ch&192)==128 || ch=='\r')continue;
        if(ch>='a' && ch<='z')ch-=32;
        const char *g=strchr(set,ch);
        const uint8_t *rows=glyphs[g?g-set:MP_ARRAY_SIZE(glyphs)-1];
        for(int j=0;j<7;j++)for(int i=0;i<5;i++)
            if(rows[j]&(16>>i))paint_box(f,x+i*scale,y+j*scale,scale,scale,p);
        x+=6*scale+dx;
    }
}
static mp_obj_t drawing(PARAMS){
    frame_t *f=raw_frame(a[0]);
    static const qstr names[][5]={
        {MP_QSTR_x0,MP_QSTR_y0,MP_QSTR_x1,MP_QSTR_y1},
        {MP_QSTR_x,MP_QSTR_y,MP_QSTR_w,MP_QSTR_h},
        {MP_QSTR_x,MP_QSTR_y,MP_QSTR_radius},
        {MP_QSTR_cx,MP_QSTR_cy,MP_QSTR_rx,MP_QSTR_ry,MP_QSTR_rotation},
        {MP_QSTR_x,MP_QSTR_y},{MP_QSTR_x0,MP_QSTR_y0,MP_QSTR_x1,MP_QSTR_y1},
        {MP_QSTR_x,MP_QSTR_y}
    };
    int d=((int[]){4,4,3,5,2,4,2})[op];
    mp_arg_t fields[10];
    for(int i=0;i<d;i++)fields[i]=(mp_arg_t){names[op][i],MP_ARG_REQUIRED|MP_ARG_INT,{0}};
    int m=d;
    if(op==6)fields[m++]=(mp_arg_t)AR(text);
    fields[m++]=(mp_arg_t)AO(color);
    if(op==6){
        fields[m++]=(mp_arg_t)AI(scale,1);
        fields[m++]=(mp_arg_t)AI(x_spacing,0);
        fields[m++]=(mp_arg_t)AI(y_spacing,0);
    }else{
        if(op==4)fields[m++]=(mp_arg_t)AI(size,5);
        fields[m++]=(mp_arg_t)AI(thickness,1);
        if(op>=1 && op<=3)fields[m++]=(mp_arg_t)AB(fill,false);
    }
    mp_obj_t args[10],*pair;
    mp_arg_val_t v[10];
    if(n>=2 && (mp_obj_is_type(a[1],&mp_type_tuple)||mp_obj_is_type(a[1],&mp_type_list))){
        require_op(n-2+d<=10);
        mp_obj_get_array_fixed_n(a[1],d,&pair);
        memcpy(args,pair,d*sizeof(mp_obj_t));memcpy(args+d,a+2,(n-2)*sizeof(mp_obj_t));
        mp_arg_parse_all(n-2+d,args,k,m,fields,v);
    }else mp_arg_parse_all(n-1,a+1,k,m,fields,v);
    for(int i=0;i<d;i++)checked(I(i),-32767,32767);
    int x=I(0),y=I(1);
    mp_obj_t col=O(d+(op==6));
    int p=col==mp_const_none?white(f):parse_color(col,gray_frame(f));
    if(op==6){
        size_t len;
        const char *str=mp_obj_str_get_data(O(2),&len);
        require_op(len<=32767);
        lettering(f,x,y,str,p,checked(I(4),1,32),checked(I(5),-100,100),checked(I(6),-100,100));
        return a[0];
    }
    int t=checked(I(d+1+(op==4)),1,64);
    if(op==4){
        int r=checked(I(3),0,32767);
        stroke(f,x-r,y,x+r,y,t,p);stroke(f,x,y-r,x,y+r,t,p);
    }else if(op==1){
        int w=checked(I(2),1,32767),h=checked(I(3),1,32767);
        if(B(6)||2*t>=MIN(w,h))paint_box(f,x,y,w,h,p);
        else{
            paint_box(f,x,y,w,t,p);paint_box(f,x,y+h-t,w,t,p);
            paint_box(f,x,y,t,h,p);paint_box(f,x+w-t,y,t,h,p);
        }
    }else if(op==2||op==3){
        oval(f,x,y,checked(I(2),0,32767),op==2?I(2):checked(I(3),0,32767),op==2?0:I(4),t,B(d+2),p);
    }else{
        int u=I(2),z=I(3);
        stroke(f,x,y,u,z,t,p);
        if(op==5){
            float ang=atan2f(y-z,x-u),l=MIN(12.f,hypotf(x-u,y-z)*.35f);
            for(int i=-1;i<=1;i+=2)stroke(f,u,z,u+roundf(l*cosf(ang+i*.5f)),z+roundf(l*sinf(ang+i*.5f)),t,p);
        }
    }
    return a[0];
}
static mp_obj_t paste(PARAMS){
    static const mp_arg_t fields[]={AR(image),AI(x,0),AI(y,0),AO(x_scale),AO(y_scale),AO(roi),AI(rgb_channel,-1),AI(alpha,255),AO(mask)};
    PARSE();
    frame_t *f=raw_frame(a[0]),*g=raw_frame(O(0)),*mask=matching(f,O(8),true);
    int x=checked(I(1),-32767,32767),y=checked(I(2),-32767,32767),alpha=checked(I(7),0,255);
    rect_t r=clip_roi(g,O(5));
    float xs=real_arg(O(3),1),ys=real_arg(O(4),1);
    int w=scaled(r.w,xs),h=scaled(r.h,ys),ch=checked(I(6),-1,2);
    frame_t *buf=new_raw(w,h,f->fmt);
    resample(g,buf,r.x,r.y,r.w,r.h,xs<0,ys<0,gray_frame(g)?-1:ch);
    for(int j=MAX(0,-y);j<MIN(h,f->h-y);j++)for(int i=MAX(0,-x);i<MIN(w,f->w-x);i++){
        int idx=(j+y)*f->w+i+x;
        if(!allowed(mask,idx))continue;
        int p=read_pixel(buf,j*w+i),q=read_pixel(f,idx);
        if(alpha!=255){
            if(gray_frame(f))p=(p*alpha+q*(255-alpha)+127)/255;
            else{
                int c[3];
                for(int b=0;b<3;b++)c[b]=(channel8(p,b)*alpha+channel8(q,b)*(255-alpha)+127)/255;
                p=rgb8(c);
            }
        }
        write_pixel(f,idx,p);
    }
    return a[0];
}
DEF_OP(draw_line,drawing,0);
DEF_OP(draw_rectangle,drawing,1);
DEF_OP(draw_circle,drawing,2);
DEF_OP(draw_ellipse,drawing,3);
DEF_OP(draw_cross,drawing,4);
DEF_OP(draw_arrow,drawing,5);
DEF_OP(draw_string,drawing,6);
DEF_OP(draw_image,paste,7);
