'use strict';
(() => {
const by=id=>document.getElementById(id);
const eye=by('eye'), screen=eye.getContext('2d',{alpha:false}), sheet=by('sheet'), mobile=by('mobile');
const enter=by('enter'), label=enter.querySelector('span'), status=by('status');
const sound=new FieldSound();
const preferences=by('preferences'),volume=by('volume'),sensitivity=by('sensitivity');
const bits={KeyW:1,KeyS:2,KeyA:4,KeyD:8,KeyE:16,KeyN:32,KeyR:64,ShiftLeft:128,ShiftRight:128,KeyC:256,ControlLeft:256,KeyQ:512,KeyP:1024,KeyG:2048,KeyT:4096,BracketRight:8192,BracketLeft:16384,ArrowLeft:32768,ArrowRight:65536,ArrowUp:131072,ArrowDown:262144,Space:524288,KeyL:1048576,KeyJ:4194304};
const names=['up','down','left','right','interact','menu','restart'];
// Tap actions travel in pending only. After a delayed reply the adapter may
// have released every key; a heartbeat must not answer a second time.
const taps=bits.KeyE|bits.KeyN|bits.KeyR|bits.KeyP|bits.KeyG|bits.KeyT|bits.KeyL|bits.KeyJ;
const held=new Set();let pending=0,dx=0,dy=0,lastHeld=0,drag=null,thumb=0,joy=0;
let session='',grant='',seq=0,after=-1,shown=-1,warm=0,ready=false,playing=false,played=false,locking=false;
let active=false,dirty=false,epoch=0,frameAt=0,game=null,checkAt=0,hasAudio=false;
const wait=ms=>new Promise(r=>setTimeout(r,ms));
const touch=matchMedia('(pointer:coarse)').matches || navigator.maxTouchPoints>0;
document.body.classList.toggle('touch',touch);
const send=(name,data,auth=session,keepalive=false)=>fetch('/'+name,{method:'POST',headers:{'Content-Type':'application/json','Authorization':'Bearer '+auth,'X-Lemuria':'visit'},body:JSON.stringify(data),cache:'no-store',credentials:'omit',keepalive,signal:keepalive?undefined:AbortSignal.timeout(4200)});
async function post(name,data={},auth){
  const r=await send(name,data,auth);if(r.status!==200)throw Error(String(r.status));return r.json();
}
function display(text){if(status.textContent!==text) status.textContent=text;}
function controls(open){
  const restore=!by('legend').hidden;
  for(const area of document.querySelectorAll('#sheet > :not(#legend)'))area.inert=open;
  by('legend').hidden=!open;by('guide').setAttribute('aria-expanded',String(open));
  if(open){by('legend').scrollTop=0;by('back').focus();}
  else if(restore)by('guide').focus();
}
function clearInput(){
  held.clear();pending=lastHeld=dx=dy=thumb=joy=0;drag=trailTap=null;
  by('stick').firstElementChild.style.transform='';
}
function released(text=''){
  if(playing)preferences.close();
  ++epoch;locking=false;playing=false;active=false;dirty=false;
  clearInput();sound.quiet();
  if(document.pointerLockElement)document.exitPointerLock();
  document.body.classList.remove('in');sheet.inert=false;mobile.hidden=true;
  if(grant){send('release',{seq:++seq,grant},session,true).catch(()=>{});grant='';}
  if(ready){label.textContent=played?'Resume':'Enter the shore';enter.disabled=false;}
  display(text);
}
function missing(forget=false){
  ready=false;warm=0;after=shown=-1;game=null;checkAt=0;enter.disabled=true;label.textContent='Connecting';
  released('Looking for the live game…');
  if(forget)session='';
  screen.clearRect(0,0,eye.width,eye.height);delete eye.dataset.frame;delete eye.dataset.audio;
}
async function frames(){
  for(;;){
    if(document.hidden){await wait(300);continue;}
    try{
      if(!session){
        const {invite}=await post('visit');const visit=await post('open',{},invite);
        if(!visit.discover||visit.role!=='human')throw Error('wrong station');
        session=visit.session;seq=0;
        label.textContent='Preparing the shore';display('');
      }
      const owner=session;
      if(game===null||performance.now()>=checkAt){
        const f=await post('features');if(session!==owner)continue;
        if(!['frame','first_person','takeover'].every(k=>f.capabilities.includes(k)))throw Error('waiting');
        if(game!==null&&game!==f.epoch)missing();
        game=f.epoch;hasAudio=f.capabilities.includes('audio')&&!!window.AudioContext;
        by('sound').hidden=!hasAudio;checkAt=performance.now()+2400;
      }
      if(!ready){
        const state=await post('warm');
        if(session!==owner)continue;
        if(state.pending!==0||!state.rendering){warm=0;await wait(380);continue;}
      }
      const source=game,r=await send('frame',{after,epoch:source});
      if(source!==game||session!==owner)continue;
      if(r.status===409){missing();continue;}
      if(r.status===204||r.status===202){
        if(ready&&performance.now()-frameAt>3500)missing();
        await wait(6);continue;
      }
      if(!r.ok)throw Error(String(r.status));
      const n=Number(r.headers.get('X-Frame-Number'));
      if(!Number.isSafeInteger(n)||!(n>after))throw Error('sequence');after=n;
      if(!ready&&++warm<7)continue;
      const bmp=await createImageBitmap(await r.blob());
      if(source!==game||session!==owner||document.hidden){bmp.close();continue;}
      if(eye.width!==bmp.width||eye.height!==bmp.height){eye.width=bmp.width;eye.height=bmp.height;}
      screen.drawImage(bmp,0,0);bmp.close();shown=n;eye.dataset.frame=String(n);frameAt=performance.now();
      if(!ready){ready=true;enter.disabled=false;label.textContent=played?'Resume':'Enter the shore';display('');}
      if(!playing)await wait(90);
    }catch(e){
      if(String(e.message)==='409'&&!session){display('The shore is open in another tab. Close it to continue here.');await wait(1200);continue;}
      if(['403','409','503'].includes(e.message)){missing(e.message==='403');await wait(450);continue;}
      if(ready&&performance.now()-frameAt<2500){await wait(100);continue;}
      missing();await wait(750);
    }
  }
}
function mask(){let m=joy;for(const code of held)m|=bits[code]||0;return m&~taps;}
function key(code,on){
  if(on){
    if(!held.has(code)){
      pending|=bits[code];
      // Keep the return modifier with the tap even if a slow heartbeat
      // outlives both keys. The next heartbeat still uses the live mask.
      if(code==='KeyJ')pending|=mask()&bits.ShiftLeft;
      held.add(code);
    }
  }else held.delete(code);
  pump();
}
// Scale before quantizing. pump() retains fractional counts for slow aiming.
function stroke(x,y){dx+=x*look;dy+=y*look;pump();}
// Transmit the first five PlayRelay bits in their standard positions. Higher
// bits carry P/G/T, both brackets, arrow look, hit lighting and the line.
function auxiliary(b){
  return (b&bits.KeyC?1:0)|(b&bits.Space?2:0)|(b&bits.ShiftLeft?4:0)|(b&bits.KeyQ?16:0)|
    ((b>>5)&0x3fe0)|(b&bits.KeyL?16384:0)|(b&bits.KeyJ?32768:0);
}
async function listen(){
  const ctx=sound.ctx,source=game,age=epoch;
  const live=()=>ctx&&ctx===sound.ctx&&playing&&epoch===age&&game===source&&!document.hidden;
  while(live()){
    try{
      const lead=sound.next-ctx.currentTime;
      // The first audible block includes a 65 ms start margin and can be
      // 125 ms long. Don't sleep through the next Unreal tick: the mixer
      // retains only 125 ms, not two ticks at a loaded 10 Hz. This bounds
      // drift without delaying playback or issuing a second concurrent read.
      if(lead>.195){await wait(1000*(lead-.130));continue;}
      // Muting closes the context, not its pending read. Only the owner
      // handles the reply; replacements recheck live() after it settles.
      if(sound.reading){await sound.reading.catch(()=>{});continue;}
      sound.reading=send('audio',{after:sound.cursor,epoch:source});
      let r;
      try{r=await sound.reading;}finally{sound.reading=null;}
      if(!live())return;
      if(r.status===202||r.status===429){await wait(16);continue;}
      if(r.status!==200){if(r.status===409||r.status===403)missing(r.status===403);else sound.quiet();return;}
      const raw=await r.arrayBuffer();if(!live())return;
      sound.play(raw,Number(r.headers.get('X-Audio-Number')),Number(r.headers.get('X-Audio-Rate')));
      eye.dataset.audio=String(sound.peak);await wait(10);
    }catch{if(live())await wait(90);}
  }
}
async function pump(){
  if(!playing||!grant)return;
  if(active){dirty=true;return;}
  const age=epoch;active=true;dirty=false;let stale=false;
  const take=d=>Math.round(Math.max(-2048,Math.min(2048,d)));
  const x=take(dx), y=take(dy),bitsNow=mask()|pending;
  dx-=x;dy-=y;pending=0;
  try{
    await post('input',{seq:++seq,grant,keys:names.filter((k,i)=>bitsNow&(1<<i)),dx:x,dy:y,aux:auxiliary(bitsNow),presented:shown});
    if(age!==epoch)return;
    lastHeld=bitsNow;
  }catch(e){
    // 412: the picture on screen is too old to steer by. Nothing moved;
    // a fresh picture can resume continuous input, never a choice or tap.
    if(e.message==='412')stale=true;
    else if(age===epoch)released('Connection interrupted. Click to rejoin.');
  }
  finally{
    if(epoch===age){active=false;if(!stale)if(dirty||lastHeld!==mask()||pending||Math.abs(dx)>.51||Math.abs(dy)>.51)pump();}
  }
}
function captureMouse(){
  if(!touch&&eye.requestPointerLock){
    try{eye.requestPointerLock()?.catch(()=>{});}catch{}
  }
}
async function play(event){
  if(!event.isTrusted||document.hidden||!ready||playing||locking||game===null||preferences.open)return;
  const age=++epoch,owner=session,source=game;locking=true;enter.disabled=true;controls(false);
  if(hasAudio)sound.start();
  captureMouse();
  try{
    const result=await post('takeover',{seq:++seq,epoch:source,presented:shown});
    if(age!==epoch||owner!==session||source!==game){send('release',{seq:++seq,grant:result.grant},owner,true).catch(()=>{});return;}
    grant=result.grant;locking=false;playing=played=true;
    sheet.inert=true;mobile.hidden=!touch;document.body.classList.add('in');pump();listen();
  }catch{if(age===epoch){checkAt=0;released('Can’t take control yet. Try again in a moment.');}}
}
// Device preferences never enter the saved book, control messages or media clock.
const storeKey='lemuria.settings.v1';
let saved;
try{saved=JSON.parse(localStorage.getItem(storeKey));}catch{}
function setting(key,min,max,step=1){
  const value=saved?.[key];
  return Number.isInteger(value)&&value>=min&&value<=max&&value%step===0?value:100;
}
let audible=setting('audible',1,100),look=1;
function saveSettings(){
  try{localStorage.setItem(storeKey,JSON.stringify({volume:sound.volume,audible,sensitivity:sensitivity.valueAsNumber}));}catch{}
}
function speed(percent){
  sensitivity.value=percent;
  look=percent/100;
  by('look-value').value=look.toFixed(2)+'×';
  sensitivity.setAttribute('aria-valuetext',by('look-value').value);
}
function level(value){
  sound.setVolume(value);
  if(sound.enabled)audible=sound.volume;
  volume.value=sound.volume;
  by('volume-value').value=sound.volume+'%';
  by('mute').textContent=sound.enabled?'Mute':'Unmute';
  by('sound').classList.toggle('muted',!sound.enabled);by('sound').setAttribute('aria-label',sound.enabled?'Mute sound':'Enable sound');
  if(playing&&hasAudio&&sound.enabled&&!sound.ctx){sound.start();listen();}
}
function toggle(e){
  if(!e.isTrusted)return;
  level(sound.enabled?0:audible);saveSettings();
}
function options(e){
  if(!e.isTrusted||locking||document.hidden)return;
  if(preferences.open){
    preferences.close();
    if(playing)captureMouse();
    else by('settings').focus();
    return;
  }
  controls(false);
  preferences.showModal();
  if(playing){
    // Keep playback live for adjustment, but send only neutral input.
    clearInput();pump();
    if(document.pointerLockElement)document.exitPointerLock();
  }
}
level(setting('volume',0,100));
speed(setting('sensitivity',25,300,5));
volume.oninput=e=>{if(e.isTrusted){level(volume.valueAsNumber);saveSettings();}};
sensitivity.oninput=e=>{if(e.isTrusted){speed(sensitivity.valueAsNumber);saveSettings();}};
by('mute').onclick=toggle;
by('settings').onclick=by('adjust').onclick=by('done').onclick=options;
by('defaults').onclick=e=>{if(e.isTrusted){level(100);speed(100);saveSettings();}};
const fullscreen=()=>{if(document.fullscreenElement)document.exitFullscreen().catch(()=>{});else document.documentElement.requestFullscreen?.().catch(()=>{});};
by('expand').onclick=fullscreen;by('sound').onclick=toggle;enter.onclick=play;
by('guide').onclick=()=>controls(true);by('back').onclick=()=>controls(false);by('pause').onclick=()=>released();
if(!document.documentElement.requestFullscreen)by('expand').hidden=true;
addEventListener('keydown',e=>{
  if(preferences.open&&e.code==='Escape'){e.preventDefault();options(e);return;}
  if(e.code==='Escape'){if(playing||locking)released();else controls(false);return;}
  if(e.metaKey||e.altKey||e.ctrlKey&&!playing)return;
  if(e.code==='KeyO'&&!e.repeat){options(e);return;}
  if(e.code==='KeyM'&&!e.repeat)toggle(e);
  if(preferences.open)return;
  if(e.code==='KeyF'&&!e.repeat)fullscreen();
  if(!playing)return;
  if(bits[e.code]){e.preventDefault();if(!e.repeat)key(e.code,true);}
});
addEventListener('keyup',e=>{if(playing&&!preferences.open&&bits[e.code]){e.preventDefault();key(e.code,false);}});
function leave(){if(playing||locking)released();}
addEventListener('pagehide',()=>{
  leave();
  if(session)send('leave',{},session,true).catch(()=>{});
  session='';game=null;ready=false;after=shown=-1;warm=0;enter.disabled=true;
});
addEventListener('blur',leave);document.addEventListener('visibilitychange',()=>{if(document.hidden)leave();});
document.addEventListener('pointerlockchange',()=>{
  if(!document.pointerLockElement&&playing&&!preferences.open)released();
  if(document.pointerLockElement&&preferences.open)document.exitPointerLock();
});
document.addEventListener('mousemove',e=>{if(playing&&!preferences.open&&document.pointerLockElement===eye)stroke(e.movementX,e.movementY);});
eye.addEventListener('pointerdown',e=>{
  if(!playing||preferences.open)return;
  if(document.pointerLockElement===eye){key(e.button===2?'KeyQ':'KeyE',true);return;}
  drag={id:e.pointerId,x:e.clientX,y:e.clientY,start:performance.now(),length:0};eye.setPointerCapture(e.pointerId);
});
eye.addEventListener('pointermove',e=>{
  if(!playing||!drag||e.pointerId!==drag.id)return;
  const x=e.clientX-drag.x,y=e.clientY-drag.y;drag.x=e.clientX;drag.y=e.clientY;drag.length+=Math.hypot(x,y);
  stroke(x*(touch?2.8:1.75),y*(touch?2.8:1.75));
});
eye.addEventListener('pointerup',e=>{
  if(!playing)return;
  if(drag?.id===e.pointerId){if(drag.length<7&&performance.now()-drag.start<400)key('KeyE',true);drag=null;}
  key(e.button===2?'KeyQ':'KeyE',false);
});
eye.oncontextmenu=e=>e.preventDefault();
const stick=by('stick');
function steer(e){
  if(e.pointerId!==thumb)return;
  const b=stick.getBoundingClientRect(),x=e.clientX-b.left-b.width/2,y=e.clientY-b.top-b.height/2;
  const r=Math.max(1,Math.hypot(x,y)/(b.width*.32));stick.firstElementChild.style.transform=`translate(${x/r}px,${y/r}px)`;
  joy=(x>13?8:x< -13?4:0)|(y>13?2:y< -13?1:0)|(Math.hypot(x,y)>55?128:0);pump();
}
stick.onpointerdown=e=>{thumb=e.pointerId;stick.setPointerCapture(thumb);steer(e);};stick.onpointermove=steer;
stick.onlostpointercapture=()=>{thumb=joy=0;stick.firstElementChild.style.transform='';pump();};
for(const [id,code] of [['duck','KeyC'],['notes','KeyN'],['use','KeyE'],['focus','KeyQ'],['rise','Space']]){
  by(id).onpointerdown=e=>{by(id).setPointerCapture(e.pointerId);key(code,true);};
  by(id).onlostpointercapture=()=>key(code,false);
}
let trailTap=null;
by('follow').onpointerdown=e=>{
  if(trailTap)return;
  by('follow').setPointerCapture(e.pointerId);
  trailTap={id:e.pointerId,at:performance.now(),epoch};
};
by('follow').onpointerup=e=>{
  if(!playing||trailTap?.id!==e.pointerId||trailTap.epoch!==epoch)return;
  // One transition: the route direction and the tap must reach the same tick.
  pending|=bits.KeyJ|(performance.now()-trailTap.at>530?bits.ShiftLeft:0);
  trailTap=null;pump();
};
by('follow').onlostpointercapture=()=>{trailTap=null;};
setInterval(()=>{if(playing&&!active)pump();},33);
setInterval(()=>{if(ready&&performance.now()-frameAt>3000)missing();},500);
frames();
})();
