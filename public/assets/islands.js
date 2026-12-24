// Hiển thị các nước đi, phần thưởng và xác suất đã được PHP tính cho đúng phiên bản bàn.
import {h,icon,action} from './ui.js'

const cellName=p=>'ABCDEF'[p%6]+(1+Math.floor(p/6))
const tileNames={cloud:'Đảo mây',wind:'Đảo gió',gold:'Đèn vàng',home:'Nhà'}
const gemShapes=[
 '<circle cx="30" cy="29" r="21" fill="#b6d8e8"/><circle cx="27" cy="25" r="17" fill="#fffaf2" stroke="none"/><path d="M16 26q1-8 10-11" stroke="#b1f5eb"/>',
 '<path d="M5 24 17 9h26l12 15-25 28Z" fill="#ff8d83"/><path d="M7 24h46L31 50Z" fill="#e6546f"/><path d="M30 10 19 24l11 26 11-26Z" fill="#ffb6a0"/><path d="M13 21l6-8h7" stroke="#fff6d9"/>',
 '<path d="M30 3 49 21 45 43 30 55 14 43 10 21Z" fill="#52a0eb"/><path d="M30 5 19 24 30 53 40 24Z" fill="#93e3fe"/><path d="M16 21 27 10" stroke="#dffff5"/>'
]
const gem=k=>`<svg aria-hidden="true" class="pearl" viewBox="0 0 60 60" stroke="#143952" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round">${gemShapes[k]}</svg>`
const cargoGems=(s,i)=>s.gems[i].map((count,k)=>`<span role="img" class="gem-slot ${count?'collected':''}" title="${count} ${h(s.reefs[k].gem)}" aria-label="${count} ${h(s.reefs[k].gem)}">${gem(k)}${count>1?`<b>${count}</b>`:''}</span>`).join('')
export function islandStats(slug,s,i){
 if(slug==='cau-may')return `<span class="sky-stats">${s.score[i]} điểm · ${icon('wind',15)} ${s.wind[i]} gió</span>`
 if(slug==='dao-ngoc')return `<span class="sea-stats">Kho ${s.score[i]} · Tàu ${s.cargo[i]}</span><span class="tiny-gems">${cargoGems(s,i)}</span>`
 return ''
}

function tileSymbol(type){
 if(type==='wind')return icon('wind',28)
 if(type==='gold')return `<svg class="lamp" aria-hidden="true" viewBox="0 0 40 44" fill="#ffbd38" stroke="#744015" stroke-linecap="round" stroke-width="2.6"><path d="M20 3v7m0 21v10m-7-5h14M12 8h16"/><rect x="6" y="10" width="28" height="23" rx="10"/><ellipse cx="20" cy="21.5" rx="7" ry="11" fill="#fff39b"/><path d="M6 21h28" stroke-width="1.6"/></svg>`
 return icon('cloud',26)
}
function skyCell(s,p,can){
 const type=s.tiles[p],owner=s.owner[p],coord=cellName(p),move=s.legal[p]
 const free=owner===null,far=move?.far,last=s.last?.cell===p
 const desc=[coord,tileNames[type],free?(move?`Từ ${cellName(move.from)} · +${move.points} điểm${move.bonus?' (gồm '+move.bonus+' điểm nối cầu)':''} · ${far?'Tốn 1 gió':'Đi gần'}${type==='wind'?' · Nhận 1 gió':''}`:'Chưa tới được'):'Cờ '+(owner+1),last?'Nước mới nhất':''].filter(Boolean).join(' · ')
 const joins=free?'':(p%6&&s.owner[p-1]===owner?'<i class="joined west"></i>':'')+(p>=6&&s.owner[p-6]===owner?'<i class="joined north"></i>':'')
 const flag=`<span class="sky-flag">${icon('flag',32)}<b>${owner+1}</b></span>`
 return `<button type="button" class="sky-tile ${type} ${free?'free':'claimed team-'+owner} ${move?'reachable':''} ${far?'far':''} ${last?'just-placed':''}"
    data-action="move" data-type="bridge" data-cell="${p}" ${move?`data-from="${move.from}"`:''} aria-label="${desc}" title="${desc}" ${can&&move?'':'disabled'}>
    ${joins}<span class="island-top">${free?tileSymbol(type):flag}
    ${move?`<b class="sky-points">+${move.points}</b>`:''}${far?`<i class="wind-cost">${icon('wind',12)}</i>`:''}</span>
    ${p<6?`<span class="sky-x">${coord[0]}</span>`:''}${p%6===0?`<span class="sky-y">${coord[1]}</span>`:''}
 </button>`
}
export function skyways(s,me,can,replay){
 const label=s.winners?'Kết thúc ván':can?'Chọn đảo có điểm':'Đường đi của cờ '+(s.turn+1)
 const tip=s.winners?h(s.reason):'Đi ngang hoặc dọc từ cờ của mình. Bay qua một ô tốn 1 gió.'
 return `<div class="sky-layout">
  <div class="sky-map" role="group" aria-label="Cầu Mây, 6 hàng 6 cột">
   <div class="sky-grid">${s.tiles.map((_,p)=>skyCell(s,p,can)).join('')}</div>
  </div>
  <div class="sky-guide">
   <div class="island-head"><b>${label}</b><span>${s.steps}/34 đảo</span></div>
   <p>${tip}</p>
   ${s.nextGust?`<div class="gust-counter ${s.nextGust===1?'gust-ready':''}">
     ${icon('wind',21)}
     <span>${s.nextGust===1?'Sắp có lượt thưởng':'Đổi gió sau '+s.nextGust+' cờ'}<small>Cứ 4 cờ, người vừa đặt được đi tiếp nếu còn đường.</small></span>
     <i aria-hidden="true">${[1,2,3,4].map(n=>`<b class="${n<=4-s.nextGust?'marked':''}"></b>`).join('')}</i>
   </div>`:''}
   <div class="sky-legend">
    <span><i>${tileSymbol('gold')}</i>Đèn vàng <b>4 điểm</b></span>
    <span><i>${tileSymbol('wind')}</i>Đảo gió <b>1 điểm, +1 gió</b></span>
    <span><i>${icon('move-horizontal',19)}</i>Nối hai cờ <b>+2 mỗi trục</b></span>
    <span><i class="far-key">${icon('wind',18)}</i>Viền đứt <b>Tốn 1 gió</b></span>
   </div>
   <div class="island-log" role="status">${s.last?`<b>Cờ ${s.last.by+1}</b> · ${h(s.note)}`:s.winners?h(s.reason):'Đảo mây được 1 điểm. Khi hết đường, bên nhiều điểm hơn thắng.'}</div>
  </div>
 </div>`
}

