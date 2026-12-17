import { readFileSync } from 'node:fs';
import { randomBytes } from 'node:crypto';
import assert from 'node:assert/strict';
import { io } from 'socket.io-client';
export const dir='.local/qa';
export const cfg=JSON.parse(readFileSync(dir+'/config.json','utf8'));
export const base=cfg.url;
assert.equal(base,'http://127.0.0.1:8795','Chỉ chạy bộ thử ở hồ sơ qa');
assert.equal(cfg.mail.mode,'preview','Không gửi email ra ngoài trong lúc thử');
export const suffix=()=>randomBytes(5).toString('hex');
export const pass=()=>randomBytes(15).toString('hex');
export const adminCredentials=()=>{
  const login=readFileSync(dir+'/QUAN-TRI.txt','utf8').split(/\r?\n/);
  return {username:login[0].split(': ')[1],password:login[1].split(': ')[1]};
};
export class Client {
  constructor(){this.cookies=new Map();this.csrf='';}
  cookieString(){return [...this.cookies].map(([k,v])=>k+'='+v).join('; ')}
  async request(method,op,data={},expect=200,headers={}){
    const url=base+'/api.php?op='+op+(method==='GET'?'&'+new URLSearchParams(data):'');
    // Đo nghiêm ngặt từng lần gọi. Không tự thử lại và không ghi tham số hoặc cookie vào lỗi.
    let res,msg;
    try{
      res=await fetch(url,{method,headers:{'Content-Type':'application/json','Origin':base,'X-CSRF':this.csrf,'Cookie':this.cookieString(),...headers},
        body:method==='GET'?undefined:JSON.stringify(data),signal:AbortSignal.timeout(15000)});
      msg=await res.json();
    }catch(error){
      const stage=res?'đọc phản hồi':'kết nối';
      throw Error(method+' '+op+' · '+stage+' · '+error.name,{cause:error.cause??error});
    }
    for(const c of res.headers.getSetCookie()){
      const [n,v]=c.split(';')[0].split('=');
      if(v==='deleted') this.cookies.delete(n); else this.cookies.set(n,v);
    }
    this.now=msg.now;
    if(res.status!==expect)throw Error(op+' HTTP '+res.status+' (cần '+expect+') '+(msg.error??''));
    if(expect!==200)return msg.error;
    if(op==='boot'){Object.assign(this,{csrf:msg.data.csrf,user:msg.data.user});}
    if(['guest','login','register'].includes(op))this.user=msg.data;
    return msg.data;
  }
  get(op,a={},s=200){return this.request('GET',op,a,s)}
  post(op,a={},s=200){return this.request('POST',op,a,s)}
  async open(role='guest'){
    await this.get('boot');
    if(role==='guest')await this.post('guest',{name:'QA '+suffix()});
    if(role==='member'){this.credentials={username:'qa'+suffix(),password:pass()};await this.post('register',this.credentials);}
    if(role==='admin')await this.post('login',adminCredentials());
    return this;
  }
  async socket(prepare){
    const t=await this.get('ticket');
    const s=io(t.origin,{autoConnect:false,auth:{ticket:t.ticket},transports:['websocket'],forceNew:true,reconnection:false,extraHeaders:{Origin:base}});
    prepare?.(s);
    await new Promise((resolve,reject)=>{s.once('connect',resolve);s.once('connect_error',reject);s.connect()});
    return s;
  }
}
export const delay=ms=>new Promise(r=>setTimeout(r,ms));
export async function eventually(fn,max=5000) {
  const start=Date.now();
  do{const r=await fn();if(r)return r;await delay(100);}while(Date.now()-start<max);
  throw Error('Hết hạn chờ điều kiện kiểm thử');
}
