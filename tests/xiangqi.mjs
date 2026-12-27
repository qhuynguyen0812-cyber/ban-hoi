// Hai thành viên QA và một khán giả, chỉ chạy trên máy chủ thử.
import assert from 'node:assert/strict';
import {Client,delay,eventually,suffix} from './client.mjs';

const game='co-tuong';
const [a,b,w]=await Promise.all(['member','member','guest'].map(role=>new Client().open(role)));
const received=[],sock=await b.socket(s=>s.on('match',m=>received.push(m)));
const payload=(m,action)=>({match:m.id,version:m.version,action,command:crypto.randomUUID(),withView:true});
const play=(p,m,action,status=200)=>p.post('play',payload(m,action),status);
const roomData={game,capacity:2,name:'Cờ tướng QA '+suffix(),spectators:true,seconds:15,access:'pin',pin:'543210',rules:{clock:180}};
let room;
const read=async(p=a)=>(await p.get('room',room)).match;
async function stop(){
  if(!room)return;
  const m=await read();
  if(m)await play(a,m,{type:'resign'});
  await a.post('close',room);
  room=null;
}
async function start(){
  await b.post('ready',{...room,ready:true});
  await a.post('start',room);
  return read();
}
try{
  const [g]=await a.get('games',{q:'co tuong',players:2,level:3,duration:20});
  assert.equal(g.slug,game);
  assert.deepEqual([g.min_players,g.max_players,g.default_rules.clock],[2,2,600]);
  await a.post('create',{...roomData,capacity:3},422);
  await a.post('create',{...roomData,rules:{clock:2}},422);
  await a.post('create',{...roomData,botLevel:'club'},422);
  room=await a.post('create',roomData);
  const {code}=await a.get('room',room);
  await b.post('join',{code,pin:roomData.pin});
  await w.post('watch',{code,pin:roomData.pin});
  const m=await start();
  assert.deepEqual(m.state.clocks,[180000,180000]);
  assert.equal(m.state.board.length,90);
  assert.equal(m.state.legal.length,44);
  assert.equal((await read(w)).me,null);
  const req=payload(m,{type:'move',move:'b2b9',turn:0,clocks:[1,1],winners:[0]});
  await w.post('play',req,403);
  await b.post('play',req,409);
  await play(a,m,{type:'move',move:'b2b7'},422);
  await play(a,m,{type:'move',move:'b2b9q'},422);
  await play(a,m,{type:'roll'},422);
  const ack=await a.post('play',req);
  assert.deepEqual(ack.view,await read());
  assert.equal(ack.view.state.board[1],'C');
  assert.equal(ack.view.state.board[64],'.');
  assert.equal(ack.view.state.turn,1);
  assert(ack.view.state.clocks[0]>160000&&ack.view.state.clocks[0]<180000);
  assert.equal(ack.view.state.clocks[1],180000);
  for(const k of ['trail','uciPosition','offeredAt','server_state','winners'])assert(!(k in ack.view.state));
  assert.deepEqual(await a.post('play',req),{match:m.id,version:1,finished:false,duplicate:true});
  await b.post('play',req,409);
  await play(b,m,{type:'move',move:'a9b9'},409);
  assert.equal((await a.get('receipt',{match:m.id,command:req.command})).version,1);
  assert.equal(await w.get('receipt',{match:m.id,command:req.command}),null);
  await eventually(()=>received.some(e=>e.match===m.id&&e.version===1));
  const reply=await play(b,ack.view,{type:'move',move:'a9b9'});
  assert.deepEqual(reply.view,await read(b));
  assert.equal((await read(w)).state.board[1],'r');
  const deadline=reply.view.deadline;
  await play(a,reply.view,{type:'offer'});
  const offer=await read(b);
  assert.equal(offer.deadline,deadline);
  assert.equal(offer.state.offer,0);
  await play(a,offer,{type:'accept'},422);
  await play(b,offer,{type:'decline'});
  const declined=await read();
  assert.equal(declined.deadline,deadline);
  assert.equal(declined.state.offer,null);
  await play(a,declined,{type:'offer'},422);
  await play(b,declined,{type:'resign'});
  const replay=await a.get('replay',{id:m.id,seq:1});
  assert.deepEqual(replay.snapshot,ack.view.state);
  assert.equal(replay.people[0].outcome,'win');
  assert.equal(replay.people[0].elo_after,null);
  await w.get('replay',{id:m.id,seq:0},403);
  console.log('Đạt • phòng riêng, khán giả, bắt quân, đồng hồ, lệnh trùng và cũ, Socket.IO, xin hòa và xem lại.');
  let next=await start();
  await play(a,next,{type:'offer'});
  assert((await play(b,await read(),{type:'accept'})).finished);
  assert.equal((await a.get('summary',{id:next.id})).reason,'Hai bên đồng ý hòa');
  next=await start();
  const str=['b0c2','b9c7','c2b0','c7b9'];
  for(let i=0;i<8;i++){
    const res=await play(i%2?b:a,next,{type:'move',move:str[i%4]});
    assert.equal(res.finished,i===7);
    if(!res.finished)next=res.view;
  }
  const repeat=await a.get('replay',{id:next.id,seq:8});
  assert.equal(repeat.snapshot.reason,'Lặp thế ba lần');
  assert.equal(repeat.snapshot.board,m.state.board);
  assert(repeat.people.every(x=>x.outcome==='draw'));
  // Hai Pháo cùng cột. Một quân đỡ chiếu sẽ biến thành ngòi của Pháo trước.
  next=await start();
  const mate='b0c2 g6g5 h2e2 e6e5 e2e5 b7b8 b2b4 h7h8 b4e4'.split(' ');
  for(const [i,move] of mate.entries()){
    const res=await play(i%2?b:a,next,{type:'move',move});
    assert.equal(res.finished,i===mate.length-1);
    if(!res.finished)next=res.view;
  }
  const end=await b.get('replay',{id:next.id,seq:mate.length});
  assert.equal(end.snapshot.reason,'Chiếu bí');
  assert.equal(end.snapshot.check,true);
  assert.deepEqual(end.snapshot.legal,[]);
  assert.deepEqual(end.people.map(p=>p.outcome),['win','loss']);
  console.log('Đạt • chiếu bí bằng hai Pháo từ thế xuất phát, lưu đúng kết quả.');
  const timer=await start();
  await delay(7700);
  await Promise.all([a.get('pulse'),b.get('pulse')]);
  const auto=await eventually(async()=>{const v=await read();return v?.version===1&&v},13000);
  assert.equal(auto.log[0].source,'timer');
  assert(timer.state.legal.includes(auto.state.last));
  assert.equal(auto.state.clocks[0],165000);
  await stop();
  console.log('Đạt • hòa thỏa thuận, hòa lặp thế, chơi lại và hết giờ lượt.');
  for(const botLevel of ['practice','expert']){
    room=await a.post('quick',{game,capacity:2,solo:true,botLevel});
    let v=await read();
    await play(a,v,{type:'offer'});
    v=await eventually(async()=>{const t=await read();return t?.version===2&&t});
    assert.equal(v.state.offer,null);
    for(let i=0;i<3;i++){
      const step=await play(a,v,{type:'move',move:i?v.state.legal[0]:'h2e2'});
      const limit=step.view.version+1;
      v=await eventually(async()=>{const t=await read();return t?.version===limit&&t},9500);
      assert.equal(v.state.turn,0);
      assert.equal(v.log[0].source,'bot');
      assert(step.view.state.legal.includes(v.state.last));
      assert(!('uciPosition' in v.state||'trail' in v.state));
      assert(botLevel==='expert'?['fairy-stockfish','php'].includes(v.state.lastBotEngine):v.state.lastBotEngine==='basic');
      console.log('Đạt •',botLevel,v.state.lastBotEngine,v.state.last,v.state.at-step.view.state.at,'ms');
    }
    await stop();
  }
  const options={game,capacity:2};
  await w.post('ranked',options,403);
  assert.equal((await a.post('ranked',options)).id,null);
  const ranked=await b.post('ranked',options);
  assert(ranked.id);
  const rank=(await a.get('room',ranked)).match;
  assert(rank.people.every(p=>p.controller==='human'));
  await play(a,rank,{type:'resign'});
  const final=await b.get('summary',{id:rank.id});
  assert.equal(final.people.find(p=>p.user_id===a.user.id).elo_after,1184);
  assert.equal(final.people.find(p=>p.user_id===b.user.id).elo_after,1216);
  for(const period of ['all','week','month']){
    let page=1,leader,list;
    do{
      list=await b.get('ranking',{game,period,page});
      leader=list.items.find(p=>p.id===b.user.id);
    }while(!leader&&page++*list.size<list.total);
    assert.equal(Number(leader?.points),period==='all'?1216:16);
  }
  console.log('Đạt • ghép hạng, Elo riêng Cờ tướng và xếp hạng theo kỳ.');
}finally{sock.close();await stop();}
