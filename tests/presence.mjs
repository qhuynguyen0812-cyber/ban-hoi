// Chỉ dùng đồng hồ thật, phiên HTTP và kết nối WebSocket như trình duyệt.
import assert from 'node:assert/strict';
import {Client,eventually,delay,suffix} from './client.mjs';
import {randomUUID} from 'node:crypto';

const [a,b,c]=await Promise.all(['member','member','guest'].map(role=>new Client().open(role)));
const ws=await b.socket();
const send=(p,m,action,code=200)=>p.post('play',{match:m.id,version:m.version,command:randomUUID(),action},code);
async function open(game,people){
  const r=await a.post('create',{game,name:'Nối lại '+suffix(),seconds:90,capacity:people.length,access:'pin',pin:'037410'});
  const {code}=await a.get('room',r);
  for(const p of people.slice(1)){
    await p.post('join',{code,pin:'037410'});
    await p.post('ready',{...r,ready:true});
  }
  await a.post('start',r);
  return r;
}
const ping=async p=>p.get('pulse');
async function observe(r,ranked){
  const events=[];
  const save=e=>{if(e.id===r.id)events.push(e)};
  ws.on('match',save);
  const off=await a.socket();
  await delay(4450);
  await ping(a);
  const start=Date.now();
  off.disconnect();
  let absent=false,takeover=false,restored=false;
  try{
    for(;;){
      await ping(b);
      assert(Date.now()-start<46000,'Không có quyết định sau thời gian mất kết nối');
      const m=(await b.get('room',r).catch(e=>{
        if(ranked&&String(e).includes('HTTP 404'))return {};
        throw e;
      })).match;
      if(!m){
        assert(ranked);
        await eventually(()=>events.some(e=>e.finished));
        assert(absent);
        return Date.now()-start;
      }
      absent ||= !!m.people.find(t=>t.user_id===a.user.id).disconnected_at;
      if(!ranked&&m.version>0){
        assert(absent);
        takeover=Date.now()-start;
        assert.equal(m.log[0].source,'bot');
        assert.equal(m.people[0].controller,'bot');
        await eventually(()=>events.some(e=>e.version===1));
        const back=await a.socket();
        try{
          await ping(a);
          const active=await eventually(async()=>{
            const latest=(await b.get('room',r)).match;
            return latest.people[0].controller==='human'&&!latest.people[0].disconnected_at&&latest;
          },8500);
          restored=Date.now()-start-takeover;
          await send(b,active,{type:'move',move:active.state.legal[0]});
          const home=(await a.get('room',r)).match;
          assert.equal(home.state.turn,home.me);
          await send(a,home,{type:'move',move:home.state.legal[0]});
          const updated=(await b.get('room',r)).match;
          assert.equal(updated.log[0].source,'player');
          assert.equal(updated.version,3);
          await send(b,updated,{type:'resign'});
          await a.post('close',r);
        } finally {back.close();}
        return {takeover,restored};
      }
      await delay(900);
    }
  }finally{ws.off('match',save);}
}

try{
  const game=await open('chess',[a,b]);
  const times=await observe(game,false);
  console.log('Đạt • ngắt kết nối, máy đi thay sau '+times.takeover+' ms, trả quyền sau '+times.restored+' ms, hai bên tiếp tục ván.');
  const trio=await open('sac',[a,b,c]);
  const m=(await a.get('room',trio)).match;
  await a.post('leave',trio,409);
  await send(a,m,{type:'resign'});
  await a.post('leave',trio);
  assert.equal((await a.get('pulse')).room,null);
  await a.get('room',trio,403);
  const mid=await b.get('room',trio);
  assert.equal(mid.host_id,b.user.id);
  assert.equal(mid.match.state.turn,1);
  assert.equal(mid.match.state.counts[0],0);
  await send(a,mid.match,{type:'draw'},409);
  const elsewhere=await a.post('quick',{game:'chess',solo:true});
  await send(b,mid.match,{type:'resign'});
  const result=await a.get('replay',{id:m.id,seq:2});
  assert.deepEqual(result.people.map(p=>p.outcome),['loss','loss','win']);
  assert.equal((await a.get('pulse')).room.id,elsewhere.id);
  await b.post('close',trio);
  await send(a,(await a.get('room',elsewhere)).match,{type:'resign'});
  await a.post('close',elsewhere);
  console.log('Đạt • rời sau khi bị loại, chuyển chủ, ngồi bàn mới trong khi bàn cũ kết thúc, bảo toàn lịch sử.');
  const q={game:'chess',capacity:2};
  await a.post('ranked',q);
  await a.post('cancel');
  assert.equal((await a.get('pulse')).queued,null);
  assert.equal((await a.post('ranked',q)).id,null);
  const ranked=await b.post('ranked',q);
  const rank=(await a.get('room',ranked)).match;
  const lost=await observe(ranked,true);
  const out=await b.get('summary',{id:rank.id});
  assert.equal(out.reason,'Mất kết nối quá hạn');
  assert.equal(out.people.find(p=>p.user_id===a.user.id).elo_after,1184);
  assert.equal(out.people.find(p=>p.user_id===b.user.id).elo_after,1216);
  assert((await b.get('profile',{id:b.user.id})).badges.length>0);
  console.log('Đạt • hủy hàng chờ, ván hạng không dùng máy, sau '+lost+' ms xử thua đúng người, cộng trừ Elo và mở huy hiệu.');
}finally{ws.close();}
