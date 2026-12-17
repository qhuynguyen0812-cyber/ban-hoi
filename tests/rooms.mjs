import {Client, suffix} from './client.mjs';
import assert from 'node:assert/strict';
const [a,b,c,d]=await Promise.all(['member','guest','guest','guest'].map(r=>new Client().open(r)));
const options={name:'Thử bàn '+suffix(),game:'chess',capacity:2,access:'pin',pin:'001234',spectators:true,rules:{clock:300}};
await b.post('create',options,403);
let races=0;
for(let i=0;i<6;i++){
 const {id}=await a.post('create',options);
 const room=await a.get('room',{id});
 const code=room.code;
 assert(!('secret_hash' in room));
 assert.equal(room.rules.clock,300);
 if(i===0){await b.post('join',{code,pin:'000000'},403);await c.get('room',{id},403);}
 const results=await Promise.allSettled([b,c].map(x=>x.post('join',{code,pin:options.pin})));
 const winner=results.findIndex(r=>r.status==='fulfilled');
 assert(winner>=0);
 assert.match(String(results[1-winner].reason),/HTTP 409/);
 const seated=[b,c][winner];
 const other=[b,c][1-winner];
 assert.equal((await a.get('room',{id})).seats.length,2);
 if(i===0){
   await seated.post('kick',{id,seat:1},403);
   await seated.post('ready',{id,ready:true});
   const inv=await a.post('invite',{id});
   const token=inv.url.split('/').pop();
   await d.post('watch',{code,token});
   assert((await d.get('room',{id})).watching);
   await other.post('watch',{code,token},403);
   await d.post('bot',{id},403);
   await a.post('settings',{...options,id,spectators:false});
   await d.get('room',{id},403);
   assert.equal((await a.get('room',{id})).seats[1].ready,0);
 }
 await a.post('kick',{id,seat:2});
 await seated.get('room',{id},403);
 await a.post('close',{id});
 races++;
}
const quick={game:'pho',capacity:3,seconds:90};
const [r1,r2]=await Promise.all([b.post('quick',quick),c.post('quick',quick)]);
assert.equal(r1.id,r2.id);
const r=await b.get('room',r1);
const [host,guest]=r.host_id===b.user.id?[b,c]:[c,b];
await host.post('leave',r1);
assert.equal((await guest.get('room',r1)).host_id,guest.user.id);
await guest.post('bot',r1);
await guest.post('close',r1);
console.log('Đạt • '+races+'/6 tranh ghế cuối, mã 6 số, vé một lần, khán giả, phân quyền, đổi luật, chuyển chủ và ghép nhanh đồng thời.');
