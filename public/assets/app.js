import {$,$$,h,icon,clockGame,state,avatar,userName,game,action,link,only,field,area,select,toggle,submit,top,empty,pager,params,url,fmt,date,get,post,whenReadable,gameTag,rating,gamesList,numbers,member,admin,profileLink,results,route,formData,modal,copy,close,confirmBox,toast,theme,refresh,sound,now,setMain,error,updateHTML} from './ui.js'
import {header,livebar,home,stats,leaders,cards,roomList,catalogPage,playOptions,enterRoom,arrangeRoom,rulesField,rulesData,botField,botHint,pinOption,guide,suggest} from './browse.js'
import {authPage,signup,socialPage,settings,editPage,profile,historyPage,friendsPage,inbox,share,commentBox,detail,reportForm,tokenPage} from './account.js'
import {tableMarkup,redrawTable,connectionBadge,loadChat,sendChat,inviteDialog,ruleDialog,playersDialog,finalBox,replayPage,dmPage} from './room.js'
import {ticks,boardOps,boardClick} from './boards.js'
import {dashboard,manage,adminSubmit} from './admin.js'
let navigation=0,tableSeq=0,replayTimer=null,socketTimer=null,pulseTime=0,homeTimer=0,searchTimer=0,latestResult=0,queuedBefore=false,bootSeq=0,connectedOnce=false,authContinuation=null
let openingTicket=null,pulseSeq=0
// Các thẻ cùng trình duyệt dùng chung cookie. Chỉ phát tín hiệu, không truyền thông tin đăng nhập.
const sessions=typeof BroadcastChannel==='function'?new BroadcastChannel('banhoi-session'):null
sessions?.addEventListener('message',()=>bootstrap().catch(error))
const titles={games:'Trò chơi',ranking:'Bảng xếp hạng',rooms:'Tìm phòng',history:'Lịch sử',friends:'Bạn bè',profile:'Hồ sơ',settings:'Cài đặt',search:'Tìm kiếm',admin:'Quản trị',room:'Phòng chơi',inbox:'Thông báo',replay:'Xem lại',result:'Kết quả',guide:'Hướng dẫn',terms:'Điều khoản',contact:'Liên hệ',dm:'Tin nhắn',invite:'Lời mời'}
const is=(key)=>key===(route()[0]||'home')
function go(path){
 if(location.hash===path)navigate()
 else location.hash=path
}
function dialogForAuth(name,continuation=null){
 authContinuation=continuation
 authPage(name)
}
function requireMember(f){
 if(member())return f()
 dialogForAuth('login',f)
}
async function ensureUser(name=''){
 if(!state.user){await post('guest',{name});await bootstrap(false);sessions?.postMessage('changed')}
}
function syncBadge(){
 const badge=$('#table-head .connection')
 if(!badge)return
 const next=document.createElement('template')
 next.innerHTML=connectionBadge()
 if(!badge.isEqualNode(next.content.firstChild))badge.replaceWith(next.content.firstChild)
}
function wire(t){
 clearTimeout(socketTimer)
 state.socket?.removeAllListeners().disconnect()
 state.live=false
 openingTicket=null
 if(!window.io)return
 // Socket.IO chỉ hỏi vé khi đường truyền đã mở. Từ lúc gửi vé, mỗi lần đổi người phải nối lại.
 openingTicket=t
 const socket=state.socket=window.io(t.origin,{
  auth:send=>{
   if(openingTicket===t)openingTicket=null
   send({ticket:t.ticket})
  },
  transports:['websocket'],forceNew:true,reconnectionDelay:750,reconnectionDelayMax:4000
 })
 socket.on('connect',()=>{
  state.live=true
  // Tin nhắn và nước đi có thể đến trong lúc mở kết nối đầu tiên.
  if(connectedOnce || (state.user && (is('room')||is('dm'))))resync()
  else syncBadge()
  connectedOnce=true
 })
 const renew=async()=>{
   if(socket!==state.socket)return
   try{
     const ticket=await get('ticket',state.user?{auth:1}:{})
     if(socket===state.socket)wire(ticket)
   }catch{if(socket===state.socket)socketTimer=setTimeout(renew,4000)}
 }
 socket.on('connect_error',e=>{if(!socket.active){clearTimeout(socketTimer);socketTimer=setTimeout(renew,1500)}})
 socket.on('disconnect',reason=>{
  state.live=false;state.roomRead=null;syncBadge()
  if(reason==='io server disconnect'){clearTimeout(socketTimer);socketTimer=setTimeout(renew,500)}
 })
 socket.on('match',e=>{
   // Tín hiệu cũ có thể tới lúc trình duyệt đã báo ngoại tuyến. Khi có
   // mạng lại, resync sẽ đọc cả nước mới và kết quả nếu ván đã kết thúc.
   if(!navigator.onLine)return
   if(is('room')&&+route()[1]===e.id){
    if(e.finished)finished(e.match).catch(error)
    else{
     const m=state.table?.match
     if(clockGame(state.table?.slug)&&m?.id===e.match){
       if(m.version>=e.version)return
       // Nếu tín hiệu tới trước phản hồi chứa bàn, đừng tải cùng một nước hai lần.
       // Vẫn đọc phòng khi phản hồi đến muộn hoặc thất lạc.
       if(e.version===m.version+1&&$('.chess-board[data-sending]')){
         setTimeout(()=>{
           const current=state.table?.match
           if(current?.id===e.match&&current.version<e.version)syncTable().catch(error)
         },140)
         return
       }
     }
     syncTable().catch(error)
    }
   }else if(e.finished)pulse().catch(()=>{})
 })
 socket.on('table',e=>{
   if(is('room')&&+route()[1]===e.id)syncTable().catch(()=>{})
   else if(state.room?.id===e.id)pulse().catch(()=>{})
 })
 socket.on('queue',e=>{pulse().catch(()=>{});if(e.id)go('#room/'+e.id)})
 socket.on('lobby',()=>{clearTimeout(homeTimer);homeTimer=setTimeout(()=>updateLists().catch(()=>{}),500)})
 socket.on('chat',e=>{if(+$('#chat')?.dataset.room===e.id)loadChat().catch(()=>{})})
 socket.on('dm',e=>{if([e.from,e.to].includes(+$('#chat')?.dataset.user)){loadChat().catch(()=>{});if(!e.moderated&&e.from!==state.user.id)sound('chat')}})
 socket.on('social',()=>{if(is('friends'))navigate(false)})
 for(const event of ['broadcast','inbox'])socket.on(event,()=>{pulse().catch(()=>{});if(is('inbox'))navigate(false)})
 socket.on('account',async()=>{try{const b=await get('boot');if(!b.user && state.user)expired()}catch{}})
 socketTimer=setTimeout(renew,13*60*1000)
}
async function bootstrap(draw=true,renew=true){
 const id=++bootSeq
 ++pulseSeq
 const initial=draw&&is('home')?{home:1}:{}
 let o
 try{
   o=await get('boot',initial)
   if(id!==bootSeq)return
   state.csrf=o.csrf
   if(o.canRefresh&&renew){await refresh();o=await get('boot',initial)}
 }catch(e){
   // Phiên có thể đã được gia hạn. Đọc lại trước khi dùng dữ liệu khách cũ.
   if(e.name==='AbortError'){
    await whenReadable()
    if(id===bootSeq)return bootstrap(draw,renew)
    return
   }
   if(!o)throw e
 }
 if(id!==bootSeq)return
 const was=state.user?.id
 if(was!==o.user?.id){queuedBefore=false;latestResult=0}
 const {socket,home:listing,...data}=o
 Object.assign(state,data)
 theme(state.user?.theme||localStorage.getItem('banhoi-theme'))
 if(!state.socket||was!==state.user?.id||state.socketIdentity!==state.user?.id){
   state.socketIdentity=state.user?.id
   // Khi chưa gửi vé, giữ nguyên kết nối đang mở và dùng vé mới nhất của cùng máy chủ.
   if(state.socket?.active && openingTicket?.origin===socket.origin)openingTicket.ticket=socket.ticket
   else wire(socket)
 }
 header()
 if(draw)await navigate(true,listing?{...listing,games:data.games}:null)
}
function expired(){
 if(!state.user)return
 ++navigation;++tableSeq;clearTimeout(socketTimer);clearTimeout(replayTimer)
 state.user=null;state.room=null;state.queued=null;state.table=null;state.unread=0
 state.socket?.removeAllListeners().disconnect();state.socket=null;openingTicket=null;state.live=false
 close();header()
 setMain(empty('Phiên đã kết thúc','Đăng nhập lại để tiếp tục.','user',action('login','Đăng nhập','log-in','primary')))
}
window.addEventListener('expired',expired)
let nextRenew=0
// Số liệu có thể đến từ trang chủ, nhịp phiên hoặc lần đọc công khai.
// Cùng dùng một thứ tự để phản hồi chậm không ghi đè số liệu mới.
let statsSeq=0,statsExpiry=0
function expireStats(){
 clearTimeout(statsExpiry)
 statsExpiry=setTimeout(()=>showStats(null,statsSeq),16000)
}
function showStats(value,seq){
 if(seq!==statsSeq||!is('home')||!$('#stats'))return
 clearTimeout(statsExpiry)
 updateHTML($('#stats'),stats(value))
 if(value)expireStats()
}
// Mạng nối lại hoặc có thông báo cũng có thể gọi pulse ngoài lịch định kỳ.
// Chỉ giữ nhịp nền cho bàn đang mở hoặc khi đang chờ ghép trận.
const idleInBackground=()=>document.hidden&&!state.room&&!state.queued&&!is('room')
async function pulse(){
 if(!navigator.onLine||idleInBackground())return
 const visible=is('home')&&!document.hidden&&$('#stats')
 const request=visible?++statsSeq:0
 if(!state.user){
   if(visible)showStats(await get('stats'),request)
   return
 }
 const uid=state.user.id,seq=++pulseSeq
 const {stats:counts,...data}=await get('pulse',visible?{stats:1}:{})
 if(state.user?.id!==uid||seq!==pulseSeq)return
 if(data.uid!==uid){await bootstrap();return}
 if(counts)showStats(counts,request)
 const wasQueued=!!state.queued
 Object.assign(state,data)
 livebar();pulseTime=now()
 if(data.renewSoon && navigator.locks && performance.now()>=nextRenew){
   nextRenew=performance.now()+20000
   refresh(true).catch(()=>{})
 }
 if(wasQueued&&!state.queued&&!state.room)toast('Đã kết thúc tìm trận. Bạn có thể ghép lại.')
 if(state.room?.mode==='ranked' && state.room.state==='playing' && !is('room') && (wasQueued||!queuedBefore)){
   toast('Đã tìm được đối thủ!');go('#room/'+state.room.id)
 }
 queuedBefore=true
}
// Khi có thông báo sảnh, cập nhật số liệu tại chỗ để giữ tiêu điểm và vị trí cuộn.
const gameDetails=list=>JSON.stringify(list.map(({rooms,stars,reviews,...g})=>g))
function updateShelf(list){
 const root=$('#home-games')
 const lucky=$('#lucky')
 if(lucky)lucky.disabled=!list.length
 const signature=gameDetails(list)
 if(signature!==shelfSignature){
  const active=document.activeElement
  const id=active.closest('[data-box]')?.dataset.box
  updateHTML(root,showcase?showcase.games(list):cards(list))
  shelfSignature=signature
  if(id){
    const same=$$('[data-box]',root).find(el=>el.dataset.box===id)
    const selector=active.matches('button')?'button':active.matches('.box-rules')?'.box-rules':active.closest('.meta')?'.meta a':'h3 a'
    const next=same&&$(selector,same)
    ;(next||$('#choose-title'))?.focus({preventScroll:true})
  }
  return
 }
 for(const el of $$('.game-card',root)){
  const g=list.find(g=>g.slug===$('[data-game]',el)?.dataset.game)
  if(!g)continue
  const stars=$('.rating',el),rooms=$('.meta a',el)||$('.meta',el).lastElementChild
  const score=g.stars?Number(g.stars).toFixed(1):'Chưa đánh giá'
  if(stars&&(stars.title!==g.reviews+' đánh giá'||stars.textContent.trim()!==score))stars.outerHTML=rating(g)
  const count=' '+fmt(g.rooms)+' phòng mở'
  if(rooms&&rooms.lastChild.textContent!==count)rooms.lastChild.textContent=count
 }
}
// Tránh thay các nút khi máy chủ báo cùng một danh sách. Nếu thứ tự
// thay đổi, bám theo đúng phòng hoặc hồ sơ, không bám theo số thứ tự.
function refreshList(root,html){
 const active=document.activeElement
 const held=root.contains(active)
 updateHTML(root,html)
 if(!held||document.activeElement===active)return
 const target=$$('a,button',root).find(el=>el.tagName===active.tagName&&
   (el.matches('a')?el.href===active.href:
     el.dataset.action===active.dataset.action&&el.dataset.code===active.dataset.code&&el.dataset.mode===active.dataset.mode))
 const fallback=$('.section-head a',root.closest('section'))
 ;(target||fallback)?.focus({preventScroll:true})
}
let shelfSignature='',showcase=null,homeRequest=0
async function updateLists(){
 if(!is('home')&&!is('rooms')&&!is('games'))return
 const current=location.hash,token=navigation
 if(!is('home')){
   const games=await get('games')
   if(current!==location.hash||token!==navigation)return
   state.games=games
   if(!$('#modal').open&&!$('.filters:focus-within'))await navigate(false)
   return
 }
 if(document.hidden)return
 const request=++statsSeq
 const info=await get('home')
 if(current!==location.hash||token!==navigation||!$('#stats'))return
 const slug=$('#home-filter .selected')?.dataset.game||''
 state.games=info.games
 showStats(info.stats,request)
 updateShelf(state.games)
 refreshList($('#home-rank'),leaders(info.leaders,'all',0,true))
 await filterHome(slug,info.rooms)
}
function selectFilter(slug){
 $$('#home-filter button').forEach(b=>{
  b.classList.toggle('selected',b.dataset.game===slug)
  b.setAttribute('aria-pressed',String(b.dataset.game===slug))
 })
}
async function filterHome(slug,initial=null){
 const root=$('#home-rooms'),request=++homeRequest
 if(!root)return
 const current=()=>request===homeRequest&&root.isConnected&&is('home')
 selectFilter(slug)
 root.setAttribute('aria-busy','true')
 try{
   const rooms=!slug&&initial?initial:(await get('rooms',{game:slug,state:'waiting'})).items.slice(0,5)
   if(!current())return
   refreshList(root,roomList(rooms,true,slug))
   root.dataset.filter=slug
 }catch(e){
   if(!current())return
   selectFilter(root.dataset.filter||'')
   throw e
 }finally{
   if(current())root.removeAttribute('aria-busy')
 }
}
async function syncTable(){
 if(!navigator.onLine||!is('room')||!$('#board-zone')||!state.user)return
 const id=Number(route()[1]),seq=++tableSeq
 if(state.closing===id)return
 try{
  const r=await get('room',{id})
  if(seq!==tableSeq||!is('room')||+route()[1]!==id||state.closing===id)return
  const last=state.table?.match?.id
  if(state.roomRead!==true){state.roomRead=true;syncBadge()}
  redrawTable(r)
  // Khán giả không có lịch sử riêng. Chỉ lấy kết quả ván vừa xem khi bàn chuyển về phòng chờ.
  if(last && state.table===r && !r.match && (r.watching || r.last?.id===last))await finished(last,true)
 }catch(e){
   if(e.name==='AbortError'||state.closing===id||!is('room')||+route()[1]!==id||seq!==tableSeq)return
   if((e.status===403||e.status===404)&&seq===tableSeq && is('room')&&+route()[1]===id){
    const last=state.table?.match?.id
    await pulse()
    if(last)try{const o=await get('summary',{id:last});if(o.people.some(p=>p.user_id===state.user.id)){if(is('room')&&+route()[1]===id)go('#result/'+last);return}}catch{}
    if(is('room')&&+route()[1]===id){go('#rooms');toast('Bạn đã rời bàn hoặc phòng đã đóng.')}
   }else if(e.status!==409){
     if(state.roomRead!==false){state.roomRead=false;syncBadge()}
     throw e
   }
 }
}
async function finished(id,noRefresh=false){
 if(latestResult===id || !is('room') || !state.table)return
 const room=state.table.id,uid=state.user?.id
 if(state.table.match && state.table.match.id!==id)return
 latestResult=id;state.autoplay=false
 let o
 try{[o]=await Promise.all([get('summary',{id}),pulse()])}
 catch(e){
  if(latestResult===id)latestResult=0
  if(e.name!=='AbortError')throw e
  // Bàn có thể đã chuyển sang phòng chờ nên đồng bộ phòng sẽ không báo kết quả nữa.
  await whenReadable()
  const r=state.table
  if(is('room')&&+route()[1]===room&&r?.id===room&&state.user?.id===uid&&
     (r.match?.id===id||r.last?.id===id||r.watching))return finished(id,noRefresh)
  return
 }
 if(!is('room')||+route()[1]!==room)return
 if(o.is_ranked||o.state==='void'){close();go('#result/'+id);return}
 if(!noRefresh)await syncTable()
 if(!is('room')||+route()[1]!==room||(state.table?.match&&state.table.match.id!==id))return
 sound('finish');modal('Kết quả',finalBox(o))
}
async function afterMove(res){
 if(res?.finished)return finished(res.match)
 const r=state.table,m=r?.match
 if(res&&clockGame(r?.slug)&&m?.id===res.match&&is('room')&&+route()[1]===r.id){
   if(m.version>=res.version)return
   const view=res.view
   if(view?.id===m.id&&view.me===m.me&&view.version===res.version&&view.version===m.version+1){
     redrawTable({...r,match:view})
     return
   }
 }
 return syncTable()
}
// Giữ hộp chọn trên màn hình cho tới khi bàn đã sẵn sàng. Vẫn khóa nút gửi
// trong suốt lần chuyển trang, kể cả khi mạng chậm.
function openTable(id){
 const path='#room/'+id
 if(is('invite')||location.hash===path)history.replaceState(null,'',location.pathname+path)
 else history.pushState(null,'',path)
 return navigate()
}
async function navigate(reset=true,firstHome=null){
 const token=++navigation
 ++statsSeq
 clearTimeout(statsExpiry)
 const [name='home',id,mode,watchToken]=route(),page=name||'home'
 const watch=mode==='watch',inv=watch?watchToken:mode
 if(page!=='replay'||reset){state.autoplay=false;clearTimeout(replayTimer)}
 const entering=page==='room'&&$('#modal[open] form[data-busy]:is([data-form=play-options],[data-form=join],[data-form=room-options])')
 if(reset && !entering && $('#modal').open)close()
 if(reset)header()
 if(page!=='room'||Number(id)!==state.table?.id)state.table=null
 if(['dm','room','profile','replay','result'].includes(page)&&id&&!/^[1-9]\d{0,15}$/.test(id)){
   setMain(empty('Đường dẫn không hợp lệ','','map',link('#home','Về trang chủ')));return
 }
 const privatePages=['friends','history','inbox','dm','profile','settings','admin','room','replay']
 if(!state.user&&privatePages.includes(page)&&!(page==='profile'&&id)){
   setMain(empty('Đăng nhập để tiếp tục','Bạn có thể đăng nhập hoặc đăng ký thành viên.','user-round',action('login','Đăng nhập','log-in','primary')+action('register','Đăng ký')));return
 }
 if((['friends','dm'].includes(page)&&!member())||(page==='admin'&&!admin())){
   setMain(empty('Bạn chưa có quyền truy cập','Tính năng này yêu cầu tài khoản phù hợp.','lock-keyhole',link('#home','Về trang chủ')));return
 }
 const started=location.hash
 try{
  let html
  switch(page){
    case 'home':{
     const [info,skin]=await Promise.all([firstHome||get('home'),
        $('#landing-style')?import('./landing.js').catch(()=>null):null])
     if(token!==navigation||started!==location.hash)return
     state.games=info.games
     showcase=skin
     shelfSignature=gameDetails(state.games)
     html=home(info,skin)
     break
    }
    case 'rooms':case 'games':case 'search':case 'ranking':html=await catalogPage(page);break
    case 'game':html=await detail(id);break
    case 'room':{
     const r=await get('room',{id})
     if(token!==navigation||started!==location.hash)return
     if(!r.watching&&r.seats.some(p=>p.user_id===state.user?.id)){
       const {id,code,state:status,version,mode,slug}=r
       state.room={id,code,state:status,version,mode,slug}
       state.queued=null
     }
     html=tableMarkup(r)
     pulse().catch(()=>{})
     break
    }
    case 'profile':html=await profile(id);break
    case 'history':html=await historyPage();break
    case 'friends':html=await friendsPage();break
    case 'inbox':html=await inbox();break
    case 'dm':html=await dmPage(id);break
    case 'settings':html=settings();break
    case 'signup':html=signup();break
    case 'replay':{
     const snapshot=await get('replay',{id,seq:params().seq||0})
     // Tránh ghi đè bàn đang chơi khi phản hồi xem lại của trang cũ đến trễ.
     if(token!==navigation||started!==location.hash)return
     if(snapshot.seq>=snapshot.version)state.autoplay=false
     html=replayPage(snapshot)
     break
    }
    case 'result':html=`<div class="panel narrow">${finalBox(await get('summary',{id}),true)}</div>`;break
    case 'invite':html=!/^\d{6}$/.test(id)||!/^[\w-]{43}$/.test(inv)?empty('Liên kết mời không hợp lệ','Hãy xin chủ phòng một liên kết mới.','mail',link('#rooms','Tìm phòng')):empty((watch?'Lời mời xem phòng #':'Lời mời vào phòng #')+id,'Liên kết có hiệu lực trong 15 phút.','mail',action('open-invite','Nhận lời mời','door-open','primary'));break
    case 'verify':case 'reset':case 'unsubscribe':html=tokenPage(page,id);break
    case 'admin':html=await dashboard();break
    case 'guide':case 'terms':case 'contact':html=guide(page);break
    default:html=empty('Không tìm thấy trang','','map',link('#home','Về trang chủ'))
  }
  if(token!==navigation||started!==location.hash)return
  if(entering?.isConnected)close()
  const incremental=!reset&&(
    (page==='replay'&&$('.replay .board-label')?.dataset.match===id)||
    (['games','rooms'].includes(page)&&$('.filters')?.dataset.path===page))
  setMain(html,page==='game'?game(id)?.name:titles[page],
    page==='home'&&showcase?()=>showcase.start(playOptions):null,incremental)
  if(page==='home')expireStats()
  if(page==='replay')$('#time-control').value=state.replay.seq
  livebar();ticks()
  if(reset)scrollTo({top:0,left:0,behavior:'instant'})
  if($('#chat'))loadChat().catch(error)
  if(page==='invite'&&/^\d{6}$/.test(id)&&/^[\w-]{43}$/.test(inv))enterRoom(id,'invite',watch,inv)
  if(page==='replay'&&state.autoplay){
   replayTimer=setTimeout(()=>seek(state.replay.seq+1,true),1050)
  }
 }catch(e){
  if(token!==navigation)return
  if(e.name==='AbortError'){
   await whenReadable()
   if(token===navigation&&started===location.hash)return navigate(reset)
   return
  }
  if(entering?.isConnected)close()
  if(page==='room')pulse().catch(()=>{})
  setMain(empty('Chưa mở được trang',e.message,'circle-alert',action('retry','Thử lại','refresh-cw','primary')+link('#home','Trang chủ')))
 }
}
function seek(seq,auto=false){
 clearTimeout(replayTimer)
 state.autoplay=auto && seq<state.replay.version
 history.replaceState(null,'',url('replay/'+state.replay.id,{seq}))
 navigate(false)
}
async function runAction(b){
 const d=b.dataset,op=d.action
 if(boardOps.includes(op))return boardClick(op,d,afterMove)
 const r=state.table
 switch(op){
 case 'retry':return bootstrap()
 case 'online-info':
   return modal('Ai đang trực tuyến?',`<p>Bàn Hội đếm thành viên và người chơi ở chế độ khách có kết nối trong 25 giây gần nhất. Mỗi tài khoản chỉ tính một lần, kể cả khi mở nhiều tab hoặc dùng nhiều thiết bị.</p><p>Đối thủ máy và người chỉ xem sảnh mà chưa đăng nhập hay vào chơi đều không được tính.</p><p>Khi bạn đóng trang, có thể mất khoảng nửa phút để số người giảm.</p>`)
 case 'dismiss':close();authContinuation=null;break
 case 'login':case 'register':case 'guest':case 'forgot':{
   const enter=$('[data-form="join"]')
   if(enter && op==='login'){
     const data=formData(enter)
     authContinuation=()=>enterRoom(/^[0-9]{6}$/.test(data.code)?data.code:'',data.pin!==undefined?'ask':'public',!!data.watch,data.token)
   }
   return authPage(op)
 }
 case 'social':{
   const res=await post('oauth.begin',{intent:'login',provider:d.provider})
   location.assign(res.url);break
 }
 case 'social-settings':return socialPage(d.provider,state.linked.includes(d.provider))
 case 'logout':
   if(state.room && state.room.state==='playing' && !(await confirmBox('Đăng xuất?', 'Bạn đang trong ván. Sau thời gian chờ, ván hạng sẽ tính thua hoặc máy sẽ chơi thay.','Đăng xuất')))return
   await post('logout');close();await bootstrap(false,false);sessions?.postMessage('changed');go('#home');break
 case 'account':{
   const menu=$('#account-list');menu.hidden=!menu.hidden;b.setAttribute('aria-expanded',String(!menu.hidden));break
 }
 case 'create':return requireMember(()=>arrangeRoom(null,d.game))
 case 'code':return enterRoom()
 case 'enter-room':return enterRoom(d.code,d.access,d.watch==='1')
 case 'open-invite':{
   const [,code,mode,token]=route()
   return enterRoom(code,'invite',mode==='watch',mode==='watch'?token:mode)
 }
 case 'play-options':return playOptions(d.game,d.mode)
 case 'home-filter':return filterHome(d.game)
 case 'copy':return copy(d.url)
 case 'cancel':await post('cancel');state.queued=null;close();await pulse();toast('Đã hủy tìm trận');break
 case 'room-edit':return arrangeRoom(r)
 case 'invite':return inviteDialog()
 case 'invite-link':case 'invite-user':{
   if(!r||+d.room!==r.id)return
   const invite=await post('invite',{id:r.id,watch:d.watch==='1',user:d.user})
   if(!b.isConnected||!$('#modal').open||state.table?.id!==r.id)return
   if(op==='invite-link')return share(invite.url)
   b.textContent='Đã mời';b.dataset.sent='1';break
 }
 case 'rules':return ruleDialog(r.slug)
 case 'players':return playersDialog()
 case 'kick':case 'close-room':case 'leave':{
   const title=op==='kick'?'Mời ghế '+d.seat+' ra khỏi phòng?':op==='close-room'?'Đóng phòng?':'Rời phòng?'
   if(!(await confirmBox(title,op==='close-room'?'Mọi người sẽ rời bàn.':'Bạn có thể tiếp tục chơi ở một phòng khác.','Xác nhận',true)))return
   if(op==='kick'){await post(op,{id:r.id,seat:d.seat});return syncTable()}
   state.closing=r.id;tableSeq++
   try{
     await post(op==='close-room'?'close':op,{id:r.id})
     ++pulseSeq;state.room=null;state.table=null;go('#rooms')
   }finally{state.closing=null}
   break
 }
 case 'bot':case 'ready':case 'start':{
   const mine=r.seats.find(x=>x.user_id===state.user.id)
   try{await post(op,{id:r.id,...(op==='bot'?{seat:+d.seat}:{ready:!mine?.ready})})}
   finally{await syncTable()}
   return
 }
 case 'react':return sendChat(d.text)
 case 'older':return loadChat(d.id)
 case 'load-chat':return loadChat()
 case 'to-chat':case 'to-board':{
   const target=$(op==='to-chat'?'#chat':'#board-zone')
   if(target){target.focus({preventScroll:true});target.scrollIntoView({block:'start',behavior:'instant'})}
   break
 }
 case 'seek':return seek(+d.seq)
 case 'auto-replay':return seek(state.replay.seq>=state.replay.version?0:state.replay.seq,!state.autoplay)
 case 'sound':{
   const u=state.user
   state.user=await post('preferences',{theme:u.theme,sound_on:!u.sound_on,web_on:!!u.web_on,email_invites:!!u.email_invites,newsletter:!!u.newsletter})
   sound();b.innerHTML=icon(state.user.sound_on?'volume-2':'volume-x');b.title=state.user.sound_on?'Tắt âm thanh':'Bật âm thanh';b.setAttribute('aria-label',b.title);break
 }
 case 'edit-profile':case 'change-email':case 'change-pass':case 'delete-account':return editPage(op)
 case 'resend':await post('email.resend');toast('Đã đưa thư xác nhận vào hàng đợi.');break
 case 'friend':return requireMember(async()=>{
    if(['block','remove'].includes(d.op)&& !(await confirmBox('Xác nhận',d.op==='block'?'Chặn sẽ hủy quan hệ bạn bè, lời mời và tin nhắn mới.':'Gỡ kết nối hoặc lời mời này?','Đồng ý',true)))return
    await post('friend',{do:d.op,user:d.user});await navigate(false);toast('Đã cập nhật danh sách bạn bè.')
 })
 case 'report':if(!state.user)return dialogForAuth('login',()=>reportForm(d));return reportForm(d)
 case 'like':return requireMember(async()=>{await post('like',{id:d.id,value:!!+d.value});await navigate(false)})
 case 'review':case 'edit-comment':case 'reply':case 'edit-mine':return requireMember(async()=>{
    const slug=route()[1]
    const data=op==='edit-mine'?(await get('comments',{game:slug})).mine:op==='edit-comment'?state.comments.find(c=>c.id===+d.id):op==='reply'?{parent:d.id}:{}
    commentBox({...data,parent:data?.parent_id||data?.parent},slug)
 })
 case 'delete-comment':if(await confirmBox('Xóa bình luận?','Bình luận đã xóa sẽ biến mất khỏi trang trò chơi.','Xóa',true)){await post('comment',{do:'delete',id:d.id});await navigate(false)}break
 case 'read':await post('read',{id:d.id});await pulse();if(d.link?.startsWith('#'))go(d.link);else await navigate(false);break
 case 'read-all':await post('read');await pulse();await navigate(false);break
 case 'share':return share(d.url)
 case 'native-share':return navigator.share({title:'Bàn Hội',url:d.url})
 case 'manage':case 'compose':return manage({...d,label:b.textContent.trim()})
 case 'support':modal('Gửi phản hồi',`<form class="stack" data-form="support">${area('body','Mô tả vấn đề','',490)}${submit('Gửi phản hồi','send')}</form>`);break
 }
}
async function submitForm(f){
 const a=formData(f),op=f.dataset.form
 if(a.repeat!==undefined && a.repeat!==a.password)throw Error('Hai mật khẩu chưa khớp.')
 if(a.password && new TextEncoder().encode(a.password).length>72)throw Error('Mật khẩu vượt quá 72 byte.')
 switch(op){
 case 'search':$('#suggest').hidden=true;go(url('search',a));break
 case 'filters':go(url(f.dataset.path,a));break
 case 'oauth.begin':{
   const res=await post(op,a)
   if(res.url){location.assign(res.url);return}
   close();await bootstrap();toast('Đã ngắt liên kết.');break
 }
 case 'register':case 'login':case 'guest':{
   if(a.social)a.social=true
   await post(op,a)
   if(is('signup'))history.replaceState(null,'',location.pathname+'#home')
   const next=authContinuation;authContinuation=null;close()
   await bootstrap(false)
   sessions?.postMessage('changed')
   if(next && member()){await next();return}
   await navigate(false);toast(op==='register'?'Đã tạo tài khoản.':'Xin chào '+state.user.display_name+'!')
   break
 }
 case 'forgot':await post(op,a);modal('Kiểm tra email','<p>Nếu email đã được xác thực, bạn sẽ nhận liên kết đặt lại mật khẩu trong ít phút. Ở bản thử, thư nằm trong thư mục thư thử trên máy.</p>');break
 case 'reset':case 'verify':case 'unsubscribe':
   await post(op,a);history.replaceState(null,'','#home');await bootstrap();toast(op==='verify'?'Đã xác thực email.':op==='unsubscribe'?'Đã ngừng nhận bản tin.':'Mật khẩu đã được thay đổi.');if(op==='reset')authPage('login');break
 case 'join':{
   await ensureUser(a.name)
   const r=await post(a.watch?'watch':'join',a)
   return openTable(r.id)
 }
 case 'play-options':{
   if(a.mode==='ranked'&&!member())return dialogForAuth('login',()=>playOptions(a.game,'ranked'))
   await ensureUser(a.name)
   const r=await post(a.mode==='ranked'?'ranked':'quick',{game:a.game,capacity:+a.capacity,solo:a.mode==='solo',...(a.mode==='solo'?{botLevel:a.botLevel}:{})})
   if(r.id)return openTable(r.id)
   close();await pulse();break
 }
 case 'room-options':{
   const room=await post(f.dataset.id?'settings':'create',{...a,id:f.dataset.id,seconds:+a.seconds,capacity:+a.capacity,spectators:!!a.spectators,rules:rulesData(f)})
   if(!f.dataset.id)return openTable(room.id)
   close();await pulse();await syncTable();break
 }
 case 'message':return sendChat(a.body,true)
 case 'profile.save':case 'preferences':{
   if(op==='profile.save')a.favorites=new FormData(f).getAll('favorites')
   if(op==='preferences')for(const key of ['web_on','sound_on','newsletter','email_invites'])a[key]=!!a[key]
   state.user=await post(op,a);close();theme(state.user.theme);localStorage.setItem('banhoi-theme',state.user.theme);header();await navigate(false);toast('Đã lưu thay đổi.');break
 }
 case 'email.change':case 'password.change':
   await post(op,a);close();toast(op==='email.change'?'Kiểm tra thư xác nhận ở email mới.':'Đã đổi mật khẩu và thu hồi các phiên khác.');break
 case 'account.delete':await post(op,a);close();await bootstrap(false,false);sessions?.postMessage('changed');go('#home');toast('Đã xóa tài khoản.');break
 case 'comment':await post('comment',a);close();state.games=await get('games');await navigate(false);toast('Đã cập nhật bình luận.');break
 case 'report':await post('report',{...a,reason:a.kind+' · '+a.reason});close();toast('Đã chuyển báo cáo đến quản trị viên.');break
 case 'support':{const {id}=await post('support',a);close();toast('Đã gửi phản hồi #'+id+' tới quản trị viên.');break}
 case 'admin':await adminSubmit(f);state.games=await get('games');await navigate(false);break
 }
}
document.addEventListener('click',async ev=>{
 const btn=ev.target.closest('[data-action]')
 if(ev.target===$('#modal')){
   const m=ev.target.getBoundingClientRect()
   if(ev.clientX<m.left||ev.clientX>m.right||ev.clientY<m.top||ev.clientY>m.bottom){close();authContinuation=null}
 }
 const menu=$('#account-list')
 if(menu && !ev.target.closest('.account-menu .profile-toggle')){menu.hidden=true;$('.profile-toggle')?.setAttribute('aria-expanded','false')}
 if($('#suggest')&&!ev.target.closest('#searchbox'))$('#suggest').hidden=true
 const a=ev.target.closest('a[href^="#"]')
 if(a && a.id!=='skip'){
   if($('#modal').open)close()
   if(a.hash===location.hash){ev.preventDefault();navigate()}
 }
 if(!btn||btn.disabled)return
 // Các ô giữ nguyên qua nhiều lượt. Socket có thể báo lượt mới trước khi
 // phản hồi HTTP cũ về, nên mỗi lệnh chỉ khóa nút trong phiên bản của nó.
 const match=boardOps.includes(btn.dataset.action)&&state.table?.match
 const lock=match?match.id+'/'+match.version:'1'
 if(btn.dataset.busy===lock)return
 btn.dataset.busy=lock
 try{await runAction(btn)}catch(e){error(e)}finally{
   if(btn.dataset.busy===lock)delete btn.dataset.busy
   if(btn.dataset.sent)btn.disabled=true
 }
})
document.addEventListener('submit',async e=>{
 const f=e.target
 if(!f.dataset.form)return
 e.preventDefault()
 if(f.dataset.busy)return
 f.dataset.busy='1'
 const btn=$('button[type="submit"]',f)||$('button:not([type])',f)
 if(btn)btn.disabled=true
 try{await submitForm(f)}catch(err){error(err)}finally{delete f.dataset.busy;if(btn)btn.disabled=false}
})
document.addEventListener('change',e=>{
 const el=e.target
 if(el.name==='game'&&el.closest('dialog')){
  const g=game(el.value)
  if(!g)return
  const current=+$('#capacity select')?.value
  $('#capacity').innerHTML=select('capacity','Số người',numbers(g.max_players),Math.min(current||2,g.max_players))
  if($('#rule-option'))$('#rule-option').innerHTML=rulesField(g)
  if($('#bot-field'))$('#bot-field').innerHTML=botField(g,$('#bot-field select')?.value)
 }
 if(['botLevel','mode','game'].includes(el.name)&&el.closest('dialog')&&$('#bot-field')){
  const opts=formData(el.form)
  const show=!opts.mode||opts.mode==='solo'
  $('#bot-field').hidden=$('#bot-note').hidden=!show
  if(show)$('#bot-note').textContent=botHint(game(opts.game),opts.botLevel)
 }
 if(el.name==='access')pinOption()
 if(el.id==='time-control')seek(+el.value)
})
document.addEventListener('input',e=>{if(e.target.closest('#searchbox'))suggest(e.target)})
document.addEventListener('keydown',e=>{
 if(e.key==='Escape'){
  if($('#suggest'))$('#suggest').hidden=true
  if($('#account-list'))$('#account-list').hidden=true
  authContinuation=null
 }
 if(!$('#modal').open && is('replay') && state.replay && !e.target.closest('input,textarea,select') && ['ArrowLeft','ArrowRight'].includes(e.key)){
    e.preventDefault();seek(Math.max(0,Math.min(state.replay.version,state.replay.seq+(e.key==='ArrowLeft'?-1:1))))
 }
})
$('#skip').onclick=e=>{e.preventDefault();$('#main').focus()}
window.addEventListener('hashchange',()=>navigate())
window.addEventListener('offline',()=>{state.roomRead=false;syncBadge();showStats(null,++statsSeq)})
function resync(){
 syncBadge()
 if(!navigator.onLine)return
 pulse().catch(()=>{});syncTable().catch(()=>{});loadChat().catch(()=>{})
}
window.addEventListener('online',resync)
window.addEventListener('reads-resumed',resync)
document.addEventListener('visibilitychange',()=>{if(!document.hidden)resync()})
// Khi WebSocket gián đoạn, bàn đang mở vẫn đọc được lượt mới và tin nhắn qua HTTP.
// Chỉ rút ngắn nhịp đọc ở thẻ người dùng đang nhìn. Không chồng các đợt đọc lên nhau.
let pulsing=false,lastPoll=performance.now()
setInterval(async()=>{
 if(pulsing||!navigator.onLine)return
 if(!state.user&&(document.hidden||!is('home')||!$('#stats')))return
 if(idleInBackground())return
 const fallback=!document.hidden&&((!state.live&&(is('room')||is('dm')||state.queued))||(is('room')&&state.roomRead===false))
 const at=performance.now()
 if(at-lastPoll<(fallback?1450:6450))return
 pulsing=true;lastPoll=at
 try{
   const reads=[]
   if(!fallback||state.queued||now()-pulseTime>=5000)reads.push(pulse())
   if(is('room'))reads.push(syncTable())
   if(!state.live)reads.push(loadChat())
   await Promise.allSettled(reads)
 }finally{pulsing=false}
},500)
setInterval(()=>{if(!document.hidden&&is('home'))updateLists().catch(()=>{})},20000)
setInterval(ticks,250)
const q=new URLSearchParams(location.search)
if(!location.hash){
 if(q.has('room'))history.replaceState(null,'',url('rooms',{q:q.get('room')}))
 if(q.has('result')||q.has('profile')){const key=q.has('result')?'result':'profile';history.replaceState(null,'','#'+key+'/'+encodeURIComponent(q.get(key)))}
}
if(['room','result','profile'].some(key=>q.has(key)))history.replaceState(null,'',location.pathname+location.hash)
if(q.has('oauth_error')){history.replaceState(null,'',location.pathname+'#home');toast('Đăng nhập mạng xã hội chưa thành công.',true)}
bootstrap().catch(e=>{
 if(e.name!=='AbortError')setMain(empty('Chưa kết nối được Bàn Hội',e.message,'wifi-off',action('retry','Thử lại','refresh-cw','primary')))
})
