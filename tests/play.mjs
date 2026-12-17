import {Client,eventually,delay,suffix} from './client.mjs';
import assert from 'node:assert/strict';
const [a,b,w]=await Promise.all(['member','member','guest'].map(r=>new Client().open(r)));
const sock=await b.socket();
let events=[];sock.on('match',m=>events.push(m));
const play=(p,m,action,status=200,command=crypto.randomUUID())=>p.post('play',{match:m.id,version:m.version,action,command},status);
const opened=async(game,seconds=30)=>{
  const r=await a.post('create',{game,capacity:2,name:'Bàn thử '+suffix(),spectators:true,seconds,access:'pin',pin:'123456'});
  const {code}=await a.get('room',r);
  await b.post('join',{code,pin:'123456'});
  await a.post('start',r,409);
  await b.post('ready',{...r,ready:true});
  await w.post('watch',{code,pin:'123456'});
  await a.post('start',r);
  return r;
};
try{
 const table=await opened('chess');
 const m=(await a.get('room',table)).match;
 const move={type:'move',move:'f2f3'},uuid=crypto.randomUUID();
 await play(w,m,move,403);
 await play(b,m,move,409);
 await play(a,m,{type:'move',move:'e1e8'},422);
 await play(a,m,move,200,uuid);
 const dup=await play(a,m,move,200,uuid);
 assert(dup.duplicate);
 await play(a,m,move,409);
 await eventually(()=>events.some(e=>e.match===m.id && e.version===1));
 for(const [p,move] of [[b,'e7e5'],[a,'g2g4'],[b,'d8h4']])
  await play(p,(await p.get('room',table)).match,{type:'move',move});
 const game=await b.get('replay',{id:m.id,seq:4});
 assert.equal(game.people[1].outcome,'win');
 assert.equal(game.snapshot.reason,'Chiếu hết');
 await w.get('replay',{id:m.id},403);
 await a.post('close',table);
 console.log('Đạt • xác thực lượt, lệnh trùng và cũ, WebSocket, chiếu hết, lưu ván và phát lại.');
 const r=await opened('sac');
 const A=(await a.get('room',r)).match, B=(await b.get('room',r)).match, W=(await w.get('room',r)).match;
 for(const t of [A,B,W]){
    assert(!('deck' in t.state || 'hands' in t.state ||'discard' in t.state));
    assert.equal(t.state.hand.length,t===W?0:6);
 }
 assert.deepEqual(W.state.legal,[]);
 await play(a,A,{type:'draw'});
 await play(b,(await b.get('room',r)).match,{type:'resign'});
 const replay=await a.get('replay',{id:A.id,seq:1});
 assert.equal(replay.snapshot.hand.length,7);
 assert(!('deck' in replay.snapshot || 'hands' in replay.snapshot));
 await a.post('close',r);
 console.log('Đạt • che bài từng ghế, khán giả và phát lại.');
 for(const game of ['pho','ludo']){
   const r=await opened(game);
   const t=(await a.get('room',r)).match;
   await play(a,t,{type:'roll',dice:[8,9],die:12,coins:[10000000,0]});
   const roll=(await a.get('room',r)).match;
   if(game==='ludo')assert(roll.state.lastDie>=1 && roll.state.lastDie<=6);
   else {assert(roll.state.dice.every(n=>n>0&&n<7));assert(roll.state.coins[0]<2000);}
   await play(b,roll,{type:'resign'});
   await a.post('close',r);
 }
 console.log('Đạt • máy chủ bỏ qua giá trị xúc xắc và ví tiền từ máy khách.');
 const ranked={game:'chess',capacity:2};
 await w.post('ranked',ranked,403);
 assert.equal((await a.post('ranked',ranked)).id,null);
 const rr=await b.post('ranked',ranked);
 assert.ok(rr.id);
 const rank=(await a.get('room',rr)).match;
 await play(a,rank,{type:'resign'});
 assert.equal((await a.get('profile',{id:a.user.id})).stats[0].elo,1184);
 assert.equal((await b.get('profile',{id:b.user.id})).stats[0].elo,1216);
 for(const period of ['all','week','month']){
   let page=1,found=false,list;
   do{
     list=await a.get('ranking',{game:'chess',period,page});
     found=list.items.some(x=>x.id===b.user.id && Number(x.points)===(period==='all'?1216:16));
   }while(!found && page++*list.size<list.total);
   assert(found);
 }
 console.log('Đạt • ghép hạng, biến động Elo và bảng tuần, tháng, mọi thời đại.');
 const solo=await a.post('quick',{game:'chess',solo:true});
 const mr=(await a.get('room',solo)).match;
 const ws=await a.socket(); const received=[];
 ws.on('match',x=>received.push(x));
 try{
   await play(a,mr,{type:'move',move:'e2e4'});
   await eventually(()=>received.some(x=>x.match===mr.id&&x.version===2),7000);
   const newState=(await a.get('room',solo)).match;
   assert.equal(newState.log[0].source,'bot');
   await play(a,newState,{type:'resign'});
   await a.post('leave',solo);
 }finally{ws.close();}
 console.log('Đạt • bot đi và WebSocket báo phiên bản kế.');
 const timer=await opened('sac',15);
 const then=Date.now();
 await delay(7800);await Promise.all([a.get('pulse'),b.get('pulse')]);
 const done=await eventually(async()=>{const m=(await b.get('room',timer)).match;return m?.version===1&&m},14000);
 assert.equal(done.log[0].source,'timer');assert.equal(done.state.counts[0],7);
 console.log('Đạt • rút tự động sau '+(Date.now()-then)+' ms.');
 await play(b,done,{type:'resign'});
 await a.post('close',timer);
} finally {sock.close();}
await import('./turns.mjs');