function reef(s,k,can){
 const r=s.reefs[k],gems=s.gems[s.turn],missing=can&&gems[k]===0&&gems.filter(n=>n>0).length===2
 const hold=s.cargo[s.turn]
 const total=hold+r.value+(missing?5:0)
 const reward=missing||s.round===s.limit?'Cất ngay '+total+' điểm':'Trên thuyền sẽ có '+total+' điểm'
 const risk=r.risk?'Gieo 1–'+r.risk/5+(hold?' mất '+hold+' điểm trên thuyền':' gặp xoáy'):'Không có xoáy'
 const aria=`Lặn ở ${r.name}, +${r.value} điểm${missing?', đủ bộ thưởng 5 điểm':''}, ${r.risk}% gặp xoáy${can?'. '+reward+'. '+risk:''}`
 return `<button type="button" class="reef reef-${k} ${s.last?.reef===k?'last-reef':''}" data-action="move" data-type="dive" data-reef="${k}"
   aria-label="${aria}" ${can?`title="${reward} · ${risk}"`:''} ${can?'':'disabled'}>
    <span class="reef-gem">${gem(k)}</span>
    <b class="reef-title">${h(r.name)}</b>
    <span class="reef-reward">+${r.value} điểm</span>
    <span class="risk ${r.risk>=50?'high':''}">${r.risk===0?'An toàn':`Xoáy ${r.risk}%`}</span>
    <span class="risk-meter" aria-hidden="true"><i style="width:${r.risk}%"></i></span>
    <span class="dive-cta">${missing?'Đủ bộ +5':can?(s.round===s.limit?'Cất '+total+' điểm':'Lặn ở đây'):'Bậc '+s.depth[k]}</span>
  </button>`
}
function seaLog(s){
 const e=s.last
 if(!e)return s.winners?h(s.reason):'Chọn bãi lặn. Gặp xoáy sẽ mất số ngọc trên thuyền, kho luôn an toàn.'
 const dice=e.type==='dive'?`<span class="sea-roll" title="${e.risk?'Gặp xoáy khi gieo từ 1 đến '+e.risk/5:'Không có xoáy'}">${icon('dices',16)} ${e.roll}/20 · ${e.risk}% xoáy</span>`:''
 return `<span><b>Tàu ${e.by+1}</b> · ${h(s.note)}</span>${dice}`
}
export function pearls(s,me,can,replay){
 const target=me===null||replay||s.out.includes(me)?s.turn:me
 const hold=s.cargo[target],name=target===me?'Tàu của bạn':'Tàu '+(target+1)
 const last=s.round===s.limit,done=!!s.winners
 const msg=done?s.reason:last?'Vòng cuối, lặn thành công sẽ tự cất.':'Đủ ba màu tự cất và thưởng 5 điểm.'
 const button=me===null||replay||s.out.includes(me)?'':action('move',hold?'Cất '+hold+' điểm':'Về bến','anchor','primary dock',
    `data-type="bank" ${can&&hold?'':'disabled'} title="Về bến để cất điểm, giảm 1 bậc sóng ở mọi bãi"`)
 return `<div class="pearl-layout">
  <div class="island-head"><b>Vòng ${s.round} / ${s.limit}</b><span>${h(msg)}</span></div>
  <div class="sea-map" role="group" aria-label="Ba bãi lặn chung">${s.reefs.map((_,k)=>reef(s,k,can)).join('')}</div>
  <div class="shipyard">
   <div class="grow"><b>${name} · ${hold} điểm</b><small>${done?'Điểm kho quyết định kết quả.':hold?(can&&s.reefs.some(r=>r.risk>0)?'Gặp xoáy mất '+hold+' điểm trên tàu.':'Về bến cất điểm, giảm sóng cả 3 bãi.'):'Lặn để lấy ngọc.'}</small></div>
   <div class="gem-tray">${cargoGems(s,target)}</div>${button}
  </div>
  <div class="island-log sea-log ${s.last?.hit?'swirl':''}" role="status">${seaLog(s)}</div>
 </div>`
}
