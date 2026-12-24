// Chỉ chạy tại QA. Đo bàn người chơi trong khi máy cờ khác đang nạp.
import {Client,delay,eventually} from './client.mjs';
import {strict as assert} from 'node:assert';
import {writeFileSync,mkdirSync} from 'node:fs';
const slow=process.argv.includes('--slow');
const [user,host,guest]=await Promise.all([1,2,3].map(()=>new Client().open()));
const solo=await user.post('quick',{game:'chess',capacity:2,seconds:15,solo:true});
const pair=await host.post('quick',{game:'chess',capacity:2,seconds:90});
const {code,host_id}=await host.get('room',pair);
assert.equal(host_id,host.user.id);
const send=(p,m,action)=>p.post('play',{match:m.id,version:m.version,action,command:crypto.randomUUID()});
const notices=[],times=[];
const sock=await guest.socket(ws=>ws.on('match',e=>notices.push({...e,time:performance.now()})));
try{
 await guest.post('join',{code});
 await guest.post('ready',{...pair,ready:true});
 await host.post('start',pair);
 const read=async()=> (await user.get('room',solo)).match;
 const first=await read(),start=performance.now();
 await send(user,first,{type:'move',move:'e2e4'});
 const result=await Promise.allSettled([
  (async()=>{
   await delay(1300);
   for(const [k,move] of ['e2e4','e7e5','g1f3','b8c6','f1b5','a7a6','b5a4','g8f6','e1g1','f8e7'].entries()){
    const active=k%2?guest:host;
    const {match}=await active.get('room',pair);
    assert.equal(match.version,k);
    const t=performance.now();
    await send(active,match,{type:'move',move});
    const notice=await eventually(()=>notices.find(n=>n.match===match.id&&n.version===k+1),2000);
    times.push(Math.ceil(notice.time-t));
    if(k<9)await delay(610);
   }
  })(),
  (async()=>{
    const m=await eventually(async()=>{const m=await read();return m?.version===2&&m},6800);
    return {engine:m.state.lastBotEngine,ms:Math.ceil(performance.now()-start)};
  })()]);
 for(const item of result)if(item.status==='rejected')throw item.reason;
 const initial=result[1].value;
 const m=await read(),t=performance.now();
 await send(user,m,{type:'move',move:m.state.legal[0]});
 const next=await eventually(async()=>{const m=await read();return m?.version===4&&m},6400);
 const second={engine:next.state.lastBotEngine,ms:Math.ceil(performance.now()-t)};
 const info={initial,second,signals:times,slow};
 console.log(JSON.stringify(info));
 assert.equal(times.length,10);
 assert(Math.max(...times)<1300);
 assert(initial.ms<6700&&second.ms<6200);
 if(slow)assert.equal(initial.engine,'php');
 else assert(['php','stockfish'].includes(initial.engine));
 assert.equal(second.engine,(await user.get('boot')).stockfish?'stockfish':'php');
 mkdirSync('output/strength',{recursive:true});
 writeFileSync('output/strength/'+(slow?'cold':'normal')+'.json',JSON.stringify(info,null,2));
 console.log('Đạt • bàn người nhận đủ 10 lượt trong lúc nạp máy. Cả hai nước máy đều hợp lệ.');
}finally{
 sock.disconnect();
 for (const [c,r] of [[host,pair],[user,solo]]){
  const {match}=await c.get('room',r);
  if(match)await send(c,match,{type:'resign'});
  await c.post('close',r);
 }
}
