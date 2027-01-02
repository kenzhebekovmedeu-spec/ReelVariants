import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import http from 'node:http';
import {spawn,spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
const root=path.dirname(fileURLToPath(import.meta.url)), catalog=JSON.parse(fs.readFileSync(path.join(root,'catalog.json'),'utf8'));
const args=process.argv.slice(2), id=args.shift(), options={fps:24,scale:1,start:0,duration:null,out:null,browser:null};
for(let i=0;i<args.length;i+=2){const key=args[i]?.replace(/^--/,'');if(!Object.hasOwn(options,key)||i+1>=args.length)throw Error('Unknown option: '+args[i]);options[key]=args[i+1];}
const item=catalog.find(x=>x.id===id);if(!item||!options.out)throw Error('Usage: node render.mjs TEMPLATE --out new.mp4 [--fps 24 --scale 0.5 --start 0 --duration 3 --browser chromium-path]');
const output=path.resolve(options.out), fps=Number(options.fps), scale=Number(options.scale), start=Number(options.start), requested=options.duration===null?null:Number(options.duration);
if(path.extname(output).toLowerCase()!=='.mp4'||fs.existsSync(output))throw Error('Choose a new MP4 output path.');
if(![12,24,25,30,50,60].includes(fps)||![0.5,1].includes(scale)||!Number.isFinite(start)||start<0||requested!==null&&(!Number.isFinite(requested)||requested<=0||requested>30))throw Error('Invalid render settings.');
if(!fs.statSync(path.dirname(output)).isDirectory())throw Error('Output parent must already exist.');
const selected=[item.id],preview=fs.mkdtempSync(path.join(os.tmpdir(),'rv-motion3d-frames-'));
const mime={'.html':'text/html; charset=utf-8','.js':'text/javascript','.mjs':'text/javascript','.json':'application/json','.png':'image/png','.jpg':'image/jpeg','.webp':'image/webp','.svg':'image/svg+xml','.ttf':'font/ttf','.woff2':'font/woff2','.css':'text/css','.txt':'text/plain'};
const server=http.createServer((req,res)=>{
 try {
  const pathname=decodeURIComponent(new URL(req.url,'http://localhost').pathname);
  const f=path.resolve(root,'.'+pathname);
  if(!f.startsWith(root+path.sep)||!fs.realpathSync(f).startsWith(fs.realpathSync(root)+path.sep)||!fs.statSync(f).isFile()){res.writeHead(404);return res.end();}
  res.setHeader('Content-Type',mime[path.extname(f).toLowerCase()]||'application/octet-stream');
  res.setHeader('Cache-Control','no-store');fs.createReadStream(f).pipe(res);
 } catch{res.writeHead(404);res.end();}
});
await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
const origin='http://127.0.0.1:'+server.address().port;
const profile=fs.mkdtempSync(path.join(os.tmpdir(),'rv-3d-edge-'));
const browsers=[options.browser,process.env.CHROME_PATH,'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe','C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe','/usr/bin/chromium','/usr/bin/google-chrome'].filter(Boolean);
const browser=browsers.find(x=>fs.existsSync(x));if(!browser){server.close();throw Error('Install a Chromium browser or pass --browser path.')}
const edge=spawn(browser,['--headless=new','--disable-background-networking','--disable-component-update','--disable-sync','--no-first-run','--no-default-browser-check','--remote-debugging-port=0','--user-data-dir='+profile,'--use-angle=swiftshader','--enable-unsafe-swiftshader','--autoplay-policy=user-gesture-required','about:blank'],{windowsHide:true,stdio:'ignore'});
const delay=ms=>new Promise(r=>setTimeout(r,ms));
let port;
for(let i=0;i<100;i++){try{port=Number(fs.readFileSync(path.join(profile,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]);if(port)break;}catch{}await delay(100);}
if(!port){edge.kill();server.close();throw Error('Edge debug port did not start')}
function connect(url,origin){
 return new Promise((resolve,reject)=>{
  const ws=new WebSocket(url);let serial=0;const pending=new Map();const errors=[];const blocked=[];
  function call(method,params={}){return new Promise((resolve,reject)=>{const id=++serial;const timer=setTimeout(()=>{pending.delete(id);reject(Error(method+' timed out'));},30000);pending.set(id,{resolve,reject,timer});ws.send(JSON.stringify({id,method,params}));});}
  ws.onopen=()=>resolve({call,ws,errors,blocked});
  ws.onerror=e=>reject(Error('CDP connection error'));
  ws.onmessage=e=>{const m=JSON.parse(e.data);
   if(m.id&&pending.has(m.id)){const p=pending.get(m.id);clearTimeout(p.timer);pending.delete(m.id);if(m.error)p.reject(Error(m.error.message));else p.resolve(m.result);return;}
   if(m.method==='Runtime.exceptionThrown')errors.push(m.params.exceptionDetails.exception?.description||m.params.exceptionDetails.text);
   if(m.method==='Fetch.requestPaused'){const p=m.params,u=p.request.url;const allowed=u.startsWith(origin+'/')||u.startsWith('data:')||u.startsWith('blob:');if(!allowed)blocked.push(u);call(allowed?'Fetch.continueRequest':'Fetch.failRequest',allowed?{requestId:p.requestId}:{requestId:p.requestId,errorReason:'BlockedByClient'}).catch(()=>{});}
  };
 });
}
const reports=[];
try{
 for(const item of catalog.filter(x=>!selected.length||selected.includes(x.id))){
  const target=await (await fetch('http://127.0.0.1:'+port+'/json/new?about:blank',{method:'PUT'})).json();
  const c=await connect(target.webSocketDebuggerUrl,origin);const {call}=c;
  try{
   await call('Runtime.enable');await call('Page.enable');await call('Fetch.enable',{patterns:[{urlPattern:'*'}]});
   await call('Emulation.setDeviceMetricsOverride',{width:item.width,height:item.height,deviceScaleFactor:scale,mobile:false});
   await call('Page.navigate',{url:origin+'/'+item.source});
   let info;
   for(let k=0;k<75;k++){
    await delay(200);
    let r=await call('Runtime.evaluate',{expression:"({ready:document.readyState,ids:Object.keys(window.__timelines||{}),canvases:document.querySelectorAll('canvas').length,body:[document.body?.scrollWidth,document.body?.scrollHeight]})",returnByValue:true});
    info=r.result?.value;
    if(info?.ready==='complete'&&info.ids?.length)break;
   }
   if(!info?.ids?.length)throw Error('No registered timeline');
   // For an original standalone composition, its own registered timeline supplies frame-seek time.
   const id=info.ids[0];const timeline=JSON.stringify(id);
   const br=await call('Runtime.evaluate',{expression:"(async()=>{const jobs=Object.values(window.__hf?.buildReady||{});if(jobs.length)await Promise.race([Promise.all(jobs),new Promise((_,reject)=>setTimeout(()=>reject(Error('scene build timeout')),18000))]);return true})()",awaitPromise:true,returnByValue:true});
   if(br.exceptionDetails)throw Error(br.exceptionDetails.exception?.description||br.exceptionDetails.text);
   const durResult=await call('Runtime.evaluate',{expression:'window.__timelines['+timeline+'].duration()',returnByValue:true});
   const maxDuration=Math.min(item.duration,durResult.result.value);if(!(maxDuration>start))throw Error('Start is outside the timeline.');
   const frames=Math.floor((Math.min(requested??maxDuration-start,maxDuration-start))*fps+1e-4);
   if(frames<1)throw Error('No output frames.');
   for(let i=0;i<frames;i++){
    const t=start+i/fps;
    const expr='(async()=>{const tl=window.__timelines['+timeline+'];tl.pause();tl.totalTime('+t+',false);await document.fonts.ready;await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));return tl.time()})()';
    const ev=await call('Runtime.evaluate',{expression:expr,awaitPromise:true,returnByValue:true});
    if(ev.exceptionDetails||c.errors.length||c.blocked.length)throw Error('Runtime failure: '+JSON.stringify({exception:ev.exceptionDetails?.text,errors:c.errors,blocked:c.blocked}));
    const snap=await call('Page.captureScreenshot',{format:'jpeg',quality:95,fromSurface:true,captureBeyondViewport:false});
    fs.writeFileSync(path.join(preview,'frame'+String(i).padStart(5,'0')+'.jpg'),Buffer.from(snap.data,'base64'));
    if(i%Math.max(1,fps*2)===0)console.log('Frame '+(i+1)+'/'+frames);
   }
   const encode=spawnSync('ffmpeg',['-v','error','-nostdin','-n','-framerate',String(fps),'-i',path.join(preview,'frame%05d.jpg'),'-an','-c:v','libx264','-pix_fmt','yuv420p','-preset','veryfast','-crf','18','-threads','2','-movflags','+faststart',output],{encoding:'utf8',windowsHide:true});
   if(encode.status!==0)throw Error('FFmpeg failed: '+encode.stderr);
   const probe=spawnSync('ffprobe',['-v','error','-show_entries','stream=codec_type,width,height,r_frame_rate:format=duration','-of','json',output],{encoding:'utf8',windowsHide:true});
   if(probe.status!==0)throw Error('Probe failed');
   const meta=JSON.parse(probe.stdout);const video=meta.streams.find(x=>x.codec_type==='video');
   if(video?.width!==Math.round(item.width*scale)||video?.height!==Math.round(item.height*scale)||meta.streams.some(x=>x.codec_type==='audio')||Math.abs(Number(meta.format.duration)-frames/fps)>.09)throw Error('Output verification failed');
   const decoded=spawnSync('ffmpeg',['-v','error','-xerror','-nostdin','-threads','2','-i',output,'-f','null','-'],{encoding:'utf8',windowsHide:true});
   if(decoded.status!==0)throw Error('Output decode failed');
   reports.push({id:item.id,status:'verified',frames,meta});console.log(JSON.stringify(reports[0]));
  }catch(e){const row={id:item.id,status:'failed',error:String(e),errors:c.errors,blocked:c.blocked};reports.push(row);console.log(JSON.stringify(row));}
  finally{c.ws.close();await fetch('http://127.0.0.1:'+port+'/json/close/'+target.id).catch(()=>{});}

 }
}finally{edge.kill();server.close();
 // Only remove our own generated frame cache (never input or output files).
 if(path.dirname(preview)===path.resolve(os.tmpdir())&&path.basename(preview).startsWith('rv-motion3d-frames-'))fs.rmSync(preview,{recursive:true,force:true});
}
if(reports[0]?.status!=='verified')process.exitCode=2;
