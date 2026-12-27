import { $,h,icon,state,avatar,game,printBoard,action,link,only,field,area,select,toggle,submit,top,empty,pager,params,url,fmt,date,get,post,gameTag,rating,gamesList,numbers,member,admin,profileLink,results,route,formData,modal,copy,close,confirmBox,toast } from './ui.js'
const pass=(name='password',label='Mật khẩu',fresh=true)=>field(name,label,'',`minlength="8" maxlength="72" required autocomplete="${fresh?'new-password':'current-password'}" placeholder="Ít nhất 8 ký tự"`,'password')
const mail=(req=true)=>field('email','Email'+(req?'':' (tùy chọn)'),'','autocomplete="email" maxlength="254" '+(req?'required':'placeholder="Dùng để khôi phục mật khẩu"'),'email')
const userField=`<label class="field"><span>Tên đăng nhập</span><input class="form-control" name="username" required autocomplete="username" minlength="3" maxlength="32" pattern="[a-zA-Z0-9_]{3,32}" placeholder="Chữ không dấu, số, gạch dưới"></label>`
const experience={'':'Chưa chia sẻ',new:'Mới tập chơi',sometimes:'Chơi thỉnh thoảng',regular:'Chơi thường xuyên',experienced:'Nhiều kinh nghiệm'}
const providerName=key=>key==='google'?'Google':'Facebook'
export function socialPage(provider,linked){
 if(!state.providers.includes(provider))return
 const intent=linked?'unlink':'link',label=(linked?'Ngắt liên kết với ':'Liên kết với ')+providerName(provider)
 modal(label,`<form data-form="oauth.begin" class="stack">
 <input type="hidden" name="provider" value="${h(provider)}"><input type="hidden" name="intent" value="${intent}">
 <p>Nhập mật khẩu Bàn Hội để xác nhận. ${linked?'Bạn vẫn có thể dùng tên đăng nhập và mật khẩu.':'Sau đó bạn sẽ được chuyển đến '+providerName(provider)+' để xác thực.'}</p>
 ${pass('current','Mật khẩu hiện tại',false)}${submit(label,'link')}</form>`)
}
export function signup(){
 if(!state.enrollment)return empty('Lượt đăng ký đã hết hạn','Hãy đăng nhập lại với nhà cung cấp của bạn.','user',action('login','Đăng nhập','log-in','primary'))
 return `<section class="panel narrow"><form data-form="register" class="stack"><h1>Hoàn tất đăng ký</h1>
 <p>Đã xác nhận qua ${providerName(state.enrollment)}. Chọn tên đăng nhập và đặt mật khẩu dự phòng riêng cho Bàn Hội.</p>
 <input type="hidden" name="social" value="1">${userField}${mail(false)}${pass()}${pass('repeat','Nhập lại mật khẩu')}
 ${submit('Tạo tài khoản và liên kết','user-plus')}<p>Đã có tài khoản? Đăng nhập bằng mật khẩu, rồi mở Cài đặt để liên kết.</p>
 ${action('login','Dùng tài khoản đã có','log-in','soft')}</form></section>`
}
export function authPage(mode){
 const reg=mode==='register'
 const login=mode==='login'
 if(mode==='forgot')return modal('Quên mật khẩu',`<form data-form="forgot" class="stack"><p>Nhập email đã xác thực. Liên kết đặt lại mật khẩu có hiệu lực trong 30 phút.</p>${mail()}${submit('Gửi liên kết','mail')}${action('login','Về đăng nhập','','plain')}</form>`)
 if(mode==='guest')return modal('Chơi với tư cách khách',`<form data-form="guest" class="stack"><p>Bạn có thể ghép nhanh, chơi với máy hoặc tham gia bằng mã phòng. Phiên khách có hiệu lực 24 giờ.</p>${field('name','Tên hiển thị','','maxlength="32" placeholder="Để trống để nhận tên ngẫu nhiên"')}${submit('Chơi thử','gamepad-2')}</form>`)
 modal(reg?'Tạo tài khoản':'Chào bạn trở lại!',`<form class="stack" data-form="${mode}">${reg?'<p>Một tài khoản để lưu thành tích, tạo phòng riêng và chơi xếp hạng.</p>':''}
 ${userField}${reg?mail(false):''}${pass('password','Mật khẩu',reg)}${reg?pass('repeat','Nhập lại mật khẩu'):''}
 ${login?'<div class="actions end">'+action('forgot','Quên mật khẩu?','','plain text-link mini')+'</div>':''}
 ${submit(reg?'Đăng ký':'Đăng nhập',reg?'user-plus':'log-in')}
 ${state.providers.map(x=>action('social','Tiếp tục với '+providerName(x),'external-link','soft',`data-provider="${x}"`)).join('')}
 <div class="actions center"><span>${reg?'Đã có tài khoản?':'Bạn mới đến?'} </span>${action(reg?'login':'register',reg?'Đăng nhập':'Tạo tài khoản','','plain text-link mini')}</div>
 ${state.user?'':action('guest','Chơi với tư cách khách','gamepad-2','soft')}</form>`)
}
export function tokenPage(op,token){
 const info={reset:['Đặt lại mật khẩu','Đặt mật khẩu mới để đăng nhập lại.','Lưu mật khẩu'],verify:['Xác nhận email','Xác nhận địa chỉ nhận thư của bạn tại Bàn Hội.','Xác nhận'],unsubscribe:['Hủy bản tin','Bạn vẫn nhận được thư bảo mật tài khoản.','Ngừng nhận bản tin']}[op]
 return `<section class="panel narrow"><form class="stack" data-form="${op}"><input name="token" value="${h(token)}" type="hidden"><h1>${info[0]}</h1><p>${info[1]}</p>${op==='reset'?pass()+pass('repeat','Nhập lại mật khẩu'):''}${submit(info[2],'check')}</form></section>`
}
export function settings(){
 const u=state.user
 return top('Cài đặt','Tùy chỉnh trải nghiệm và quyền riêng tư của bạn.')+`<div class="split settings-page"><form class="stack panel" data-form="preferences"><h2>Trải nghiệm</h2>
 ${select('theme','Giao diện',[['system','Theo thiết bị'],['light','Sáng'],['dark','Tối']],u.theme)}
 ${toggle('sound_on','Âm thanh khi chơi',u.sound_on)}${toggle('web_on','Thông báo trên website',u.web_on)}
 <hr><h3>Thư điện tử</h3>
 ${u.email_verified_at?'':`<p class="hint">Thêm và xác thực email để bật các tùy chọn nhận thư.</p>`}
 ${toggle('email_invites','Lời mời chơi từ bạn bè',u.email_invites,u.email_verified_at?'':'disabled')}
 ${toggle('newsletter','Bản tin sự kiện và xếp hạng tuần',u.newsletter,u.email_verified_at?'':'disabled')}
 ${submit('Lưu tùy chọn','check')}</form>
 <div class="stack"><section class="stack panel"><h2>Tài khoản</h2>
 <div class="person">${avatar(u)}<div class="grow"><strong>${h(u.display_name)}</strong><small>${u.username?'@'+h(u.username):'Khách · đến '+date(u.guest_until)}</small></div></div>
 ${member()?`<div class="break"><strong>${h(u.email||'Chưa thêm email')}</strong><small class="d-block">${u.email_verified_at?'Đã xác thực':u.email?'Đang chờ xác thực':''}</small></div>
 ${u.email&&!u.email_verified_at?action('resend','Gửi lại thư xác thực','mail'):''}
 ${action('edit-profile','Sửa hồ sơ','pencil')}${action('change-email',u.email?'Đổi email':'Thêm email','mail')}
 ${action('change-pass','Đổi mật khẩu','key-round')}
 ${state.providers.map(key=>action('social-settings',(state.linked.includes(key)?'Ngắt liên kết với ':'Liên kết với ')+providerName(key),'link','soft',`data-provider="${key}"`)).join('')}${admin()?'':action('delete-account','Xóa tài khoản','trash-2','plain red')}`:
 `<p class="hint">Đăng ký để lưu hồ sơ lâu dài, kết bạn và xếp hạng.</p>${action('register','Tạo tài khoản','user-plus','primary')}`}</section></div></div>`
}
export function editPage(name){
 const u=state.user
 if(name==='edit-profile'){
   modal('Hồ sơ của bạn',`<form class="stack" data-form="profile.save"><div class="faces">${state.avatars.map((key,i)=>`<label title="Ảnh ${i+1}"><input type="radio" name="avatar" value="${key}" aria-label="Ảnh ${i+1}" ${u.avatar_url===key?'checked':''}>${avatar({avatar_url:key})}</label>`).join('')}</div>
   ${field('name','Tên hiển thị',u.display_name,'required maxlength="60"')}
   ${area('bio','Giới thiệu',u.bio||'',320,false)}${field('country','Mã quốc gia',u.country||'','maxlength="2" pattern="[A-Za-z]{2}" placeholder="VD: VN, JP, US"')}
   ${select('experience','Kinh nghiệm',Object.entries(experience),u.experience||'')}
   <fieldset><legend class="fs-6 fw-semibold">Trò yêu thích</legend><div class="cols2">
   ${state.games.map(g=>toggle('favorites',g.name,u.favorites.includes(g.slug),`value="${h(g.slug)}"`)).join('')}</div></fieldset>
   ${submit('Lưu hồ sơ','check')}</form>`)
 }else{
  const [op,title,extra]={
    'change-pass':['password.change','Đổi mật khẩu',pass('password','Mật khẩu mới')+pass('repeat','Nhập lại mật khẩu mới')],
    'change-email':['email.change','Xác thực email mới',mail()+'<small>Email mới chỉ có hiệu lực khi bạn xác nhận trong thư.</small>'],
    'delete-account':['account.delete','Xóa tài khoản',`<p>Thao tác này không thể hoàn tác. Hồ sơ sẽ được ẩn danh, các phiên bị thu hồi, kết quả ván được giữ cho người đã chơi cùng.</p>${field('confirm','Nhập '+u.username+' để xác nhận','','required autocomplete="off"')}`]
  }[name]
  modal(title,`<form class="stack" data-form="${op}">${pass('current','Mật khẩu hiện tại',false)}${extra}${submit(title,'',op==='account.delete'?'danger':'primary')}</form>`)
 }
}
const friendBtn=(id,op,label,sym,cls='soft')=>action('friend',label,sym,cls,`data-user="${id}" data-op="${op}"`)
export const reportBtn=(user,keys='')=>only('report','Báo cáo vi phạm','flag',`data-user="${user}" ${keys}`)
export function reportForm(d){
 modal('Báo cáo vi phạm',`<form class="stack" data-form="report">
 ${['user','message','comment','match'].filter(k=>d[k]).map(k=>`<input type="hidden" name="${k}" value="${h(d[k])}">`).join('')}
 ${select('kind','Loại vi phạm',[['Gian lận','Gian lận'],['Ngôn từ','Ngôn từ thiếu tôn trọng'],['Bỏ ván','Bỏ ván'],['Khác','Khác']])}${area('reason','Mô tả sự việc','',450)}
 ${submit('Gửi cho quản trị viên','flag')}</form>`)
}
export async function profile(id){
 const {person:p,rel,stats,blocked,badges}=await get('profile',{id:id||state.user?.id||0})
 const owner=state.user?.id===p.id
 const relation=blocked?friendBtn(p.id,'unblock','Bỏ chặn','lock-open'):rel?.status==='accepted'?link('#dm/'+id,'Nhắn tin','message-circle','primary')+friendBtn(id,'remove','Hủy kết bạn','user-minus'):rel?rel.requested_by===state.user?.id?friendBtn(p.id,'remove','Rút lời mời','x'):friendBtn(p.id,'accept','Đồng ý kết bạn','check','primary'):friendBtn(p.id,'request','Kết bạn','user-plus','primary')
 const total=k=>stats.reduce((sum,s)=>sum+s[k],0),played=total('played'),wins=total('wins')
 const country=p.country?new Intl.DisplayNames(['vi'],{type:'region'}).of(p.country):''
 return `<section class="profile-head panel"><div class="row-flex">${avatar(p,'big')}<div class="grow"><h1>${h(p.display_name)}</h1><small>${p.username?'@'+h(p.username):'Khách'} · ${p.online?'Trực tuyến':'Ngoại tuyến'} ${country?'· '+h(country):''}</small></div></div>
 <p>${h(p.bio||'')}</p>
 ${p.experience||p.favorites.length?`<div class="tags interests">${p.experience?'<span class="tag">'+icon('award',15)+h(experience[p.experience])+'</span>':''}
 ${p.favorites.filter(game).map(slug=>link('#game/'+slug,h(game(slug).name),'heart','pale mini')).join('')}</div>`:''}
 <div class="actions">${owner?action('edit-profile','Sửa hồ sơ','pencil')+link('#settings','Cài đặt','settings')+link('#history','Lịch sử đấu','history'):relation+(blocked?'':friendBtn(p.id,'block','Chặn','ban'))+reportBtn(p.id)}
 ${action('share','Chia sẻ','share-2','soft',`data-url="${location.origin}/?profile=${p.id}#profile/${p.id}"`)}</div></section>
 <section class="numbers">${[['Đã chơi',played],['Thắng',wins],['Thua',total('losses')],['Hòa',total('draws')],['Tỷ lệ thắng',played?Math.round(100*wins/played)+'%':'—']].map(([t,n])=>`<div class="panel"><b>${n}</b><small>${t}</small></div>`).join('')}</section>
 <div class="split"><section class="panel"><h2>Thành tích theo trò</h2>${stats.map(s=>`<div class="person"><img class="thumb" alt="" width="64" height="50" src="assets/${s.slug}.svg"><div class="grow"><strong>${h(s.name)}</strong><small>${s.played} ván · ${s.wins} thắng · ${s.losses} thua · ${s.draws} hòa</small></div><div class="text-end"><b>${fmt(s.elo)} Elo</b><small class="d-block">${s.played?Math.round(100*s.wins/s.played)+'% thắng':'Chưa chơi'}</small></div></div>`).join('')}</section>
 <section class="panel"><h2>Huy hiệu</h2>${badges.length?badges.map(b=>`<div class="person">${icon('award',28)}<div class="grow"><b>${h(b.name)}</b><small>${date(b.awarded_at)}</small></div></div>`).join(''):empty('Chưa có huy hiệu','Chơi ván đầu tiên với tài khoản thành viên để mở khóa.','award')}</section></div>`
}
export async function historyPage(){
 const v=params(),o=await get('history',v)
 return top('Lịch sử đấu','Xem lại từng lượt từ góc nhìn của bạn.')+`<div class="tags mb-3">${gamesList().map(([id,t])=>link(url('history',{game:id}),h(t),'','chip '+(id===(v.game||'')?'selected':''))).join('')}</div><section class="panel">${o.items.map(m=>`<a class="room-line" href="#replay/${m.id}"><img alt="" src="assets/${m.slug}.svg" class="thumb" width="62" height="46"><div class="grow"><strong>${h(m.name)} · #${m.id}</strong><small>${date(m.ended_at)} · ${m.is_ranked?'Hạng':'Thường'} · ${m.version} lệnh</small></div>
 <b class="${m.outcome==='loss'?'red':''}">${results[m.outcome]} ${m.delta!=null?' · '+(m.delta>0?'+':'')+m.delta+' Elo':''}</b>${icon('chevron-right')}</a>`).join('')||empty('Chưa có ván hoàn tất','Sau khi chơi, bạn có thể xem lại từng nước tại đây.','history',link('#games','Chọn trò','gamepad-2','primary'))}${pager(o,'history')}</section>`
}
export async function friendsPage(){
 const {list,blocked}=await get('friends')
 const people=(items,mode)=>items.map(p=>`<article class="person wrap-flex">${avatar(p)}<div class="grow"><strong>${profileLink(p)}</strong><small>@${h(p.username)} · ${p.online?'Trực tuyến':'Ngoại tuyến'}</small></div><div class="actions">${mode==='blocked'?friendBtn(p.id,'unblock','Bỏ chặn','lock-open','soft mini'):mode==='friends'?link('#dm/'+p.id,'Nhắn tin','message-circle','pale mini'):(p.requested_by===state.user.id?friendBtn(p.id,'remove','Hủy lời mời','x','soft mini'):friendBtn(p.id,'accept','Đồng ý','check','primary mini')+friendBtn(p.id,'remove','Từ chối','','soft mini'))}</div></article>`).join('')
 return top('Bạn bè','Tìm một người bạn, nhắn tin hoặc mời vào bàn.',link('#search','Tìm người chơi','search','primary'))+`<div class="split"><section class="panel"><h2>Bạn của tôi</h2>${people(list.filter(p=>p.status==='accepted'),'friends')||empty('Chưa có bạn','Tìm theo tên đăng nhập hoặc kết bạn từ phòng chơi.','users')}</section>
 <div class="stack"><section class="panel"><h3>Lời mời đang chờ</h3>${people(list.filter(p=>p.status==='pending'),'pending')||'<p>Không có lời mời mới.</p>'}</section>
 <section class="panel"><h3>Đã chặn</h3>${people(blocked,'blocked')||'<p>Danh sách trống.</p>'}</section></div></div>`
}
export async function inbox(){
 const {items}=await get('notifications')
 return top('Thông báo','',action('read-all','Đánh dấu đã đọc','check-check'))+`<div class="panel">${items.map(n=>`<button class="person inbox-row ${n.read_at?'':'fresh'}" data-action="read" data-id="${n.id}" data-link="${h(n.content.link)}">${icon(n.kind==='badge'?'award':'bell',22)}<div class="grow"><strong>${h(n.content.title)}</strong><p>${h(n.content.text)}</p><small>${date(n.created_at)}</small></div>${n.content.link?icon('chevron-right'):''}</button>`).join('')||empty('Hộp thư trống','Lời mời và thành tích sẽ xuất hiện tại đây.','bell')}</div>`
}
export function share(linkUrl){
 const u=new URL(linkUrl,location.href)
 if(u.origin!==location.origin)throw Error('Đường dẫn không hợp lệ.')
 const online=!['localhost','127.0.0.1'].includes(location.hostname)
 const value=encodeURIComponent(u.href)
 const links=[['Facebook','https://www.facebook.com/sharer/sharer.php?u='+value],['X','https://twitter.com/intent/tweet?url='+value],['Zalo','https://zalo.me/share?url='+value],['Messenger','fb-messenger://share/?link='+value]]
 modal('Chia sẻ',`<div class="stack">${field('url','Liên kết',u.href,'readonly')}${action('copy','Sao chép liên kết','copy','primary',`data-url="${h(u.href)}"`)}
 ${online?'':'<p class="hint">Đây là địa chỉ cục bộ. Hãy mở trong cửa sổ riêng tư trên cùng máy để thử. Chỉ chia sẻ ra ngoài sau khi có địa chỉ web công khai.</p>'}
 <div class="actions">${links.map(([n,v])=>online?`<a target="_blank" rel="noopener noreferrer" class="button soft" href="${h(v)}">${h(n)}</a>`:`<button disabled class="button soft">${n}</button>`).join('')}</div>
 ${online&&navigator.share?action('native-share','Chọn ứng dụng khác','share-2','soft',`data-url="${h(u.href)}"`):''}</div>`)
}
export function commentBox(data,slug){
 const reply=!!data.parent
 modal(reply?'Trả lời bình luận':data.id?'Sửa đánh giá':'Đánh giá trò chơi',`<form class="stack" data-form="comment">
 <input name="game" type="hidden" value="${h(slug)}"><input name="do" type="hidden" value="${data.id?'edit':'new'}">
 ${data.id?`<input type="hidden" name="id" value="${h(data.id)}">`:''}${reply?`<input type="hidden" name="parent" value="${h(data.parent)}">`:`<div class="star-choice" aria-label="Số sao">${[1,2,3,4,5].map(x=>`<label><input name="stars" type="radio" value="${x}" aria-label="${x} sao" ${x===Number(data.stars||5)?'checked':''}>${icon('star',32)}</label>`).join('')}</div>`}
 ${area('body',reply?'Phản hồi':'Chia sẻ cảm nhận',data.body||'')}
 ${submit('Đăng','send')}</form>`)
}
export async function detail(slug){
 const g=game(slug)||await get('game',{game:slug}),v=params()
 const o=await get('comments',{game:slug,...v})
 state.comments=[...o.items,...o.replies]
 const box=c=>`<div class="comment ${c.parent_id?'reply':''}">${avatar(c,'small')}<div class="grow"><div class="line wrap-flex"><b><a href="#profile/${c.author_id}">${h(c.display_name)}</a></b><small>${date(c.created_at)}${c.updated_at?' · đã sửa':''}</small></div>
 ${c.stars?`<span class="stars" aria-label="${c.stars} sao">${'★'.repeat(c.stars)}${'☆'.repeat(5-c.stars)}</span>`:''}
 <p class="preserve">${h(c.body)}</p><div class="actions">
 ${action('like',String(c.likes),'thumbs-up',c.liked?'pale mini':'plain mini',`data-id="${c.id}" data-value="${+!c.liked}" aria-label="Thích"`)}
 ${!c.parent_id?action('reply','Trả lời','reply','plain mini',`data-id="${c.id}"`):''}
 ${c.author_id===state.user?.id?only('edit-comment','Sửa','pencil',`data-id="${c.id}"`)+only('delete-comment','Xóa','trash-2',`data-id="${c.id}"`):reportBtn(c.author_id,`data-comment="${c.id}"`)}
 </div></div></div>`
 return `<div class="detail-head panel"><img src="${h(g.image_url)}" width="420" height="216" alt=""><div class="stack"><div><h1>${h(g.name)}</h1><p>${h(g.summary)}</p></div>
 <div class="tags">${gameTag(g)}<span class="tag">${h(g.genre)}</span><span class="tag">${['','Dễ','Vừa','Khó'][g.difficulty]}</span>${rating(g)} · ${g.reviews} lượt</div>
 <div class="actions">${action('play-options','Chơi ngay','play','primary',`data-game="${g.slug}"`)}${link('#rooms?game='+g.slug,'Tìm phòng','search')}${action('create','Tạo phòng','plus','soft',`data-game="${g.slug}"`)}</div></div></div>
 <div class="split detail-body"><section class="panel prose"><h2>Cách chơi</h2>${g.instructions.split('\n').map(t=>'<p>'+h(t)+'</p>').join('')}
 ${printBoard(slug)}</section>
 <section class="panel"><div class="section-head"><h2>Đánh giá (${o.total})</h2>${o.mine?action('edit-mine','Sửa đánh giá','pencil','soft mini'):o.canReview?action('review','Đánh giá','star','pale mini'):''}</div>
 ${o.mine?.visibility==='hidden'?'<p class="hint">Quản trị viên đã ẩn đánh giá của bạn.</p>':o.canReview?'':'<p class="hint">Hoàn tất một ván và đăng nhập bằng tài khoản đã chơi để chấm sao.</p>'}
 <div class="tags">${link('#game/'+slug,'Mới nhất','','chip '+(v.sort!=='likes'?'selected':''))}${link('#game/'+slug+'?sort=likes','Hữu ích nhất','','chip '+(v.sort==='likes'?'selected':''))}</div>
 ${o.items.map(c=>box(c)+o.replies.filter(x=>x.parent_id===c.id).map(box).join('')).join('')||empty('Chưa có đánh giá','Chia sẻ trải nghiệm của bạn sau một ván.','star')}${pager(o,'game/'+slug)}</section></div>`
}
