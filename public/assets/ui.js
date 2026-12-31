// Các hàm dùng chung. Văn bản do người dùng nhập luôn đi qua h() trước khi hiển thị.
export const $=(q,p=document)=>p.querySelector(q), $$=(q,p=document)=>[...p.querySelectorAll(q)]
export const h=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const iconRef=$('#ui-symbols')?'#bh-ui-':'lib/icons.svg#'
export const icon=(n,size=18)=>`<svg aria-hidden="true" class="ico" width="${size}" height="${size}" viewBox="0 0 24 24"><use href="${iconRef}${h(n)}"/></svg>`
const faces={fox:'🦊',panda:'🐼',tiger:'🐯',owl:'🦉',frog:'🐸',rabbit:'🐰',cat:'🐱',bear:'🐻',penguin:'🐧',koala:'🐨',dog:'🐶',chick:'🐥',bot:'🤖'}
export const avatar=(p,cls='')=>`<span class="face ${cls}" aria-hidden="true">${faces[p?.avatar_url]||'🎲'}${p?.online?'<i></i>':''}</span>`
export const userName=p=>p?.display_name||('Máy '+(['Mít','Na','Bơ','Ổi','Mận','Dâu'][p?.seat_no-1]||''))
export const botNames={practice:'Tập chơi',club:'Câu lạc bộ',strong:'Thi đấu',expert:'Cao thủ'}
export const state={user:null,games:[],csrf:'',delta:0,room:null,queued:null,unread:0,socket:null,table:null,live:false}
export const route=()=>location.hash.slice(1).split('?')[0].split('/').map(p=>{try{return decodeURIComponent(p)}catch{return ''}})
export const params=()=>Object.fromEntries(new URLSearchParams(location.hash.split('?')[1]||''))
export const clockGame=slug=>slug==='chess'||slug==='co-tuong'
export const game=g=>state.games.find(x=>x.slug===g)
export const member=()=>state.user && state.user.role!=='guest'
export const admin=()=>state.user?.role==='admin'
export const fmt=n=>Number(n||0).toLocaleString('vi-VN')
// Đếm bằng đồng hồ đơn điệu của trình duyệt. Giữ mẫu khứ hồi nhanh nhất trong
// 30 giây gần đây để một phản hồi về muộn không cộng thời gian cho cả bàn.
const localTime=()=>performance.timeOrigin+performance.now()
let clockSamples=[]
function syncClock(server,sent){
 const received=localTime()
 clockSamples=clockSamples.filter(s=>s.received>=received-30000).slice(-31)
 clockSamples.push({received,rtt:received-sent,delta:server-(sent+received)/2})
 state.delta=clockSamples.reduce((best,s)=>s.rtt<=best.rtt?s:best).delta
}
export const now=()=>localTime()+state.delta
export function date(value,short=false){
 if(!value)return '—'
 const time=new Date(typeof value==='string'?value.replace(' ','T')+'Z':value)
 return time.toLocaleString('vi-VN',{timeZone:'Asia/Ho_Chi_Minh',hour:'2-digit',minute:'2-digit',...short?{}:{day:'2-digit',month:'2-digit',year:'numeric'}})
}
export const url=(path,data={})=>{const q=new URLSearchParams(Object.entries(data).filter(([,v])=>v!=='' && v!==undefined && v!==null)).toString();return '#'+path+(q?'?'+q:'')}
export const empty=(title,desc='',symbol='inbox',cta='',image='')=>`<div class="empty">${image?`<img src="${h(image)}" width="864" height="736" alt="" decoding="async">`:icon(symbol,34)}<h3>${h(title)}</h3>${desc?'<p>'+h(desc)+'</p>':''}${cta}</div>`
export const action=(name,label,symbol='',cls='soft',attrs='')=>`<button type="button" class="button ${cls}" data-action="${name}" ${attrs}>${symbol?icon(symbol):''}${label}</button>`
export const link=(path,label,symbol='',cls='soft',title='')=>`<a href="${h(path)}" class="button ${h(cls)}" ${title?'aria-label="'+h(title)+'" title="'+h(title)+'"':''}>${symbol?icon(symbol):''}${label}</a>`
export const only=(name,title,symbol,attrs='')=>action(name,'',symbol,'circle',`aria-label="${h(title)}" title="${h(title)}" ${attrs}`)
export const submit=(label,symbol='',cls='primary')=>`<button type="submit" class="button ${cls}">${symbol?icon(symbol):''}${h(label)}</button>`
export const field=(name,label,value='',attrs='',type='text')=>`<label class="field${name==='q'?' query-field':''}"><span>${h(label)}</span><input class="form-control" type="${type}" name="${name}" value="${h(value)}" ${attrs}></label>`
export const area=(name,label,value='',max=1800,required=true)=>`<label class="field"><span>${h(label)}</span><textarea class="form-control" name="${name}" rows="3" maxlength="${max}" ${required?'required':''}>${h(value)}</textarea></label>`
export const options=(items,selected)=>items.map(([value,label])=>`<option value="${h(value)}" ${String(selected)===String(value)?'selected':''}>${h(label)}</option>`).join('')
export const select=(name,label,items,selected='',attrs='')=>`<label class="field"><span>${h(label)}</span><select class="form-select" name="${name}" ${attrs}>${options(items,selected)}</select></label>`
export const toggle=(name,label,checked=false,attrs='')=>`<label class="tick"><input type="checkbox" class="form-check-input" name="${name}" ${checked?'checked':''} ${attrs}><span>${h(label)}</span></label>`
export const gamesList=(all=true)=>[...all?[['','Tất cả trò']]:[],...state.games.map(g=>[g.slug,g.name])]
export const numbers=(n,min=2,s=' người')=>Array.from({length:n-min+1},(_,i)=>[i+min,(i+min)+s])
export function pager(o,path,values=params()){
 const pages=Math.ceil(o.total/o.size)
 if(pages<=1)return ''
 const page=o.page
 const items=Array.from({length:pages},(_,i)=>i+1).filter(i=>i===1||i===pages||Math.abs(i-page)<2)
 return `<nav class="pager" aria-label="Chọn trang">${items.map((i,k)=>(k&&items[k-1]!==i-1?'<span>…</span>':'')+`<a href="${h(url(path,{...values,page:i}))}" ${page===i?'aria-current="page"':''}>${i}</a>`).join('')}</nav>`
}
export function top(title,desc='',extra=''){
 return `<div class="section-head page-title"><div><h1>${h(title)}</h1>${desc?'<p>'+h(desc)+'</p>':''}</div><div class="actions">${extra}</div></div>`
}
export function toast(text,bad=false){
 const node=document.createElement('div');node.className='notice'+(bad?' bad':'');node.textContent=text
 $('#alerts').append(node);setTimeout(()=>node.remove(),4200)
}
// Dùng lớp CSS để các trình duyệt chưa hỗ trợ :has() vẫn thể hiện lựa chọn.
function markChoices(){
 const dialog=$('#modal')
 const stars=Number($('.star-choice input:checked',dialog)?.value||0)
 for(const el of $$('.pick-games input,.choices input,.star-choice input',dialog)){
   el.closest('label').classList.toggle('chosen',el.name==='stars'?Number(el.value)<=stars:el.checked)
 }
}
$('#modal').addEventListener('change',markChoices)
$('#modal').addEventListener('close',({target})=>{
 document.body.classList.toggle('dialog-open',target.open)
 // WebKit đôi khi giữ tiêu điểm ở nút trong hộp vừa đóng thêm một khung.
 // Giữ nguyên nếu trình duyệt đã trả tiêu điểm về ô chat hoặc nút khác.
 const active=document.activeElement
 if(!target.open&&$('.final-box',target)&&(active===document.body||target.contains(active)))
   $('.waiting-panel h2')?.focus({preventScroll:true})
})
export function modal(title,html,wide=false){
 const el=$('#modal')
 el.className=wide?'wide':''
 el.innerHTML=`<div class="modal-top"><h2 id="dialog-title">${h(title)}</h2>${only('dismiss','Đóng','x')}</div><div class="modal-body">${html}<p class="form-error" role="alert"></p></div>`
 markChoices()
 document.body.classList.add('dialog-open')
 if(!el.open)el.showModal()
 el.scrollTop=0
 const first=$('.pick-games input:checked',el)||$('input:not([type=hidden]):not([type=checkbox]):not([type=radio]),textarea',el)
 first?.focus({preventScroll:true})
}
export function close(){
 const dialog=$('#modal')
 dialog.close()
 document.body.classList.toggle('dialog-open',dialog.open)
}
export function error(err){
 if(err?.name==='AbortError')return
 const msg=err?.message||String(err)
 if($('#modal').open && $('#modal .form-error'))$('#modal .form-error').textContent=msg
 else toast(msg,true)
}
export const confirmBox=(title,text,doIt='Xác nhận',danger=false)=>new Promise(resolve=>{
 const dialog=$('#modal')
 modal(title,`<p>${h(text)}</p><div class="actions end">${action('dismiss','Quay lại')}<button class="button ${danger?'danger':'primary'}" id="confirm-ok">${h(doIt)}</button></div>`)
 let ok=false
 $('#confirm-ok').onclick=()=>{ok=true;close()}
 dialog.addEventListener('close',()=>resolve(ok),{once:true})
})
// WebKit ngừng nhận fetch trước khi phát pagehide. Trong khoảng đó bộ đếm,
// lượt đọc lại và cả tín hiệu Socket.IO của trang cũ vẫn có thể chạy.
let reads=new AbortController(),resumeFrame,missedRead=false
// WebKit 17.4 đôi khi không cung cấp reason cho tín hiệu đã hủy.
// Các nơi chờ đọc bàn hoặc biên nhận đều cần nhận được AbortError.
function readReason(signal){
 return signal.reason??new DOMException('Đã dừng đọc khi chuyển trang.','AbortError')
}
function checkRead(signal){
 if(!signal?.aborted)return
 throw readReason(signal)
}
function suspendReads(){
 cancelAnimationFrame(resumeFrame)
 reads.abort()
}
function resumeReads(){
 if(!reads.signal.aborted)return
 reads=new AbortController()
 if(missedRead){
  missedRead=false
  window.dispatchEvent(new Event('reads-resumed'))
 }
}
function leaving(){
 suspendReads()
 // Safari trên iPhone còn vẽ được một khung ngay sau navigate. Chỉ khôi
 // phục khi trang vẫn tiếp tục vẽ. pagehide sẽ hủy cả khung đang chờ.
 resumeFrame=requestAnimationFrame(()=>{
  resumeFrame=requestAnimationFrame(resumeReads)
 })
}
// Trên iPhone, tải lại có thể chỉ phát navigate rồi pagehide. Đổi phần
// sau dấu # trong Bàn Hội và tải tệp vẫn dùng tài liệu hiện tại.
window.navigation?.addEventListener('navigate',event=>{
 if(event.defaultPrevented||event.destination.sameDocument||event.downloadRequest!=null)return
 leaving()
})
window.addEventListener('beforeunload',leaving)
window.addEventListener('pagehide',()=>{
 suspendReads()
 missedRead=true
})
window.addEventListener('pageshow',event=>{if(event.persisted)resumeReads()})

