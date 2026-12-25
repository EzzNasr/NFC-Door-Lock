#pragma once
#include <Arduino.h>

const char INDEX_HTML[] PROGMEM = R"HTML(<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>NFC Door Lock</title>
<style>
body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;background:#000;color:#fff;font-family:-apple-system,sans-serif}
main{background:#1c1c1e;border-radius:28px;padding:36px;width:82%;max-width:360px;text-align:center}
#icon{font-size:64px;margin:12px}
input,button{box-sizing:border-box;width:100%;border:0;border-radius:14px;padding:16px;font-size:18px;margin-top:12px}
input{background:#333;color:#fff;text-align:center}
button{background:#0a84ff;color:#fff;font-weight:700}
#lock{background:#ff453a}
</style></head><body><main>
<h2 id="text">...</h2><div id="icon">&#128274;</div>
<input id="pin" type="password" placeholder="PIN" inputmode="numeric">
<button onclick="send('open')">UNLOCK</button>
<button id="lock" onclick="send('close')">LOCK</button>
</main><script>
const $=id=>document.getElementById(id);
async function refresh(){
  try{const s=(await (await fetch('/status')).json()).status;
  $('text').textContent=s==='open'?'UNLOCKED':'Locked';
  $('icon').innerHTML=s==='open'?'&#128275;':'&#128274;';}catch(e){$('text').textContent='Offline';}
}
async function send(a){
  const r=await fetch('/'+a+'?token='+encodeURIComponent($('pin').value));
  if(r.ok) refresh(); else $('text').textContent=r.status===429?'Wait 30 s':'WRONG PIN';
}
setInterval(refresh,1500);refresh();
</script></body></html>)HTML";
