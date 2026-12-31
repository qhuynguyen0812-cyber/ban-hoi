// Chạy từ thư mục dự án bằng npm test. Không làm việc trên cơ sở dữ liệu dùng thật.
import {spawn} from 'node:child_process';
import {existsSync,mkdirSync,readdirSync,writeFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {performance} from 'node:perf_hooks';
import {base,cfg,dir} from './client.mjs';
import assert from 'node:assert/strict';

assert.equal(cfg.db.host,'127.0.0.1');
assert.equal(cfg.db.port,33367);
const php=existsSync('.local/php/php.exe')?resolve('.local/php/php.exe'):'php';
const env={...process.env,BANHOI_DATA:resolve(dir)};
const tests=['standings.php','gateway.mjs','chess.php','xiangqi.php','beacon.php','games.php','islands.php','withdrawals.php','tactics.php','auth.mjs','rooms.mjs','room_lifecycle.mjs','play.mjs','xiangqi.mjs','beacon.mjs','islands.mjs','bots.mjs','clock_bots.mjs','engine_start.mjs','renewal.mjs','presence.mjs','mail.mjs','community.mjs','oauth.php'];
const data={started:new Date().toISOString(),target:base,mail:cfg.mail.mode,checks:[],ok:false};
const folder='output/checks/'+data.started.replace(/[:.]/g,'-');
mkdirSync(folder,{recursive:true});
function run(file,args,echo=true){
 return new Promise((res,rej)=>{
    const child=spawn(file,args,{env,windowsHide:true,stdio:['ignore','pipe','pipe']});
    let stdout='',stderr='';
    child.stdout.setEncoding('utf8');child.stderr.setEncoding('utf8');
    child.stdout.on('data',s=>{stdout+=s;if(echo)process.stdout.write(s)});
    child.stderr.on('data',s=>{stderr+=s;process.stderr.write(s)});
    child.once('error',rej);
    child.once('close',code=>res({code,stdout,errors:!!stderr}));
 });
}
try{
 const health=await fetch(base+'/health.php',{signal:AbortSignal.timeout(5000)});
 assert((await health.json()).ok,'Chưa mở máy chủ QA');
 assert.equal(await (await fetch(cfg.originSocket+'/health')).text(),'banhoi-ws');
 const roots=['bin','public','public/assets','src','src/Games','tests'];
 const files=roots.flatMap(path=>readdirSync(path).filter(s=>/\.(?:php|m?js)$/.test(s)).map(s=>path+'/'+s));
 for(const file of files){
   const p=file.endsWith('.php');
   const {code,errors}=await run(p?php:process.execPath,[p?'-l':'--check',file],false);
   assert(code===0&&!errors,'Cú pháp '+file);
 }
 data.syntax=files.length;
 console.log('Đạt • cú pháp',data.syntax,'tệp PHP và JavaScript.');
 for(const file of tests){
   console.log('\n--- '+file);
   const start=performance.now();
   const result=await run(file.endsWith('.php')?php:process.execPath,['tests/'+file]);
   const ok=result.code===0&&!result.errors;
   data.checks.push({file,ok,ms:Math.round(performance.now()-start),results:result.stdout.split(/\r?\n/).filter(s=>s.startsWith('Đạt'))});
   if(!ok)throw Error('Kiểm tra thất bại ở '+file);
 }
 data.ok=true;
}finally{
 data.ended=new Date().toISOString();
 writeFileSync(folder+'/report.json',JSON.stringify(data,null,2));
 console.log('Báo cáo',folder);
}