// Lệnh tải lại của chính Safari iOS có thể bỏ qua cả navigate lẫn
// beforeunload. Lúc đó đồng hồ và socket vẫn chạy, nhưng trang cũ ngừng
// vẽ sau tối đa một khung. Chỉ đợi lúc trang hiện, không giữ thẻ nền.
const touchWebKit=navigator.maxTouchPoints>0&&CSS.supports('-webkit-touch-callout','none')
function waitForPaint(signal){
 return new Promise(resolve=>{
  let frame=requestAnimationFrame(()=>{frame=requestAnimationFrame(done)})
  function done(){
   cancelAnimationFrame(frame)
   signal.removeEventListener('abort',done)
   document.removeEventListener('visibilitychange',done)
   resolve()
  }
  signal.addEventListener('abort',done,{once:true})
  document.addEventListener('visibilitychange',done,{once:true})
 })
}
let refreshing
async function request(op,data,method,retry=true){
 const get=method==='GET'
 const path='api.php?op='+encodeURIComponent(op)+(get?'&'+new URLSearchParams(data):'')
 // Khi một kết nối HTTP vừa đóng, thử đọc lại bàn một lần trong cùng hạn 16 giây.
 // Không tự phát lại lệnh chơi, yêu cầu thay đổi dữ liệu hay phản hồi lỗi HTTP.
 const lifetime=get?reads.signal:null
 const timeout=AbortSignal.timeout(16000)
 const signal=lifetime && AbortSignal.any?AbortSignal.any([lifetime,timeout]):timeout
 const options={method,cache:'no-store',headers:get?{}:{'Content-Type':'application/json','X-CSRF':state.csrf},body:get?undefined:JSON.stringify(data),signal}
 const mayReadAgain=get && ['room','summary','replay'].includes(op)
 let res,body,t
 for(let attempt=0;attempt<2;attempt++){
   // Kiểm tra cả khi vừa đợi 100 ms. Không hủy hay tự phát lại POST đã gửi.
   checkRead(lifetime)
   if(get&&touchWebKit&&!document.hidden){
     await waitForPaint(lifetime)
     checkRead(lifetime)
   }
   t=localTime()
   res=null
   try{
     res=await fetch(path,options)
     body=await res.json().catch(err=>{if(err instanceof SyntaxError)return null;throw err})
     break
   }catch(err){
     checkRead(lifetime)
     if(attempt || !mayReadAgain || !navigator.onLine || signal.aborted || (res && !res.ok) || !(err instanceof TypeError)){
       throw Error('Mất kết nối với máy chủ. Hãy kiểm tra mạng rồi thử lại.')
     }
     await new Promise(resolve=>setTimeout(resolve,100))
   }
 }
 checkRead(lifetime)
 if(Number.isFinite(body?.now))syncClock(body.now,t)
 if(res.status===401 && retry && !['refresh','logout','login'].includes(op)){
   try{await refresh()}catch(err){
       if(err.status!==401)throw err
       window.dispatchEvent(new Event('expired'));throw Error('Phiên đã hết hạn. Hãy đăng nhập lại.')
     }
   checkRead(lifetime)
   return request(op,data,method,false)
 }
 if(!res.ok||!body){const err=Error(body?.error||'Máy chủ đang bận. Vui lòng thử lại.');err.status=res.status;throw err}
 return body.data
}
// Hủy cả thời gian chờ đọc lại và chờ gia hạn phiên. Nếu đợi hết 100 ms
// rồi mới báo hủy, trang có thể đã vẽ lại và bỏ lỡ việc mở bàn.
function read(op,data){
 const {signal}=reads
 return new Promise((resolve,reject)=>{
  const stop=()=>{missedRead=true;reject(readReason(signal))}
  if(signal.aborted)return stop()
  signal.addEventListener('abort',stop,{once:true})
  request(op,data,'GET').then(resolve,reject).finally(()=>signal.removeEventListener('abort',stop))
 })
}
// Khi người chơi hủy việc rời trang, tiếp tục tác vụ đang chờ trên chính trang đó.
export async function whenReadable(){
 while(reads.signal.aborted){
  missedRead=true
  await new Promise(resolve=>window.addEventListener('reads-resumed',resolve,{once:true}))
 }
}
// Nước đi có thể đã được lưu trước khi trình duyệt ngắt phản hồi. Nếu
// người chơi ở lại trang, chỉ hỏi biên nhận theo cùng mã lệnh, không gửi lại nước đi.
async function readReceipt(data){
 for(;;){
  const {signal}=reads
  try{return await read('receipt',data)}
  catch(err){
   if(!signal.aborted||err.name!=='AbortError')throw err
   await whenReadable()
  }
 }
}
export const get=(op,data={})=>op==='receipt'?readReceipt(data):read(op,data)
export const post=(op,data={})=>request(op,data,'POST')
export function refresh(early=false){
 if(!refreshing){
  // Đọc lại sau khi giành khóa. Nếu thẻ khác vừa gia hạn thì không xoay cookie lần nữa.
  const uid=state.user?.id
  const renew=async()=>{
    const s=await get('boot')
    state.csrf=s.csrf
    if(s.user){
      if(!early||!s.renewSoon||s.user.id!==uid)return
    }else if(!s.canRefresh)throw Object.assign(Error('Phiên đã kết thúc.'),{status:401})
    return post('refresh')
  }
  refreshing=(navigator.locks?navigator.locks.request('banhoi-renew',renew):renew()).finally(()=>{refreshing=null})
 }
 return refreshing
}
export function theme(t){
 const dark=t==='dark'||((!t||t==='system')&&matchMedia('(prefers-color-scheme:dark)').matches)
 document.documentElement.dataset.bsTheme=dark?'dark':'light'
}
export function sound(type='move'){
 if(!state.user?.sound_on)return
 try{
  const audio=state.audio??=new AudioContext()
  if(audio.state==='suspended')audio.resume()
  const seq=type==='finish'?[523,659,784,1047]:type==='roll'?[240,330,410]:type==='chat'?[720]:
    type==='bridge'?[523,784]:type==='bank'?[659,784,988]:type==='dive'?[660,494,370]:[434,622]
  seq.forEach((f,i)=>{
   const t=audio.currentTime+i*.075,osc=audio.createOscillator(),amp=audio.createGain()
   osc.type='sine';osc.frequency.value=f;osc.connect(amp);amp.connect(audio.destination)
   amp.gain.setValueAtTime(.0001,t);amp.gain.exponentialRampToValueAtTime(.075,t+.01);amp.gain.exponentialRampToValueAtTime(.0001,t+.14)
   osc.start(t);osc.stop(t+.15)
  })
 }catch{}
}
export const results={win:'Thắng',loss:'Thua',draw:'Hòa',void:'Đã hủy'}
export const printBoard=slug=>['cau-may','dao-ngoc'].includes(slug)
 ?`<a class="button pale mt-3" href="assets/ban-choi.pdf#page=${slug==='cau-may'?1:2}" target="_blank" rel="noopener">${icon('printer')} Bàn chơi để in · PDF A4</a>`:''
