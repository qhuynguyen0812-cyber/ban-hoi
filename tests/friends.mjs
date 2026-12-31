// Kiểm tra khi đã mở đường dẫn chơi chung. Không ghi dữ liệu người dùng hay tạo ván.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import http from 'node:http';
import {io} from 'socket.io-client';
const read = name=>readFileSync('.local/friends-tools/'+name,'utf8').trim();
const run=read('current.txt');
assert.match(run,/^[a-f0-9]{32}$/);
const publicUrl=read('link.txt');
assert.match(publicUrl,/^https:\/\/[a-z0-9-]+\.[a-z0-9-]+\.ts\.net:8443\/$/);
const {host,origin}=new URL(publicUrl);
assert.equal(read(run+'/ready.txt'),origin);
const gateway=Number(read(run+'/port.txt'));
assert.ok(Number.isInteger(gateway)&&gateway>1024&&gateway<65536);

// Chỉ kiểm tra các tuyến bị giới hạn trên cổng nội bộ của chính hồ sơ này.
function check(path,extra={}){
  return new Promise((resolve,reject)=>{
    const req=http.get({host:'127.0.0.1',port:gateway,path,timeout:6000,
      headers:{host,'x-forwarded-proto':'https',...extra}},res=>{
      res.resume();
      res.on('end',()=>resolve(res.statusCode));
      res.on('error',reject);
    });
    req.on('timeout',()=>req.destroy(new Error('Quá hạn')));
    req.on('error',reject);
  });
}
assert.equal(await check('/'),200);
assert.equal(await check('/',{host:'localhost'}),403);
for(const path of ['/events','/health.php','/api.php?op=admin','/bin/','/.local/','/database/','/docs/','/src/']){
  assert.equal(await check(path),404,path);
}
console.log('Đạt kiểm tra phạm vi đường dẫn trên cổng chia sẻ.');
const signal=AbortSignal.timeout(35000);
const home=await fetch(publicUrl,{signal,redirect:'error'});
assert.equal(home.status,200);
assert.match(home.headers.get('content-security-policy')||'',/wss:\/\/[a-z0-9.-]+:8443/);
assert.match(await home.text(),/Bàn Hội/);
const api=await fetch(publicUrl+'api.php?op=boot',{signal,redirect:'error'});
assert.equal(api.status,200);
const {data}=await api.json();
assert.equal(data.user,null);
assert.deepEqual(data.providers,[]);
assert.equal(data.socket.origin,origin);
assert.equal(data.games.length,8);
for(const game of data.games)assert.equal(await check('/'+game.image_url),200,game.slug);
for(const file of ['islands.js','islands.css','archipelago.svg','ban-choi.pdf','ban-tuong.svg','box-co-tuong.webp','box-den-bien.webp','beacon.js','beacon.css','den-bien.svg','pieces.svg','pho-skyline.svg',...'card-back.svg cloudline.svg felt.svg jewels.svg paddock.svg panda-chat.svg pony.svg seasons.svg sky-tokens.svg voyages.svg walnut.svg'.split(' ')])assert.equal(await check('/assets/'+file),200,file);
const cookies=api.headers.getSetCookie();
assert.ok(cookies.length>0&&cookies.every(c=>/;\s*secure\b/i.test(c)&&/;\s*httponly\b/i.test(c)));
console.log('Đạt kiểm tra HTTPS, trang chủ, 8 trò chơi và cookie.');
const socket=io(origin,{autoConnect:false,forceNew:true,transports:['websocket'],extraHeaders:{Origin:origin},
  auth:{ticket:data.socket.ticket},reconnection:false,timeout:15000});
try{
  await new Promise((resolve,reject)=>{
    socket.once('connect',resolve);
    socket.once('connect_error',reject);
    socket.connect();
  });
  assert.equal(socket.io.engine.transport.name,'websocket');
  console.log('Đã kết nối trực tiếp qua WebSocket trên cùng tên miền.');
}finally{socket.disconnect();}
