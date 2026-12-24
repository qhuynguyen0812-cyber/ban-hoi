// Cổng HTTPS cho nhóm bạn. Chỉ chuyển trang chơi, API và kết nối WebSocket.
// Đường hầm không trỏ thẳng vào Apache, MySQL hay cổng nhận sự kiện nội bộ.
import { makeShareServer } from './share-http.mjs';
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { join } from 'node:path';
import { setTimeout as pause } from 'node:timers/promises';

const run=process.argv[2];
if(!/^[a-f0-9]{32}$/.test(run))throw Error('Thiếu mã phiên chia sẻ.');
const path=join('.local','friends-tools',run);
const here=name=>join(path,name);
const loop='127.0.0.1';
const {server,activate}=makeShareServer(8815,8816);
server.listen(0,loop,()=>writeFileSync(here('port.txt'),String(server.address().port),{flag:'wx'}));
for(let i=0;i<1800&&!existsSync(here('open.txt'));i++)await pause(100);
const next=readFileSync(here('open.txt'),'utf8').trim();
const cfg=JSON.parse(readFileSync('.local/friends/config.json','utf8'));
if(!/^https:\/\/[a-z0-9-]+\.[a-z0-9-]+\.ts\.net:8443$/.test(next)||
  !cfg.friendsOnly||cfg.mail.mode!=='preview'||cfg.db.port!==33387||cfg.url!==next||cfg.originSocket!==next||
  cfg.relayOrigin!=='http://127.0.0.1:8816')throw Error('Sai cấu hình chơi chung.');
const boot=await (await fetch('http://127.0.0.1:8815/api.php?op=boot',{signal:AbortSignal.timeout(6000)})).json();
if(boot?.data?.socket?.origin!==next||boot.data.providers.length)throw Error('Chưa sẵn sàng.');
activate(next);
writeFileSync(here('ready.txt'),next,{flag:'wx'});