export const gameTag=g=>`<span class="tag">${icon('users',15)} ${g.max_players===2?'2':'2–'+g.max_players} người</span><span class="tag">${icon('clock-3',15)} ${g.duration_min} phút</span>`
export const rating=g=>`<span class="rating" title="${g.reviews} đánh giá">${icon('star',16)} ${g.stars?Number(g.stars).toFixed(1):'Chưa đánh giá'}</span>`
export const profileLink=p=>p.role==='guest'||(!p.user_id&&!p.id)?h(userName(p)):`<a class="person-link" href="#profile/${p.user_id||p.id}">${h(userName(p))}</a>`
// Đồng bộ những vùng thay đổi theo lượt, giữ nguyên ô bàn, tiêu điểm và hình
// SVG đang vẽ. Chỉ nhận HTML do các hàm dựng giao diện của ứng dụng tạo ra.
function nodeKey(el){
 if(el.nodeType!==1)return el.nodeName
 const d=el.dataset
 const key=el.id||d.key||d.square||d.pony||d.token||d.card||d.code||d.game||d.box||
   (d.action?[d.action,d.type,d.horse,d.mode].join('/'):el.localName==='a'?el.getAttribute('href'):'')
 return el.nodeName+'|'+(el.classList[0]||'')+'|'+(key||'')
}
function syncNode(el,next){
 if(el.nodeType!==1){el.nodeValue=next.nodeValue;return}
 // Khóa đang gửi thuộc về lần bấm, không thuộc về phản hồi của máy chủ.
 for(const attr of el.getAttributeNames()){
   if(!next.hasAttribute(attr)&&attr!=='data-busy'&&!(attr==='open'&&el.matches('.play-log')))el.removeAttribute(attr)
 }
 for(const attr of next.attributes){
   if(attr.name==='open'&&el.matches('.play-log'))continue
   let value=attr.value
   if(attr.name==='class'){
     for(const name of ['moving','toss','urgent']){
       if(el.classList.contains(name))value+=' '+name
     }
   }
   if(el.getAttribute(attr.name)!==value)el.setAttribute(attr.name,value)
 }
 // Đồng hồ được cập nhật ngay sau khi gắn dữ liệu, không xóa số giữa hai nhịp.
 if(el.hasAttribute('data-until')||el.hasAttribute('data-clock'))return
 syncChildren(el,next)
}
function syncChildren(root,next){
 let cursor=root.firstChild
 for(const child of [...next.childNodes]){
   if(!cursor){root.append(child);continue}
   if(cursor.isEqualNode(child)){cursor=cursor.nextSibling;continue}
   const key=nodeKey(child)
   let same=cursor
   while(same&&nodeKey(same)!==key)same=same.nextSibling
   if(!same){root.insertBefore(child,cursor);continue}
   if(same!==cursor){
     if(root.moveBefore)root.moveBefore(same,cursor)
     else root.insertBefore(same,cursor)
   }
   if(same===cursor||!same.isEqualNode(child))syncNode(same,child)
   cursor=same.nextSibling
 }
 while(cursor){
   const old=cursor
   cursor=cursor.nextSibling
   old.remove()
 }
}
export function updateHTML(root,html){
 const template=document.createElement('template')
 template.innerHTML=html
 syncChildren(root,template.content)
}

let leavePage
export function setMain(html,title,enter,incremental=false){
 leavePage?.()
 leavePage=null
 if(incremental)updateHTML($('#main'),html)
 else $('#main').innerHTML=html
 $('#main').classList.toggle('with-table',!!$('.table-grid'))
 document.body.classList.toggle('in-game',!!$('#board-zone .play-panel'))
 document.title=title?title+' · Bàn Hội':'Bàn Hội · Chơi boardgame trực tuyến'
 leavePage=enter?.()
}
export const formData=form=>Object.fromEntries(new FormData(form))
export async function copy(text){
 try{await navigator.clipboard.writeText(text);toast('Đã sao chép')}
 catch{modal('Sao chép liên kết',field('url','Giữ để sao chép',text,'readonly'));$('#modal input').select()}
}
