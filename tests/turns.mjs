// Đo trực tiếp hạn chót do máy chủ trả về, không dựa vào giờ trên máy khách.
import assert from 'node:assert/strict';
import {Client,delay,suffix,eventually,dir} from './client.mjs';
import {execFileSync} from 'node:child_process';
import {existsSync} from 'node:fs';
import {resolve} from 'node:path';
const [a,b]=await Promise.all(['member','guest'].map(r=>new Client().open(r)));
const play=(p,m,action)=>p.post('play',{match:m.id,version:m.version,action,command:crypto.randomUUID()});
const failures=[];
function check(value,name){
 console.log((value?'Đạt':'Lỗi')+' • '+name);
 if(!value)failures.push(name);
}
async function pair(game,run){
 const name='QA-clock-'+suffix();
 const room=await a.post('create',{game,capacity:2,name,seconds:15,access:'pin',pin:'004822'});
 const {code}=await a.get('room',room);
 await b.post('join',{code,pin:'004822'});
 await b.post('ready',{...room,ready:true});
 await a.post('start',room);
 const read=async()=>(await a.get('room',room)).match;
 // Lệnh đầu qua PHP CLI cho kết quả xác định. Các lệnh sau vẫn đi qua HTTP.
 function rollSix(m){
   const php=existsSync('.local/php/php.exe')?resolve('.local/php/php.exe'):'php';
   const result=execFileSync(php,['tests/first_roll.php'],{
     input:JSON.stringify({user:a.user.id,match:m.id,room:name}),encoding:'utf8',windowsHide:true,
     env:{...process.env,BANHOI_DATA:resolve(dir)}
   });
   assert.equal(JSON.parse(result).version,1);
 }
 try{await run(read,rollSix)}
 finally{
   const last=await read();
   if(last)await play(a,last,{type:'resign'});
   await a.post('close',room);
 }
}
await pair('pho',async (read,rollSix)=>{
 const start=await read();
 await delay(550);
 rollSix(start);
 const after=await read();
 assert.equal(after.state.turn,0);
 check(start.deadline===after.deadline,'Phố hội giữ hạn khi tung, chênh '+(after.deadline-start.deadline)+' ms');
 assert.deepEqual(after.state.dice,[6,6]);
 assert.equal(after.state.phase,'buy');
 await delay(110);
 await play(a,after,{type:'buy'});
 const bought=await read(),lot=bought.state.pos[0];
 check(bought.deadline===start.deadline,'Mua đất không cộng thêm giờ');
 await play(a,bought,{type:'build',lot});
 const built=await read();
 check(built.deadline===start.deadline,'Xây tầng không cộng thêm giờ');
 await play(a,built,{type:'sell',lot});
 check((await read()).deadline===start.deadline,'Bán tầng không cộng thêm giờ');
 await play(a,await read(),{type:'end'});
 const next=await read();
 check(next.deadline>start.deadline&&next.state.turn===1,'Người kế có đồng hồ mới');
});
await pair('ludo',async (read,rollSix)=>{
 const m=await read();
 await delay(100);
 rollSix(m);
 const after=await read();
 assert.equal(after.state.die,6);
 check(m.deadline===after.deadline,'Cá ngựa giữ hạn khi chọn quân, chênh '+(after.deadline-m.deadline)+' ms');
 await delay(75);
 await play(a,after,{type:'horse',horse:0});
 const extra=await read();
 check(extra.deadline>after.deadline&&extra.state.turn===m.state.turn,'Thêm lượt sau khi đổ sáu có đồng hồ mới');
});
await pair('ludo',async (read,rollSix)=>{
 const start=await read();
 await delay(4500);
 rollSix(start);
 await delay(3000);
 await Promise.all([a.get('pulse'),b.get('pulse')]);
 const extra=await eventually(async()=>{
   const m=await read();
   return m.version===2&&m;
 },11000);
 check(extra.log[0].source==='timer'&&extra.log[0].action==='horse'&&extra.state.turn===0
   &&extra.state.horses[0].includes(0)&&extra.deadline>start.deadline,'Hết giờ chọn ngựa, máy xuất quân rồi trả lượt thưởng');
});
await pair('chess',async read=>{
 const start=await read();
 await delay(180);await play(a,start,{type:'offer'});
 const offered=await read();
 await delay(120);await play(b,offered,{type:'decline'});
 const after=await read();
 check(start.deadline===after.deadline&&offered.deadline===start.deadline&&after.state.clocks[0]<start.state.clocks[0]&&after.state.clocks[1]===start.state.clocks[1],'Xin và từ chối hòa không dừng đồng hồ');
});
await pair('pho',async read=>{
 await delay(7500);
 await Promise.all([a.get('pulse'),b.get('pulse')]);
 const next=await eventually(async()=>{const m=await read();return m.state.turn===1&&m},11000);
 check(next.log.length===2&&next.log.every(e=>e.source==='timer')&&next.log[0].action==='end'&&next.log[1].action==='roll','Phố hội tự tung và khép lượt hết giờ, không chờ thêm lượt thứ hai');
});
assert.deepEqual(failures,[]);
