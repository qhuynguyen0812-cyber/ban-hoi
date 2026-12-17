// Tạm ngừng đọc một WebSocket để buộc gói cũ đến muộn đúng lúc đổi kết nối.
// Phiên đối chứng phải thấy gói thật trước lúc phiên thứ hai đổi vé.
import {Client, eventually} from './client.mjs';
import {connectSignals,expectSignal,closeSignals} from './signals.mjs';
import {randomUUID} from 'node:crypto';
import assert from 'node:assert/strict';
const [a,b]=await Promise.all([new Client().open(),new Client().open()]);
const room=await a.post('quick',{game:'chess',capacity:2});
const {code,host_id}=await a.get('room',room);
assert.equal(host_id,a.user.id);
const errors=[];
const track=p=>connectSignals(p,reason=>errors.push(reason));
try {
 await b.post('join',{code});
 await b.post('ready',{...room,ready:true});
 await a.post('start',room);
 const {match:m}=await a.get('room',room);
 await Promise.all([a,b].map(track));
 const moves=['e2e4','e7e5','g1f3','b8c6','f1b5','a7a6',null];
 for(const [version,move] of moves.entries()){
   for(const p of [a,b])expectSignal(p,room.id,m.id,version+1);
   const old=b.ws;
   const transport=old.io.engine.transport.ws;
   transport.pause();
   try{
     const actor=version%2?b:a;
     const action=move?{type:'move',move}:{type:'resign'};
     const r=await actor.post('play',{match:m.id,version,command:randomUUID(),action});
     assert.equal(r.version,version+1);
     assert.equal(r.finished,!move);
     await eventually(()=>a.expect.arrived,4500);
     assert.equal(b.expect.arrived,0);
     assert(await track(b));
     assert(old.connected&&b.ws.connected);
   }finally{transport.resume();}
   await eventually(()=>b.expect.arrived,4500);
   assert.equal(b.expect.finished,!move);
   assert(!old.connected&&b.ws.connected);
   if(move)assert.equal((await b.get('room',room)).match.version,version+1);
   else assert.equal((await b.get('summary',{id:m.id})).version,version+1);
 }
 assert.deepEqual(errors,[]);
 console.log('Đạt • đổi kết nối khi gói cũ còn trên đường, nhận đủ 6 nước và 1 kết quả từ máy chủ.');
}finally{
 for(const p of [a,b])closeSignals(p);
 const {match}=await a.get('room',room);
 if(match)await a.post('play',{match:match.id,version:match.version,command:randomUUID(),action:{type:'resign'}});
 await a.post('close',room);
}
