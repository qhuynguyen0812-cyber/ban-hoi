import {$,h,icon,avatar,top,state,route,params,link,action,select,toggle,area,field,submit,modal,empty,pager,get,post,formData,date,fmt,close,toast} from './ui.js'
import {rulesField,rulesData} from './browse.js'
const tabs={overview:'Tổng quan',users:'Người dùng',games:'Trò chơi',rooms:'Phòng',comments:'Bình luận',reports:'Báo cáo',mail:'Gửi tin',audit:'Nhật ký'}
const roles={admin:'Quản trị',member:'Thành viên',guest:'Khách'}
const status={pending:'Chờ xử lý',resolved:'Đã xử lý',dismissed:'Bác báo cáo',waiting:'Đang chờ',playing:'Đang chơi',visible:'Đang hiện',hidden:'Đã ẩn'}
const tools=(op,id,value,t,cls='soft mini')=>action('manage',t,'',cls,`data-op="${op}" data-id="${id}" data-value="${value}"`)
function adminRow(type,o){
 let title='',body='',extra='',buttons=''
 if(type==='users'){
   const locked=o.status==='locked'
   title=h(o.display_name)+' <small>#'+o.id+'</small>'
   body=h(o.username?'@'+o.username:'Khách')+' · '+roles[o.role]+' · '+(locked?'Đã khóa':'Đang hoạt động')
   extra='Tạo '+date(o.created_at)
   if(o.id!==state.user.id)buttons=tools('status',o.id,locked?'active':'locked',locked?'Mở khóa':'Khóa')+(o.role==='guest'?'':tools('role',o.id,o.role==='admin'?'member':'admin',o.role==='admin'?'Hạ quyền':'Làm quản trị'))
 }else if(type==='games'){
   title=h(o.name);body=(o.enabled?'Đang mở':'Tạm đóng')+' · Bản luật '+o.rules_version
   extra=Object.entries(o.default_rules).map(([key,v])=>({clock:'Giây mỗi bên',hand:'Lá ban đầu',safe:'Vạch an toàn',rounds:'Số vòng'}[key])+' · '+(typeof v==='boolean'?v?'Bật':'Tắt':v)).join(' ')
   buttons=tools('game',o.id,'','Cấu hình')
 }else if(type==='rooms'){
   title=h(o.name)+' · #'+h(o.code)
   body=h(o.game)+' · '+o.occupied+'/'+o.capacity+' · '+status[o.state]
   extra=date(o.touched_at);buttons=tools('close',o.id,'','Đóng phòng','soft red mini')
 }else if(type==='comments'){
   title=h(o.display_name)+' · '+h(o.game)+' · '+(o.stars?o.stars+' ★':'Trả lời')
   body=h(o.body);extra=status[o.visibility]+' · '+date(o.created_at)
   buttons=tools('comment',o.id,o.visibility==='visible'?'hidden':'visible',o.visibility==='visible'?'Ẩn':'Hiện')+tools('comment',o.id,'deleted','Xóa','soft mini red')
 }else if(type==='reports'){
   title='#'+o.id+' · '+h(o.reporter)+(o.target_id?' báo cáo '+h(o.target):' · Phản hồi kỹ thuật')+' · '+status[o.status]
   body=h(o.reason)+(o.reply_text?'<blockquote>Đã trả lời · '+h(o.reply_text)+'</blockquote>':'')+(o.message_body||o.comment_body?'<blockquote>'+h(o.message_body||o.comment_body)+'</blockquote>':'')
   extra=date(o.created_at)+(o.match_id?' · Ván #'+o.match_id:'')
   if(o.status==='pending')buttons=(o.message_id?tools('message',o.message_id,'','Ẩn tin'):o.comment_id?tools('comment',o.comment_id,'hidden','Ẩn bình luận'):'')+
      tools('report',o.id,'resolved','Đã xử lý','pale mini')+tools('report',o.id,'dismissed','Bác bỏ')
 }else if(type==='audit'){
   title=h(o.display_name)+' · '+h(o.action_name)+(o.target_id?' #'+o.target_id:'');body=h(o.reason);extra=date(o.created_at)
 }else{
   title='Thư #'+o.id+' · Người nhận #'+o.recipient_id;body=o.sent_at?'Đã xử lý '+date(o.sent_at):o.attempts>=5?'Lỗi sau 5 lần thử':'Đang chờ'
   extra='Số lần xử lý '+o.attempts+' · '+h(o.last_error||'')
 }
 return `<div class="admin-row"><div class="grow"><b>${title}</b><div class="admin-content">${body}</div><small>${extra}</small></div><div class="actions">${buttons}</div></div>`
}
export async function dashboard(){
 const type=Object.hasOwn(tabs,route()[1])?route()[1]:'overview'
 const v=params()
 const data=await get('admin',{type,q:v.q||'',page:v.page||1})
 state.adminData=data
 const nav=`<nav class="tags mb-4">${Object.entries(tabs).map(([key,t])=>link('#admin/'+key,t,'','chip '+(key===type?'selected':''))).join('')}</nav>`
 const base=top('Quản trị Bàn Hội','Theo dõi hoạt động và xử lý phản ánh.')+nav
 if(type==='overview'){
    const max=Math.max(1,...data.days.flatMap(d=>[d.games,d.members]))
    state.mailMode=data.mailMode
    return base+`<section class="numbers">${Object.entries({users:'Tài khoản',online:'Trực tuyến',matches:'Ván đã mở',rooms:'Phòng mở',reports:'Chờ xử lý',mail:'Thư chờ'}).map(([key,t])=>`<div class="panel"><b>${fmt(data.stats[key])}</b><small>${t}</small></div>`).join('')}</section>
    <section class="panel"><div class="section-head"><h2>Hoạt động 14 ngày</h2><div class="tags"><span class="tag">Ván chơi</span><span class="badge-soft full">Thành viên mới</span></div></div>
    <div class="chart">${data.days.map(d=>`<div title="${d.day} · ${d.games} ván · ${d.members} tài khoản"><b style="height:${d.games?Math.max(1,100*d.games/max):0}%"></b><i style="height:${d.members?Math.max(1,100*d.members/max):0}%"></i><small>${d.day.slice(-2)}</small></div>`).join('')}</div><p class="hint">${data.days[0].day} — ${data.days.at(-1).day} · Giờ Việt Nam</p></section>`
 }
 let extra=''
 if(type==='mail'){
    const {mailMode}=await get('admin')
    state.mailMode=mailMode
    extra=`<section class="panel mb-4"><div class="section-head"><h2>Thông báo &amp; bản tin</h2><span class="badge-soft">${mailMode==='preview'?'Thư thử trên máy':'SMTP'}</span></div>
    <p>Thông báo xuất hiện trong website. Bản tin chỉ đến thành viên đã xác thực email và bật nhận bản tin.</p><div class="actions mt-3">${action('compose','Thông báo hệ thống','bell','primary','data-op="broadcast"')}${action('compose','Soạn bản tin','mail','soft','data-op="newsletter"')}</div></section>`
 }
 const search=['mail','games'].includes(type)?'':`<form class="actions" data-form="filters" data-path="admin/${type}"><input type="search" class="form-control grow" aria-label="Từ khóa" name="q" maxlength="80" value="${h(v.q)}">${submit('Lọc','search')}</form>`
 return base+extra+`<section class="panel"><div class="section-head"><h2>${tabs[type]} (${data.total})</h2>${search}</div>${data.items.map(o=>adminRow(type,o)).join('')||empty('Danh sách trống')}${pager(data,'admin/'+type)}</section>`
}
export function manage(d){
 const item=state.adminData.items.find(o=>o.id===Number(d.id))
 const title=({role:'Thay đổi phân quyền',status:'Thay đổi trạng thái',game:'Cấu hình trò chơi',comment:'Kiểm duyệt bình luận',close:'Đóng phòng',report:'Xử lý báo cáo',message:'Ẩn tin nhắn',broadcast:'Thông báo hệ thống',newsletter:'Bản tin email'})[d.op]
 let extra=''
 if(d.op==='game')extra=`<strong>${h(item.name)}</strong>${toggle('enabled','Cho mở ván mới',item.enabled)}${rulesField(item)}<p>Các ván đã bắt đầu giữ nguyên luật.</p>`
 else if(['newsletter','broadcast'].includes(d.op))extra=field('title','Tiêu đề','','maxlength="100" required')+area('body','Nội dung')+toggle('confirm',d.op==='newsletter'&&state.mailMode==='preview'?'Xác nhận tạo thư thử cho người đăng ký':'Xác nhận gửi cho những người đã bật nhận tin',false,'required')
 else extra=`<p>${h(d.label)} · #${h(d.id)}. ${d.op==='close'?'Ván đang diễn ra sẽ bị hủy và không tính điểm.':''}${d.value==='deleted'?'Thao tác không thể hoàn tác.':''}</p>`
 if(d.op==='report')extra+=area('reply','Trả lời người gửi qua chuông thông báo (tùy chọn)','',480,false)
 modal(title,`<form class="stack" data-form="admin"><input type="hidden" name="do" value="${h(d.op)}"><input type="hidden" name="id" value="${h(d.id)}"><input type="hidden" name="value" value="${h(d.value)}">
 ${extra}${field('reason','Lý do ghi nhật ký','','minlength="3" maxlength="500" required')}${submit('Xác nhận','check')}</form>`)
}
export async function adminSubmit(form){
 const a=formData(form)
 if(a.do==='game'){a.enabled=!!a.enabled;a.rules=rulesData(form)}
 const answer=await post('admin',a)
 close()
 toast(answer.count!==undefined?'Đã tiếp nhận cho '+answer.count+' người.':'Đã cập nhật và ghi nhật ký.')
}
