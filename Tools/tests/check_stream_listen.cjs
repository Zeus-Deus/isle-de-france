// Deterministic clock test of the actual page's pull loop. The engine serves
// PCM only on game-thread ticks. This is not a played-audio acceptance test.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.resolve(process.argv[2] || path.join(__dirname, '../..'));
const script = name => fs.readFileSync(path.join(root, 'Tools/relay/web', name+'.js'), 'utf8');
const code = script('field');
const body = code.slice(code.indexOf('async function listen()'), code.indexOf('async function pump()'));
assert(body.includes("send('audio'") && body.includes('sound.play('));
const clip = fs.readFileSync(path.join(root, 'Content/Field/Court.pcm'));
assert(clip.length >= 48000*4*12);
async function exercise(hz, service) {
  const end = 10*hz, block = Math.floor(48000/hz), step = block/48000;
  let time = .00001, lost = 0, calls = 0, last = 0, silent = 0, tail = 0;
  const ctx = {
    get currentTime(){ return time; },
    createBuffer(channels,n,rate){
      assert.equal(channels,2); assert.equal(rate,48000);
      return {duration:n/rate,getChannelData:()=>new Float32Array(n)};
    },
    createBufferSource(){return {connect(){},start(when){
      if(tail) silent+=Math.max(0,when-tail);
      tail=when+this.buffer.duration;
      assert(when>=time && tail<time+.29, 'unbounded listener lead');
    }};}
  };
  const scope={document:{hidden:false},game:1,epoch:1,playing:true,eye:{dataset:{}},ctx,
    wait:async ms=>{assert(ms>0 && ms<350 && ms!==90,'unexpected retry from listener');time+=ms/1000;},
    send:async (kind,{after,epoch})=>{
      assert.equal(kind,'audio');assert.equal(epoch,1);assert.equal(after,last);
      assert(++calls<end*2);
      // A request which just missed the next draw has to wait a whole
      // extra draw. A reader can never reclaim more than the newest 125 ms.
      const frame=Math.ceil((time+service/2000)/step);
      time=frame*step+service/2000;
      const number=frame*block,n=Math.min(number-after,6000);
      lost+=number-after-n;last=number;
      if(frame>=end)scope.playing=false;
      const pcm=clip.subarray((number-n)*4,number*4);
      return {status:200,headers:{get:k=>k==='X-Audio-Number'?number:48000},
        arrayBuffer:async()=>pcm.buffer.slice(pcm.byteOffset,pcm.byteOffset+pcm.byteLength)};
    }};
  await vm.runInNewContext(script('sound')+'\nconst sound=new FieldSound();sound.ctx=ctx;\n'+body+'\nlisten()',scope);
  assert(last>=end*block && calls>hz && Number(scope.eye.dataset.audio)>0);
  console.log(hz+' Hz, '+service+' ms round trip: missed '+lost+' source frames, '+Math.round(silent*1000)+' ms unscheduled');
  return lost===0 && silent<.001;
}
(async()=>{
  const missed=[];
  for(const hz of [8,10,11,12,15,20,24,28,30,40,60]){
    const service=hz<=15?28:hz<=30?12:5;
    if(!await exercise(hz,service))missed.push(hz);
  }
  assert.deepEqual(missed,[], 'audio listener slept through an available draw at these rates: '+missed);
})().catch(err=>{console.error(err);process.exitCode=1;});
