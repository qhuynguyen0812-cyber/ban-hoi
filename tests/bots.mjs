// Chỉ dùng tài khoản thử trên QA, PHP tự quyết định nước đi.
import {Client,delay,eventually,suffix} from './client.mjs';
import assert from 'node:assert/strict';
const a=await new Client().open('member');
const boot=await a.get('boot');
const levels=boot.stockfish?['expert','club','strong','practice']:['expert','practice'];
const elo=async()=> (await a.get('profile')).stats.map(({slug,elo,ranked})=>[slug,elo,ranked]);
const before=await elo();
const move=(m,action,status=200)=>a.post('play',{match:m.id,version:m.version,command:crypto.randomUUID(),action},status);
const chess={game:'chess',capacity:2,solo:true};
await a.post('ranked',{game:'chess',botLevel:'expert'},422);
await a.post('ranked',{game:'chess',rules:{botLevel:'practice'}},422);
await a.post('quick',{...chess,solo:false,botLevel:'practice'},422);
await a.post('quick',{...chess,botLevel:'invalid'},422);
await a.post('quick',{...chess,game:'sac',botLevel:'club'},422);
console.log('Đạt • máy chủ từ chối chọn mức sai trò, tự bịa mức và gắn máy khi ghép người.');
async function close(r){
 const room=await a.get('room',r);
 if(room.match){
    const result=await move(room.match,{type:'resign'});
    assert(result.finished);
    const summary=await a.get('summary',{id:room.match.id});
    assert(!summary.is_ranked && summary.people.every(p=>p.elo_before===null&&p.elo_after===null));
 }
 await a.post('close',r);
}
for(const level of levels){
 const r=await a.post('quick',{...chess,...(level==='expert'?{}:{botLevel:level})});
 try{
   let m=(await a.get('room',r)).match;
   assert.equal(m.state.botLevel,level);
   assert.equal(m.people[1].controller,'bot');
   if(level==='expert'){
     await move(m,{type:'offer'});
     m=await eventually(async()=>{const v=(await a.get('room',r)).match;return v.version===2&&v;});
     assert.equal(m.state.offer,null);
     assert.equal(m.state.turn,0);
     assert.equal(m.log[0].action,'decline');
   }
   const version=m.version+2;
   await move(m,{type:'move',move:'e2e4',botLevel:'bad',lastBotEngine:'fake',winners:[0]});
   const reply=await eventually(async()=>{const v=(await a.get('room',r)).match;return v.version===version&&v;},9000);
   assert.equal(reply.state.turn,0);
   assert.equal(reply.state.botLevel,level);
   assert.equal(reply.state.lastBotEngine,level==='practice'?'basic':boot.stockfish?'stockfish':'php');
   assert(!('uciPosition' in reply.state));
   assert.equal(reply.log[0].source,'bot');
   assert(reply.state.clocks[1]<600000 && reply.state.clocks[1]>590000);
   const rep=await a.get('replay',{id:reply.id},404);
   assert(rep);
   console.log('Đạt • Cờ vua',level,reply.state.lastBotEngine,'phản hồi trong',600000-reply.state.clocks[1],'ms, PHP giữ lượt và đồng hồ.');
 }finally{await close(r);}
}
for(const game of ['cau-may','dao-ngoc','sac','ludo','pho','co-tuong','den-bien']){
 const r=await a.post('quick',{game,capacity:2,solo:true});
 try{
   const m=(await a.get('room',r)).match;
   assert.equal(m.state.botLevel,'expert');
   assert.equal(m.people.filter(p=>p.controller==='bot').length,1);
   if(game==='sac')assert(!('deck' in m.state||'hands' in m.state||'discard' in m.state));
 }finally{await close(r);}
}
const opts={game:'cau-may',capacity:2,access:'invite',pin:'123456',name:'Thử máy '+suffix(),botLevel:'practice'};
const r=await a.post('create',opts);
try{
 await a.post('bot',r);
 await a.post('start',r);
 let m=(await a.get('room',r)).match;
 assert.equal(m.state.botLevel,'practice');
 await move(m,{type:'bridge',cell:1});
 const reply=await eventually(async()=>{const v=(await a.get('room',r)).match;return v.version===2&&v;});
 assert.equal(reply.state.lastBotEngine,'basic');
 await move(reply,{type:'resign'});
 await a.post('settings',{...opts,...r,botLevel:'expert'});
 await a.post('start',r);
 m=(await a.get('room',r)).match;
 assert.equal(m.state.botLevel,'expert');
 await move(m,{type:'bridge',cell:1});
 const strong=await eventually(async()=>{const v=(await a.get('room',r)).match;return v.version===2&&v;});
 assert.equal(strong.state.lastBotEngine,'php');
 assert.equal(strong.state.owner.filter(x=>x===1).length,2);
 console.log('Đạt • chủ phòng đổi mức Tập chơi sang Cao thủ khi chơi lại, hai lượt máy do PHP xác nhận.');
}finally{await close(r);}
const fresh=await a.post('quick',chess);
try{
 const m=(await a.get('room',fresh)).match;
 await move(m,{type:'move',move:'d2d4'});
 await move({...m,version:1},{type:'resign'});
 await delay(1700);
 const done=await a.get('summary',{id:m.id});
 assert.equal(done.version,2);
 assert.equal(done.people[1].outcome,'win');
}finally{await close(fresh);}
assert.deepEqual(await elo(),before);
console.log('Đạt • cả 8 trò giữ nguyên Elo và số ván hạng, máy không đi sau khi ván kết thúc.');
