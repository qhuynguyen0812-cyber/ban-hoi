// Chạy chính cổng của trang chia sẻ với nguồn QA, chỉ lắng nghe trên loopback.
import {strict as assert} from 'node:assert';
import {createHash} from 'node:crypto';
import {once} from 'node:events';
import http from 'node:http';
import {readFileSync} from 'node:fs';
import {makeShareServer} from '../bin/share-http.mjs';
import {cfg,base} from './client.mjs';

assert.equal(cfg.db.port,33367);
assert.equal(cfg.originSocket,'http://127.0.0.1:8796');
const {server,activate}=makeShareServer(8795,8796);
const host='127.0.0.1',header=new URL(base).host;
const browser=process.argv.includes('--browser');
if(browser)server.prependListener('request',(req,res)=>{
  req.headers['x-forwarded-proto']='https';
  res.setHeader('X-BanHoi-QA','gateway');
});
server.listen(0,host);
await once(server,'listening');
const {port}=server.address();
function read(path,status=200,cache='no-store',extra={}){
  return new Promise((resolve,reject)=>{
    const req=http.get({host,port,path,timeout:8000,headers:{Host:header,'x-forwarded-proto':'https',...extra}},res=>{
      const chunks=[];
      res.on('data',b=>chunks.push(b));
      res.on('error',reject);
      res.on('end',()=>{
        try{
          assert.equal(res.statusCode,status,path);
          const cc=res.headers['cache-control'];
          assert.equal(cc,cache,path);
          if(cc!=='no-store')assert.ok(!res.headers['set-cookie'],path);
          resolve({body:Buffer.concat(chunks),headers:res.headers});
        }catch(error){reject(error);}
      });
    });
    req.on('error',reject);
    req.on('timeout',()=>req.destroy(Error('Đọc chậm')));
  });
}
const sha=data=>createHash('sha256').update(data).digest('hex').slice(0,16);
try{
  await read('/',503);
  activate(base);
  if(browser){
    process.stdout.write(String(port)+'\n');
    process.stdin.resume();
    await once(process.stdin,'end');
  }else{
    const {body,headers}=await read('/');
    const html=body.toString();
    const map=html.match(/<script type="importmap">(.+?)<\/script>/)[1];
    assert.ok(headers['content-security-policy'].includes("'sha256-"+createHash('sha256').update(map).digest('base64')+"'"));
    const imports=JSON.parse(map).imports;
    assert.equal(Object.keys(imports).length,10)
    assert.ok(headers['content-security-policy'].includes("worker-src 'self'"))
    const data=html.match(/id="landing-style"[^>]*data-art="([^"]+)"/)
    assert.ok(data)
    const art=JSON.parse(data[1].replaceAll('&quot;','"'))
    assert.deepEqual(Object.keys(art).sort(),['cau-may','chess','co-tuong','dao-ngoc','den-bien','lobby','ludo','pho','poster','sac','scene','trophy'])
    for(const [key,path] of Object.entries(art)){
      const expected=({scene:'lib/tableau.js',poster:'assets/ban-hoi.webp',lobby:'assets/doi-ban.webp',trophy:'assets/cup-vang.webp'})[key]||'assets/box-'+key+'.webp'
      assert.equal(path.split('?v=')[0],expected)
      assert.match(path,/\?v=[a-f0-9]{16}$/)
    };
    const assets=new Set([...html.matchAll(/(?:href|src)="(?:\.\/)?((?:assets|lib)\/[\w.-]+\.(?:js|css)\?v=[\da-f]{16})"/g)].map(m=>m[1]));
    assert.equal(assets.size,19)
    for(const path of Object.values(art))assets.add(path)
    assert.equal(assets.size,31)
    const drawings='co-tuong.svg ban-tuong.svg den-bien.svg pieces.svg pho-skyline.svg archipelago.svg card-back.svg cloudline.svg felt.svg jewels.svg paddock.svg panda-chat.svg pony.svg seasons.svg sky-tokens.svg voyages.svg walnut.svg'
    for(const name of drawings.split(' ')){
      const svg=await read('/assets/'+name,200,'private, max-age=3600')
      assert.deepEqual(svg.body,readFileSync('public/assets/'+name),name)
    }
    for(const path of assets){
       const [name,v]=path.split('?v=');
       const {body}=await read('/'+path,200,'private, max-age=604800, immutable');
       assert.equal(sha(body),v);
       assert.equal(sha(readFileSync('public/'+name)),v);
       assert.notEqual(sha(Buffer.concat([body,Buffer.from(' ')])),v);
       if(name.startsWith('assets/')&&name.endsWith('.js')&&name!=='assets/app.js')assert.equal(imports['./'+name],'./'+path);
    }
    const boot=await read('/api.php?op=boot&home=1');
    assert.ok(boot.headers['set-cookie']?.length);
    const info=JSON.parse(boot.body).data;
    assert.equal(info.user,null);
    assert.equal(info.games.length,8);
    assert.ok(info.home.stats && info.home.rooms && info.home.leaders);
    const cookie=boot.headers['set-cookie'].map(c=>c.split(';')[0]).join('; ');
    const again=await read('/api.php?op=boot',200,'no-store',{cookie});
    assert.ok(JSON.parse(again.body).data.csrf===info.csrf);
    assert.ok(JSON.parse((await read('/api.php?op=boot')).body).data.csrf!==info.csrf);
    await read('/api.php?op=pulse',401);
    await read('/api.php?op=admin',404);
    await read('/health.php',404);
    await read('/web/panda.js',404)
    await read('/lib/covers.js',404)
    await read('/assets/box-demo.webp',404)
    await read('/assets/ui.js');
    await read('/assets/ui.js?v=abc');
    await read('/assets/hero.svg',200,'private, max-age=3600',{cookie});
    await read('/lib/be-vietnam-pro-latin-400-normal.woff2',200,'private, max-age=2592000');
    console.log('Đạt • 31 URL theo nội dung, 10 mô-đun, cảnh 3D và 11 ảnh, CSP, phiên tách biệt, HTML, API và lỗi đều không lưu đệm.');
  }
}finally{server.close();server.closeAllConnections();}
