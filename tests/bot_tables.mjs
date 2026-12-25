// Nhiều máy suy nghĩ cùng lúc, hủy hai ván trong lúc đang chờ.
// Chỉ tạo khách QA, không yêu cầu khóa hoặc đổi đồng hồ.
// Bàn thứ 13 dùng hai phiên người chơi để đo cả thời gian thông báo trong lúc máy bận.
import {Client,delay,eventually} from './client.mjs';
import {writeFileSync,mkdirSync} from 'node:fs';
import assert from 'node:assert/strict';
const clients=[], replies=[], human=[];
const host=await new Client().open('guest'), guest=await new Client().open('guest');
let pair, socket;
const events=[];
async function checkPair(){
   const game=(await host.get('room',pair)).match;
   assert(game.people.every(p=>p.controller==='human'));
   for(const [i,move] of ['f2f3','e7e5','g2g4','d8h4'].entries()){
      const player=i%2?guest:host;
      const begin=performance.now();
      const m=await play(player,{id:game.id,version:i},{type:'move',move});
      const ackMs=Math.ceil(performance.now()-begin);
      assert.equal(m.version,i+1);
      assert.equal(m.finished,i===3);
      const tick=await eventually(()=>events.find(e=>e.match===game.id && (m.finished?e.finished:e.version===m.version)),5000);
      human.push({version:m.version,ackMs,signalMs:Math.ceil(tick.arrived-begin)});
   }
   assert.equal((await guest.get('summary',{id:game.id})).reason,'Chiếu hết');
}
const start=Date.now();
const play=(c,m,action)=>c.post('play',{match:m.id,version:m.version,command:crypto.randomUUID(),action});
const all=async fn=>{
 const results=await Promise.allSettled(clients.map(fn));
 for(const item of results)if(item.status==='rejected')throw item.reason;
};
try{
 for(let i=0;i<12;i++)clients.push(await new Client().open('guest'));
 const stockfish=(await clients[0].get('boot')).stockfish;
 await all(async(c,i)=>{
    c.room=await c.post('quick',{game:'chess',solo:true,capacity:2,seconds:15});
    c.initial=(await c.get('room',c.room)).match;
    assert.equal(c.initial.state.botLevel,'expert');
 });
 assert.equal(new Set(clients.map(c=>c.initial.id)).size,clients.length);
 pair=await host.post('quick',{game:'chess',capacity:2,solo:false});
 const {code}=await host.get('room',pair);
 await guest.post('join',{code});
 await guest.post('ready',{...pair,ready:true});
 socket=await guest.socket(s=>s.on('match',e=>events.push({...e,arrived:performance.now()})));
 await host.post('start',pair);
 const begin=Date.now();
 const list=['e2e4','d2d4','c2c4','g1f3','b2b3','g2g3'];
 await all(async(c,i)=>{
    if(i<10)await play(c,c.initial,{type:'move',move:list[i%list.length]});
 });
 // Cho 10 bàn đầu bắt đầu tính. Hai bàn cuối sẽ đầu hàng ngay sau nước đầu,
 // không phụ thuộc vào tốc độ trả lời của máy hoặc thời gian nạp Stockfish.
 await delay(260);
 const outcome=await Promise.allSettled([checkPair(),all(async(c,i)=>{
    if(i>=10){
       const first=await play(c,c.initial,{type:'move',move:list[i%list.length]});
       assert.equal(first.version,1);
       const end=await play(c,{id:first.match,version:first.version},{type:'resign'});
       assert(end.finished);
       return;
    }
    const m=await eventually(async()=>{
       const v=(await c.get('room',c.room)).match;
       return v?.version===2&&v;
    },10500);
    assert.equal(m.state.turn,0);
    assert.equal(m.log[0].source,'bot');
    assert.equal(m.state.ply,2);
    assert.equal(m.state.board[list[i%list.length][2].charCodeAt(0)-97+(8-Number(list[i%list.length][3]))*8],list[i%list.length]==='g1f3'?'N':'P');
    assert(['php','stockfish'].includes(m.state.lastBotEngine));
    replies.push({table:i+1,ms:Date.now()-begin,engine:m.state.lastBotEngine});
 })]);
 for(const task of outcome)if(task.status==='rejected')throw task.reason;
 assert.equal(human.length,4);
 for(const c of clients.slice(-2)){
    const done=await c.get('summary',{id:c.initial.id});
    assert.equal(done.version,2);
    assert.equal(done.reason,'Đầu hàng');
 }
 const result={tables:clients.length,cancelled:2,stockfish,human,ms:Date.now()-start,replies:replies.sort((a,b)=>a.table-b.table)};
 assert.equal(replies.length,10);
 mkdirSync('output/strength',{recursive:true});
 writeFileSync('output/strength/tables.json',JSON.stringify(result,null,2));
 console.log('Đạt • 12 bàn cùng lúc, 2 ván đầu hàng vẫn kết thúc ở lệnh 2, 10 bàn còn lại nhận đúng lượt. Bàn người chơi nhận đủ 4 thông báo.',JSON.stringify(result));
}finally{
 socket?.disconnect();
 if(pair){
   const current=(await host.get('room',pair)).match;
   if(current)await play(host,current,{type:'resign'});
   await host.post('close',pair);
 }
 await all(async c=>{
   if(!c.room)return;
   const current=(await c.get('room',c.room)).match;
   if(current)await play(c,current,{type:'resign'});
   await c.post('close',c.room);
 });
}
