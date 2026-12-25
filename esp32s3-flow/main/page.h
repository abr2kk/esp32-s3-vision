#pragma once
static const char PAGE[]=R"flow(<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>光流观测 · ESP32-S3</title><link rel="icon" href="data:,">
<style>
*{box-sizing:border-box}body{margin:0;background:#0b1016;color:#eff5fa;font:15px system-ui,'Microsoft Yahei',sans-serif}
main{width:min(94vw,1090px);margin:4vh auto}header,.row,footer{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
h1{font-size:25px;letter-spacing:1px;margin:4px 0}small,.muted{color:#90a5b9}small{font:12px ui-monospace,monospace;letter-spacing:1.6px}
#status{color:#ffcb79}#status.live{color:#65f0c3}section{display:grid;grid-template-columns:minmax(0,1fr) 255px;gap:20px;margin:20px 0}
figure{margin:0;position:relative;aspect-ratio:4/3;display:grid;place-items:center;background:black;border:1px solid #293542;border-radius:14px;overflow:hidden}
canvas{width:100%;height:100%;object-fit:contain;position:absolute}
aside{display:flex;flex-direction:column;gap:17px;color:#98acbc;padding:18px;border-radius:14px;background:#131c26;border:1px solid #263440}
strong{color:#70f1cb;font:600 38px ui-monospace,monospace}b{color:#f5faff;font:600 17px ui-monospace,monospace}
hr{border:none;border-top:1px solid #2b3947;width:100%;margin:0}label{display:flex;gap:8px;align-items:center}
input,button,select{color:inherit;accent-color:#62dfbb;font:inherit}button,input[type=password],select{background:#1c2a38;border:1px solid #344555;border-radius:8px;padding:9px 13px}
input[type=range]{width:110px}button,select,input[type=range]{cursor:pointer}button:hover{background:#2a4053}button:disabled{opacity:.45}#pause{color:#70f1cb}
#login{z-index:1;padding:12px;text-align:center}#key{max-width:64vw}
#hint{font-size:13px;line-height:1.7;color:#b7c7d4;margin-top:auto}
footer{padding:14px 0;border-top:1px solid #263440}#note{font-size:13px;color:#91a9b9}
@media(max-width:820px){section{grid-template-columns:1fr;gap:12px}aside{display:grid;grid-template-columns:1fr 1fr;gap:12px}aside hr{display:none}#hint{grid-column:1/-1}strong{font-size:24px}b{font-size:14px}main{margin:16px auto}}
</style></head><body><main>
<header><div><small>ESP32-S3　/　OPTICAL FLOW</small><h1>光流观测</h1></div>
<div class="row"><span id="status" role="status">正在连接</span><select id="mode" aria-label="采集模式" disabled>
<option value="3">极速 · 窄视野</option><option value="2">高速 · 中心裁剪</option><option value="1">均衡 · 中等视野</option><option value="0">广角 · 完整视野</option></select></div></header>
<section><figure id="screen"><canvas id="view" width="960" height="720"></canvas>
<form id="login" hidden><p>请输入摄像头访问密钥</p><input id="key" type="password" autocomplete="off" required> <button>查看</button></form></figure>
<aside><div class="row">板端帧率 <span><strong id="fps">—</strong> fps</span></div>
<div class="row">网页显示 <b id="web">—</b></div><div class="row">光流耗时 <b id="us">—</b></div>
<hr><div class="row">有效点 <b id="valid">—</b></div><div class="row">运动点 <b id="moving">—</b></div>
<hr><div class="row">水平中位移 <b id="dx">—</b></div><div class="row">垂直中位移 <b id="dy">—</b></div>
<div id="hint">箭头指向画面中物体的移动方向。</div></aside></section>
<footer><label><input type="checkbox" id="arrows" checked>运动箭头</label><label><input type="checkbox" id="points" checked>有效点</label>
<label>箭头倍率<input type="range" min="1" max="10" value="4" id="gain"><output id="scale">4×</output></label>
<div><button id="pause" disabled>暂停</button> <button id="full">全屏</button></div></footer>
<div id="note">160 × 120 灰度采集　·　右移和下移为正，单位为像素／帧　·　摄像头移动时，画面运动方向与相机运动方向相反。</div>
</main><script>
const $=id=>document.getElementById(id),g=$('view').getContext('2d');
let key=location.hash.slice(1)||localStorage.getItem('viewKey')||'';
if(location.hash)history.replaceState(null,'','/');
let ctl,paused=false,last=null,latest=null,painting=false,mark=0,shown=0;
function state(s,on=false){$('status').textContent=s;$('status').classList.toggle('live',on)}
function draw(){
 if(!last)return;
 const {img,v}=last;g.drawImage(img,0,0,960,720);
 g.lineCap='round';g.lineJoin='round';
 for(let i=0;i<96;i++){
  const k=32+i*4;
  if(!v.getUint8(k+2))continue;
  const x=(14+i%12*12)*6,y=(18+Math.floor(i/12)*12)*6,dx=v.getInt8(k)/16,dy=v.getInt8(k+1)/16;
  const mag=Math.hypot(dx,dy);
  if($('points').checked){g.beginPath();g.arc(x,y,3.5,0,7);g.fillStyle='#61f5c8';g.fill();g.lineWidth=1.4;g.strokeStyle='#062d35';g.stroke()}
  if(!$('arrows').checked||mag<.5)continue;
  const a=dx/mag,b=dy/mag,len=Math.min(100,mag*6*Number($('gain').value)),u=x+a*len,w=y+b*len;
  g.beginPath();g.moveTo(x,y);g.lineTo(u,w);g.lineTo(u-7*a+5*b,w-7*b-5*a);g.moveTo(u,w);g.lineTo(u-7*a-5*b,w-7*b+5*a);
  g.lineWidth=5;g.strokeStyle='#101824bc';g.stroke();g.lineWidth=2.8;g.strokeStyle=mag>3?'#ff9470':'#ffdc76';g.stroke();
 }
}
async function paint(){
 if(painting||!latest)return;painting=true;
 const data=latest,owner=ctl;latest=null;
 try{
  const v=new DataView(data.buffer,data.byteOffset),u=k=>v.getUint32(k,true),s=k=>v.getInt16(k,true);
  const img=await createImageBitmap(new Blob([data.subarray(424)],{type:'image/jpeg'}));
  if(paused||owner!==ctl||document.hidden){img.close();return}
  last?.img.close();last={img,v};draw();shown++;
  const n=performance.now();
  if(!mark)mark=n;
  if(n-mark>=1000){$('web').textContent=(shown*1000/(n-mark)).toFixed(1)+' fps';shown=0;mark=n}
  const valid=s(420),move=s(422);
  $('fps').textContent=u(20)?(u(20)/100).toFixed(1):'—';$('us').textContent=(u(16)/1000).toFixed(2)+' ms';
  $('valid').textContent=valid+' / 96';$('moving').textContent=move;
  $('dx').textContent=valid>=4?(s(416)/16).toFixed(2)+' px':'—';
  $('dy').textContent=valid>=4?(s(418)/16).toFixed(2)+' px':'—';
  $('hint').textContent=u(28)<30?'画面太暗。请补光，检查镜头是否被遮挡，或切换广角。':valid<4?'可跟踪的纹理太少。请增加照明，或切换广角并对准清晰边缘。':move?'绿色点表示有效跟踪位置，黄色箭头表示移动，橙色表示位移较大。':'当前运动较小。绿色点为有效跟踪位置。';
  if(document.activeElement!==$('mode'))$('mode').value=u(24);
  $('mode').disabled=$('pause').disabled=false;state('●　板端运行中',true);
 }catch{state('等待完整画面')}finally{painting=false;if(latest)queuePaint()}
}
let queued=false;
function queuePaint(){
 if(!queued&&!painting){queued=true;requestAnimationFrame(()=>{queued=false;paint()})}
}
function connect(){
 ctl?.abort();latest=null;shown=mark=0;
 if(paused||document.hidden){state('已暂停显示');return}
 if(!key){$('login').hidden=false;state('需要密钥');return}
 $('login').hidden=true;state('正在连接');
 ctl=new AbortController();receive(ctl);
}
async function receive(c){
 const {signal}=c;
 let timer;
 const watchdog=()=>{clearTimeout(timer);timer=setTimeout(()=>c.abort(),5000)};
 try{
  watchdog();
  const r=await fetch('/stream',{signal,headers:{Authorization:'Bearer '+key}});
  if(r.status===403){
   localStorage.removeItem('viewKey');key='';$('login').hidden=false;state('请检查密钥');return;
  }
  if(!r.ok)throw Error();
  localStorage.setItem('viewKey',key);
  const reader=r.body.getReader();let buf=new Uint8Array();
  while(!signal.aborted){
   const {value,done}=await reader.read();if(done)break;
   watchdog();
   if(!buf.length)buf=value;
   else{const next=new Uint8Array(buf.length+value.length);next.set(buf);next.set(value,buf.length);buf=next}
   while(buf.length>=4){
    const v=new DataView(buf.buffer,buf.byteOffset,buf.length),n=v.getUint32(0,true);
    if(n<428||n>38824)throw Error();
    if(buf.length<n+4)break;
    if(v.getUint32(4,true)!==0x31574c46)throw Error();
    latest=buf.slice(4,n+4);buf=buf.subarray(n+4);queuePaint()
   }
  }
 }catch{}finally{clearTimeout(timer);c.abort()}
 if(c===ctl&&!paused&&!document.hidden){
  state('正在重连');setTimeout(()=>{if(c===ctl)connect()},700)
 }
}
$('login').onsubmit=e=>{e.preventDefault();key=$('key').value.trim();$('key').value='';connect()};
$('mode').onchange=async()=>{
 try{
  const r=await fetch('/mode',{method:'POST',headers:{Authorization:'Bearer '+key,'X-Mode':$('mode').value},signal:AbortSignal.timeout(4000)});
  if(!r.ok)throw Error();
 }catch{state('切换失败');$('mode').blur();connect()}
};
$('pause').onclick=()=>{paused=!paused;$('pause').textContent=paused?'继续':'暂停';$('mode').disabled=paused;connect()};
$('full').onclick=()=>document.fullscreenElement?document.exitFullscreen():$('screen').requestFullscreen();
for(const id of ['points','arrows','gain'])$(id).oninput=()=>{$('scale').textContent=$('gain').value+'×';draw()};
document.addEventListener('visibilitychange',connect);
connect();
</script></body></html>)flow";
