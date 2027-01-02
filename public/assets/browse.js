import { $,h,icon,state,avatar,game,botNames,action,link,only,field,area,select,toggle,submit,top,empty,pager,params,url,fmt,date,get,gameTag,rating,gamesList,numbers,member,admin,profileLink,results,route,formData,modal,updateHTML } from './ui.js'
export const logo=`<a class="logo" href="#home" aria-label="Bàn Hội · Trang chủ"><img src="assets/logo.svg" alt="" width="42" height="42">Bàn Hội</a>`
export function header(){
 const page=route()[0]||'home',u=state.user
 const nav=[['home','Trang chủ','house'],['games','Trò chơi','gamepad-2'],['create','Tạo phòng','plus'],['rooms','Tìm phòng','door-open'],['ranking','Xếp hạng','trophy']]
 updateHTML($('#header'),`<div class="wrap headrow">${logo}<nav class="navigation" aria-label="Điều hướng chính">${nav.map(([slug,name,sym])=>slug==='create'?`<button type="button" data-action="create">${icon(sym,18)}${name}</button>`:`<a href="#${slug}" ${page===slug||page==='game'&&slug==='games'?'aria-current="page"':''}>${icon(sym,18)}${name}</a>`).join('')}</nav>
 <div class="headend"><form id="searchbox" data-form="search" role="search"><label class="lookup">${icon('search')}<input aria-label="Tìm trò, phòng, người chơi" name="q" maxlength="80" placeholder="Tìm kiếm…" autocomplete="off" value="${page==='search'?h(params().q||''):''}"></label><div id="suggest" hidden></div></form>${link('#search',icon('search',21),'','circle small-search','Tìm kiếm')}
 ${u?`<a href="#inbox" aria-label="Thông báo" class="button circle bell">${icon('bell',21)}<b id="unread" ${state.unread?'':'hidden'}>${Math.min(99,state.unread)}</b></a>
 <div class="account-menu">${action('account',avatar(u)+icon('chevron-down',16),'','profile-toggle','aria-label="Tài khoản" aria-expanded="false"')}
 <div class="flyout" id="account-list" hidden><strong>${h(u.display_name)}</strong><small>${u.username?'@'+h(u.username):'Chơi với tư cách khách'}</small>
 ${member()?link('#profile/'+u.id,'Hồ sơ của tôi','user-round','plain')+link('#friends','Bạn bè & tin nhắn','users','plain'):action('register','Tạo tài khoản','user-plus','plain')+action('login','Đăng nhập','log-in','plain')}
 ${link('#history','Lịch sử đấu','history','plain')+link('#settings','Cài đặt','settings','plain')}${admin()?link('#admin','Quản trị','shield-check','plain'):''}${action('logout','Đăng xuất','log-out','plain red')}</div></div>`:
 `<div class="auth-actions">${action('login','Đăng nhập','','plain signin')}${action('register','Đăng ký','','primary signup')}</div>`}</div></div>`)
 const search=$('#searchbox input')
 if(search)search.value=search.defaultValue
 updateHTML($('#footer'),`<div class="wrap footer-row"><div>${logo}<small>© 2026 Nhóm 5</small></div><div class="actions"><a href="#guide">Hướng dẫn</a><a href="#terms">Điều khoản</a>${state.contact?`<a href="mailto:${h(state.contact)}">Liên hệ</a>`:'<a href="#contact">Liên hệ</a>'}${state.community?.startsWith('https://')?`<a target="_blank" rel="noopener noreferrer" href="${h(state.community)}">Cộng đồng</a>`:''}</div></div>`)
 livebar()
}
export function livebar(){
 const page=route()[0],q=state.queued,r=state.room
 updateHTML($('#livebar'),q?`<div class="return-bar"><div class="wrap">${icon('radar')} Đang tìm đối thủ · ${h(game(q.slug)?.name)} · ${q.elo} Elo <b data-until="${Number(q.untilMs)}"></b>${action('cancel','Hủy tìm','','mini soft')}</div></div>`:
   r&&!(page==='room'&&String(r.id)===route()[1])?`<div class="return-bar"><div class="wrap">${icon('gamepad-2')} Bạn đang ở phòng ${h(r.code)} ${link('#room/'+r.id,'Về bàn','arrow-right','soft mini')}</div></div>`:'')
 const badge=$('#unread')
 if(badge){
   badge.hidden=!state.unread
   const count=String(Math.min(99,state.unread))
   if(badge.textContent!==count)badge.textContent=count
 }
}
export const createBtn=()=>action('create','Tạo phòng','plus','primary')
export const codeBtn=()=>action('code','Nhập mã phòng','hash','soft')
const quickBtn=slug=>action('play-options','Chơi ngay','play','primary',`data-game="${h(slug||'')}"`)
const newGame=g=>g.slug==='den-bien'
export function cards(games){
 if(!games.length)return empty('Chưa có trò phù hợp','Thử thay đổi bộ lọc.','gamepad-2',link('#games','Xóa bộ lọc'))
 const list=[...games].sort((a,b)=>Number(newGame(b))-Number(newGame(a)))
 return `<div class="gamegrid">${list.map(g=>`<article class="game-card" data-key="game-${h(g.slug)}">
 <a class="game-art" href="#game/${g.slug}" aria-label="Xem ${h(g.name)}"><img width="420" height="216" src="${h(g.image_url)}" alt=""><span>${icon('users',15)} ${g.max_players===2?'2':'2–'+g.max_players}</span>${newGame(g)?'<b class="new-game">Mới</b>':''}</a>
 <div class="game-info"><div class="line"><h3><a href="#game/${g.slug}">${h(g.name)}</a></h3><span title="Thời lượng dự kiến">${icon('clock-3',14)} ${g.duration_min} phút</span></div><p>${h(g.summary)}</p>
 <div class="line meta">${rating(g)}<span>${icon('door-open',15)} ${fmt(g.rooms)} phòng mở</span></div>
 <div class="game-actions">${action('play-options','Chơi ngay','play','pale',`data-game="${g.slug}"`)}${link('#game/'+g.slug,icon('book-open',18),'','square soft','Luật và đánh giá '+g.name)}</div></div></article>`).join('')}</div>`
}
const images=JSON.parse($('#landing-style')?.dataset.art||'{}')
export function roomList(items,home=false,slug=''){
 if(!items.length){
   if(!home)return empty('Không tìm thấy phòng phù hợp','Đổi bộ lọc hoặc tạo một phòng theo ý bạn.','door-open',
     `<div class="actions">${createBtn()}${link('#rooms','Xóa bộ lọc')}</div>`)
   const attrs=`data-game="${h(slug)}"`
   const quick=images.lobby&&!member()
   const start=quick?action('play-options','Ghép nhanh','zap','primary',attrs+' data-mode="quick"'):
     action('create','Tạo phòng','plus','primary',attrs)
   const solo=action('play-options','Chơi với máy','bot','soft',attrs+' data-mode="solo"')
   return empty('Chưa có bàn nào đang chờ',quick?'Ghép nhanh để mở bàn và rủ bạn vào chơi.':'Bạn có thể mở bàn mới hoặc chơi ngay với máy.',
      'door-open',`<div class="actions">${start}${solo}</div>`,images.lobby)
 }
 return `<div class="list-group-custom">${items.map(r=>{
   const watching=r.display!=='waiting',locked=r.access_mode!=='public',mine=r.id===state.room?.id
   const status={waiting:'Đang chờ',playing:'Đang chơi',full:'Đủ người'}[r.display]
   const cover=home&&Object.hasOwn(images,r.slug)?images[r.slug]:null
   return `<article class="room-line" data-key="room-${r.id}"><img alt="" src="${h(cover||'assets/'+r.slug+'.svg')}" class="thumb${cover?' miniature':''}"${cover?' data-box="'+h(r.slug)+'"':''} width="58" height="48"><div class="grow"><strong>${locked?icon('lock-keyhole',15):''} ${h(r.name)}</strong><small>${h(r.game)} · #${h(r.code)} ${r.mode==='ranked'?'· Xếp hạng':''}</small><small class="room-status">${status}${watching?'':' · Còn '+(r.capacity-r.occupied)+' chỗ'}</small></div><div class="room-amount">${icon('users',16)} ${r.occupied}/${r.capacity}<small>${r.turn_seconds} giây/lượt</small></div><span class="badge-soft ${r.display}">${watching?status:'Còn '+(r.capacity-r.occupied)+' chỗ'}</span>
   ${mine?link('#room/'+r.id,'Về bàn','','primary mini'):!watching||r.allow_spectators?action('enter-room',watching?'Xem':'Vào bàn',watching?'eye':'arrow-right',watching?'soft mini':'pale mini',`data-code="${h(r.code)}" data-access="${r.access_mode}" data-watch="${+watching}"`):'<small class="no-watch">Không nhận<br>khán giả</small>'}</article>`
 }).join('')}</div>`
}
export function leaders(list,period='all',from=0,home=false){
 if(!list.length)return empty('Bảng hạng còn trống','Hoàn thành một ván xếp hạng để ghi tên lên bảng.','trophy',action('play-options','Tìm trận hạng','swords','pale mini','data-mode="ranked"'),home?images.trophy:'')
 return `<div class="leader-list">${list.map((p,i)=>`<a href="#profile/${p.id}" class="rank-line"><b class="place p${from+i}">${from+i+1}</b>${avatar(p)}<div class="grow"><strong>${h(p.display_name)}</strong><small>${fmt(p.games)} ván hạng</small></div><b>${period!=='all'&&p.points>0?'+':''}${fmt(p.points)} <small>Elo</small></b></a>`).join('')}</div>`
}
export function stats(s){
 if(!s)return `<span>${icon('wifi-off',17)} Chưa cập nhật được số người và phòng</span>`
 const self=s.includesMe?(s.online===1?' (bạn)':' (gồm bạn)'):''
 const count=fmt(s.online),playing=fmt(s.playing)
 const long=count.length+playing.length>4?' long-count':''
 return `<button type="button" class="online-count${long}" data-action="online-info" aria-haspopup="dialog"
   aria-label="${count} người trực tuyến${self}. Cách tính" title="Cách tính người trực tuyến">
   <i class="online-dot${s.online?'':' empty-dot'}" aria-hidden="true"></i><b>${count}</b>
   <span><span class="count-unit">người </span>trực tuyến${self}</span><i class="count-info" aria-hidden="true">i</i></button>
   <span>${icon('gamepad-2',19)} <b>${playing}</b> phòng đang chơi</span>`
}
export function home(o,skin=null){
 const opening=skin?skin.opening(stats(o.stats)):`<section class="hero">
 <div class="hero-copy"><div class="hero-kicker">${icon('dices',19)} Boardgame trực tuyến</div>
 <h1>Rủ hội vào bàn,<br><em>chơi ngay một ván!</em></h1>
 <p>Chơi cùng bạn bè, gặp đối thủ mới hoặc thử sức với máy. Vào bàn ngay, không cần tài khoản.</p>
 <div class="actions">${action('play-options','Chơi ngay','play','sun large')}${link('#rooms','Tìm phòng','search','ghost large')}</div>
 <div id="stats" class="stats">${stats(o.stats)}</div></div>
 <div class="hero-art"><img src="assets/hero.svg" alt="Gấu trúc đỏ gieo xúc xắc bên bàn cờ" width="640" height="410" fetchpriority="high"></div></section>
 <section class="home-section"><div class="section-head"><h2>Chọn trò chơi</h2>${link('#games','Xem tất cả '+icon('arrow-right',17),'','plain text-link')}</div>
 <div id="home-games">${cards(state.games)}</div></section>`
 return opening+`<div class="home-columns home-section"><section class="panel"><div class="section-head"><h2>Phòng đang chờ</h2>${link('#rooms','Tất cả '+icon('chevron-right',16),'','plain text-link')}</div>
 <div class="tags" id="home-filter">${gamesList().map(([id,g],i)=>action('home-filter',h(g),'','chip '+(!i?'selected':''),`data-game="${id}" aria-pressed="${!i}"`)).join('')}</div><div id="home-rooms">${roomList(o.rooms,true)}</div></section>
 <section class="panel"><div class="section-head"><h2>${icon('trophy',24)} Cao thủ</h2>${link('#ranking','Xếp hạng '+icon('chevron-right',16),'','plain text-link')}</div><div id="home-rank">${leaders(o.leaders,'all',0,true)}</div></section></div>`+(skin?skin.instructions():`
 <section class="home-section"><div class="section-head"><h2>Vào bàn thế nào?</h2>${link('#guide','Hướng dẫn '+icon('arrow-right',17),'','plain text-link')}</div>
 <div class="steps">${[['01','Chọn trò','Mở thẻ trò chơi để đọc luật hoặc nhấn Chơi ngay.'],['02','Tìm đồng đội','Ghép nhanh, nhập mã phòng hoặc thêm máy vào bàn.'],['03','Bắt đầu','Báo sẵn sàng để chủ phòng mở ván. Đến lượt, bàn sẽ sáng lên.']].map(([n,t,d])=>`<article><b>${n}</b><div><h3>${t}</h3><p>${d}</p></div></article>`).join('')}</div></section>`)
}
const searchField=v=>field('q','Từ khóa',v,'maxlength="80" placeholder="Nhập từ khóa…"','search')
const filters=(path,inner)=>`<form class="filters panel" data-form="filters" data-path="${path}">${inner}${submit('Tìm','search')}${link('#'+path,'Xóa lọc','','plain')}</form>`
export async function catalogPage(name){
 const v=params()
 if(name==='games'){
    const list=await get('games',v)
    return top('Trò chơi','Xem luật, đánh giá và chọn bàn phù hợp.',quickBtn())+filters('games',searchField(v.q)+select('players','Số người',[['','Tất cả'],...numbers(6)],v.players)+select('level','Độ khó',[['','Tất cả'],[1,'Dễ'],[2,'Vừa'],[3,'Khó']],v.level)+select('duration','Thời lượng',[['','Bất kỳ'],[10,'≤ 10 phút'],[15,'≤ 15 phút'],[20,'≤ 20 phút'],[30,'≤ 30 phút']],v.duration))+cards(list)
 }
 if(name==='rooms'){
   const list=await get('rooms',v)
   return top('Tìm phòng','Lọc số chỗ trống để tìm bàn đang chờ, hoặc vào xem ván đang chơi.',codeBtn()+createBtn())+filters('rooms',searchField(v.q)+select('game','Trò chơi',gamesList(),v.game)+select('players','Sức chứa',[['','Tất cả'],...numbers(6)],v.players)+select('free','Chỗ trống',[['','Tất cả'],...numbers(5,1,' chỗ')],v.free)+select('state','Trạng thái',[['','Tất cả'],['waiting','Đang chờ'],['playing','Đang chơi'],['full','Đủ người']],v.state)+select('access','Loại phòng',[['','Tất cả'],['public','Công khai'],['private','Riêng tư']],v.access))+
    `<section class="panel"><div class="section-head"><h2>${list.total} phòng</h2>${action('play-options','Ghép nhanh','zap','pale mini',`data-game="${h(v.game)}" data-mode="quick"`)}</div>${roomList(list.items)}${pager(list,'rooms')}</section>`
 }
 if(name==='ranking'){
   const list=await get('ranking',v)
   return top('Bảng xếp hạng','Kết quả các trận xếp hạng giữa người chơi.',action('play-options','Ghép hạng','swords','primary','data-mode="ranked"'))+filters('ranking',select('game','Trò chơi',[['','Tổng hợp'],...gamesList(false)],v.game)+select('period','Thời gian',[['all','Mọi thời đại'],['week','Tuần này'],['month','Tháng này']],v.period))+
     `<div class="panel ranking"><p class="hint">${v.period&&v.period!=='all'?'Tổng thay đổi Elo trong kỳ, theo giờ Việt Nam.':'Điểm ban đầu là 1.200. Bảng tổng hợp lấy trung bình Elo của các trò đã đấu hạng.'}</p>${leaders(list.items,v.period,(list.page-1)*list.size)}${pager(list,'ranking')}</div>`
 }
 const res=await get('search',{q:v.q||'',page:v.page||1})
 return top('Tìm kiếm')+filters('search',searchField(v.q))+`<section class="home-section"><h2>Trò chơi</h2>${cards(res.games)}</section>
 <div class="home-section split"><section class="panel"><h2>Phòng chơi</h2>${roomList(res.rooms.items)}${link(url('rooms',{q:v.q}),'Tất cả phòng','arrow-right','plain')}</section>
 <section class="panel"><h2>Người chơi</h2>${res.people.items.map(p=>`<a class="person" href="#profile/${p.id}">${avatar(p)}<div class="grow"><strong>${h(p.display_name)}</strong><small>@${h(p.username)}</small></div>${icon('chevron-right')}</a>`).join('')||empty('Không thấy người chơi')}${pager(res.people,'search')}</section></div>`
}
let suggestTimer
export function suggest(input){
 clearTimeout(suggestTimer)
 const q=input.value.trim(),el=$('#suggest')
 el.hidden=true
 if(!q)return
 suggestTimer=setTimeout(async()=>{
  try{
   const {people,games,rooms}=await get('search',{q})
   if(input.value.trim()!==q || document.activeElement!==input)return
   const group=(sym,t,label,path)=>`<a href="${h(path)}">${icon(sym)}<div class="grow"><strong>${h(label)}</strong><small>${t}</small></div></a>`
   el.innerHTML=games.slice(0,3).map(g=>group('gamepad-2','Trò chơi',g.name,'#game/'+g.slug)).join('')+rooms.items.slice(0,3).map(r=>group('door-open','Phòng #'+r.code,r.name,url('rooms',{q:r.code}))).join('')+people.items.slice(0,3).map(p=>group('user','Người chơi',p.username,'#profile/'+p.id)).join('')+link(url('search',{q}),'Tất cả kết quả','search','plain')
   el.hidden=false
  }catch{el.hidden=true}
 },180)
}
export function rulesField(g,rules=g.default_rules){
 switch(g.slug){
 case 'co-tuong':
 case 'chess':return select('clock','Đồng hồ mỗi bên',[180,300,600,900,1800].map(t=>[t,t/60+' phút']),rules.clock)
 case 'sac':return select('hand','Bài ban đầu',numbers(9,4,' lá'),rules.hand)
 case 'ludo':return toggle('safe','Bảo vệ các ô xuất phát',rules.safe)
 case 'cau-may':return select('wind','Gió ban đầu mỗi bên',numbers(3,1,' gió'),rules.wind)
 case 'den-bien':return select('days','Thời gian trên đảo',[4,6,8].map(n=>[n,n+' ngày']),rules.days)
 case 'dao-ngoc':return select('voyages','Số vòng đi biển',[6,9,12].map(n=>[n,n+' vòng']),rules.voyages)
 case 'pho':return select('rounds','Số vòng tối đa',[8,12,18,25,40].map(n=>[n,n+' vòng']),rules.rounds)
 }
}
export function rulesData(f){
 const o=formData(f)
 for(const name of ['wind','voyages','days','clock','hand','rounds'])if(o[name])return {[name]:+o[name]}
 return {safe:!!o.safe}
}
export function botField(g,level='expert'){
 const engine=g.slug==='chess'&&state.stockfish
 const choices=engine?['expert','strong','club','practice']:['expert','practice']
 const selected=choices.includes(level)?level:'expert'
 return select('botLevel','Độ khó máy',choices.map(k=>[k,botNames[k]]),selected,'aria-describedby="bot-note"')
}
export function botHint(g,level){
 if(level==='practice')return 'Máy đi đơn giản để bạn làm quen. Ván với máy không tính Elo.'
 if(g.slug==='chess'&&state.stockfish){
   const aim=level==='strong'?'Mục tiêu 2.200 Elo':level==='club'?'Mục tiêu 1.600 Elo':'Sức tối đa trong thời gian mỗi nước'
   return 'Stockfish 19 · '+aim+'. Ván với máy không tính Elo.'
 }
 const tip={'den-bien':'Máy đoán ý từ những lá đã lật. Thử 4 người để có thêm đối thủ.', 'co-tuong':'Tính các đường chiếu, bắt quân và nước phản công.',chess:'Tính nước đáp trả và các đòn bắt quân.',sac:'Tính chuỗi đánh liên tiếp và đoán màu từ các lượt rút.',ludo:'Biết né đòn và chặn ngựa sắp về đích.',pho:'Ước tính tiền thuê trước khi mua hoặc xây.', 'cau-may':'Tính trước lượt đổi gió và chặn đường nối cờ.', 'dao-ngoc':'Cân nhắc cả sóng xoáy và nước đáp trả.'}
 return tip[g.slug]+' Ván với máy không tính Elo.'
}
export function arrangeRoom(r=null,slug=''){
 const g=game(r?.slug||slug)||state.games[0]
 if(!g)return modal('Chưa có trò','Các trò chơi đang tạm đóng.')
 const existing=!!r
 modal(existing?'Cài đặt phòng':'Tạo phòng',`<form class="stack" data-form="room-options" data-id="${r?.id||''}">
 ${field('name','Tên phòng',r?.name||'Bàn của '+state.user.display_name,'required minlength="2" maxlength="72"')}
 ${existing?`<input type="hidden" name="game" value="${g.slug}"><b>${h(g.name)}</b>`:select('game','Trò chơi',gamesList(false),g.slug)}
 <div class="cols2"><div id="capacity">${select('capacity','Số người',numbers(g.max_players),r?.capacity||Math.min(4,g.max_players))}</div>${select('seconds','Mỗi lượt',[15,30,45,60,90,120].map(x=>[x,x+' giây']),r?.turn_seconds||45)}</div>
 <div class="cols2 bot-fields"><div id="rule-option">${rulesField(g,r?.rules)}</div><div id="bot-field">${botField(g,r?.rules.botLevel)}</div></div>
 <small id="bot-note" aria-live="polite">${h(botHint(g,r?.rules.botLevel))}</small>
 ${select('access','Quyền vào phòng',[['public','Công khai'],['pin','Riêng tư · Mật khẩu'],['invite','Riêng tư · Mã mời']],r?.access_mode)}
 <div id="pin-option"></div>${toggle('spectators','Cho phép khán giả',existing?r.allow_spectators:true)}
 ${existing?'<small>Thay đổi cài đặt sẽ đặt lại trạng thái sẵn sàng và vô hiệu các liên kết mời cũ.</small>':''}
 ${submit(existing?'Lưu cài đặt':'Tạo phòng',existing?'check':'plus')}</form>`)
 pinOption()
}
export function pinOption(){
 const form=$('[data-form="room-options"]')
 if(!form)return
 const mode=form.elements.access.value,r=state.table
 const keep=form.dataset.id && r?.access_mode===mode
 $('#pin-option').innerHTML=mode==='public'?'':field('pin',mode==='pin'?'Mật khẩu 6 số':'Mã mời 6 số','',`inputmode="numeric" pattern="[0-9]{6}" maxlength="6" ${keep?'placeholder="Bỏ trống để giữ mã cũ"':'placeholder="Ví dụ 093125" required'}`)
}
export function playOptions(slug='',mode=''){
 const g=game(slug)||state.games[0]
 if(!g)return modal('Đang bảo trì','Hiện chưa có trò mở.')
 if(state.room)return modal('Bạn đang có bàn',`<p>Về phòng #${h(state.room.code)} để tiếp tục hoặc rời bàn trước khi tìm ván khác.</p>${link('#room/'+state.room.id,'Về bàn','arrow-right','primary')}`)
 if(state.queued)return modal('Đang tìm trận',action('cancel','Hủy tìm trận','x'))
 const thumb=t=>Object.hasOwn(images,t.slug)?
   `<img class="miniature" data-box="${h(t.slug)}" src="${h(images[t.slug])}" alt="">`:
   `<img src="${h(t.image_url)}" alt="">`
 modal('Chọn cách chơi',`<form class="stack" data-form="play-options"><div class="play-fields stack"><div class="pick-games">${state.games.map(t=>`<label><input type="radio" name="game" value="${t.slug}" ${g.slug===t.slug?'checked':''}>${thumb(t)}<span>${h(t.name)}</span></label>`).join('')}</div>
 <div class="choices">${[['solo','Chơi với máy','Vào ván ngay, không cần chờ.','bot'],['quick','Ghép nhanh','Tìm bàn công khai hoặc mở bàn mới.','zap'],['ranked','Đấu xếp hạng','Ghép đối thủ gần Elo. Cần tài khoản.','trophy']].map(([k,t,desc,sym])=>`<label><input type="radio" name="mode" value="${k}" ${(mode||'solo')===k?'checked':''}>${icon(sym,24)}<div class="grow"><strong>${t}</strong><small>${desc}</small></div></label>`).join('')}</div>
 <div class="cols2 bot-fields"><div id="capacity">${select('capacity','Số người',numbers(g.max_players),g.slug==='den-bien'?4:2)}</div>
 <div id="bot-field" ${mode && mode!=='solo'?'hidden':''}>${botField(g)}</div></div>
 <small id="bot-note" aria-live="polite" ${mode && mode!=='solo'?'hidden':''}>${h(botHint(g,'expert'))}</small>
 ${!state.user?field('name','Tên khách (tùy chọn)','','maxlength="32" placeholder="Để trống để lấy tên tự động"'):''}
 <div class="actions center">${action('code','Nhập mã phòng','hash','plain')}${action('create','Tạo phòng','plus','plain')}</div></div>
 ${submit('Tiếp tục','arrow-right')}</form>`,true)
}
export function enterRoom(code='',access='ask',watch=false,token=''){
 const pin=!token && access!=='public',prompt=access==='ask',viewOnly=token && route()[2]==='watch'
 modal(watch?'Xem ván đấu':token?'Bạn được mời vào bàn':'Vào phòng',`<form class="stack" data-form="join">
 ${field('code','Mã phòng',code,'required inputmode="numeric" pattern="[0-9]{6}" maxlength="6" placeholder="6 chữ số" '+(code?'readonly':''))}
 ${pin?field('pin',prompt?'Mã bảo vệ (nếu có)':access==='pin'?'Mật khẩu phòng':'Mã mời','','inputmode="numeric" maxlength="6" pattern="[0-9]{6}" '+(prompt?'':'required'),'password'):''}
 ${token?`<input type="hidden" name="token" value="${h(token)}"><p class="hint">Liên kết dùng một lần. Với lời mời đích danh, hãy đăng nhập đúng tài khoản trước khi vào.</p>`:''}
 ${!state.user?field('name','Tên khách (tùy chọn)','','maxlength="32"')+action('login','Đăng nhập bằng tài khoản','user-round','plain'):''}
 ${viewOnly?'<input type="hidden" name="watch" value="1"><p>Vé này chỉ dành cho khán giả. Bạn có thể xem ván đấu và đọc trò chuyện.</p>':toggle('watch','Vào xem với tư cách khán giả',watch)}${submit(viewOnly?'Vào xem':'Vào phòng',viewOnly?'eye':'door-open')}</form>`)
}
export function guide(name){
 const guide=name==='guide',terms=name==='terms'
 return top(guide?'Hướng dẫn chơi':terms?'Điều khoản sử dụng':'Liên hệ')+`<article class="panel prose">${guide?`<h2>Bắt đầu ván đầu tiên</h2><ol><li>Nhấn <b>Chơi ngay</b>, chọn trò và số người. Chế độ <b>Chơi với máy</b> mặc định ở mức <b>Cao thủ</b>. Đổi sang <b>Tập chơi</b> để làm quen. Ván với máy không thay đổi Elo. Mức Elo của máy Cờ vua là mục tiêu ước tính của Stockfish trong thời gian cho phép. Bạn có thể chơi bằng tên khách trong 24 giờ.</li><li><b>Ghép nhanh</b> tìm bàn có cùng luật. Khi chưa ai chờ, bạn sẽ làm chủ bàn và có thể mời bạn hoặc thêm máy. Thành viên có thể tạo phòng riêng với mã bảo vệ sáu số.</li><li>Trong phòng chờ, từng người bấm <b>Sẵn sàng</b>. Chủ phòng chọn <b>Bắt đầu</b> khi đủ từ hai người. Thời gian lượt do chủ phòng chọn.</li><li>Đầu hàng sẽ tính thua. Mất kết nối, mở lại cùng trình duyệt và chọn <b>Về bàn</b>. Sau khoảng 30 giây vắng mặt, máy chơi thay ở ván thường, ván hạng xử thua người hết hạn trước. Các ghế cùng hết hạn được xếp ngang nhau. Nếu tất cả người còn chơi cùng hết hạn, họ được xử hòa. Hết hạn một lượt, máy thực hiện thao tác hợp lệ.</li></ol>
 <h2>Xếp hạng &amp; kết bạn</h2><p>Thành viên bắt đầu với 1.200 Elo mỗi trò. Máy chủ tìm đối thủ chênh tối đa 100 điểm rồi nới 50 điểm mỗi 15 giây, tối đa 300. Khi đủ người, ván bắt đầu ngay. Hàng chờ kết thúc sau 90 giây.</p><p>Gõ tên người chơi trên thanh tìm kiếm, vào hồ sơ để kết bạn. Từ phòng, mở Mời bạn để gửi một vé dùng một lần trong 15 phút.</p>
 <h2>Luật từng trò</h2><div class="actions">${state.games.map(g=>link('#game/'+g.slug,h(g.name),'book-open')).join('')}</div>`:terms?`<h2>Quy tắc chung</h2><p>Chơi công bằng và tôn trọng nhau. Không mạo danh, gian lận, xúc phạm hoặc phát tán nội dung riêng tư. Dùng chức năng báo cáo để quản trị viên xem xét. Có thể khóa tài khoản vi phạm và hủy ván có vấn đề.</p><p>Xu và điểm trong trò chỉ có giá trị trong ván hoặc bảng xếp hạng. Bàn Hội không có thanh toán hay đổi thưởng.</p><h2>Dữ liệu</h2><p>Hồ sơ, đánh giá và kết quả có thể được người khác xem. Lịch sử chi tiết chỉ dành cho người có mặt trong ván. Không chia sẻ mật khẩu, mã bảo vệ, vé mời hay liên kết đặt lại mật khẩu. Bạn có thể tắt bản tin, đổi thông tin hoặc xóa tài khoản trong Cài đặt. Khi xóa, hồ sơ được ẩn danh và kết quả ván được giữ để bảo toàn lịch sử của người khác.</p>`:`<h2>Nhóm 5 · Bàn Hội</h2><p>Để phản ánh vi phạm, mở hồ sơ đối phương hoặc chọn biểu tượng cờ cạnh tin nhắn, bình luận. Nhóm quản trị sẽ xem xét và gửi phản hồi qua chuông thông báo.</p><p>Để báo lỗi kỹ thuật cho nhóm vận hành, ghi lại trình duyệt, thời gian, trò chơi và mã ván. Đừng gửi mật khẩu hoặc mã riêng của phòng.</p>${member()?action('support','Gửi phản hồi cho quản trị','flag','primary'):action('login','Đăng nhập để phản hồi','user-round','primary')}`}</article>`
}
