// Cổng HTTPS cho nhóm bạn. Chỉ chuyển trang chơi, API và kết nối WebSocket.
// Đường hầm không trỏ thẳng vào Apache, MySQL hay cổng nhận sự kiện nội bộ.
import http from 'node:http';
import { createHash } from 'node:crypto';
import { isIP } from 'node:net';
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { join } from 'node:path';
import { setTimeout as pause } from 'node:timers/promises';

const run=process.argv[2];
if(!/^[a-f0-9]{32}$/.test(run))throw Error('Thiếu mã phiên chia sẻ.');
const path=join('.local','friends-tools',run);
const here=name=>join(path,name);
const loop='127.0.0.1', web=8815, realtime=8816;
const assets=new Set(
  'account.js admin.js app.js boards.js browse.js chess.svg hero.svg logo.svg ludo.svg motion.js people.css pho-skyline.svg pho.svg pieces.svg play.css room.js sac.svg share.png style.css ui.js'
  .split(' ').map(f=>'/assets/'+f)
);
const library=/^\/lib\/(?:icons\.svg|bootstrap\.min\.css|socket\.io\.min\.js|baloo-2-(?:latin|vietnamese)-wght-normal\.woff2|be-vietnam-pro-(?:latin|vietnamese)-[4567]00-normal\.woff2)$/;
const limits=new Map();
let origin='',host='',cookiePrefix='';
function withinLimit(req,kind){
  const v=req.headers['x-forwarded-for']?.split(',').at(-1)?.trim();
  const key=kind+':'+(isIP(v||'')?v:loop), now=Date.now();
  let entry=limits.get(key);
  if(!entry||entry.until<=now){
    if(!entry&&limits.size>=10000)return false;
    entry={until:now+10000,count:0};
    limits.set(key,entry);
  }
  return ++entry.count<=({view:450,post:145,socket:35})[kind];
}
setInterval(()=>{for(const [k,v] of limits)if(v.until<Date.now())limits.delete(k);},15000).unref();
const safety={'cache-control':'no-store','x-robots-tag':'noindex, nofollow, noarchive',
  'x-content-type-options':'nosniff','referrer-policy':'no-referrer','x-frame-options':'DENY'};
