// Exercise the real key queue, including a request still in flight when the
// game forgets the previous held mask. Only continuous controls may repeat.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const js = fs.readFileSync(path.join(process.argv[2] || path.join(__dirname,'../relay/web'),'field.js'),'utf8');
const slice = (a,b) => js.slice(js.indexOf(a),js.indexOf(b));
const source = [slice('const bits=', 'const wait='),slice('function mask()', 'async function listen()'),
  slice('async function pump()', 'function captureMouse()'),
  "playing=true;grant='test';({key,pump})"].join('\n');
const turn = () => new Promise(resolve=>setImmediate(resolve));
async function exercise(){
  const packets=[];
  const page=vm.runInNewContext(source,{post:(kind,p)=>new Promise((yes,no)=>{
    assert.equal(kind,'input');packets.push({keys:p.keys.join(','),aux:p.aux,yes,no});
  })});
  const flush=async()=>{while(packets.length){packets.shift().yes();await turn();}};
  for(const [code,keys,aux] of [['KeyG','',64],['KeyT','',128],['KeyP','',32],['KeyJ','',32768],
      ['KeyL','',16384],['KeyE','interact',0],['KeyN','menu',0],['KeyR','restart',0]]){
    page.key('ShiftLeft',true);
    page.key(code,true);page.key(code,true); // behind the current heartbeat
    packets.shift().yes();await turn();
    const first=packets.shift();
    assert.equal(first.keys,keys);assert.equal(first.aux,aux|4);
    // The adapter can expire the buttons before the reply arrives. The next
    // heartbeat must not look like a second choice, even with no keyup yet.
    page.pump();first.yes();await turn();
    assert.equal(packets.length,1);
    assert.equal(packets[0].keys,'',code);assert.equal(packets[0].aux,4,code);
    page.key(code,false);page.key('ShiftLeft',false);await flush();
    page.key(code,true);page.key(code,false);
    assert.equal(packets[0].keys,keys);assert.equal(packets[0].aux,aux);
    await flush();
  }
  for(const [code,keys,aux] of [['KeyW','up',0],['KeyC','',1],['KeyQ','',16],['Space','',2],
      ['ArrowLeft','',1024],['BracketRight','',256]]){
    page.key(code,true);await flush();page.pump();
    assert.equal(packets[0].keys,keys);assert.equal(packets[0].aux,aux,code);
    page.key(code,false);await flush();
  }
  for(const shift of ['ShiftLeft','ShiftRight']){
    // The Shift request is still in flight. By the time the queued route
    // reaches the game, both physical keys and the old input have expired.
    page.key(shift,true);
    const pressed=packets.shift();assert.equal(pressed.aux,4);
    page.key('KeyJ',true);page.key('KeyJ',false);page.key(shift,false);
    assert.equal(packets.length,0);pressed.yes();await turn();
    assert.equal(packets.length,1);
    assert.equal(packets[0].aux,32768|4,'lost return direction: '+shift);
    packets.shift().yes();await turn();
    assert.equal(packets[0].aux,0,'return kept sprinting');await flush();
    page.key('KeyJ',true);page.key('KeyJ',false);
    assert.equal(packets[0].aux,32768,'next route inherited return');await flush();
  }
  page.key('KeyE',true);packets.shift().no(new Error('412'));await turn();
  page.pump();assert.equal(packets[0].keys,'','never replay a choice made against stale video');
  await flush();
  console.log('Field controls: one packet per tap, continuous motion, no stale choice replay.');
}
exercise().catch(e=>{console.error(e);process.exitCode=1;});
