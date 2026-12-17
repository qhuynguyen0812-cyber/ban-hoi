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

// Khi phòng còn nhiều ghế, máy phải ngồi đúng ghế chủ đã chọn.
const fixed=await a.post('create',{...options,game:'sac',capacity:4,rules:{hand:6},spectators:false});
try{
  await a.post('invite',{...fixed,watch:true},409);
  await a.post('invite',{...fixed,watch:'false'},422);
  await a.post('bot',{...fixed,seat:5},422);
  await a.post('bot',{...fixed,seat:4});
  await a.post('bot',{...fixed,seat:4},409);
  assert.deepEqual((await a.get('room',fixed)).seats.map(p=>p.seat_no),[1,4]);
  await a.post('bot',fixed);
  assert.deepEqual((await a.get('room',fixed)).seats.map(p=>p.seat_no),[1,2,4]);
  await a.post('bot',{...fixed,seat:3});
  await a.post('invite',fixed,409);
  console.log('Đạt • chọn ghế máy, từ chối ghế bận hoặc ngoài sức chứa và chặn mời khi đã đủ người, không nhận khán giả.');
}finally{await a.post('close',fixed);}

// Vé xem không thể trở thành vé chơi khi phòng riêng vừa trống ghế.
{
 const privateTable=await a.post('create',options);
 try{
   const {code}=await a.get('room',privateTable);
   const playTicket=(await a.post('invite',privateTable)).url.split('/').pop();
   await a.post('bot',{...privateTable,seat:2});
   await a.post('invite',{...privateTable,watch:false},409);
   const viewerUrl=(await a.post('invite',privateTable)).url;
   assert(viewerUrl.includes('#invite/'+code+'/watch/'));
   const token=viewerUrl.split('/').pop();
   await a.post('kick',{...privateTable,seat:2});
   const stillWatching=(await a.post('invite',{...privateTable,watch:true})).url;
   assert(stillWatching.includes('#invite/'+code+'/watch/'));
   await d.post('join',{code,token:stillWatching.split('/').pop()},403);
   await d.post('join',{code,token},403);
   await d.post('watch',{code,token});
   assert((await d.get('room',privateTable)).watching);
   await d.post('leave',privateTable);
   await c.post('watch',{code,token},403);
   await b.post('watch',{code,token:playTicket});
   assert((await b.get('room',privateTable)).watching);
   assert.equal((await a.get('room',privateTable)).seats.length,1);
   console.log('Đạt • vé xem chỉ dùng một lần để xem, kể cả khi có ghế trống. Người được mời chơi có thể chọn xem.');
 }finally{await a.post('close',privateTable);}
}

// Danh mục trộn cột mã ASCII với tên hiển thị utf8mb4. Thử cả giao diện tìm chung và quản trị.
const reader=await new Client().open('anon');
const admin=await new Client().open('admin');
const mark=suffix().replaceAll('0','x');
const title='Cà phê Mùa Hạ '+mark;
const nickname='Đỗ Hồng Ánh '+mark;
await a.post('profile.save',{name:nickname,avatar:'fox',experience:'regular',favorites:['ludo']});
const opened=await a.post('create',{game:'ludo',name:title,capacity:3,access:'public'});
const inRoom=async args=>(await reader.get('rooms',args)).items.some(x=>x.id===opened.id);
try {
 const room=await a.get('room',opened);
 const code=room.code;
 assert.equal(room.seats.length,1);
 for (const q of [title,title.toLocaleLowerCase('vi'),'Cờ cá ngựa',code]){
   assert(await inRoom({q,game:'ludo',players:3,state:'waiting',free:2}));
   assert((await reader.get('search',{q})).rooms.items.some(x=>x.id===opened.id));
 }
 assert((await reader.get('search',{q:'Cờ cá ngựa'})).games.some(g=>g.slug==='ludo'));
 for(const q of [nickname,a.user.username]){
   const people=(await reader.get('search',{q})).people.items;
   assert(people.some(x=>x.id===a.user.id));
   assert((await admin.get('admin',{type:'users',q})).items.some(x=>x.id===a.user.id));
 }
 for(const q of [title,code,'Cờ cá ngựa']){
    assert((await admin.get('admin',{type:'rooms',q})).items.some(x=>x.id===opened.id));
 }
 for(const q of ['0','%','_','!','🎲','Bàn Đẹp','Phố hội']){
   await reader.get('search',{q});
   if(['0','%','_','!'].includes(q)&&!title.includes(q))assert(!(await inRoom({q})));
 }
 for(const op of ['rooms','ranking'])await reader.get(op,{game:'Cờ vua'},422);
 await a.get('history',{game:'Trò'},422);
 await d.post('quick',{game:'Cờ vua'},422);
 await a.post('profile.save',{name:nickname,avatar:'fox',favorites:['Cờ cá ngựa']},422);
 for (const free of ['0','-1',6,'ba'])await reader.get('rooms',{free},422);
 // PHP empty('0') là true. Dữ liệu có giá trị 0 vẫn phải được kiểm tra.
 for(const key of ['players','state','access'])await reader.get('rooms',{[key]:'0'},422);
 assert(!(await inRoom({q:title,game:'0'})));
 assert(await inRoom({q:title,game:'',players:'',free:'',access:'',state:''}));
 assert(!(await inRoom({q:title,players:2})));
 assert(!(await inRoom({q:title,free:1})));
 await Promise.all([b.post('join',{code}),b.post('join',{code})]);
 assert.equal((await a.get('room',opened)).seats.length,2);
 assert(await inRoom({q:title,free:1}));
 await b.post('ready',{...opened,ready:true});
 await a.post('start',opened);
 assert(await inRoom({q:title,state:'playing'}));
 assert(!(await inRoom({q:title,free:1})));
 await c.post('join',{code},409);
} finally {
 await admin.post('admin',{do:'close',id:opened.id,reason:'Kết thúc phép thử tìm và lọc bàn'});
}
assert(!(await inRoom({q:title})));
console.log('Đạt • tìm tiếng Việt, mã sáu số, quản trị, ký tự đặc biệt, lọc ghế trống, phân biệt 0 với ô trống, vào trùng và chặn vào bàn đang chơi.');