function reject(res,code){
  if(res.headersSent)return res.destroy();
  res.writeHead(code,{...safety,'content-type':'application/json; charset=utf-8'});
  res.end(JSON.stringify({error:code===429?'Vui lòng chờ vài giây rồi thử lại.':
    code===503?'Bàn Hội đang khởi động. Vui lòng tải lại sau ít giây.':'Không thể mở mục này.'}));
}
function secure(req){
  return origin && req.headers.host===host && req.headers['x-forwarded-proto']==='https';
}
function allowedPath(req){
  if(!req.url.startsWith('/')||req.url.length>4096||/[\x00-\x20\\#]/.test(req.url))return false;
  const route=req.url.split('?',1)[0];
  if(route==='/api.php'){
    const params=new URL(req.url,origin).searchParams;
    const op=params.get('op');
    if(params.getAll('op').length!==1||!op||!/^[a-z.]{1,36}$/.test(op)||['admin','oauth.begin'].includes(op))return false;
    if(req.method==='POST')return req.headers.origin===origin &&
      /^application\/json(?:;|$)/i.test(req.headers['content-type']||'') && !req.headers['content-encoding'];
    return req.method==='GET';
  }
  return (req.method==='GET'||req.method==='HEAD')&&(route==='/'||route==='/index.php'||assets.has(route)||library.test(route));
}
const server=http.createServer({maxHeaderSize:16384,requestTimeout:20000,headersTimeout:12000},async(req,res)=>{
  if(!origin)return reject(res,503);
  if(!secure(req)){
    if(req.headers.host===host && req.headers['x-forwarded-proto']==='http' && req.method==='GET' && allowedPath(req)){
      res.writeHead(308,{...safety,location:origin+req.url});res.end();return;
    }
    return reject(res,403);
  }
  if(req.url==='/robots.txt'){res.writeHead(200,{...safety,'content-type':'text/plain'});res.end('User-agent: *\nDisallow: /\n');return;}
  if(!allowedPath(req))return reject(res,404);
  const post=req.method==='POST';
  if(!withinLimit(req,post?'post':'view'))return reject(res,429);
  const headers={host:loop+':'+web};
  for(const name of ['origin','accept','accept-encoding','content-type','x-csrf']){
    if(req.headers[name])headers[name]=req.headers[name];
  }
  // Trình duyệt có thể kèm cookie ở cổng khác trên cùng tên miền.
  const cookies=req.headers.cookie?.split(';').map(s=>s.trim()).filter(s=>s.startsWith(cookiePrefix));
  if(cookies?.length)headers.cookie=cookies.join('; ');
  // PHP cũng kiểm tra kích thước. Không chuyển tiếp các tiêu đề định tuyến của trình duyệt.
  const chunks=[];
  let size=0;
  try{
    for await(const data of req){
      size+=data.length;
      if(size>(post?65536:0))return reject(res,413);
      chunks.push(data);
    }
    if(post)headers['content-length']=String(size);
    const outbound=http.request({host:loop,port:web,path:req.url,method:req.method,headers,timeout:20000},reply=>{
      const h={...safety};
      for(const name of ['content-type','content-length','content-encoding','vary','content-security-policy','permissions-policy']){
        if(reply.headers[name]!==undefined)h[name]=reply.headers[name];
      }
      const tokens=reply.headers['set-cookie']?.filter(value=>value.startsWith(cookiePrefix));
      if(tokens?.length)h['set-cookie']=tokens;
      if(reply.statusCode>=500){reply.resume();return reject(res,503);}
      res.writeHead(reply.statusCode,h);
      reply.on('error',()=>res.destroy());
      reply.pipe(res);
    });
    outbound.on('timeout',()=>outbound.destroy());
    outbound.on('error',()=>reject(res,503));
    res.on('close',()=>{if(!res.writableFinished)outbound.destroy();});
    outbound.end(Buffer.concat(chunks,size));
  }catch{reject(res,400);}
});
server.on('upgrade',(req,client,head)=>{
  client.on('error',()=>client.destroy());
  if(!secure(req)||req.method!=='GET'||req.headers.origin!==origin||req.headers.upgrade?.toLowerCase()!=='websocket'
    ||req.url.length>512||!req.url.startsWith('/socket.io/?')||!withinLimit(req,'socket'))return client.destroy();
  const params=new URL(req.url,origin).searchParams;
  const key=req.headers['sec-websocket-key'];
  if(params.get('EIO')!=='4'||params.get('transport')!=='websocket'||!key||!/^[A-Za-z0-9+/]{22}==$/.test(key)
    ||req.headers['sec-websocket-version']!=='13')return client.destroy();
  // Đường dẫn cố định. Chỉ worker PHP mới cần gọi /events qua mạng cục bộ.
  const outbound=http.request({host:loop,port:realtime,path:'/socket.io/?EIO=4&transport=websocket',headers:{
    connection:'Upgrade',upgrade:'websocket','sec-websocket-key':key,'sec-websocket-version':'13',origin
  },agent:false});
  const deadline=setTimeout(()=>outbound.destroy(),12000);
  outbound.on('error',()=>{clearTimeout(deadline);client.destroy();});
  outbound.on('response',reply=>{clearTimeout(deadline);reply.resume();client.destroy();});
  outbound.on('upgrade',(reply,upstream,initial)=>{
    clearTimeout(deadline);
    upstream.on('error',()=>upstream.destroy());
    upstream.on('close',()=>client.destroy());
    client.on('close',()=>upstream.destroy());
    const accept=reply.headers['sec-websocket-accept'];
    if(client.destroyed||reply.statusCode!==101||!accept){upstream.destroy();return;}
    client.write('HTTP/1.1 101 Switching Protocols\r\nConnection: Upgrade\r\nUpgrade: websocket\r\nSec-WebSocket-Accept: '+accept+'\r\n\r\n');
    if(initial.length)client.write(initial);
    if(head.length)upstream.write(head);
    client.pipe(upstream).pipe(client);
  });
  outbound.end();
});
server.listen(0,loop,()=>writeFileSync(here('port.txt'),String(server.address().port),{flag:'wx'}));
for(let i=0;i<1800&&!existsSync(here('open.txt'));i++)await pause(100);
const next=readFileSync(here('open.txt'),'utf8').trim();
const cfg=JSON.parse(readFileSync('.local/friends/config.json','utf8'));
if(!/^https:\/\/[a-z0-9-]+\.[a-z0-9-]+\.ts\.net:8443$/.test(next)||
  !cfg.friendsOnly||cfg.mail.mode!=='preview'||cfg.db.port!==33387||cfg.url!==next||cfg.originSocket!==next||
  cfg.relayOrigin!=='http://127.0.0.1:8816')throw Error('Sai cấu hình chơi chung.');
const boot=await (await fetch('http://127.0.0.1:8815/api.php?op=boot',{signal:AbortSignal.timeout(6000)})).json();
if(boot?.data?.socket?.origin!==next||boot.data.providers.length)throw Error('Chưa sẵn sàng.');
host=new URL(next).host;
cookiePrefix='bh_'+createHash('sha256').update(next).digest('hex').slice(0,10)+'_';
origin=next;
writeFileSync(here('ready.txt'),origin,{flag:'wx'});
