// SVG -> PNG, and SVG -> A4 PDF, for the perfboard drawings
const {chromium}=require('playwright'),fs=require('fs'),path=require('path');
(async()=>{const b=await chromium.launch(),d=path.join(__dirname,'../perfboard');let h='';
for(const n of ['component_side','solder_side_mirrored']){const s=fs.readFileSync(`${d}/${n}.svg`,'utf8');const [,w,k]=s.match(/viewBox="0 0 (\d+) (\d+)"/);
const p=await b.newPage({viewport:{width:+w,height:+k},deviceScaleFactor:2});await p.setContent(`<body style="margin:0">${s}`);await p.screenshot({path:`${d}/${n}.png`});
h+=`<div style="page-break-after:always;text-align:center">${s.replace(/width="\d+" height="\d+"/,'style="width:190mm;height:270mm"')}</div>`}
const q=await b.newPage({viewport:{width:940,height:1140},deviceScaleFactor:2}),l=fs.readFileSync(path.join(d,'../single_layer/layout.svg'),'utf8').replace(/width="[\d.]+mm" height="[\d.]+mm"/,'width="940" height="1137"').replace(/<\?xml[^]*?(?=<svg)/,'');
await q.setContent(`<body style="margin:0;background:#fff">${l}`);await q.screenshot({path:path.join(d,'../single_layer/layout.png')});
const p=await b.newPage();await p.setContent(`<body style="margin:0">${h}`);await p.pdf({path:`${d}/perfboard_print.pdf`,format:'A4',margin:{top:'8mm',left:'8mm',right:'8mm'},printBackground:true});await b.close()})()
