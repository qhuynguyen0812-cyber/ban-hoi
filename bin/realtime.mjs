// Chỉ chuyển tín hiệu. Trình duyệt dùng phiên PHP để lấy phần trạng thái được phép xem.
import { createServer } from 'node:http';
import { createHmac, timingSafeEqual } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { Server } from 'socket.io';
const data=process.env.BANHOI_DATA || '.local/site';
const cfg=JSON.parse(readFileSync(data+'/config.json','utf8'));
const key = label => createHmac('sha256',cfg.secret).update(label).digest();
const ok = (purpose,body,sig) => {
  const mac=createHmac('sha256',key(purpose)).update(body).digest();
  const got=Buffer.from(sig || '','hex');
  return got.length===mac.length && timingSafeEqual(got,mac);
};
const server=createServer(async(req,res)=>{
  if(req.url==='/health')return res.end('banhoi-ws');
  if(req.method!=='POST'||req.url!=='/events'){res.writeHead(404).end();return;}
  try{
    let body='';
    for await (const part of req){ body+=part; if(body.length>524288)throw Error(); }
    if(!ok('relay',body,req.headers['x-signature']))throw Error();
    const {time,events}=JSON.parse(body);
    if(Math.abs(time-Date.now())>15000||!Array.isArray(events))throw Error();
    let lobby=false;
    for(const {event,users,data} of events) {
      if(event==='lobby'){lobby=true;continue;}
      if(event==='broadcast'){io.emit('broadcast');continue;}
      if(!['table','chat','queue','inbox','dm','social','account','match'].includes(event)||!users.length)continue;
      io.to(users.map(id=>'user:'+id)).emit(event,data);
    }
    if(lobby)io.emit('lobby');
    res.writeHead(204).end();
  } catch {res.writeHead(403).end();}
});
const io=new Server(server,{transports:['websocket'],serveClient:false,maxHttpBufferSize:4096,
  allowRequest:(req,cb)=>cb(null,req.headers.origin===cfg.url)});
io.use((client,next)=>{
  try {
    const [body,sig]=String(client.handshake.auth.ticket).split('.');
    if(!body||!sig||!ok('ticket',body,sig))throw Error();
    const {uid,exp}=JSON.parse(Buffer.from(body,'base64url'));
    if(!Number.isSafeInteger(uid)||!Number.isFinite(exp)||exp<=Date.now())throw Error();
    client.data={uid,exp};
    next();
  }catch{next(Error('ticket'));}
});
io.on('connection',client=>{
  if(client.data.uid)client.join('user:'+client.data.uid);
  const timer=setTimeout(()=>client.disconnect(true),client.data.exp-Date.now());
  client.on('disconnect',()=>clearTimeout(timer));
});
// Khi dùng HTTPS qua proxy, cổng nhận tín hiệu nội bộ tách khỏi URL mà trình duyệt kết nối.
const relay=new URL(cfg.relayOrigin||cfg.originSocket);
if(relay.protocol!=='http:'||relay.hostname!=='127.0.0.1'||!relay.port||relay.pathname!=='/'||relay.search||relay.hash||relay.username||relay.password){
  throw Error('Cần cấu hình relayOrigin dạng http://127.0.0.1:cổng');
}
server.listen(Number(relay.port),'127.0.0.1',()=>console.log('Bàn Hội • Socket.IO sẵn sàng'));
