// Phần chuyển tiếp HTTP và WebSocket dùng chung cho hồ sơ chia sẻ và bài thử trên loopback.
import http from 'node:http';
import { createHash } from 'node:crypto';
import { isIP } from 'node:net';

const loop='127.0.0.1';
export function makeShareServer(web,realtime){
  const assets=new Set(
    'account.js admin.js app.js boards.js browse.js islands.js islands.css beacon.css beacon.js den-bien.svg box-den-bien.webp cau-may.svg dao-ngoc.svg archipelago.svg ban-choi.pdf chess.svg hero.svg logo.svg ludo.svg motion.js people.css pho-skyline.svg pho.svg pieces.svg play.css room.js sac.svg share.png style.css ui.js landing.css landing.js ban-hoi.webp doi-ban.webp cup-vang.webp box-cau-may.webp box-dao-ngoc.webp box-sac.webp box-ludo.webp box-chess.webp box-pho.webp box-co-tuong.webp co-tuong.svg ban-tuong.svg card-back.svg cloudline.svg felt.svg jewels.svg paddock.svg panda-chat.svg pony.svg seasons.svg sky-tokens.svg voyages.svg walnut.svg'
    .split(' ').map(f=>'/assets/'+f)
  );
  const library=/^\/lib\/(?:tableau\.js|icons\.svg|bootstrap\.min\.css|socket\.io\.min\.js|baloo-2-(?:latin|vietnamese)-wght-normal\.woff2|be-vietnam-pro-(?:latin|vietnamese)-[4567]00-normal\.woff2)$/;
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
  const sweeper=setInterval(()=>{for(const [k,v] of limits)if(v.until<Date.now())limits.delete(k);},15000).unref();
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
    const pathOnly=req.url.split('?',1)[0];
    const isAsset=assets.has(pathOnly)||library.test(pathOnly);
    const headers={host:loop+':'+web, 'x-banhoi-art':'1'};
    for(const name of ['origin','accept','accept-encoding','content-type','x-csrf']){
      if(req.headers[name])headers[name]=req.headers[name];
    }
    // Trình duyệt có thể kèm cookie ở cổng khác trên cùng tên miền.
    const cookies=req.headers.cookie?.split(';').map(s=>s.trim()).filter(s=>s.startsWith(cookiePrefix));
    if(!isAsset&&cookies?.length)headers.cookie=cookies.join('; ');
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
        // Chỉ các đường dẫn tĩnh có trong danh sách ở trên mới được lưu trên máy khách.
        // HTML, API, lỗi và tài nguyên có cookie luôn giữ no-store.
        if(isAsset&&reply.statusCode===200&&!reply.headers['set-cookie']){
          if(/\.(?:js|css|webp)\?v=[0-9a-f]{16}$/.test(req.url))h['cache-control']='private, max-age=604800, immutable';
          else if(pathOnly.endsWith('.woff2'))h['cache-control']='private, max-age=2592000';
          else if(/\.(?:svg|png|webp)$/.test(pathOnly))h['cache-control']='private, max-age=3600';
        }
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
  server.on('close',()=>clearInterval(sweeper));
  return {server,activate(next){
    if(origin)throw Error('Cổng đã khởi động.');
    host=new URL(next).host;
    cookiePrefix='bh_'+createHash('sha256').update(next).digest('hex').slice(0,10)+'_';
    origin=next;
  }};
}
