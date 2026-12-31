import {$,$$,h,icon,clockGame,action,only,field,select,submit,toast,modal,close,avatar,userName,fmt,now,state,post,get,sound,link,results,confirmBox,updateHTML,route} from './ui.js'
import {beacon,beaconStat,guardChoice} from './beacon.js'
import {skyways,pearls,islandStats} from './islands.js'
import {chessPreview,animateChess,placeChess} from './motion.js'
const letters='abcdefgh',pnames={p:'Tốt',b:'Tượng',q:'Hậu',k:'Vua',r:'Xe',n:'Mã'}
const sq=i=>letters[i%8]+(8-Math.floor(i/8))
const chessMan=p=>`<svg class="chessman ${p===p.toUpperCase()?'white':'black'}" viewBox="0 0 48 48" aria-hidden="true"><use href="#bh-pieces-${p.toLowerCase()}"/></svg>`
export const palette=['#ed5745','#268bdd','#109765','#ebac26','#9b66e3','#e062ac']
const seats=['Đỏ','Xanh biển','Xanh lá','Vàng','Tím','Hồng']
const suitNames={g:'Lá',b:'Sóng',r:'Đào',y:'Nắng','*':'Đổi màu'}
const suitSym={g:'leaf',b:'waves',r:'flower-2',y:'sun','*':'rainbow'}
const faceNames={'2+':'Mưa +2','4+':'Bão +4',s:'Dừng',r:'Xoay',w:'Cầu vồng'}
const specials={start:'flag',gift:'gift',fee:'coins',news:'newspaper',station:'landmark',fair:'party-popper',jail:'lock-keyhole',train:'train-front'}
const districts=['#f09872','#579bcf','#f1ca55','#88ba70','#a880d2','#47bdb7','#ed859d','#416abc']
let chosen=null,rotated=false,declared=false,latestKey='',pending=null,selection=null
const sending=m=>pending&&m&&pending.id===m.id&&pending.version===m.version&&pending.uid===state.user?.id
const pendingLabel=()=>pending.syncing?'Đang đồng bộ…':'Đang gửi nước đi…'
const playBtn=(type,label,sym='',active=true,attrs='',cls='primary')=>action('move',label,sym,cls,`data-type="${type}" ${active?'':'disabled'} ${attrs}`)
const pieceLabel=p=>p==='.'?'Trống':pnames[p.toLowerCase()]+' '+(p===p.toLowerCase()?'đen':'trắng')
// Nét khắc là đường SVG nội bộ, không phụ thuộc phông chữ Hán trên thiết bị.
const xqNames={p:'Tốt',b:'Tượng',a:'Sĩ',k:'Tướng',r:'Xe',n:'Mã',c:'Pháo'}
let vietnamese=false
try{vietnamese=localStorage.getItem('banhoi-xiangqi-labels')==='vi'}catch{}
function xqMan(p){
 const label=xqNames[p.toLowerCase()]
 return `<svg class="chessman xq-man ${p===p.toUpperCase()?'vermilion':'ink'}" viewBox="0 0 100 100" aria-hidden="true">
  <circle cx="50" cy="50" r="42" stroke-width="4"/><circle cx="50" cy="50" r="36.8" stroke-width="1.65"/>
  <path class="xq-glint" d="M7 34A46 46 0 0 1 61 5M24 74Q45 95 73 76"/>
  <path class="xq-cut" d="M93 65A45 45 0 0 1 42 95M19 34Q29 12 58 16"/>
  <use href="#bh-co-tuong-xq-${p}" transform="translate(20 20) scale(.06)"/>
  <text x="50" y="59" font-size="${label.length>2?28:33}" ${label.length>4?'textLength="71" lengthAdjust="spacingAndGlyphs"':''}>${label}</text>
 </svg>`
}
function notation(name,flip,xq){
 const rank=name[0]===(flip?(xq?'i':'h'):'a')
 const file=name[1]===(xq?(flip?'9':'0'):(flip?'8':'1'))
 return (rank?`<small class="rank" aria-hidden="true">${name[1]}</small>`:'')+
        (file?`<small class="file" aria-hidden="true">${name[0]}</small>`:'')
}
function xqNote(s,can){
 if(s.reason)return s.reason
 if(!s.last&&s.offer===null)return can?'Đỏ đi trước · Chọn quân để xem nước đi':'Đỏ đi trước'
 const prefix=s.check?(s.turn?'Đen':'Đỏ')+' bị chiếu · ':''
 return prefix+s.note.replace(/ · Chiếu$/,'')
}
function chess(s,me,can,replay,preview,xq){
 const flip=(me===1)!==rotated
 const initialFile=xq?(me?'h7':'b2'):(me?'e7':'e2')
 const initial=can?(s.legal.find(m=>m.startsWith(initialFile))||s.legal[0])?.slice(0,2):null
 const squares=[...s.board].map((p,i)=>{
  const name=xq?'abcdefghi'[i%9]+(9-Math.floor(i/9)):sq(i)
  const last=s.last?.startsWith(name)||s.last?.slice(2,4)===name
  const check=s.check&&p===(s.turn?'k':'K')
  const label=xq&&p!=='.'?xqNames[p.toLowerCase()]+' '+(p===p.toUpperCase()?'đỏ':'đen'):pieceLabel(p)
  const shade=!xq&&(8-Math.floor(i/8)+i%8)%2
  return `<button type="button" class="square-cell ${p!=='.'?'occupied':''} ${shade?'shade':''} ${last?'last':''} ${check?'check':''}" data-action="square" tabindex="${initial===name?0:-1}" data-square="${name}" aria-label="${name} · ${label}${xq&&check?' · Bị chiếu':''}" ${can?'':'disabled'}>
  ${p==='.'?'':xq?xqMan(p):chessMan(p)}${notation(name,flip,xq)}</button>`
 })
 if(flip)squares.reverse()
 const offer=s.offer!==null&&!replay?`<div class="offer">${s.offer===me?'Đã gửi lời mời hòa':me===null?'Có lời mời hòa':'Đối thủ xin hòa '+playBtn('accept','Đồng ý','check',true,'','pale mini')+playBtn('decline','Từ chối','x',true,'','soft mini')}</div>`:''
 const cls=xq?' xq-board'+(vietnamese?' vietnamese':''):''
 return `<div class="chess-layout">${offer}<div class="chess-board${cls}" data-cols="${xq?9:8}" role="group" aria-label="Bàn cờ ${xq?'tướng':'vua'}" ${preview?`data-sending="${h(s.last)}" aria-busy="true"`:''}>${squares.join('')}</div>
 ${xq?`<div class="xq-note ${s.check?'red':''}" role="status">${h(preview?pendingLabel():xqNote(s,can))}</div>`:''}
 <div class="actions center board-actions">${action('flip','Xoay bàn','rotate-cw','soft mini')}${xq?action('piece-labels',vietnamese?'Chữ Hán':'Tên Việt','','soft mini','title="Đổi cách ghi tên quân"'):''}${replay||me===null?'':playBtn('offer','Xin hòa','handshake',can&&s.offer===null&&s.canOffer!==false,'','soft mini')}${!xq&&s.check?'<b class="red">'+(s.reason==='Chiếu hết'?'Chiếu hết':'Đang bị chiếu')+'</b>':''}
 </div></div>`
}
function cardLabel(c){return (faceNames[c.slice(1)]||c.slice(1))+' · '+suitNames[c[0]]}
function card(c,k=-1,active=false){
 const face=c.slice(1),mark={s:'circle-slash',r:'refresh-cw',w:'rainbow'}[face]
 const center=mark?icon(mark,36):h(face==='2+'?'+2':face==='4+'?'+4':face)
 const attrs=k<0?'role="img"':`data-action="card" data-index="${k}" ${active?'':'disabled'}`
 const tag=k<0?'div':'button'
 return `<${tag} class="color-card suit-${c[0]==='*'?'wild':c[0]} ${active?'playable':''}" title="${cardLabel(c)}" aria-label="${cardLabel(c)}" ${attrs}><span>${icon(suitSym[c[0]],16)}</span><b>${center}</b><small>${faceNames[face]||suitNames[c[0]]}</small></${tag}>`
}
function colors(s,me,can,replay){
 return `<div class="color-table"><div class="color-center">
 <button type="button" class="deck" data-type="draw" data-action="move" ${can?'':'disabled'} aria-label="Rút một lá"><b>Rút bài</b><small>${s.remaining} lá</small></button>
 <div class="active-suit"><span>${icon(s.dir>0?'rotate-cw':'rotate-ccw',26)}</span><small>Đang chọn</small><b class="suit-${s.suit}">${icon(suitSym[s.suit])} ${suitNames[s.suit]}</b></div>
 ${card(s.top)}</div>
 <div class="centered">${h(s.note)}</div></div>
 ${me===null?'<p class="hint text-center mt-3">Bạn đang xem. Bài trên tay chỉ hiện với chủ bài.</p>':`<div class="hand-head line"><h3>Bài của bạn (${s.hand.length})</h3>${s.hand.length===2&&!replay?action('declare',declared?'✓ Đã báo còn một':'Còn một!','megaphone','sun mini','aria-pressed="'+declared+'" '+(!can?'disabled':'')):''}</div>
 <div class="hand${s.hand.length===6?' six':''}">${s.hand.map((c,k)=>card(c,k,can&&s.legal.includes(k))).join('')}</div>
 <p class="hint text-center">${replay?'Bài trên tay ở lượt này':can?s.hand.length===2?'Bật “Còn một!” trước khi đánh để tránh bị phạt.':s.legal.length?'Chọn lá có dấu ✓ hoặc rút thêm một lá.':'Không có lá phù hợp. Hãy rút bài.':'Đợi đến lượt để đánh bài.'}</p>`}`
}
function die(value){
 const dots=[[],[5],[1,9],[1,5,9],[1,3,7,9],[1,3,5,7,9],[1,3,4,6,7,9]][value]||[]
 return `<span class="dice" role="img" aria-label="${value||'Chưa tung'}">${dots.map(j=>`<i style="grid-column:${(j-1)%3+1};grid-row:${Math.ceil(j/3)}"></i>`).join('')||'<b>?</b>'}</span>`
}
const rotate=([x,y],k)=>k?rotate([14-y,x],k-1):[x,y]
const quarter=[[1,6],[2,6],[3,6],[4,6],[5,6],[6,5],[6,4],[6,3],[6,2],[6,1],[6,0],[7,0],[8,0]]
const path=Array.from({length:52},(_,n)=>rotate(quarter[n%13],Math.floor(n/13)))
const cellAt=([x,y],col,span=1)=>`style="grid-column:${x+1} / span ${span};grid-row:${y+1} / span ${span};--team:${col}"`
const pony=(n,i,k,can,attrs)=>`<button type="button" data-pony="${i}-${k}" class="pony ${can?'can':''}" data-action="move" data-type="horse" data-horse="${k}" ${can?'':'disabled'} ${attrs} title="${seats[i]} · Ngựa ${k+1}" aria-label="Ngựa ${k+1} ${seats[i]}"><svg class="racer" aria-hidden="true" viewBox="0 0 96 96"><use href="#bh-pony-horse"/></svg><span>${k+1}</span></button>`
function ludo(s,me,can,replay){
 let content=''
 for(let d=0;d<4;d++){
  const i=s.starts.indexOf(13*d),c=palette[i]||'#91a59e',o=rotate([0,0],d)
  content+=`<div class="corral ${o[0]?'east ':''}${i<0?'vacant':''}" ${cellAt(o.map(t=>t?9:0),c,6)}><div>${[0,1,2,3].map(k=>`<span>${i>=0&&s.horses[i][k]===-1?pony(0,i,k,can&&i===me&&Object.hasOwn(s.legal,k),''):''}</span>`).join('')}</div></div>`
  content+='<i class="race-check" aria-hidden="true" '+cellAt(rotate([6,6],d),c)+'></i>'
  for(let j=1;j<=6;j++)content+=`<span class="lane finish" data-lane="${i}-${51+j}" ${cellAt(rotate([j,7],d),c)}>${j===6?icon('flag',14):j}</span>`
 }
 content+=path.map((xy,j)=>`<span data-track="${j}" class="lane ${j%13===0?'start':j%13===3?'direction':''}" ${cellAt(xy,palette[s.starts.indexOf(j)]||'#cdd8ce')}>${j%13===0?icon(s.safe?'shield':'star',15):''}</span>`).join('')
 content+=`<span class="center-mark">${icon('trophy',22)}</span>`
 s.horses.forEach((group,i)=>group.forEach((pos,k)=>{
  if(pos<0)return
  const sq=pos<52?path[(pos+s.starts[i])%52]:rotate([pos-51,7],s.starts[i]/13)
  if(pos===57){
   if(group.indexOf(57)===k)content+=`<b class="home-count" data-home="${i}" ${cellAt(sq,palette[i])}>${group.filter(t=>t===57).length}</b>`
   return
  }
  content+=pony(pos,i,k,can&&i===me&&Object.hasOwn(s.legal,k),cellAt(sq,palette[i]))
 }))
 return `<div class="ludo-board">${content}</div><div class="actions center board-actions">${die(s.lastDie)}
 ${replay?'':playBtn('roll','Tung xúc xắc','dices',can&&!s.die)}
 ${can&&s.die?Object.keys(s.legal).map(k=>playBtn('horse','Ngựa '+(+k+1),'',true,`data-horse="${k}"`,'pale mini')).join(''):''}</div>
 <p class="hint text-center mt-2">${s.die&&can?'Chọn quân sáng để tiến '+s.die+' ô.':h(s.note)} ${s.safe?'· Có vạch an toàn':''}</p>`
}
const onLot=(s,j)=>s.pos.flatMap((pos,i)=>pos===j&&!s.out.includes(i)?[i]:[])
function town(s,me,can,replay){
 const points=Array.from({length:40},(_,j)=>j<10?[10-j,10]:j<20?[0,20-j]:j<30?[j-20,0]:[10,j-30])
 const place=s.map[s.pos[s.turn]]
 const cells=s.map.map((p,j)=>{
  const c=s.owner[j],selected=s.pos[s.turn]===j
  const here=onLot(s,j)
  const current=here.map(i=>`<i data-token="${i}" style="background:${palette[i]}">${i+1}</i>`).join('')
  const title=p.name+' · '+(p.cost?(c===null?fmt(p.cost)+' xu':'Thuê '+p.rent[s.level[j]]+' xu'):'Sự kiện')
  return `<button class="lot ${selected?'here':''} ${p.cost?'':'event'} ${here.length?'has-token':''} ${here.length>2?'crowded':''}" data-action="lot" data-number="${j+1}" data-lot="${j}" ${cellAt(points[j],c===null?districts[p.district]:palette[c])} title="${h(title)}" aria-label="Ô ${j+1} · ${h(title)}${here.length?' · Quân '+here.map(i=>i+1).join(', '):''}">${p.cost?`<span class="district">${c===null?'':(c+1)+' '+'▮'.repeat(s.level[j])}</span>`:icon(specials[p.type],14)}<span class="lot-name">${h(p.name)}</span><small>${p.cost?c===null?p.cost:p.rent[s.level[j]]:''}</small><div>${current}</div></button>`
 }).join('')
 return `<div class="town-board">${cells}<section class="town-center">
 <small>PHỐ HỘI · VÒNG ${s.round}/${s.limit}</small><h2>${s.pos[s.turn]+1} · ${h(place.name)}</h2>
 <div class="actions center">${(s.dice||[0,0]).map(die).join('')}</div>
 <div class="town-bill"><p>${h(s.note)}</p>
 ${s.phase==='buy'?`<b>Mua ${fmt(place.cost)} xu · Thuê ${place.rent[0]} xu</b>`:''}
 ${s.debt?`<b class="red">Nợ ${s.debt} xu${can?' · Bán tài sản trong sổ đất':''}</b>`:''}
 ${s.jail[s.turn]?`<small>Tạm giữ · còn ${s.jail[s.turn]} lượt</small>`:''}
 </div></section></div>
 <div class="actions center board-actions">${!replay&&can&&s.phase==='roll'?playBtn('roll','Tung xúc xắc','dices')+(s.jail[me]?playBtn('bail','Ra trạm · 60','key-round',s.coins[me]>=60,'','soft'):''):''}
 ${!replay&&can&&s.phase==='buy'?playBtn('buy','Mua · '+place.cost+' xu','store',s.coins[me]>=place.cost):''}
 ${!replay&&can&&['buy','manage'].includes(s.phase)?playBtn('end',s.phase==='buy'?'Bỏ qua':'Hết lượt','skip-forward',true,'',s.phase==='buy'?'soft':'primary'):''}
 ${action('properties','Sổ đất','book-open','soft')}</div>
 <p class="hint text-center mt-2">${can?'Chọn ô để xem giá, xây tầng hoặc bán đất.':'Chọn ô để xem giá, chủ đất và vị trí các quân.'}</p>`
}
export function lotModal(index=null){
 const {s,me,can,people}=selection
 const list=s.map.map((p,j)=>{
  if(index===null?s.owner[j]!==me||me===null:index!==j)return ''
  const own=s.owner[j],mine=own===me&&me!==null,lv=s.level[j]
  const refund=Math.floor((lv?p.build:p.cost)*7/10)
  const occupants=onLot(s,j)
  return `<article class="lot-info"><h3>${j+1}. ${h(p.name)}</h3>
  ${occupants.length?'<p class="lot-visitors">Đang đứng tại đây · '+occupants.map(i=>(i+1)+' – '+(me===i?'Bạn':h(userName(people[i])))).join(', ')+'</p>':''}
  ${p.cost?`<p>${own===null?'Chưa có chủ':h(userName(people[own]))+' · '+lv+' tầng'} · Giá đất ${p.cost} xu</p><small>Tiền thuê 0–3 tầng · ${p.rent.join(' / ')} xu</small>
  ${mine&&can?`<div class="actions mt-2">${playBtn('build','Xây · '+p.build,'house-plus',s.phase!=='debt'&&lv<3&&s.coins[me]>=p.build&&s.actions<6,`data-lot="${j}"`,'pale mini')}
  ${playBtn('sell',(lv?'Bán tầng':'Bán đất')+' · '+refund,'coins',true,`data-lot="${j}"`,'soft mini')}</div>`:''}`:`<p>${h({start:'Đi qua nhận 180 xu.',fee:'Đóng phí cho quỹ phố.',station:'Trạm gác, có thể ghé thăm.',jail:'Vào trạm gác và bị tạm giữ.',fair:'Nhận 100 xu.',train:'Nhận 50 xu.',gift:'Nhận thẻ Quà phố.',news:'Nhận thẻ Tin chợ.'}[p.type])}</p>`}</article>`
 }).join('')
 const balances=index===null?`<section class="town-balances lot-info"><h3>Tổng tài sản</h3>
 <p>Tiền mặt cộng 70% giá đất và từng tầng, trừ nợ. Hết ${s.limit} vòng, người còn chơi có tổng cao nhất sẽ thắng.</p>
 ${people.map((p,i)=>`<div class="line"><span>${i+1} · ${me===i?'Bạn':h(userName(p))}</span><b>${s.out.includes(i)?'Đã loại':fmt(s.worth[i])+' xu'}</b></div>`).join('')}</section>`:''
 modal(index===null?(me===null?'Sổ đất':'Sổ đất của bạn'):'Thông tin ô',balances+(list||(me===null?'<p>Chọn từng ô trên bàn để xem chủ đất và tiền thuê.</p>':'<p>Bạn chưa có đất. Đến một lô trống để mua.</p>')))
}
export function board(slug,match,replay=false){
 const {state:s,me,people}=match
 if(!replay&&pending?.syncing&&!sending(match))pending=null
 const preview=!replay&&clockGame(slug)&&sending(match)?pending.preview:null
 const can=!replay&&!preview&&me!==null&&s.turn===me&&!s.out.includes(me)
 if(selection?.match?.id!==match.id)rotated=false
 selection={s,me,people,can,replay,slug,match}
 const key=[match.id,match.version,match.seq].join('/')
 if(key!==latestKey){chosen=null;declared=false;latestKey=key}
 const turn=preview?pendingLabel():replay?'Xem lại':me===null?'Khán giả':s.out.includes(me)?'Đã rời ván':can?'Lượt của bạn':'Lượt '+h(userName(people[s.turn]))
 const head=`<div class="board-label" data-version="${replay?match.seq:match.version}" data-match="${match.id}"><b class="turn-label ${can?'mine':''}">${replay?icon('history',17):icon('sparkles',17)+icon('hourglass',17)} <span>${turn}</span></b>${!replay?`<span class="turn-clock" data-until="${match.deadline}"></span>`:''}</div>`
 const row=`<div class="player-strip">${people.map((p,i)=>{
  const extra=slug==='den-bien'?beaconStat(s,i):slug==='co-tuong'?(i?'Đen':'Đỏ'):slug==='chess'?(i?'Đen':'Trắng'):slug==='sac'?s.counts[i]+' lá':slug==='pho'?fmt(s.coins[i])+' xu':slug==='ludo'?seats[i]+' · '+s.horses[i].filter(x=>x===57).length+'/4':islandStats(slug,s,i)
  return `<div class="board-player ${(s.winners?s.winners.includes(i):s.turn===i)?'current':''} ${s.out.includes(i)?'out':''}" style="--team:${palette[i]}">
   ${clockGame(slug)?avatar({...p,avatar_url:p.avatar_url||'bot'},'small'):`<b>${i+1}</b>`}<div class="grow"><strong>${me===i?'Bạn':h(userName(p))}</strong><small>${s.out.includes(i)?'Đã loại':extra}${p.user_id&&p.controller==='bot'?' · Máy chơi thay':p.disconnected_at?' · Mất mạng':''}</small></div>
   ${clockGame(slug)?`<b class="chess-time" data-clock="${s.clocks[i]}" data-clock-start="${s.turn===i&&!replay?s.at:0}"></b>`:''}</div>`
 }).join('')}</div>`
 if(slug==='den-bien')return head+row+beacon(s,me,can,replay,people)
 if(clockGame(slug))return head+row+chess(preview||s,me,can,replay,preview,slug==='co-tuong')
 return head+row+({sac:colors,ludo,pho:town,'cau-may':skyways,'dao-ngoc':pearls}[slug])(s,me,can,replay)
}
export function ticks(){
 const time=now()
 $$('[data-until]').forEach(el=>{
  const sec=Math.max(0,Math.ceil((Number(el.dataset.until)-time)/1000))
  const label=sec+' giây'
  if(el.textContent!==label)el.textContent=label
  el.classList.toggle('urgent',sec<=8)
 })
 $$('.chess-time').forEach(el=>{
  const start=+el.dataset.clockStart,t=Math.ceil(Math.max(0,+el.dataset.clock-(start?Math.max(0,time-start):0))/1000)
  const label=String(Math.floor(t/60)).padStart(2,'0')+':'+String(t%60).padStart(2,'0')
  if(el.textContent!==label)el.textContent=label
 })
}
export function mark(){
 if(!selection||!clockGame(selection.slug))return
 const legal=selection.s.legal
 const note=$('.xq-note')
 if(note&&!sending(selection.match)){
   const cell=chosen&&$('.xq-board .square-cell[data-square="'+chosen+'"]')
   note.textContent=cell?cell.getAttribute('aria-label')+' · '+legal.filter(m=>m.startsWith(chosen)).length+' nước hợp lệ':xqNote(selection.s,selection.can)
 }
 $$('.square-cell').forEach(el=>{
  const value=el.dataset.square
  if(note&&selection.can&&el.getAttribute('aria-pressed')!==String(value===chosen))el.setAttribute('aria-pressed',String(value===chosen))
  if(selection.can&&el===document.activeElement&&el.tabIndex!==0){
    $('.square-cell[tabindex="0"]')?.setAttribute('tabindex','-1')
    el.tabIndex=0
  }
  el.classList.toggle('selected',value===chosen)
  el.classList.toggle('legal',!!chosen&&legal.some(m=>m.startsWith(chosen+value)))
 })
}
// Chỉ thay phần nhìn. Giữ nguyên state.table, phiên bản, nhật ký và hai đồng hồ
// cho đến khi nhận được ảnh chụp do PHP xác nhận.
function paintChess(match){
 const panel=$('#board-zone .play-panel:is(.chess,.co-tuong)')
 if(!panel||selection?.replay)return
 chosen=null
 if(sending(match)&&pending.preview)placeChess(match.state,pending.preview.last)
 updateHTML(panel,board(selection.slug,match))
 if(selection.can)mark()
 ticks()
}
function releaseMove(request){
 if(pending!==request)return
 const same=request.preview&&sending(state.table?.match)
 // Đã có biên nhận nhưng chưa đọc được bàn mới. Chỉ lần đồng bộ kế tiếp
 // mới có thể mở lượt, không trả quân về chỗ cũ để người chơi đi lần nữa.
 if(same&&request.saved){
   request.syncing=true
   const label=$('#board-zone .turn-label span')
   if(label)label.textContent=pendingLabel()
   return
 }
 pending=null
 if(same&&$('.chess-board[data-sending]'))paintChess(state.table.match)
}
export async function sendMove(action,handler){
 if(!selection||selection.replay||state.table?.match?.id!==selection.match?.id||sending(selection.match))return
 const {match,slug,s,can}=selection
 const command=crypto.randomUUID()
 const request=pending={id:match.id,version:match.version,uid:state.user.id}
 const here=()=>pending===request&&state.user?.id===request.uid&&state.table?.match?.id===match.id
 try{
  if($('#modal').open)close()
  let r
  try{
   if(!navigator.onLine)throw Error('Đang ngoại tuyến. Hãy nối mạng và kiểm tra lượt trước khi đi.')
   const body={match:match.id,version:match.version,command,action}
   if(clockGame(slug)&&can&&action.type==='move'&&s.legal.includes(action.move)){
     body.withView=true
     request.preview=chessPreview(s,action.move)
     paintChess(match)
     animateChess(s,action.move,true)
   }
   r=await post('play',body)
  }catch(err){
   // Có thể PHP đã lưu nhưng phản hồi bị mất. Kiểm tra đúng mã của lần bấm,
   // vì phiên bản trên bàn cũng đổi khi hết giờ hoặc người khác rời ván.
   const uncertain=!err.status||err.status>=500||err.status===200
   if(uncertain&&navigator.onLine){
    r=await get('receipt',{match:match.id,command}).catch(()=>null)
   }
   if(!r){
    if(!here())return
    if(sending(selection?.match)){chosen=null;mark()}
    // Chờ đọc lại trước khi hoàn tác một lệnh chưa rõ kết quả.
    if(!uncertain)releaseMove(request)
    if(navigator.onLine)await handler(null).catch(()=>{})
    if(state.user?.id!==request.uid||state.table?.match?.id!==match.id)return
    if(uncertain&&navigator.onLine)throw Error('Chưa xác nhận được nước đi. Kiểm tra lượt trên bàn trước khi thử lại.')
    throw err
   }
  }
  if(!here())return
  if(request.preview)request.saved=r.match===match.id&&r.version===match.version+1
  if(!r.finished&&!request.preview)sound(action.type)
  try{await handler(r)}
  catch(err){
    if(!request.saved||!here()||!sending(state.table.match))throw err
    toast('Nước đi đã lưu. Đang đồng bộ lại bàn.')
  }
  if(!r.finished&&request.preview&&here()&&state.table.match.version===r.version){
    // Lần đầu mở AudioContext có thể chặn luồng vẽ hơn 100 ms.
    // Nếu PHP trả lời sớm, để quân tới đích trước khi khởi tạo âm thanh.
    const animation=!state.audio&&$('.chess-board .moving .chessman')?.getAnimations?.()[0]
    if(animation)animation.finished.then(()=>{
      const current=state.table?.match
      if(current?.id===match.id&&current.version===r.version&&request.uid===state.user?.id)sound(action.type)
    },()=>{})
    else sound(action.type)
  }
 }finally{releaseMove(request)}
}
export async function boardClick(op,d,handler){
 if(!selection)return
 const {me,s,can,match,replay}=selection
 const go=a=>{if(match.id!==selection.match.id||match.version!==selection.match.version)throw Error('Bàn vừa thay đổi. Hãy kiểm tra lại lượt.');return sendMove(a,handler)}
 if(op==='lot'||op==='properties')return lotModal(op==='lot'?+d.lot:null)
 if(op==='piece-labels'&&selection.slug==='co-tuong'){
   vietnamese=!vietnamese
   try{localStorage.setItem('banhoi-xiangqi-labels',vietnamese?'vi':'han')}catch{}
   $('.xq-board').classList.toggle('vietnamese',vietnamese)
   $('[data-action=piece-labels]').textContent=vietnamese?'Chữ Hán':'Tên Việt'
   return
 }
 if(op==='flip'){
   rotated=!rotated
   const parent=$('.chess-board')
   // Khi xoay giữa đường, đặt quân ngay vào ô mới theo hướng vừa chọn.
   $$('.moving .chessman',parent).forEach(el=>el.getAnimations?.().forEach(a=>a.finish()))
   Array.from(parent.children).reverse().forEach(c=>parent.append(c))
   $$('.square-cell').forEach(c=>{
    c.querySelectorAll('small').forEach(x=>x.remove())
    const a=c.dataset.square,flip=(me===1)!==rotated
    c.insertAdjacentHTML('beforeend',notation(a,flip,selection.slug==='co-tuong'))
   })
   return
 }
 if(replay||me===null||sending(match))return
 if((op==='be-seal'||op==='be-watch')&&can&&selection.slug==='den-bien'){
   const card=op==='be-watch'?'watch':d.card
   const move={type:'seal',card}
   if(card==='watch'){
     const rivals=selection.people.map((p,i)=>i).filter(i=>i!==me&&!s.out.includes(i))
     if(op==='be-seal'&&rivals.length>1)return guardChoice(s,me,selection.people,match)
     if(op==='be-watch'&&(+d.mid!==match.id||+d.step!==match.version||!rivals.includes(+d.target))){
       close();throw Error('Bàn vừa thay đổi. Hãy chọn lại người để canh.')
     }
     move.target=op==='be-watch'?+d.target:rivals[0]
   }
   const tile=$$('.be-card').find(el=>el.dataset.card===card)
   tile?.classList.add('sending')
   try{return await go(move)}finally{tile?.classList.remove('sending')}
 }
 if(op==='square'&&can){
  const sq=d.square
  const valid=chosen?s.legal.filter(m=>m.startsWith(chosen+sq)):[]
  if(valid.length===1)return go({type:'move',move:valid[0]})
  if(valid.length>1)return modal('Phong tốt',`<div class="actions center">${valid.map(m=>action('promote',pnames[m[4]],'','pale',`data-move="${m}"`)).join('')}</div>`)
  chosen=chosen===sq?null:s.legal.some(m=>m.startsWith(sq))?sq:null
  mark();return
 }
 if(op==='promote')return go({type:'move',move:d.move})
 if(op==='declare'){declared=!declared;const el=$('[data-action="declare"]');el.setAttribute('aria-pressed',String(declared));el.textContent=declared?'✓ Đã báo còn một':'Còn một!';return}
 if(op==='card'&&can){
   const index=+d.index
   if(s.hand[index]?.[0]==='*')return modal('Chọn màu tiếp theo',`<div class="cols2">${['r','g','b','y'].map(k=>action('wild',suitNames[k],suitSym[k],'suit-'+k,`data-index="${index}" data-suit="${k}"`)).join('')}</div>`)
   return go({type:'card',index,declare:declared})
 }
 if(op==='wild')return go({type:'card',index:+d.index,suit:d.suit,declare:declared})
 if(op==='move'){
  if(d.type==='resign'){
   const uid=state.user?.id,room=state.table?.id
   if(!(await confirmBox('Đầu hàng?','Bạn nhận một trận thua. Nếu còn ít nhất hai người, họ sẽ chơi tiếp.','Đầu hàng',true)))return
   // Đầu hàng không phụ thuộc lượt. Đối thủ có thể đi trong khi hộp đang mở.
   // Chỉ dùng phiên bản vừa nhận nếu vẫn đúng người, đúng ghế và đúng ván.
   const current=state.table?.match,[page,id]=route()
   if(!uid||state.user?.id!==uid||page!=='room'||+id!==room||state.table?.id!==room||state.closing===room||
      !current||current.id!==match.id||current.me!==me||current.people[me]?.user_id!==uid||
      current.state.out.includes(me)||selection.replay||selection.match!==current||sending(current))return
   return sendMove({type:'resign'},handler)
  }
  return go({type:d.type,...d.horse!==undefined?{horse:+d.horse}:{},...d.lot!==undefined?{lot:+d.lot}:{},...d.cell!==undefined?{cell:+d.cell}:{},...d.reef!==undefined?{reef:+d.reef}:{}})
 }
}
export const boardOps=['be-seal','be-watch','move','square','flip','piece-labels','card','declare','wild','lot','properties','promote']
