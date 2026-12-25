#pragma once
static const char PAGE[] = R"cam(<!doctype html>
<html lang="zh-CN"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>实时预览 · ESP32-S3</title><link rel="icon" href="data:,">
<style>
*{box-sizing:border-box}body{background:#0d1218;color:#eff5fb;font:15px system-ui,"Microsoft YaHei",sans-serif;margin:0}
main{width:min(94%,900px,110vh);margin:5vh auto}header,footer,nav{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
header,footer{justify-content:space-between;margin:18px 0}h1{font-size:22px;margin:0}small,output{color:#a5b5c7;font:13px monospace}
small{display:block;margin-bottom:7px;letter-spacing:1.5px}#state{color:#f0c781}#state.live{color:#62e2c0}
figure{margin:0;background:#06090d;aspect-ratio:4/3;position:relative;border-radius:14px;overflow:hidden;display:grid;place-items:center}
img{width:100%;height:100%;object-fit:contain;position:absolute}img:not([src]),[hidden]{display:none!important}
form{max-width:90%;text-align:center;z-index:1}input,button,select,a{border:0;border-radius:9px;font:inherit;padding:10px 16px;background:#24303e;color:inherit;cursor:pointer;text-decoration:none}
input{width:min(55vw,320px);cursor:text}button:hover,a:hover{filter:brightness(1.2)}#save,form button{background:#68e2c6;color:#0a211c;font-weight:600}
button:disabled,a[aria-disabled=true]{opacity:.45;pointer-events:none}figure:fullscreen{border-radius:0}
</style></head><body><main>
<header><div><small>ESP32-S3 CAM</small><h1>实时预览</h1></div><nav><span id="state" role="status">正在连接</span><select aria-label="采集视野" id="mode" disabled><option value="1">高速 · 中心裁剪</option><option value="0">原视野 · 广角</option></select></nav></header>
<figure id="screen"><img id="feed" alt="实时画面">
<form hidden id="login"><p>输入摄像头访问密钥</p><input id="key" type="password" required autocomplete="off" aria-label="访问密钥"> <button>查看</button></form></figure>
<footer><output id="stats">等待图像</output>
<nav><button id="pause" disabled>暂停</button><button id="full" disabled>全屏</button><a id="save" aria-disabled="true" download="camera.jpg">保存当前帧</a></nav></footer>
</main><script>
const el=id=>document.getElementById(id);
const feed=el('feed'),state=el('state'),save=el('save'),pause=el('pause'),full=el('full');
let key=location.hash.slice(1)||localStorage.getItem('viewKey')||'';
if(location.hash)history.replaceState(null,'','/');
let paused=false,current='',last=0,count=0,ctl,latest=null,rendering=false;
const mode=el('mode'),stats=el('stats');
function statusText(msg,live=false){state.textContent=msg;state.classList.toggle('live',live)}
function login(){
  key='';localStorage.removeItem('viewKey');el('login').hidden=false;
  statusText('需要访问密钥');
}
el('login').onsubmit=e=>{
  e.preventDefault();key=el('key').value.trim();el('key').value='';
  el('login').hidden=true;connect();
};
pause.onclick=()=>{paused=!paused;pause.textContent=paused?'继续':'暂停';connect()};
full.onclick=()=>el('screen').requestFullscreen();
save.onclick=()=>save.download='cam-'+Date.now()+'.jpg';
mode.onchange=async()=>{
  mode.disabled=true;
  try{
    const r=await fetch('/mode',{method:'POST',headers:{Authorization:'Bearer '+key,'X-Fast':mode.value},signal:AbortSignal.timeout(5000)});
    if(!r.ok)throw Error();
    last=0;
  }catch{statusText('切换失败，正在重连');connect()}
};
async function paint(){
  if(rendering||!latest)return;
  rendering=true;
  const packet=latest,owner=ctl;
  latest=null;
  const v=new DataView(packet.buffer,packet.byteOffset,16);
  const url=URL.createObjectURL(new Blob([packet.subarray(16)],{type:'image/jpeg'}));
  try{
    const test=new Image();test.src=url;await test.decode();
    if(owner!==ctl||owner.signal.aborted||paused||document.hidden)return;
    feed.src=save.href=url;
    if(current)URL.revokeObjectURL(current);
    current=url;
    pause.disabled=full.disabled=mode.disabled=false;save.setAttribute('aria-disabled','false');
    const fast=String(v.getUint32(12,true));
    if(mode.value!==fast&&document.activeElement!==mode)mode.value=fast;
    if(!state.classList.contains('live'))statusText('●  直播中',true);
    const now=performance.now(),size=test.naturalWidth+' × '+test.naturalHeight;
    if(!last){last=now;count=0;stats.textContent=size}
    else ++count;
    if(now-last>=1000){
      const rate=v.getUint32(8,true)/100;
      stats.textContent=size+'　采集 '+(rate?rate.toFixed(1):'—')+' fps　显示 '+(count*1000/(now-last)).toFixed(1)+' fps';
      last=now;count=0;
    }
  }catch{}finally{
    if(current!==url)URL.revokeObjectURL(url);
    rendering=false;if(latest)requestAnimationFrame(paint);
  }
}
function connect(){
  ctl?.abort();latest=null;last=0;mode.disabled=true;
  if(paused||document.hidden)return statusText('已暂停');
  if(!key)return login();
  ctl=new AbortController();statusText('正在连接');stream(ctl);
}
async function stream(c){
  let timer;
  const reset=()=>{clearTimeout(timer);timer=setTimeout(()=>c.abort(),5500)};
  try{
    reset();
    const res=await fetch('/stream',{cache:'no-store',headers:{Authorization:'Bearer '+key},signal:c.signal});
    if(c!==ctl||c.signal.aborted)return;
    if(res.status===403)return login();
    if(!res.ok)throw Error();
    localStorage.setItem('viewKey',key);
    const reader=res.body.getReader();
    let buf=new Uint8Array(0);
    while(!c.signal.aborted){
      const {value,done}=await reader.read();
      if(done||c.signal.aborted)break;
      reset();
      if(!buf.length)buf=value;
      else{const a=new Uint8Array(buf.length+value.length);a.set(buf);a.set(value,buf.length);buf=a}
      while(buf.length>=16){
        const len=new DataView(buf.buffer,buf.byteOffset,16).getUint32(0,true);
        if(len<4||len>98304)throw Error();
        if(buf.length<16+len)break;
        if(!latest&&!rendering)requestAnimationFrame(paint);
        latest=buf.subarray(0,16+len);buf=buf.subarray(16+len);
      }
    }
  }catch{}finally{clearTimeout(timer);c.abort()}
  if(c===ctl&&!paused&&!document.hidden){
    statusText('正在重连');setTimeout(()=>{if(c===ctl)connect()},600);
  }
}
document.addEventListener('visibilitychange',connect);
connect();
</script></body></html>)cam";
