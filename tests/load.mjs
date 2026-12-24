// Đo trên QA thật. Không sửa cấu hình tốc độ, không bỏ qua xác thực hay gọi thẳng máy luật.
import {connectSignals,expectSignal,closeSignals} from './signals.mjs';
import { Client,base,delay } from './client.mjs';
import { mkdirSync, writeFileSync } from 'node:fs';
import { performance, monitorEventLoopDelay } from 'node:perf_hooks';
import { randomUUID, randomInt } from 'node:crypto';
import { cpus, totalmem, freemem, release } from 'node:os';
import assert from 'node:assert/strict';

const smoke=process.argv.includes('--smoke');
const duration=smoke?25000:600000;
const mixed=process.argv.includes('--mixed');
// Vẫn 35 bàn và 100 phiên. Hai bàn Đảo Ngọc dùng đủ sáu ghế.
const sizes={chess:2,sac:4,ludo:4,pho:4,'cau-may':2,'dao-ngoc':6};
const games=Object.keys(sizes);
const copies=[12,4,4,3,10,2];
const plan=smoke?games:games.flatMap((g,k)=>Array(copies[k]).fill(g));
const tables=plan.map((game,index)=>({game,index,n:sizes[game],players:[],actions:0,completed:0}));
const seats=tables.reduce((a,t)=>a+t.n,0);
const clients=[],failures=[],measurements={},sampleLog=[],details=[];
const signalErrors=[],availableMiB=[];
let begin=0,end=0,measure=false,abort=false,checkedHands=0,renewals=0,minimum=seats;
const time=()=>performance.now();
const round=n=>Math.round(n*100)/100;
const percentile=(sorted,p)=>round(sorted[Math.max(0,Math.ceil(p*sorted.length)-1)]||0);
function stats(array=[]){
 const a=[...array].sort((x,y)=>x-y);
 return {n:a.length,p50:percentile(a,.5),p95:percentile(a,.95),p99:percentile(a,.99),max:round(a.at(-1)||0),under500:a.filter(n=>n<500).length};
}
function record(key,elapsed){(measurements[key]??=[]).push(elapsed)}
async function clock(key,fn){
 const t=time(),inTest=measure&&t<end;
 const data=await fn();
 if(inTest)record(key,time()-t);
 return data;
}
function fail(context,e){
 if(failures.length<50)failures.push({context,elapsed:Math.floor(time()-begin),error:String(e.message||e).slice(0,220),cause:e.cause?.code??e.code??null});
 console.error(context,String(e.message||e).slice(0,220),e.cause?.code??e.code??'');
 abort=true;
}
async function batched(arr,size,fn){
 for(let k=0;k<arr.length;k+=size)await Promise.all(arr.slice(k,k+size).map((x,i)=>fn(x,k+i)));
}
const renewalLog=[];
function track(p){
 return connectSignals(p,reason=>{
   if(measure)fail('Mất WebSocket ngoài dự kiến ở bàn '+p.table.index,reason);
 });
}
async function refreshSocket(p){
 const started=Math.floor(time()-begin);
 const pending=await track(p);
 renewals++;
 renewalLog.push({table:p.table.index,seat:p.table.players.indexOf(p)+1,started,connected:Math.floor(time()-begin),pending});
}
async function view(t){
 const snapshots=await Promise.all(t.players.map(p=>clock('room',()=>p.get('room',t.room))));
 t.snapshots=snapshots.map(r=>r.match);
 const m=t.snapshots[0];
 for(const [i,q] of t.snapshots.entries()){
   assert(q&&q.id===m.id&&q.version===m.version&&q.me===i&&q.state.turn===m.state.turn,'Lệch trạng thái giữa các ghế');
   assert.equal(q.people[i].user_id,t.players[i].user.id);
   if(t.game==='cau-may'||t.game==='dao-ngoc')assert.deepEqual(q.state,m.state);
   if(t.game==='sac'){
     assert(!('deck' in q.state||'hands' in q.state||'discard' in q.state),'Lộ dữ liệu bài');
     assert.equal(q.state.hand.length,q.state.counts[i]);
     if(q.state.turn!==i)assert.equal(q.state.legal.length,0);
     if(measure)checkedHands++;
   }
 }
}
async function prepare(t){
 const [a,...others]=t.players;
 t.room=await a.post('quick',{game:t.game,capacity:t.n});
 const room=await a.get('room',t.room);
 assert.equal(room.host_id,a.user.id,'QA cần trống các phòng chờ công khai trước khi đo');
 assert.equal(room.seats.length,1);
 t.owned=true;
 for(const p of others){
   const res=await p.post('join',{code:room.code});
   assert.equal(res.id,t.room.id);
   await p.post('ready',{...t.room,ready:true});
 }
}
async function start(t,again=false){
 if(again)await Promise.all(t.players.slice(1).map(p=>clock('ready',()=>p.post('ready',{...t.room,ready:true}))));
 await clock('start',()=>t.players[0].post('start',t.room));
 await view(t);
}
function strategy(game,s){
 const i=s.turn;
 if(game==='chess'){
    const moves=s.legal;
    const captures=moves.filter(m=>s.board[(8-Number(m[3]))*8+m.charCodeAt(2)-97]!=='.');
    const pick=captures.length?captures:moves;
    return {type:'move',move:pick[randomInt(pick.length)]};
 }
 if(game==='sac'){
    if(!s.legal.length)return {type:'draw'};
    const index=s.legal[0];
    const suits=['b','r','g','y'].sort((a,b)=>s.hand.filter(c=>c.startsWith(b)).length-s.hand.filter(c=>c.startsWith(a)).length);
    return {type:'card',index,declare:true,suit:suits[0]};
 }
 if(game==='ludo'){
    if(!s.die)return {type:'roll'};
    const target=Object.keys(s.legal).sort((a,b)=>s.legal[b]-s.legal[a])[0];
    return {type:'horse',horse:Number(target)};
 }
 if(game==='cau-may'){
    const moves=Object.keys(s.legal);
    return {type:'bridge',cell:Number(moves[randomInt(moves.length)])};
 }
 if(game==='dao-ngoc'){
    if(s.cargo[i]>=6 && randomInt(3)!==0)return {type:'bank'};
    return {type:'dive',reef:randomInt(3)};
 }
 if(s.phase==='roll')return {type:'roll'};
 if(s.phase==='buy'&&s.coins[i]>s.map[s.pos[i]].cost+140)return {type:'buy'};
 if(s.phase==='debt')return {type:'sell',lot:s.owner.indexOf(i)};
 if(s.phase==='manage'&&!s.actions&&s.coins[i]>610){
    const lot=s.owner.findIndex((o,k)=>o===i&&s.level[k]<3);
    if(lot>=0)return {type:'build',lot};
 }
 return {type:'end'};
}
async function result(t,m,version){
 const [summary,replay]=await Promise.all([t.players[0].get('summary',{id:m.id}),t.players.at(-1).get('replay',{id:m.id,seq:version})]);
 assert.equal(summary.state,'finished');assert.equal(summary.version,version);
 assert.equal(replay.seq,summary.version);assert.equal(summary.people.length,t.n);
 assert.ok(summary.people.every(p=>['win','draw','loss'].includes(p.outcome)));
 if(t.game==='sac')assert(!('hands' in replay.snapshot||'deck' in replay.snapshot));
}
async function cycle(t){
 const i=t.snapshots[0].state.turn;
 const m=t.snapshots[i],action=strategy(t.game,m.state),actor=t.players[i];
 for(const p of t.players)expectSignal(p,t.room.id,m.id,m.version+1);
 const before=time();
 const r=await actor.post('play',{match:m.id,version:m.version,command:randomUUID(),action});
 const ack=time()-before;
 assert.equal(r.version,m.version+1);
 record('play',ack);record('play.'+t.game,ack);t.actions++;
 while(t.players.some(p=>!p.expect.arrived)){
  if(time()-before>4500){
    const missing=t.players.flatMap((p,i)=>p.expect.arrived?[]:[i+1]);
    signalErrors.push({table:t.index,match:m.id,version:r.version,reason:'missing',ackMs:round(ack),missing});
    throw Error('Quá hạn tín hiệu cho ván '+m.id+' lượt '+r.version+' ghế '+missing.join(','));
  }
  await delay(4);
 }
 const signal=Math.max(...t.players.map(p=>p.expect.arrived))-before;
 const mismatch=t.players.flatMap((p,i)=>p.expect.finished===r.finished?[]:[i+1]);
 if(signal>4500||mismatch.length){
   const reason=signal>4500?'late':'status';
   signalErrors.push({table:t.index,match:m.id,version:r.version,reason,ackMs:round(ack),
     signalMs:round(signal),mismatch,finished:!!r.finished});
   throw Error((reason==='late'?'Tín hiệu quá 4,5 giây':'Sai trạng thái kết thúc')+
     ' ở ván '+m.id+' lượt '+r.version+' · '+round(signal)+' ms · ghế sai trạng thái '+mismatch.length);
 }
 record('lastSignal',signal);
 if(!r.finished)await view(t);
 else {
   await result(t,m,r.version);
   t.completed++;
 }
 const seen=time()-before;
 record('everyoneRead',seen);
 details.push([Math.floor(before-begin),t.index,m.id,r.version,action.type,round(ack),round(signal),round(seen)]);
 if(r.finished&&time()<end&&!abort)await start(t,true);
 if(t.actions%19===0 && time()<end && !abort){
   const body='Chúc cả bàn chơi vui · '+t.actions;
   await clock('message',()=>actor.post('message',{room:t.room.id,body}));
   const history=await Promise.all(t.players.map(p=>clock('messages',()=>p.get('messages',{room:t.room.id}))));
   assert(history.every(h=>h.items.at(-1).body===body));
 }
}
async function loop(t){
 await delay(t.index*43);
 while(time()<end&&!abort){
   const startMs=time();
   await cycle(t);
   await delay(Math.max(0,Math.min(end-time(),startMs+1700+randomInt(601)-time())));
 }
}
async function heartbeat(p,i){
 await delay(25*i);
 while(!abort&&time()<end){
    const r=await clock('pulse',()=>p.get('pulse'));
    assert.equal(r.room?.id,p.table.room.id);
    await clock('poll',()=>p.get('room',p.table.room));
    if(time()>begin+duration/2&&i%10===0&&!p.renewed){
       p.renewed=true;await refreshSocket(p);
    }
    await delay(Math.max(0,Math.min(6500,end-time())));
 }
}
async function cleanup(t){
 if(!t.owned)return;
 const host=t.players[0];
 // Hai phần kết thúc tách bạch. Đầu hàng và đóng các phòng QA sau khi dừng đồng hồ không tính vào tốc độ.
 for(let i=0;i<=t.n;i++){
    const {match:m}=await host.get('room',t.room);
    if(!m)break;
    const p=t.players[m.state.turn];
    const r=await p.post('play',{match:m.id,version:m.version,command:randomUUID(),action:{type:'resign'}});
    if(r.finished){await result(t,m,r.version);break;}
 }
 await host.post('close',t.room);
 assert.equal((await host.get('pulse')).room,null);
}
const since=new Date().toISOString();
let started='';
const folder='output/load/'+(smoke?'smoke-':'full-')+since.replace(/[:.]/g,'-');
mkdirSync(folder,{recursive:true});
let meter,setupPulse,elapsed=0,stopped='';
const lag=monitorEventLoopDelay({resolution:20});
let testLoop=null;
try{
 // Mỗi bộ cookie, vé Socket.IO, tài khoản và ghế đều độc lập.
 for(const t of tables)for(let i=0;i<t.n;i++){
   const p=new Client();p.table=t;t.players.push(p);clients.push(p);
 }
 await batched(clients,8,async (p,i)=>{
   await p.open(mixed&&i%10===0?'member':'guest');
   await track(p);
 });
 assert.equal(new Set(clients.map(p=>p.user.id)).size,seats);
 setupPulse=setInterval(()=>batched(clients,10,p=>p.get('pulse')).catch(e=>fail('Duy trì khi chuẩn bị',e)),6000);
 await batched(clients,10,p=>p.get('pulse'));
 // Mỗi trò chuẩn bị lần lượt để không ghép nhầm sang một phòng khác đang hoàn thiện.
 await Promise.all(games.map(async g=>{for(const t of tables.filter(t=>t.game===g))await prepare(t);}));
 await batched(clients,12,p=>p.get('pulse'));
 await batched(tables,7,t=>start(t));
 clearInterval(setupPulse);
 assert(!abort&&clients.every(p=>p.ws.connected));
 assert.equal(new Set(tables.map(t=>t.room.id)).size,tables.length);
 lag.enable();
 begin=time();started=new Date().toISOString();end=begin+duration;measure=true;
 console.log('Bắt đầu',new Date().toISOString(),seats,'phiên',tables.length,'phòng',duration/1000,'giây');
 meter=setInterval(()=>{
   const alive=clients.filter(p=>p.ws.connected).length;
   minimum=Math.min(minimum,alive);
   sampleLog.push([Math.floor(time()-begin),alive,details.length]);
   availableMiB.push(Math.round(freemem()/2**20));
   if(sampleLog.length%30===0)console.log(sampleLog.at(-1),'p95',stats(measurements.play).p95);
 },1000);
 await Promise.all([...tables.map(t=>loop(t).catch(e=>fail('Bàn '+t.index,e))),...clients.map((p,i)=>heartbeat(p,i).catch(e=>fail('Phiên '+i,e)))]);
 // Bảo đảm đủ khoảng đo dù bộ hẹn giờ của hệ điều hành thức sớm.
 if(!abort&&time()<end)await delay(Math.ceil(end-time())+2);
 elapsed=Math.floor(time()-begin);stopped=new Date().toISOString();
 measure=false;
 assert(clients.every(p=>p.ws.connected),'Thiếu kết nối tại thời điểm kết thúc');
} catch(e){fail('Khởi tạo hoặc đo',e);}
finally{
 clearInterval(setupPulse);clearInterval(meter);measure=false;
 lag.disable();
 // Độ trễ vòng lặp của máy phát tải được báo riêng. Không trừ khỏi thời gian xác nhận lệnh.
 if(lag.count>0)testLoop={resolutionMs:20,p95Ms:round(lag.percentile(95)/1e6),maxMs:round(lag.max/1e6)};
 await batched(tables,5,async t=>{try{await cleanup(t)}catch(e){fail('Đóng bàn '+t.index,e)}});
 for(const p of clients)closeSignals(p);
}
const metrics=Object.fromEntries(Object.entries(measurements).map(([k,a])=>[k,stats(a)]));
const ok=!failures.length&&minimum===seats&&elapsed>=duration&&tables.every(t=>t.actions>0)&&metrics.play.p95<500&&checkedHands>0
 &&details.length===metrics.play.n&&metrics.lastSignal.n===metrics.play.n&&metrics.everyoneRead.n===metrics.play.n
 &&renewals===Math.ceil(seats/10)&&sampleLog.length>=Math.floor(duration/1000*.95);
const members=clients.filter(p=>p.user?.role==='member').length;
const guests=clients.filter(p=>p.user?.role==='guest').length;
const report={ok,smoke,members,guests,target:base,createdAt:since,started,stopped,durationMs:elapsed,seats,minimum,renewals,renewalLog,checkedHands,errors:failures,
 runtime:{os:release(),node:process.version,cpu:cpus()[0].model,threads:cpus().length,ramGiB:round(totalmem()/2**30)},
 tables:tables.map(({game,actions,completed})=>({game,actions,completed})),metrics,sampleLog,testLoop,signalErrors,availableMiB};
writeFileSync(folder+'/report.json',JSON.stringify(report,null,2));
writeFileSync(folder+'/commands.csv',['ms,table,match,version,action,ackMs,signalMs,allReadMs',...details.map(r=>r.join(','))].join('\n'));
console.log(folder,JSON.stringify({ok,elapsed,minimum,renewals,checkedHands,failures:failures.length,metrics}));
if(!ok)process.exitCode=1;
