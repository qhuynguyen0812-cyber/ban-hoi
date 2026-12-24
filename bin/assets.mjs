// Chỉ xuất tài nguyên trình duyệt. Không công khai thư mục node_modules.
import { mkdirSync, copyFileSync, readdirSync, writeFileSync } from 'node:fs';
import { icons } from 'lucide';
const dir = 'public/lib/';
mkdirSync(dir, {recursive:true});
for(const [pkg,stem] of [['@fontsource-variable/baloo-2','baloo-2'],['@fontsource/be-vietnam-pro','be-vietnam-pro']]){
  const src = 'node_modules/'+pkg+'/files/';
  for(const f of readdirSync(src)){
    if(f.startsWith(stem) && /-(latin|vietnamese)-(wght|400|500|600|700)-normal.woff2$/.test(f))
      copyFileSync(src+f, dir+f);
  }
}
for(const file of ['bootstrap/dist/css/bootstrap.min.css','socket.io-client/dist/socket.io.min.js'])
  copyFileSync('node_modules/'+file,dir+file.split('/').pop());
const names = new Set();
for (const file of readdirSync('public/assets').filter(n=>n.endsWith('.js'))){
  const {readFileSync}=await import('node:fs');
  const src=readFileSync('public/assets/'+file,'utf8');
  for(const m of src.matchAll(/['"]([a-z0-9-]+)['"]/g)) names.add(m[1]);
}
const symbols=[];
for(const name of names) {
  const icon=icons[name.replace(/(^|-)([a-z0-9])/g,(_,a,b)=>b.toUpperCase())];
  if (!Array.isArray(icon)) continue;
  const elements = icon.map(([tag,attrs])=>'<'+tag+' '+Object.entries(attrs).filter(([k])=>k!='key').map(([k,v])=>k+'="'+v+'"').join(' ')+'/>').join('');
  symbols.push('<symbol id="'+name+'" viewBox="0 0 24 24">'+elements+'</symbol>');
}
writeFileSync(dir+'icons.svg','<svg xmlns="http://www.w3.org/2000/svg">'+symbols.join('')+'</svg>');
console.log('Đã xuất Bootstrap, phông chữ, Socket.IO và '+symbols.length+' biểu tượng.');

// Đóng gói riêng phần 3D để tải theo nhu cầu.
await import('./studio.mjs');
