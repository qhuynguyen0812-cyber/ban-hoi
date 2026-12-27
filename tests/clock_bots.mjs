// Máy Cờ vua và Cờ tướng dùng chung worker, mỗi máy có tiến trình UCI riêng.
// Chạy với hồ sơ QA trống. Không cần cài máy ngoài để thử phương án PHP.
import assert from 'node:assert/strict';
import { Client, eventually } from './client.mjs';
const requireNative=process.argv.includes('--native');
const types=[
  {game:'chess',engine:'stockfish',size:64,first:['e2e4','d2d4','g1f3','c2c4']},
  {game:'co-tuong',engine:'fairy-stockfish',size:90,first:['h2e2','b0c2','b2b9','e3e4']}
];
const tables=types.flatMap(type=>type.first.map((first,index)=>({...type,first,index,c:new Client()})));
const play=({c},m,action)=>c.post('play',{match:m.id,version:m.version,command:crypto.randomUUID(),action,withView:true});
const read=async t=>(await t.c.get('room',t.room)).match;
async function each(fn){
  const outcomes=await Promise.allSettled(tables.map(fn));
  for(const task of outcomes)if(task.status==='rejected')throw task.reason;
}
const results=[];
try{
  for(const t of tables){
    await t.c.open();
    t.room=await t.c.post('quick',{game:t.game,solo:true,capacity:2,botLevel:'expert',seconds:45});
    t.match=await read(t);
    assert.equal(t.match.state.board.length,t.size);
  }
  assert.equal(new Set(tables.map(t=>t.match.id)).size,tables.length);
  for(let round=0;round<3;round++)await each(async t=>{
    const {match:m}=t;
    const move=round?m.state.legal[(round+3*t.index)%m.state.legal.length]:t.first;
    const ack=await play(t,m,{type:'move',move});
    const saved=ack.view;
    assert.equal(saved.id,m.id);
    assert.equal(saved.version,round*2+1);
    assert.equal(saved.state.last,move);
    const next=await eventually(async()=>{
      const n=await read(t);
      return n?.version>saved.version&&n;
    },11000);
    assert.equal(next.id,m.id);
    assert.equal(next.version,round*2+2);
    assert.equal(next.state.ply,next.version);
    assert.equal(next.state.turn,0);
    assert.equal(next.state.board.length,t.size);
    assert.equal(next.log[0].source,'bot');
    assert(saved.state.legal.includes(next.state.last));
    const engine=next.state.lastBotEngine;
    assert(engine===t.engine||(!requireNative&&engine==='php'),t.game+' '+engine);
    assert(!('uciPosition' in next.state));
    results.push({engine,ms:next.state.at-saved.state.at});
    t.match=next;
  });
  for(const engine of ['stockfish','fairy-stockfish','php']){
    const times=results.filter(r=>r.engine===engine).map(r=>r.ms);
    if(times.length)console.log(engine,times.length,'nước hợp lệ, chậm nhất',Math.max(...times),'ms');
  }
  assert.equal(results.length,24);
}finally{
  await each(async t=>{
    if(!t.room)return;
    const current=await read(t);
    if(current)await play(t,current,{type:'resign'});
    await t.c.post('close',t.room);
  });
}
console.log('Đạt • 8 bàn hai loại cờ, 24 nước máy đúng ván và đúng phiên bản.');
