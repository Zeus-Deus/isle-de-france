// Exercise the real FieldSound bus, including a new audio context after handback.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const web = process.argv[2] || path.join(__dirname, '../relay/web');
class AudioContext {
  currentTime = 0;
  createGain(){return {connect(){}, disconnect(){}, gain:{
    setTargetAtTime(value,when,fade){assert.equal(when,0);assert(fade>0);this.value=value;}
  }};}
  resume(){return Promise.resolve();}
  close(){this.closed=true;return Promise.resolve();}
}
const s = vm.runInNewContext(fs.readFileSync(path.join(web, 'sound.js'), 'utf8')+'\nnew FieldSound()',
  {AudioContext,window:{AudioContext},document:{hidden:false}});
s.start();
const original = s.ctx;
assert.equal(s.bus.gain.value,.95);
assert.equal(typeof s.setVolume,'function','the playback gain is fixed');
s.setVolume(35);
assert.equal(s.ctx,original);
assert(Math.abs(s.bus.gain.value-.95*.35)<1e-6);
s.quiet();
assert(original.closed && !s.ctx);
s.start();
assert(s.ctx!==original && Math.abs(s.bus.gain.value-.95*.35)<1e-6);
s.setVolume(0);
assert(!s.ctx && !s.enabled);
s.start();
assert(!s.ctx);
s.setVolume(80);
assert(s.enabled && !s.ctx,'setting a level is not playback consent');
s.start();
assert(Math.abs(s.bus.gain.value-.95*.8)<1e-6);
console.log('Default, live gain, reconnect, silence and consent passed.');

// Hold the station's read open while mute replaces the audio context twice.
async function singleReader(){
  const code = fs.readFileSync(path.join(web,'field.js'),'utf8');
  const body = code.slice(code.indexOf('async function listen()'),code.indexOf('async function pump()'));
  const reads = [], played = [], delays = [];
  const turn = () => new Promise(resolve=>setImmediate(resolve));
  const block = {status:200,headers:{get:()=>48000},arrayBuffer:async()=>new ArrayBuffer(16)};
  const page = {sound:s,game:1,epoch:1,playing:true,document:{hidden:false},eye:{dataset:{}},
    wait:async ms=>delays.push(ms),
    send:kind=>new Promise((resolve,reject)=>reads.push({kind,resolve,reject}))};
  const listen = vm.runInNewContext(body+'\nlisten',page);
  s.play = () => played.push(s.ctx);
  let running = 0;
  const begin = () => {++running;listen().then(()=>--running);};
  const restart = () => {s.setVolume(0);s.setVolume(80);s.start();begin();};
  begin();restart();restart();
  await turn();
  assert.equal(reads.length,1,'overlapping audio requests on mute/unmute');
  reads[0].resolve(block);
  await turn();
  assert.equal(played.length,0,'stale audio reached the new context');
  assert.equal(reads.length,2,'only the current listener may resume');

  restart();
  await turn();
  assert.equal(reads.length,2);
  reads[1].reject(new Error('old read timed out'));
  await turn();
  assert.equal(reads.length,3,'a failed read stranded the new listener');
  reads[2].resolve({status:429});
  await turn();
  assert.deepEqual(delays,[16]);
  reads[3].resolve(block);
  await turn();
  assert.deepEqual(played,[s.ctx]);
  restart();
  ++page.epoch;
  reads[4].resolve(block);
  await turn();
  assert.deepEqual(reads.map(r=>r.kind),Array(5).fill('audio'),'released listener read again');
  assert.equal(played.length,1);
  assert.equal(running,0,'listener survived handback');
  console.log('Single audio reader, stale replies, failure recovery and handback passed.');
}
singleReader().catch(err=>{console.error(err);process.exitCode=1;});
