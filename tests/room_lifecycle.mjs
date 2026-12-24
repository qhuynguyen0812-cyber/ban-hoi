// Không can thiệp vào thời gian hoặc dữ liệu. Tất cả đi qua API của hồ sơ QA.
import {Client,delay,suffix} from './client.mjs';
import assert from 'node:assert/strict';
import {writeFileSync,mkdirSync} from 'node:fs';
const [a,b,c,d,e] = await Promise.all(['member','member','guest','guest','guest'].map(role=>new Client().open(role)));
const checks=[],problems=[];
async function test(name,fn){
 try{const details=await fn();checks.push({name,details});console.log('Đạt •',name,JSON.stringify(details));}
 catch(ex){problems.push({name,error:ex.message});console.error('Lỗi •',name,ex.message);}
}
const start=performance.now();
const quick={game:'dao-ngoc',seconds:120,capacity:5};
const alone=await e.post('quick',quick);
const privateRoom={game:'sac',access:'pin',pin:'036174',seconds:90,capacity:4,name:'QA-vòng đời-'+suffix()};
const play=(p,m,action,command=crypto.randomUUID(),status=200)=>p.post('play',{match:m.id,version:m.version,action,command},status);
await test('Vé chưa dùng của ghế bị mời ra hết hiệu lực, vé của chủ còn dùng được',async()=>{
 const r=await a.post('create',privateRoom);
 try{
  const {code}=await a.get('room',r);
  await b.post('join',{code,pin:privateRoom.pin});
  const ticket=async p=>(await p.post('invite',r)).url.split('/').at(-1);
  const [left,host]=await Promise.all([ticket(b),ticket(a)]);
  const view=(await b.post('invite',{...r,watch:true})).url.split('/').at(-1);
  await a.post('kick',{...r,seat:2});
  await d.post('join',{code,token:host});
  await c.post('join',{code,token:left},403);
  await c.post('watch',{code,token:view},403);
  const regular=await ticket(d);
  await d.post('leave',r);
  await c.post('join',{code,token:regular},403);
  await d.post('join',{code,pin:privateRoom.pin});
  await c.post('join',{code,token:regular},403);
  return {people:(await a.get('room',r)).seats.length};
 }finally{await a.post('close',r)}
});
await test('Hai thẻ gửi lại cùng lệnh, hai lệnh khác nhau và mười lệnh kết thúc chỉ tính điểm một lần',async()=>{
 const r=await a.post('create',{...privateRoom,game:'chess',capacity:2});
 const read=async()=> (await a.get('room',r)).match;
 try{
  const {code}=await a.get('room',r);
  await b.post('join',{code,pin:privateRoom.pin});
  await b.post('ready',{...r,ready:true});await a.post('start',r);
  const initial=await read(),id=crypto.randomUUID();
  const same=await Promise.all(Array.from({length:10},()=>play(a,initial,{type:'move',move:'e2e4'},id)));
  assert.equal(same.filter(item=>item.duplicate).length,9);
  const receipt={match:initial.id,command:id};
  assert.deepEqual(await a.get('receipt',receipt),{match:initial.id,version:1,finished:false});
  for(const peer of [b,c,d])assert.equal(await peer.get('receipt',receipt),null);
  assert.equal(await a.get('receipt',{...receipt,command:crypto.randomUUID()}),null);
  await play(b,initial,{type:'move',move:'e7e5'},id,409);
  const m=await read();
  assert.equal(m.version,1);
  const different=await Promise.allSettled(['e7e5','e7e6','g8f6','c7c5','a7a5'].map(move=>play(b,m,{type:'move',move})));
  assert.equal(different.filter(x=>x.status==='fulfilled').length,1);
  for(const item of different.filter(x=>x.status==='rejected'))assert.match(item.reason.message,/HTTP 409/);
  const m2=await read();
  assert.equal(m2.version,2);
  const done=crypto.randomUUID();
  const final=await Promise.all(Array.from({length:10},()=>play(a,m2,{type:'resign'},done)));
  assert.equal(final.filter(x=>x.duplicate).length,9);
  assert(final.every(x=>x.version===3&&x.finished));
  const summary=await b.get('summary',{id:initial.id});
  assert.deepEqual(summary.people.map(x=>x.outcome),['loss','win']);
  assert.deepEqual(await a.get('receipt',{...receipt,command:done}),{match:initial.id,version:3,finished:true});
  for(const p of [a,b]){
    const info=await p.get('profile');
    const stat=info.stats.find(s=>s.slug==='chess');
    assert.equal(stat.played,1);assert.equal(stat.elo,1200);
    assert.equal(stat.wins,p===a?0:1);
  }
  await a.post('start',r,409);
  await b.post('ready',{...r,ready:true});await a.post('start',r);
  const fresh=await read();
  assert.notEqual(fresh.id,m.id);
  await play(a,m2,{type:'resign'},done);
  assert.equal((await read()).version,0);
  await play(b,fresh,{type:'resign'});
  return {commands:27,stored:3,rematch:true};
 }finally{
  const m=await read();if(m)await play(a,m,{type:'resign'});
  await a.post('close',r);
 }
});
await test('Ghế trống ở giữa, bài kín và tái đấu khi một ghế rời bàn',async()=>{
 const r=await a.post('create',privateRoom);
 const read=async p=>p.get('room',r);
 try{
  const {code}=await read(a);
  for(const p of [b,c]){
    await p.post('join',{code,pin:privateRoom.pin});
    await p.post('ready',{...r,ready:true});
  }
  await b.post('leave',r);
  await a.post('bot',{...r,seat:4});
  await d.post('watch',{code,pin:privateRoom.pin});
  await a.post('start',r);
  const {match}=await read(c);
  assert.deepEqual(match.people.map(x=>x.seat_no),[1,3,4]);assert.equal(match.me,1);
  assert.equal((await read(d)).match.me,null);
  await play(a,match,{type:'draw'});
  const current=(await read(c)).match;
  assert.equal(current.state.turn,1);assert.equal(current.state.hand.length,6);
  const watch=(await read(d)).match.state;
  assert.deepEqual(watch.hand,[]);assert.deepEqual(watch.legal,[]);
  assert(!['deck','hands','discard'].some(k=>k in watch));
  await play(a,current,{type:'resign'});
  await a.post('leave',r);
  const top=await read(c);
  assert.equal(top.host_id,c.user.id);assert.equal(top.match.me,1);
  await play(c,top.match,{type:'resign'});
  const rep=await c.get('replay',{id:match.id,seq:1});
  assert.deepEqual(rep.snapshot.hand,current.state.hand);
  await d.get('replay',{id:match.id,seq:1},403);
  await c.post('start',r);
  const next=await read(c);
  assert.equal(next.match.me,0);
  await play(c,next.match,{type:'resign'});
  return {seats:[1,3,4],next:[3,4],viewer:true};
 }finally{
  for(const p of [a,c])if((await p.get('pulse')).room?.id===r.id){
   const curr=await read(p);
   if(curr.match&&!curr.match.state.out.includes(curr.match.me))await play(p,curr.match,{type:'resign'});
   if((await read(p)).host_id===p.user.id&&!(await read(p)).match){await p.post('close',r);break;}
  }
 }
});
await test('Ghép nhanh bỏ qua bàn vắng và dùng lại khi chủ quay về',async()=>{
 const wait=Math.max(0,27200-(performance.now()-start));await delay(wait);
 const abandoned=await e.get('room',alone);
 assert(!abandoned.seats[0].online);
 let incoming;
 try{
  incoming=await d.post('quick',quick);
  assert.notEqual(incoming.id,alone.id,'Vào nhầm phòng có chủ vắng mặt');
  assert.equal((await d.get('room',incoming)).host_id,d.user.id);
  await d.post('leave',incoming);incoming=null;
  await e.get('pulse');
  incoming=await c.post('quick',quick);
  assert.equal(incoming.id,alone.id,'Không tìm lại chủ đã trực tuyến');
  return {online:false,foundWhenBack:true};
 }finally{
  for(const p of [d,c])if((await p.get('pulse')).room?.id===incoming?.id&&incoming)await p.post('leave',incoming);
 }
});
await e.post('close',alone);
mkdirSync('output/checks',{recursive:true});
writeFileSync('output/checks/lifecycle.json',JSON.stringify({checks,problems},null,2));
assert(!problems.length,'Còn lỗi vòng đời phòng');
