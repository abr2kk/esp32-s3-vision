#pragma once
static const char PAGE[] = R"html(<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>板端目标检测 · ESP32-S3</title><link rel="icon" href="data:,">
<style>
*{box-sizing:border-box}
body{margin:0;background:#0c1118;color:#e9eff7;font:15px system-ui,"Microsoft Yahei",sans-serif}
main{width:min(94%,920px,110vh);margin:4vh auto}
header,footer,nav,.bar{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px}
small{color:#86a0b8;font:13px monospace;letter-spacing:1px}h1{font-size:23px;margin:4px 0}
nav{gap:4px;background:#161f2c;padding:4px;border-radius:12px}
button,input,select{color:inherit;background:#212d3c;border:0;border-radius:8px;font:inherit;padding:10px 14px;cursor:pointer}
nav button{background:none;color:#a9bbcf}button.active,form button,#save{background:#69dfc4;color:#091e20;font-weight:600}
button:disabled{opacity:.45;cursor:auto}button:enabled:hover{filter:brightness(1.18)}
figure{margin:16px 0 12px;position:relative;border-radius:14px;overflow:hidden;aspect-ratio:4/3;background:#030609;display:grid;place-items:center}
canvas{width:100%;height:100%;position:absolute;object-fit:contain}
figure:fullscreen{border-radius:0}form{z-index:1;text-align:center}#key{width:min(56vw,310px);cursor:text}
#state{color:#f6c778}#state.live{color:#69dfc4}
.bar{color:#a9bbcf;min-height:26px;font-size:14px;font-variant-numeric:tabular-nums}
#found{min-height:42px;line-height:2.1;margin-top:8px;overflow-wrap:anywhere}
footer{border-top:1px solid #263447;padding-top:15px}label{display:flex;align-items:center;gap:7px}input[type=range]{accent-color:#69dfc4;padding:0;width:110px}
[hidden]{display:none!important}output{font-variant-numeric:tabular-nums}
</style></head><body><main>
<header><div><small>ESP32-S3 &nbsp;·&nbsp; YOLO11n INT8</small><h1>板端目标检测</h1></div>
<nav><button id="detect" class="active">目标检测</button><button id="raw">原始画面</button></nav></header>
<figure id="screen"><canvas width="800" height="600" id="view"></canvas>
<form id="login" hidden><p>请输入摄像头访问密钥</p><input id="key" type="password" required autocomplete="off" aria-label="访问密钥"> <button>查看</button></form></figure>
<div class="bar"><span id="state" role="status">正在连接开发板</span><span id="stats"></span></div>
<div id="found"></div>
<footer><label id="filter">置信度 <input type="range" min="20" max="90" step="5" value="30" id="threshold"><output id="value">30%</output></label>
<label id="modelLabel">模型输入<select id="model" disabled><option value="64">64 × 64 · 实验</option><option value="96" selected>96 × 96</option><option value="128">128 × 96</option><option value="160">160 × 128</option><option value="320">320 × 320</option></select></label>
<label>采集<select id="size" disabled><option value="160">160 × 120</option><option value="320">320 × 240</option><option value="800">800 × 600</option></select></label>
<div><button id="pause" disabled>暂停</button> <button id="full" disabled>全屏</button> <button id="save" disabled>保存当前帧</button></div></footer>
</main><script>
const $=id=>document.getElementById(id),cv=$('view'),ctx=cv.getContext('2d');
const names='人 自行车 汽车 摩托车 飞机 公交车 火车 卡车 船 交通灯 消防栓 停车标志 停车计时器 长椅 鸟 猫 狗 马 羊 牛 大象 熊 斑马 长颈鹿 背包 雨伞 手提包 领带 行李箱 飞盘 滑雪板 单板滑雪板 球 风筝 棒球棒 棒球手套 滑板 冲浪板 网球拍 瓶子 酒杯 杯子 叉子 刀 勺子 碗 香蕉 苹果 三明治 橙子 西兰花 胡萝卜 热狗 披萨 甜甜圈 蛋糕 椅子 沙发 盆栽 床 餐桌 马桶 电视 笔记本电脑 鼠标 遥控器 键盘 手机 微波炉 烤箱 烤面包机 水槽 冰箱 书 时钟 花瓶 剪刀 泰迪熊 吹风机 牙刷'.split(' ');
const palette=['#6affc9','#ffcb70','#81d7ff','#ff9dac','#d5afff'];
let key=location.hash.slice(1)||localStorage.getItem('viewKey')||'';
if(location.hash)history.replaceState(null,'','/');
let ai=true,paused=false,pic=null,meta=null,epoch=0,after=0,last=0;
function state(text,ok=false){$('state').textContent=text;$('state').classList.toggle('live',ok)}
function paint(){
  if(!pic)return;
  ctx.drawImage(pic,0,0,cv.width,cv.height);
  if(!meta)return;
  const hits=meta.boxes.filter(b=>b[1]>=Number($('threshold').value)),labels=[];
  ctx.font='bold 17px system-ui, sans-serif';ctx.lineWidth=3;ctx.textBaseline='middle';
  const scale=cv.width/pic.naturalWidth;
  for(const [id,score,...box] of hits){
    const [x,y,r,b]=box.map(n=>n*scale);
    const text=names[id]+' '+score+'%',color=palette[id%palette.length];
    ctx.strokeStyle=ctx.fillStyle=color;ctx.strokeRect(x,y,r-x,b-y);
    const w=ctx.measureText(text).width+14,left=Math.min(x,cv.width-w),top=y>=27?y-26:y;
    ctx.fillRect(left,top,w,26);ctx.fillStyle='#07161c';ctx.fillText(text,left+7,top+13);
    labels.push(text);
  }
  $('found').textContent=hits.length?'检测到 '+hits.length+' 个目标　'+labels.join('　'):(meta.model===64?'64 × 64 容易漏检，请靠近目标或调大模型输入':'当前帧没有达到置信度阈值的目标');
}
$('threshold').oninput=()=>{$('value').textContent=$('threshold').value+'%';paint()};
function mode(want){
  if(ai===want)return;
  ai=want;epoch++;after=0;last=0;meta=null;pic=null;paused=false;
  ctx.clearRect(0,0,cv.width,cv.height);
  $('detect').classList.toggle('active',ai);$('raw').classList.toggle('active',!ai);
  $('modelLabel').hidden=$('filter').hidden=$('found').hidden=!ai;$('found').textContent=$('stats').textContent='';
  $('pause').textContent='暂停';$('pause').disabled=$('save').disabled=$('full').disabled=true;
  state('正在获取画面');
}
$('detect').onclick=()=>mode(true);$('raw').onclick=()=>mode(false);
let switching=false,target=0,modelTarget=0,until=0;
$('size').onchange=$('model').onchange=async e=>{
  const control=e.target,model=control.id==='model';
  switching=true;epoch++;paused=false;after=0;
  $('model').disabled=$('size').disabled=$('pause').disabled=true;$('pause').textContent='暂停';
  state(model?'正在切换模型输入':'正在切换采集分辨率');
  try{
    const width=control.value;
    const res=await fetch('/'+control.id,{method:'POST',headers:{Authorization:'Bearer '+key,'X-Width':width},signal:AbortSignal.timeout(6000)});
    if(!res.ok)throw Error();
    target=model?0:Number(width);modelTarget=model?Number(width):0;until=performance.now()+5000;
  }catch{state('切换失败，正在读取当前分辨率')}
  finally{switching=false}
};
$('pause').onclick=()=>{paused=!paused;epoch++;$('pause').textContent=paused?'继续':'暂停';state(paused?'已暂停显示':'正在更新')};
$('save').onclick=()=>{const a=document.createElement('a');a.download='s3-'+Date.now()+'.jpg';a.href=cv.toDataURL('image/jpeg',.95);a.click()};
$('full').onclick=()=>$('screen').requestFullscreen();
$('login').onsubmit=e=>{e.preventDefault();key=$('key').value.trim();$('key').value='';$('login').hidden=true;state('正在连接')};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function run(){
  for(;;){
    if(!key){$('login').hidden=false;state('需要访问密钥')}
    if(!key||paused||switching||document.hidden){await sleep(180);continue}
    const generation=epoch,ctl=new AbortController(),timer=setTimeout(()=>ctl.abort(),5500);
    try{
      const res=await fetch(ai?'/detect':'/capture',{headers:{Authorization:'Bearer '+key,'X-After':String(after)},signal:ctl.signal,cache:'no-store'});
      if(res.status===403){key='';localStorage.removeItem('viewKey');continue}
      if(res.status===204){
        if(generation===epoch&&last&&performance.now()-last>6000)state('等待新的检测结果');
        await sleep(meta?.model===320?130:20);continue
      }
      if(!res.ok)throw Error();
      const data=await res.blob(),image=new Image(),url=URL.createObjectURL(data);
      image.src=url;try{await image.decode()}finally{URL.revokeObjectURL(url)}
      if(generation!==epoch)continue;
      const info=ai?JSON.parse(res.headers.get('X-Yolo')):null;
      if(((target&&target!==image.naturalWidth)||(ai&&modelTarget&&modelTarget!==info.model))&&performance.now()<until){await sleep(100);continue}
      target=modelTarget=0;$('size').value=String(image.naturalWidth);$('size').disabled=false;
      if(!pic)localStorage.setItem('viewKey',key);
      meta=info;
      if(meta){$('model').value=String(meta.model);$('model').disabled=false}
      pic=image;after=meta?meta.id:0;last=performance.now();paint();
      state(ai?'●  板端检测中':'●  实时预览',true);
      $('stats').textContent=image.naturalWidth+' × '+image.naturalHeight+(ai?'　处理 '+meta.ms+' ms　帧 #'+meta.id:'');
      $('pause').disabled=$('save').disabled=$('full').disabled=false;
      await sleep(ai?Math.min(1000,meta.ms*.65):60);
    }catch(err){if(generation===epoch)state('连接中断，正在重试');await sleep(1200)}
    finally{clearTimeout(timer)}
  }
}
run();
</script></body></html>)html";
