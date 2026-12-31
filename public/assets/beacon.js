import {h,icon,userName,action,modal} from './ui.js'

const names={net:'Thả lưới',oil:'Ép dầu',wreck:'Săn kho báu',watch:'Canh gác'}
const skies={
 shoal:['Luồng cá','Thả lưới thêm 1 cá'],
 sun:['Nắng vàng','Ép thêm 1 dầu'],
 moon:['Trăng sáng','Kho báu thêm 2 điểm'],
 mist:['Sương mù','Canh gác thêm 1 cá']
}
// Tranh thu nhỏ trên mặt lá, cùng nét mực với hải đăng.
const art={
 net:`<path d="M21 59Q18 33 35 17M31 64Q11 66 8 49M66 50Q85 49 90 35" stroke="#42c7ce" fill="none" stroke-width="5"/>
 <g transform="rotate(-18 52 37)"><path fill="#ff894d" d="M42 24Q52 3 68 18L56 29M43 48L34 61L59 51"/>
 <path fill="#399fdb" d="M30 38L11 25L15 39L11 54L31 43Q65 66 86 36Q62 9 30 38Z"/>
 <path fill="#fff4d5" d="M30 41Q60 45 82 36Q67 60 30 41Z" stroke="none"/>
 <path d="M65 26Q54 39 66 49M47 39L41 48L53 43" fill="#f8bd55"/><circle cx="72" cy="33" r="2.6" fill="#123951" stroke="none"/></g>
 <path d="M16 68Q27 59 40 66T65 65T86 64" stroke="#0390a1" fill="none" stroke-width="4"/>`,
 oil:`<path fill="#d08a3e" d="M35 15L32 5H59L56 16"/>
 <path fill="#fff4ca" d="M32 15H60V27Q80 34 75 54Q74 65 66 68H27Q18 63 20 47Q20 33 32 27Z"/>
 <path fill="#ffac18" stroke="none" d="M23 45Q32 36 47 43T73 42Q76 59 65 66H28Q21 61 23 45Z"/>
 <path d="M32 16H60M33 24H60" fill="none" stroke-width="4"/><path d="M37 32Q29 36 28 45" stroke="#fff" fill="none" stroke-width="5"/>
 <path fill="#f18118" d="M66 19Q84 37 84 49A17 17 0 0150 49Q50 38 66 19Z"/>
 <path d="M60 45Q55 52 63 56" stroke="#fff9ad" stroke-width="4" fill="none"/>`,
 wreck:`<g transform="rotate(-9 48 39)"><path fill="#be5d32" d="M16 36V25Q16 13 30 13H66Q81 14 81 26V41Z"/>
 <path fill="#ffcb49" d="M26 36V25Q26 15 32 13H42Q35 17 35 26V36M62 37V23Q62 15 57 13H67Q72 15 72 25V36"/>
 <path fill="#733657" d="M16 32H81V44H16Z"/>
 <path fill="#ffd748" d="M22 42Q18 29 33 32Q38 23 50 32Q64 27 70 42"/>
 <path fill="#42dac7" d="M40 33L49 24L59 32L52 43L45 43Z"/>
 <path fill="#da7435" d="M15 40H82L79 67H19Z"/>
 <path fill="#ffce49" d="M23 41H32L34 67H26ZM64 41H74L72 67H63ZM41 40H57V54H41Z"/>
 <path d="M49 45V49" stroke-width="4"/></g>
 <path fill="#fff0a1" d="M80 5L83 13L91 16L83 19L80 28L76 19L69 16L77 13Z"/>`,
 watch:`<g transform="rotate(-24 50 36)">
 <path d="M11 28H38V45H11Z" fill="#6787b3"/><rect x="6" y="24" width="10" height="25" rx="3" fill="#344679"/>
 <path d="M28 24H59V48H28Z" fill="#ffc559"/><path d="M49 20L79 16V55L49 52Z" fill="#ee8942"/>
 <path d="M54 27L77 24M33 30H43" fill="none" stroke="#ffe591" stroke-width="4"/>
 <path d="M75 16H81Q95 36 81 56H75Q61 38 75 16Z" fill="#ffc44e"/>
 <ellipse cx="81" cy="36" rx="9" ry="20" fill="#53cfc8"/><path d="M81 23Q77 26 78 34" stroke="#fff" fill="none" stroke-width="3"/>
 </g><path d="M12 16H26M19 9V23M70 63H82M76 57V69" fill="none" stroke="#9d6bda" stroke-width="4"/>`
}
const picture=k=>`<svg class="be-picture" viewBox="0 0 96 76" fill="none" stroke="#193952" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${art[k]}</svg>`
const who=(people,i)=>{
 const name=userName(people[i])
 return (people.some((p,j)=>j!==i&&userName(p)===name)?'Số '+(i+1)+' · ':'')+h(name)
}
export function beaconStat(s,i){
 return `${s.score[i]} điểm${s.ready[i]?' · Đã úp':''}`
}
function weather(s){
 const [sky,info]=skies[s.weather]
 const left=Math.max(0,s.target-s.oil)
 const hunger=Math.max(0,s.crew-s.food)
 const warning=hunger?'Thiếu '+hunger+' cá trước bữa tối':'Đủ cá cho tối nay'
 const finish=s.winners!==undefined
 const label=finish?'Kết thúc':s.day===s.days?'Ngày cuối':'Ngày '+s.day+' / '+s.days
 return `<div class="be-scene be-${s.weather}${left?'':' lit'}">
  <div class="be-horizon" aria-hidden="true">
   <img src="assets/den-bien.svg?v=2#${h(s.weather)}" width="600" height="308" alt=""><i></i>
  </div>
  <div class="be-date"><strong>${label}</strong><span>${sky}</span></div>
  <div class="be-supply"><b>Dầu đèn</b><strong>${s.oil} / ${s.target}</strong></div>
  <div class="be-meter" role="meter" aria-label="Dầu đèn" aria-valuemin="0" aria-valuemax="${s.target}" aria-valuenow="${Math.min(s.oil,s.target)}"><i style="width:${Math.min(100,100*s.oil/s.target)}%"></i></div>
  <div class="be-supply"><b>Kho cá</b><strong>${s.food} cá</strong></div>
  <div class="be-need ${hunger&&!finish?'low':''}">${finish?(s.stranded?'Tàu đã đi qua':s.stranded===false?'Tàu cứu hộ đã tới':'Ván đã khép lại'):warning}</div>
  <span class="be-boost">${info}</span>
 </div>`
}
export function dayReport(x,people,final=false){
 if(!x)return ''
 const info=x.caught?'Bắt được '+x.caught+' thợ săn':x.wrecks>1?'Chia kho báu':x.wrecks?'Tìm thấy kho báu':''
 return `<section class="be-report" aria-label="Kết quả ngày ${x.day}">
 <div class="be-recap"><b>${final?'Đêm cuối':'Lật bài ngày '+x.day}</b><span>+${x.fish} cá · Ăn ${x.ate} · +${x.fuel} dầu${x.short?' · Thiếu '+x.short+' cá, mất '+x.burn+' dầu':''}</span></div>
 <div class="be-results">${x.picks.map((p,i)=>!p?'':`<div data-task="${p.card}">
   ${picture(p.card)}<div><strong>${who(people,i)}</strong><span>${p.card==='watch'?'Canh '+who(people,p.target):names[p.card]}</span>${p.goal?`<small>Nhiệm vụ ${names[p.goal]} · +${p.bonus}</small>`:''}</div><b>+${p.points+p.bonus}</b></div>`).join('')}</div>
 ${info?`<small>${info}${x.caught?' · Đã tính '+(2*x.caught)+' dầu thu về':''}</small>`:''}
 </section>`
}
export function guardChoice(s,me,people,match){
 const choices=people.map((p,i)=>i===me||s.out.includes(i)?'':action('be-watch','Số '+(i+1)+' · '+h(userName(p)),'eye','soft',`data-target="${i}" data-mid="${match.id}" data-step="${match.version}"`)).join('')
 modal('Bạn muốn canh ai?',`<div class="stack be-targets"><p>Chọn một người bạn nghi sẽ đi săn kho báu. Đoán trúng được 5 điểm, đoán sai vẫn được 1 điểm. Người đó chỉ biết khi lật bài.</p>${choices}</div>`)
}
export function beacon(s,me,can,replay,people){
 const r=s.rates,done=s.winners!==undefined,goal=s.days/2
 const options={
   net:['+'+r.net+' cá','2 điểm','shoal'],
   oil:['+'+r.oil+' dầu','2 điểm','sun'],
   wreck:['Chia '+r.wreck+' điểm','Bị bắt mất phần','moon'],
   watch:['+'+r.watch+' cá · +1 dầu','Bắt đúng 5 điểm','mist']
 }
 const card=k=>{
   const [effect,pts,sky]=options[k]
   const boost=sky===s.weather,chosen=s.myCard===k
   return `<button type="button" class="be-card${chosen?' chosen':''}${boost?' boosted':''}" data-action="be-seal" data-card="${k}" ${can?'':'disabled'} aria-label="${can?'Úp lá ':''}${names[k]} · ${effect} · ${pts}">
    <span class="be-art">${picture(k)}</span><span class="be-pay"><b>${names[k]}</b><strong>${effect}</strong><small>${pts}</small></span>
    ${chosen?`<em>Đã úp</em>`:boost?`<em>+${k==='wreck'?2:1}</em>`:''}
   </button>`
 }
 const msg=done?h(s.reason):s.myCard?'Đã úp · '+(s.myCard==='watch'?'Canh '+who(people,s.myTarget):names[s.myCard]):can?'Chọn một lá để úp':replay?'Lượt '+who(people,s.turn):'Chờ '+who(people,s.turn)+' úp bài'
 return `<div class="be-board">
   ${weather(s)}
   ${s.goal?`<div class="be-goal">${icon('lock',16)} <span>Nhiệm vụ riêng · <b>${names[s.goal]} ${Math.min(s.progress,goal)}/${goal}</b></span><strong>${s.progress>=goal?'✓ ':''}+3 điểm</strong></div>`:''}
   <div class="be-instruction" aria-live="polite"><strong>${msg}</strong>${done?'':`<small>${s.ready.filter(Boolean).length}/${s.crew} đã úp</small>`}</div>
   ${done?'':`<div class="be-hand">${Object.keys(options).map(card).join('')}</div>`}
   ${s.last?dayReport(s.last,people,done&&s.stranded!==undefined):done?'':`<p class="be-tip">Đủ dầu đêm cuối, ai nhiều điểm nhất thắng. Thiếu dầu, cả nhóm thua. Mỗi tối mỗi người ăn 1 cá, thiếu 1 cá mất 2 dầu.</p>`}
 </div>`
}
