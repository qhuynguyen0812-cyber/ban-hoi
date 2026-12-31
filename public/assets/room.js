import {$,$$,h,icon,clockGame,state,avatar,userName,game,printBoard,botNames,action,link,only,field,area,select,toggle,submit,top,empty,pager,params,url,fmt,date,get,post,gameTag,rating,gamesList,member,admin,profileLink,results,route,formData,modal,copy,close,confirmBox,toast,sound,now,updateHTML} from './ui.js'
import {reportBtn} from './account.js'
import {board,ticks,mark} from './boards.js'
import {transition} from './motion.js'
export function chatShell(room,peer,readOnly=false){
 const attr=room?`data-room="${room}"`:`data-user="${peer}"`
 return `<section tabindex="-1" class="panel chat ${!room?'private-chat':''}" id="chat" ${attr}>
 <div class="line"><h3>${icon('messages-square',20)} ${room?'Trò chuyện':'Tin nhắn riêng'}</h3><div class="actions">${room?action('to-board','Về bàn','arrow-up','mini pale chat-jump'):''}${only('load-chat','Tải lại','refresh-cw')}</div></div><div class="messages" id="messages" role="log" aria-live="polite"><small>Đang tải tin…</small></div>
 ${readOnly?'<p class="hint">Khán giả chỉ đọc cuộc trò chuyện.</p>':`<div class="reactions">${['👍','😄','❤️','👏','🤔','🎉'].map(item=>`<button data-action="react" aria-label="Gửi ${item}" data-text="${item}">${item}</button>`).join('')}</div>
 <form class="message-form" data-form="message"><input autocomplete="off" class="form-control" maxlength="600" name="body" placeholder="Nhập tin nhắn…" aria-label="Tin nhắn" required><button class="button primary square" aria-label="Gửi">${icon('send')}</button></form>`}</section>`
}
// Khi đổi phòng, khung chat cũ có thể còn hiển thị trong lúc tải trang kế tiếp.
// Tín hiệu nối lại socket không được đọc hoặc gửi vào phòng đã rời.
function currentChat(el){
 if(!el||!state.user||el!==$('#chat'))return false
 const [page,id]=route()
 const room=Number(el.dataset.room)
 if(room)return page==='room'&&+id===room&&state.table?.id===room&&state.closing!==room
 return page==='dm'&&+id===Number(el.dataset.user)
}
let chatSeq=0
export async function loadChat(before=null){
 const el=$('#chat')
 if(!currentChat(el))return
 const seq=++chatSeq
 const page=id=>get('messages',{...el.dataset,...id?{before:id}:{}})
 const current=()=>seq===chatSeq&&currentChat(el)
 const o=await page(before)
 if(!current())return
 const list=$('#messages',el),rows=$$('.msg',list)
 const atEnd=()=>list.scrollTop+list.clientHeight+50>=list.scrollHeight
 // Giữ tin đang đọc ở đúng vị trí. Nếu nó nằm ở trang trước, đọc lại cả
 // trang đó để vẫn loại được tin đã bị ẩn. Không truy vấn quá số trang đã mở.
 const visible=()=>{
   const top=list.getBoundingClientRect().top
   return rows.find(node=>node.getBoundingClientRect().bottom>top)
 }
 if(!before&&o.more&&!atEnd()){
   const anchor=Number(visible()?.dataset.key.slice(4))
   let remaining=Math.ceil(rows.length/o.items.length)
   while(o.more&&o.items[0].id>anchor&&remaining>0){
     remaining--
     const older=await page(o.items[0].id)
     if(!current())return
     o.items.unshift(...older.items)
     o.more=older.more
   }
 }
 const prev=list.scrollHeight
 const html=(o.more?action('older','Xem tin cũ','history','plain mini',`data-id="${o.items[0].id}"`):'')+o.items.map(m=>{
   const own=m.sender_id===state.user.id
   return `<div data-key="msg-${m.id}" class="msg ${own?'own':''}">${own?'':avatar(m,'small')}<div class="bubble"><div><b>${own?'Bạn':m.role==='guest'?h(m.display_name):`<a href="#profile/${m.sender_id}">${h(m.display_name)}</a>`}</b><small>${date(m.sent_at,true)}</small>${own?'':reportBtn(m.sender_id,`data-message="${m.id}"`)}</div><p>${h(m.body)}</p></div></div>`
 }).join('')
 if(before){
   $('[data-action="older"]',list)?.remove()
   list.insertAdjacentHTML('afterbegin',html)
   list.scrollTop+=list.scrollHeight-prev
 }else{
   const last=rows.at(-1)?.dataset.key,latest=o.items.at(-1)
   const sent=latest?.sender_id===state.user.id&&last!=='msg-'+latest.id
   const follow=atEnd()||!last||sent
   const keys=new Set(o.items.map(m=>'msg-'+m.id))
   const top=list.getBoundingClientRect().top
   const anchor=!follow&&rows.find(n=>keys.has(n.dataset.key)&&n.getBoundingClientRect().bottom>top)
   const y=anchor&&anchor.getBoundingClientRect().top
   for(const row of rows)if(!keys.has(row.dataset.key))row.remove()
   updateHTML(list,html||'<small class="chat-empty">Chưa có tin nhắn. Chào mọi người nhé!</small>')
   if(follow)list.scrollTop=list.scrollHeight
   else if(anchor)list.scrollTop+=anchor.getBoundingClientRect().top-y
 }
}
export async function sendChat(body,fromInput=false){
 const target=$('#chat')
 if(!currentChat(target)||!body.trim())return
 // Trả tiêu điểm ngay khi bấm Gửi. Phản hồi muộn không được kéo người
 // đã quay về bàn xuống ô nhập hoặc xóa bản nháp khi chỉ gửi biểu tượng.
 const input=fromInput&&$('input[name="body"]',target)
 if(input)input.focus({preventScroll:true})
 await post('message',{...target.dataset,body})
 if(!currentChat(target))return
 if(input&&input.value===body)input.value=''
 await loadChat()
}
export async function dmPage(uid){
 const {person,rel}=await get('profile',{id:uid})
 if(rel?.status!=='accepted')return empty('Chưa thể nhắn tin','Cần kết bạn trước khi nhắn tin riêng.','lock-keyhole',link('#profile/'+uid,'Xem hồ sơ'))
 return `<div class="narrow wide-chat">${top(person.display_name,person.online?'Đang online':'Ngoại tuyến',link('#friends','Bạn bè','users'))}${chatShell(null,uid)}</div>`
}
const inviteToWatch=r=>r.state==='playing'||r.seats.length>=r.capacity
const isHost=r=>r.host_id===state.user?.id
const me=r=>r.seats.find(p=>p.user_id===state.user?.id)
const canStart=r=>r.seats.length>=2 && r.seats.every(p=>p.ready&&(p.online||!p.user_id))
export function ruleText(r){
 const v=r.rules
 if(clockGame(r.slug))return v.clock/60+' phút mỗi bên'
 return ({sac:v.hand+' lá ban đầu',ludo:v.safe?'Vạch an toàn':'Đá trên mọi ô',pho:v.rounds+' vòng',
  'cau-may':v.wind+' gió mỗi bên','dao-ngoc':v.voyages+' vòng đi biển','den-bien':v.days+' ngày trên đảo'})[r.slug]
}
export function connectionBadge(){
 const [kind,symbol,label,hint]=!navigator.onLine
   ? ['','wifi-off','Ngoại tuyến','Kiểm tra kết nối mạng để tiếp tục.']
   : state.roomRead===false
   ? ['','wifi-off','Đang nối lại','Đang đọc lại bàn. Hãy chờ đồng bộ trước khi đi tiếp.']
   : state.live
   ? ['ok','wifi','Trực tiếp','Nhận ngay tín hiệu khi bàn thay đổi.']
   : state.roomRead===true
   ? ['backup','refresh-cw','Dự phòng','Bạn vẫn chơi được. Khi mở bàn, trò chơi tự kiểm tra nước mới khoảng mỗi 1,5 giây.']
   : ['','wifi-off','Đang nối lại','Đang kiểm tra kết nối đến bàn.']
 return `<span class="connection ${kind}" title="${hint}" aria-label="${label}. ${hint}" role="status">${icon(symbol,16)} ${label}</span>`
}
const roomArt=JSON.parse($('#landing-style')?.dataset.art||'{}')
export function roomHead(r){
 const art=Object.hasOwn(roomArt,r.slug)&&roomArt[r.slug]
 const live=r.state==='playing',ranked=r.mode==='ranked'
 const level=r.match?.state.botLevel||r.rules.botLevel||'expert'
 const bot=r.seats.some(p=>!p.user_id)
 const engine=r.match?.state.lastBotEngine
 const badge=bot?' · Máy '+botNames[level]+(clockGame(r.slug)&&level!=='practice'&&engine?(engine==='stockfish'?' (Stockfish)':engine==='fairy-stockfish'?' (Fairy-Stockfish)':' (PHP)'):''):''
 return `<div class="table-heading"><div class="row-flex grow">
 <img src="${h(art||'assets/'+r.slug+'.svg')}" alt="" width="84" height="61" class="thumb${art?' tabletop':''}">
 <div class="grow"><small>${h(r.game)} · ${ranked?'Xếp hạng':r.access_mode==='public'?'Công khai':'Riêng tư'} ${r.watching?'· Đang xem':''}${h(badge)}</small>
 <h1>${h(r.name)}</h1></div></div>
 <div class="actions">${connectionBadge()}
 ${action('copy',h(r.code),'copy','soft code',`data-url="${h(r.code)}" title="Sao chép mã phòng"`)}
 ${!ranked&&!r.watching&&(!inviteToWatch(r)||r.allow_spectators)?action('invite',inviteToWatch(r)?'Mời xem':'Mời bạn','user-plus','pale'):''}
 ${only('rules','Luật chơi','book-open')}
 ${!live&&isHost(r)&&member()?only('room-edit','Cài đặt phòng','sliders-horizontal'):''}
 ${!live||r.watching?only('leave','Rời phòng','log-out'):''}</div></div>`
}
function slots(r){
 const mine=me(r)
 return `<section class="panel waiting-panel">
 <div class="section-head"><h2 tabindex="-1">Phòng chờ · ${r.seats.length}/${r.capacity}</h2><span class="tag">${icon('eye',15)} ${r.spectators} khán giả</span></div>
 <div class="tags">${[r.turn_seconds+' giây mỗi lượt',ruleText(r),r.allow_spectators?'Cho phép xem':'Không khán giả'].map(t=>`<span class="tag">${h(t)}</span>`).join('')}</div>
 <div class="seat-grid">${Array.from({length:r.capacity},(_,i)=>{
   const p=r.seats.find(t=>t.seat_no===i+1)
   if(!p)return `<div class="seat vacant"><span>${icon('armchair',34)}</span><strong>Ghế ${i+1} đang trống</strong>${isHost(r)?action('bot','Thêm máy','bot','soft mini',`data-seat="${i+1}" aria-label="Thêm máy vào ghế ${i+1}"`):'<small>Chờ người chơi…</small>'}</div>`
   const host=r.host_id===p.user_id,self=state.user.id===p.user_id
   return `<div class="seat ${p.ready?'is-ready':''}">
   <div class="seat-tools">${!self&&p.user_id?reportBtn(p.user_id):''}${isHost(r)&&!self?only('kick','Mời ra khỏi phòng','user-minus',`data-seat="${p.seat_no}"`):''}</div>
   ${avatar(p,'big')}<strong>${p.user_id&&p.role!=='guest'?profileLink(p):h(p.display_name)}${self?' (bạn)':''}</strong>
   <span class="badge-soft ${p.ready?'':'full'}">${host?icon('crown',15)+(p.online?' Chủ phòng':' Chủ phòng · Mất kết nối'):p.user_id&&!p.online?'Mất kết nối':p.ready?icon('check',15)+' Sẵn sàng':'Chưa sẵn sàng'}</span></div>`
 }).join('')}</div>
 ${r.last?`<a class="last-game" href="#replay/${r.last.id}">${icon('history')} <div class="grow"><b>Ván gần nhất · ${results[r.last.outcome]} ${r.last.score!=null?'· '+r.last.score+' điểm':''}</b><small>${h(r.last.reason)}</small></div>Xem lại ${icon('chevron-right')}</a>`:''}
 <div class="actions center">${isHost(r)?action('start','Bắt đầu','play','primary large',canStart(r)?'':'disabled')+action('close-room','Đóng phòng','','plain red'):mine?action('ready',mine.ready?'Hủy sẵn sàng':'Sẵn sàng','check',mine.ready?'soft large':'primary large'):''}
 ${!isHost(r)?action('leave','Rời phòng','log-out','soft'):''}</div>
 <p class="text-center hint mt-3">${r.watching?'Bạn sẽ thấy bàn khi chủ phòng bắt đầu.':isHost(r)?canStart(r)?'Mọi người đã sẵn sàng!':'Cần ít nhất hai người và tất cả cùng sẵn sàng.':mine?.ready?'Đang đợi chủ phòng bắt đầu.':'Bấm Sẵn sàng khi bạn đã chuẩn bị xong.'}</p>
 </section>`
}
function logs(m,which=null){
 return `<details class="panel play-log" ${which!==null?'open':''}><summary>Diễn biến ván ${m.id?'#'+m.id:''}</summary>
 ${m.log.map(e=>{
   const person=m.people.find(t=>t.seat_no===e.seat_no)
   return `<div data-key="log-${e.seq}" class="log-item ${which===e.seq?'active':''}"><small>${e.seq}</small><div class="grow"><b>${h(userName(person))} ${e.source==='timer'?'· Hết giờ':e.source==='bot'?'· Máy':''}</b>${h(e.note)}</div></div>`
 }).join('')||'<small>Chưa có lượt nào.</small>'}</details>`
}
function matchPanel(r){
 const m=r.match,s=m.state
 return `<div class="panel play-panel ${r.slug}">${board(r.slug,m)}</div>
 <div class="actions table-controls">${m.me===null?action('leave','Rời phòng','log-out','soft'):s.out.includes(m.me)?action('leave','Rời phòng','log-out','soft'):action('move','Đầu hàng','flag','plain red','data-type="resign"')}
 <span class="hint">${h(ruleText(r))} · ${r.turn_seconds} giây/lượt</span>
 ${action('to-chat','Chat','messages-square','soft mini chat-jump')}${only('sound',state.user.sound_on?'Tắt âm thanh':'Bật âm thanh',state.user.sound_on?'volume-2':'volume-x')}
 ${action('players','Người chơi','users','soft mini')}</div>${logs(m)}`
}
export function tableMarkup(r){
 state.roomRead=true
 state.table=r
 return `<div id="table-head">${roomHead(r)}</div><div class="table-grid"><div id="board-zone" tabindex="-1">${r.match?matchPanel(r):slots(r)}</div>${chatShell(r.id,null,r.watching)}</div>`
}
export function redrawTable(r){
 const prev=state.table
 if(!$('#board-zone')||prev?.id!==r.id || (prev.version>r.version) || (r.match&&prev.match?.id===r.match.id&&prev.match.version>r.match.version))return
 // Việc quay về hoặc chuyển quyền cho máy không nhất thiết tạo nước mới.
 const presence=r.match?.people.some((p,i)=>{
   const old=prev.match?.people[i]
   return old?.controller!==p.controller||old?.disconnected_at!==p.disconnected_at
 })
 const different=presence||prev.version!==r.version||prev.match?.version!==r.match?.version||prev.match?.id!==r.match?.id||prev.spectators!==r.spectators||prev.seats.length!==r.seats.length||prev.seats.some((p,i)=>p.online!==r.seats[i]?.online||p.display_name!==r.seats[i]?.display_name||p.avatar_url!==r.seats[i]?.avatar_url)
 if(!different)return
 if(prev.match&&r.match?.version!==prev.match.version && $('#modal [data-action="wild"],#modal [data-action="promote"],#modal .lot-info,#modal .be-targets'))close()
 if(prev.match&&r.match?.state.turn===r.match?.me&&prev.match.state.turn!==prev.match.me)sound()
 const animate=transition(prev,r)
 state.table=r
 updateHTML($('#table-head'),roomHead(r))
 const zone=$('#board-zone'),html=r.match?matchPanel(r):slots(r)
 if(prev.match?.id===r.match?.id)updateHTML(zone,html)
 else zone.innerHTML=html
 document.body.classList.toggle('in-game',!!r.match)
 if(r.match&&clockGame(r.slug))mark()
 animate?.()
 ticks()
}
export function playersDialog(){
 const m=state.table.match
 modal('Người chơi',m.people.map((p,i)=>`<div class="person">${avatar({...p,avatar_url:p.avatar_url||'bot'})}<div class="grow"><strong>${p.user_id?profileLink(p):h(userName(p))}</strong><small>Ghế ${p.seat_no} · ${!clockGame(state.table.slug)?'Số '+(i+1)+' · ':''}${p.controller==='bot'?(p.user_id?'Máy chơi thay':'Máy '+(botNames[m.state.botLevel]||botNames.practice)):'Người chơi'}</small></div>${p.user_id&&p.user_id!==state.user.id?reportBtn(p.user_id,`data-match="${m.id}"`):''}</div>`).join(''))
}
export async function inviteDialog(){
 const r=state.table
 const list=member()?(await get('friends')).list.filter(p=>p.status==='accepted'&&!r.seats.some(q=>q.user_id===p.id)):[]
 if(state.table?.id!==r.id||!$('#board-zone'))return
 // Khóa vai trò theo hộp mời đang hiển thị, kể cả khi ghế thay đổi trong lúc chờ.
 const watch=inviteToWatch(r),attrs=`data-room="${r.id}" data-watch="${watch?1:0}"`
 modal(watch?'Mời bạn xem bàn':'Mời bạn vào bàn',`<div class="stack">${watch?'<p>Bàn đã đủ người hoặc đang chơi. Liên kết sẽ mở ở chế độ khán giả.</p>':''}<div class="line"><span>Mã phòng</span>${action('copy',h(r.code),'copy','soft code',`data-url="${h(r.code)}"`)}</div>
 <p>${r.access_mode==='public'?'Chia sẻ mã phòng hoặc tạo một liên kết mời.':'Khi dùng mã phòng, người vào cần thêm mã bảo vệ. Dùng liên kết mời để bỏ qua bước nhập mã.'}</p>
 ${action('invite-link','Tạo liên kết mời','link','primary',attrs)}<p class="hint">Liên kết dùng một lần trong 15 phút và hết hiệu lực khi bạn rời ghế hoặc chủ phòng đổi cài đặt.</p>
 ${list.length?`<h3>Mời trực tiếp</h3><div>${list.map(p=>`<div class="person">${avatar(p)}<div class="grow"><b>${h(p.display_name)}</b></div>${action('invite-user','Mời','send','soft mini',`${attrs} data-user="${p.id}"`)}</div>`).join('')}</div>`:''}</div>`)
}
export function ruleDialog(slug){
 const g=game(slug)
 modal(g?.name||'Luật chơi',`<article class="prose">${(g?.instructions||'Luật được giữ nguyên theo cấu hình khi bắt đầu ván.').split('\n').map(t=>'<p>'+h(t)+'</p>').join('')}${printBoard(slug)}</article>`,true)
}
import {dayReport} from './beacon.js'
export function finalBox(o,summary=false){
 const self=o.people.find(p=>p.user_id===state.user?.id)
 const title=summary?'Kết quả ván #'+o.id:self?({win:'Bạn thắng!',loss:'Bạn thua ván này',draw:'Ván hòa',void:'Ván đã hủy'}[self.outcome]):'Kết thúc ván'
 return `<div class="final-box"><div class="medal">${icon(self?.outcome==='win'?'trophy':'flag',36)}</div><h2>${title}</h2><p>${h(o.name)} · ${h(o.reason)}</p></div>
 ${o.rescue?`<details class="be-finale"><summary>Xem bài và nhiệm vụ đêm cuối</summary>${dayReport(o.rescue,o.people,true)}</details>`:''}
 <div>${o.people.map(p=>`<div class="person">${avatar({...p,avatar_url:p.avatar_url||'bot'})}<div class="grow"><strong>${h(userName(p))}</strong><small>${p.score!==null?p.score+' điểm':''} ${p.elo_after!==null?fmt(p.elo_after)+' Elo ('+(p.elo_after>p.elo_before?'+':'')+(p.elo_after-p.elo_before)+')':''}</small></div><b>${results[p.outcome]}</b></div>`).join('')}</div>
 <div class="actions center mt-3">${self?link('#replay/'+o.id,'Xem lại','history','primary'):''}${action('share','Chia sẻ','share-2','soft',`data-url="${location.origin}/?result=${o.id}#result/${o.id}"`)}
 ${!summary?action('dismiss','Đóng','','plain'):link('#game/'+o.slug,'Xem trò chơi','gamepad-2','pale')}</div>`
}
export function replayPage(m){
 const id=m.id
 state.replay=m
 const mark=`<div id="replay-tools"><div class="line"><b>Lượt ${m.seq} / ${m.version}</b><small>${h(m.snapshot.note)}</small></div>
 <input type="range" min="0" max="${m.version}" value="${m.seq}" aria-label="Chọn lượt" id="time-control">
 <div class="actions center">${[['chevrons-left','Đầu ván',0],['chevron-left','Trước',m.seq-1],['chevron-right','Sau',m.seq+1],['chevrons-right','Cuối ván',m.version]].map(([sym,t,k])=>only('seek',t,sym,`data-seq="${k}" ${k<0||k>m.version||k===m.seq?'disabled':''}`)).join('')}${action('auto-replay',state.autoplay?'Dừng':'Tự phát',state.autoplay?'pause':'play','soft mini')}</div></div>`
 return top(m.name+' · Ván #'+id,date(m.ended_at),link('#history','Lịch sử','history'))+`<div class="table-grid replay"><section class="panel play-panel ${m.slug}">${board(m.slug,{...m,state:m.snapshot},true)}${mark}</section>
 <div class="stack"><section class="panel"><h3>${h(m.reason)}</h3>${link('#result/'+id,'Xem kết quả','trophy','pale mini')}</section>${logs(m,m.seq)}</div></div>`
}
