// Chỉ chạy trên QA. Ba thành viên và một khán giả với bốn phiên độc lập.
import assert from 'node:assert/strict';
import {Client,delay,eventually,suffix} from './client.mjs';

const game='den-bien', data={game,capacity:3,name:'Hải đăng '+suffix(),access:'pin',pin:'713408',spectators:true,seconds:15,rules:{days:4}};
const [a,b,c,w]=await Promise.all(['member','member','member','guest'].map(role=>new Client().open(role)));
const received=[],sock=await b.socket(s=>s.on('match',m=>received.push(m)));
const cmd=(m,action)=>({match:m.id,version:m.version,action,command:crypto.randomUUID(),withView:true});
const seal=(card,target)=>({type:'seal',card,target});
const act=(p,m,action,status=200)=>p.post('play',cmd(m,action),status);
const tick=()=>Promise.all([a,b,c,w].map(p=>p.get('pulse')));
let room;
const read=async(p=a)=>(await p.get('room',room)).match;
async function start(){
  await tick();
  for(const player of [b,c])await player.post('ready',{...room,ready:true});
  await a.post('start',room);
  return read();
}
function checkPrivate(m,viewer){
  const s=m.state;
  assert.equal(m.me,viewer);
  for(const k of ['sealed','targets','forecast','goals','server_state'])assert(!(k in s));
  for(const k of ['myCard','myTarget','progress','goal'])assert.equal(k in s,viewer!==null&&!s.out.includes(viewer));
  if(s.last)assert(s.last.picks.every(p=>!p||!('goal' in p)));
}
async function stop(){
  if(!room)return;
  for(let i=0;i<3;i++){
    const match=await read();
    if(!match)break;
    const who=[a,b,c].find((p,j)=>!match.state.out.includes(j));
    await act(who,match,{type:'resign'});
  }
  await a.post('close',room);
  room=null;
}
try{
  const [g]=await a.get('games',{q:'den bien',players:6,level:2,duration:10});
  assert.equal(g.slug,game);
  assert.deepEqual([g.min_players,g.max_players,g.default_rules.days],[2,6,6]);
  await a.post('create',{...data,capacity:7},422);
  await a.post('create',{...data,rules:{days:5}},422);
  room=await a.post('create',data);
  const {code}=await a.get('room',room);
  for(const p of [b,c,w])await p.post(p===w?'watch':'join',{code,pin:data.pin});
  let m=await start();
  const id=m.id;
  assert.deepEqual([m.state.food,m.state.target,m.state.day,m.state.days],[3,15,1,4]);
  const req=cmd(m,{...seal('watch',2),oil:300,score:[900,0,0],day:4,winners:[0],goals:['watch','watch','watch']});
  await w.post('play',req,403);
  await b.post('play',req,409);
  for(const bad of [seal('sun'),seal('watch',0),seal('watch',3),seal('watch'),{type:'reveal'}])await act(a,m,bad,422);
  const [first,second]=await Promise.all([a.post('play',req),a.post('play',req)]);
  assert.equal([first,second].filter(x=>x.duplicate).length,1);
  assert([first,second].every(x=>x.version===1&&!x.finished&&!x.view));
  assert.equal((await a.get('receipt',{match:id,command:req.command})).version,1);
  assert.equal(await w.get('receipt',{match:id,command:req.command}),null);
  await b.post('play',req,409);
  await act(b,m,seal('oil'),409);
  await a.get('replay',{id,seq:1},404);
  const ping=await eventually(()=>received.find(e=>e.match===id&&e.version===1));
  assert.deepEqual(ping,{id:room.id,match:id,version:1});
  const views=await Promise.all([a,b,c,w].map(p=>read(p)));
  for(const [i,view] of views.entries()){
    checkPrivate(view,i===3?null:i);
    assert.deepEqual(view.state.ready,[true,false,false]);
    assert.deepEqual(view.state.score,[0,0,0]);
    assert.equal(view.state.oil,0);
    assert.equal(view.state.last,null);
    assert.equal(view.log[0].note,'Ngày 1 · Đã úp bài');
    assert.equal(view.log[0].action,'seal');
    if(i!==3){
      assert.equal(view.state.myCard,i===0?'watch':null);
      assert.equal(view.state.myTarget,i===0?2:null);
    }
  }
  await act(b,views[1],seal('oil'));
  m=await read(w);
  checkPrivate(m,null);
  assert.equal(m.state.last,null);
  await act(c,m,seal('wreck'));
  m=await read(w);
  checkPrivate(m,null);
  assert.deepEqual(m.state.score,[5,2,0]);
  assert.deepEqual(m.state.last.picks.map(x=>x.card),['watch','oil','wreck']);
  assert.equal(m.state.last.caught,1);
  assert.equal(m.state.oil,3+views[0].state.rates.oil);
  for(const choices of [['oil','oil','net'],['net','oil','oil'],['oil','net','oil']]){
    for(const [j,p] of [a,b,c].entries()){
      const result=await act(p,await read(p),seal(choices[j]));
      assert.equal(result.finished,result.version===12);
    }
  }
  const result=await w.get('summary',{id});
  assert.equal(result.rescue.day,4);
  assert.deepEqual(result.rescue.picks.map(x=>x.goal),views.slice(0,3).map(m=>m.state.goal));
  assert(result.people.every(p=>p.elo_before===null&&p.elo_after===null));
  const points=[11,8,6].map((x,i)=>x+result.rescue.picks[i].bonus);
  assert.deepEqual(result.people.map(p=>p.score),points);
  assert.deepEqual(result.people.map(p=>p.outcome),points[0]===points[1]?['draw','draw','loss']:['win','loss','loss']);
  await w.get('replay',{id,seq:1},403);
  for(const [i,p] of [a,b,c].entries()){
    const step=await p.get('replay',{id,seq:1});
    assert(!('rescue' in step));
    assert.deepEqual(step.log.map(e=>e.seq),[1]);
    assert.deepEqual(step.snapshot,views[i].state);
    const last=await p.get('replay',{id,seq:12});
    assert.deepEqual(last.snapshot.last,result.rescue);
    assert.deepEqual(last.snapshot.score,result.people.map(x=>x.score));
    assert.equal(last.snapshot.stranded,false);
  }
  console.log('Đạt • PIN, 3 ghế, khán giả, lệnh trùng đồng thời, lá và mục tiêu riêng, Socket.IO, lật bài và xem lại.');
  m=await start();
  await act(a,m,seal('wreck'));
  const bturn=await read(b);
  await act(a,bturn,{type:'resign'});
  const after=await read();
  checkPrivate(after,0);
  assert.deepEqual(after.state.ready,[false,false,false]);
  assert.equal(after.deadline,bturn.deadline);
  assert.equal(after.state.target,10);
  await act(b,after,seal('watch',0),422);
  await act(b,after,seal('watch',2));
  assert((await act(c,await read(c),{type:'resign'})).finished);
  const exit=await a.get('summary',{id:m.id});
  assert.deepEqual(exit.people.map(x=>x.outcome),['loss','win','loss']);
  assert(!('rescue' in exit));
  const withdrawn=await c.get('replay',{id:m.id,seq:exit.version});
  assert.equal(withdrawn.snapshot.last,null);
  assert(!('myCard' in withdrawn.snapshot));
  m=await start();
  await delay(7400);
  await tick();
  const auto=await eventually(async()=>{const v=await read();return v?.version===1&&v},13000);
  assert.equal(auto.log[0].source,'timer');
  assert.equal(auto.state.myCard,'oil');
  assert.equal((await read(b)).state.myCard,null);
  await stop();
  console.log('Đạt • chơi lại, rút lá khi đầu hàng, hết giờ thật và phục hồi trạng thái riêng.');
  const opts={game,capacity:2};
  await w.post('ranked',opts,403);
  for(const stranded of [false,true]){
    await tick();
    assert.equal((await a.post('ranked',opts)).id,null);
    const table=await b.post('ranked',opts);
    assert(table.id);
    let match=(await a.get('room',table)).match;
    const seats=match.people.map(p=>p.user_id===a.user.id?a:b);
    for(let i=0;i<12;i++){
      const day=match.state.day;
      const who=match.state.turn;
      const card=stranded?'net':day===1?(who?'wreck':'watch'):day===2?'net':'oil';
      const res=await act(seats[who],match,seal(card,1));
      assert.equal(res.finished,i===11);
      if(!res.finished)match=(await a.get('room',table)).match;
    }
    const end=await a.get('summary',{id:match.id});
    assert.deepEqual(end.people.map(p=>p.outcome),stranded?['loss','loss']:['win','loss']);
    const sorted=end.people.map(p=>p.elo_after).sort();
    assert.deepEqual(sorted,[1184,1216]);
    if(stranded)assert(end.people.every(p=>p.elo_before===p.elo_after));
    for(const p of [a,b]){
      const hist=await p.get('history',{game});
      assert.equal(hist.items[0].id,match.id);
      let page=1,list,me;
      do{
        list=await p.get('ranking',{game,period:'all',page});
        me=list.items.find(e=>e.id===p.user.id);
      }while(!me&&page++*list.size<list.total);
      assert.equal(Number(me.points),end.people.find(e=>e.user_id===p.user.id).elo_after);
    }
  }
  console.log('Đạt • đấu hạng, lịch sử, Elo và cả nhóm mắc kẹt khi Elo hai bên đang khác nhau.');
}finally{sock.close();await stop();}