// Tạo 11 phòng bằng các tổ hợp sức chứa và thời gian lượt khác nhau.
// Kiểm tra hai trang qua API công khai, cả hai đầu của khoảng 1–5 chỗ.
const groups=[];
const filters={game:'sac',state:'waiting',access:'public',q:'Sắc màu'};
assert.equal((await reader.get('rooms',filters)).total,0,'Cần QA trống các bàn Sắc màu đang chờ');
try {
 for(let i=0;i<11;i++){
   const p=await new Client().open();
   const capacity=2+(i%5),seconds=[15,30,60][Math.floor(i/5)];
   const {id}=await p.post('quick',{game:'sac',capacity,seconds});
   const opened=await p.get('room',{id});
   assert.equal(opened.host_id,p.user.id);
   groups.push({p,id,capacity,code:opened.code});
 }
 const ids=list=>list.map(x=>x.id);
 // Chỉ năm bàn gần nhất xuất hiện ở trang chủ, thẻ trò phải đếm đủ 11.
 const home=await reader.get('home');
 assert.equal(home.games.find(g=>g.slug==='sac').rooms,11);
 assert.equal(home.stats.waiting,home.games.reduce((sum,g)=>sum+g.rooms,0));
 assert.deepEqual(ids(home.rooms),ids(groups).reverse().slice(0,5));
 const rows=[];
 for(const [page,count] of [[1,10],[2,1],[3,0]]){
   const r=await reader.get('rooms',{...filters,page});
   assert.equal(r.total,11);
   assert.equal(r.items.length,count);
   rows.push(...r.items);
 }
 assert.deepEqual(ids(rows),ids([...groups].reverse()));
 for(let free=1;free<=5;free++){
   const visible=await reader.get('rooms',{...filters,free});
   assert.deepEqual(ids(visible.items),ids(groups.filter(x=>x.capacity===free+1).reverse()));
 }
 const target=groups.find(x=>x.capacity===6);
 await d.post('join',{code:target.code});
 const four=await reader.get('rooms',{...filters,free:4,players:6});
 assert.deepEqual(ids(four.items),[target.id]);
 assert.equal(four.items[0].occupied,2);
 await d.post('leave',{id:target.id});
 assert.equal((await reader.get('rooms',{...filters,free:4,players:6})).total,0);
 console.log('Đạt • 11 bàn trên hai trang, kiểm tra đủ 1–5 chỗ trống, bàn 6 ghế cập nhật khi vào và rời.');
}finally{
 for(const {p,id} of groups)await p.post('close',{id});
}

// Thay đổi ghế cuối ngay trong lúc bốn phiên đang đọc trang chủ.
// Mỗi phiên có thể thấy trước hoặc sau thay đổi, nhưng thẻ và danh sách phải khớp nhau.
{
 const [creator,joiner,...visitors]=await Promise.all(['guest','guest','anon','anon','anon','anon'].map(role=>new Client().open(role)));
 assert.equal((await reader.get('rooms')).total,0,'Cần QA không có phòng khác để kiểm tra số bàn');
 const created=await creator.post('quick',{game:'chess',capacity:2});
 const own=await creator.get('room',created);
 assert.equal(own.host_id,creator.user.id);
 const seen=[0,0];
 async function inspect(p,expected){
   const data=await p.get('home');
   const n=data.stats.waiting;
   assert(n===0||n===1);
   if(expected!==undefined)assert.equal(n,expected);
   assert.equal(data.games.find(g=>g.slug==='chess').rooms,n);
   assert.equal(data.rooms.length,n);
   if(n===1){
     assert.equal(data.rooms[0].id,created.id);
     assert.equal(data.rooms[0].occupied,1);
   }
   seen[n]++;
 }
 try{
   for(let i=0;i<12;i++){
     await Promise.all([joiner.post('join',{code:own.code}),...visitors.map(p=>inspect(p))]);
     await inspect(reader,0);
     await Promise.all([joiner.post('leave',created),...visitors.map(p=>inspect(p))]);
     await inspect(reader,1);
   }
 }finally{
   await creator.post('close',created);
 }
 assert.equal(seen[0]+seen[1],120);
 console.log('Đạt • 120 lần đọc trang chủ qua 12 chu kỳ vào và rời ghế cuối. Khớp '+seen[0]+' lần bàn đầy và '+seen[1]+' lần bàn mở.');
}
