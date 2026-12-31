// Kệ trò chơi và nút vào bàn hoạt động ngay cả khi chưa có WebGL.
import {$,h,icon,state,action,link,rating,fmt,empty} from './ui.js'

const art=JSON.parse($('#landing-style').dataset.art)
const box=game=>Object.hasOwn(art,game.slug)?art[game.slug]:game.image_url
const newGames=['den-bien','co-tuong','cau-may','dao-ngoc']

// Đường đi của quân cờ, nét phấn và viền bàn được vẽ theo khổ của cảnh.
const path=`<svg class="felt-path" viewBox="0 0 1440 565" preserveAspectRatio="xMidYMid slice" fill="none" aria-hidden="true">
 <g stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-dasharray="6 11">
 <path d="M-38 315Q92 281 39 223C-13 177-36 292 80 175S71-15 23-35"/>
 <path d="M636 543C531 418 575 297 658 317C699 326 691 391 646 369C598 346 620 182 799 152"/>
 <path d="M1518 196Q1346 179 1324 311C1316 395 1448 351 1394 307S1233 385 1347 613"/>
 </g></svg>`
const wave=`<svg class="felt-edge" aria-hidden="true" viewBox="0 0 1440 64" preserveAspectRatio="none">
 <path fill="currentColor" d="M0 29Q130 63 340 37T748 39T1153 33Q1325 9 1440 36V65H0Z"/>
 </svg>`
const chalk=`<svg viewBox="0 0 70 64" fill="currentColor" aria-hidden="true" class="chalk">
 <path d="M3 33C5 22 8 2 14 4S13 22 3 33M19 41C30 22 50 0 54 6S36 31 19 41M24 54C41 48 65 45 65 51S41 57 24 54"/>
 </svg>`

function gameBox(g){
  const name=h(g.name),slug=h(g.slug),url='#game/'+slug
  return `<article class="game-card box" data-box="${slug}">
   <div class="lid">
    <a href="${url}" class="box-art" tabindex="-1" aria-hidden="true"><img width="864" height="736" src="${h(box(g))}" alt="" decoding="async"></a>
    <div class="box-copy">
     <h3><a href="${url}">${name}</a></h3>
     <div class="players"><span>${icon('users',16)} ${g.max_players===2?'2':'2–'+g.max_players}</span><span>${icon('clock-3',15)} ${g.duration_min} phút</span></div>
     <div class="box-controls">${action('play-options','Chơi ngay','play','box-start',`data-game="${slug}" aria-label="Chơi ngay ${name}"`)}${link(url,icon('book-open',18),'','box-rules','Luật và đánh giá '+g.name)}</div>
    </div>
   </div>
   <div class="box-foot"><p>${h(g.summary)}</p>
    <div class="line meta">${rating(g)}<span><a href="#rooms?game=${slug}&amp;state=waiting">${icon('door-open',15)} ${fmt(g.rooms)} phòng mở</a></span></div>
   </div>
  </article>`
}
export function games(list){
 if(!list.length)return empty('Hiện chưa có trò mở','Mời bạn quay lại sau.','gamepad-2')
 const order=g=>newGames.includes(g.slug)?newGames.indexOf(g.slug):newGames.length
 const sorted=[...list].sort((a,b)=>order(a)-order(b))
 return `<div class="gamegrid">${sorted.map(gameBox).join('')}</div>`
}

export function instructions(){
 const steps=[
   ['01','Chọn cách chơi','Bấm Chơi ngay để đấu máy hoặc ghép nhanh. Muốn tạo phòng riêng, hãy đăng nhập.'],
   ['02','Rủ bạn vào bàn','Gửi bạn liên kết mời. Nếu bàn công khai, bạn cũng có thể gửi mã phòng gồm 6 số.'],
   ['03','Bắt đầu ván','Người vào cùng bấm Sẵn sàng. Khi đủ người, chủ phòng bấm Bắt đầu.']
 ]
 return `<section class="how" aria-labelledby="how-title">${wave}<div class="wrap">
  <div class="section-head"><h2 id="how-title">Vào bàn thế nào?</h2>${link('#guide','Hướng dẫn '+icon('arrow-right',17),'','plain text-link')}</div>
  <div class="steps">${steps.map(([n,t,d])=>`<article><b>${n}</b><div><h3>${t}</h3><p>${d}</p></div></article>`).join('')}</div>
 </div></section>`
}

export function opening(counters){
 return `<section class="hero welcome-table" aria-labelledby="call-to-play">
 ${path}
 <div class="wrap table-width">
   <div class="invitation">
    <h1 id="call-to-play"><span>Rủ hội,${chalk}</span> <em>vào bàn!</em></h1>
    <p><span class="long">Chơi board game cùng bạn bè hoặc đấu với máy. </span><span>Không cần tài khoản.</span></p>
    <div class="actions">
     ${action('play-options','Chơi ngay','play','sun large')}
     ${action('code','Nhập mã phòng','hash','ghost large')}
    </div>
    <div id="stats" class="stats">${counters}</div>
   </div>
   <div class="hero-art" id="tableau">
    <img src="${h(art.poster)}" width="1440" height="960" fetchpriority="high" alt="Gấu trúc đỏ tung xúc xắc bên bàn cờ Bàn Hội">
   </div>
 </div>${wave}
 <button type="button" id="browse-down" aria-label="Cuộn đến phần chọn trò chơi">${icon('arrow-down',20)}</button>
 </section>
 <section class="wrap shelf" aria-labelledby="choose-title">
  <div class="section-head"><h2 id="choose-title" tabindex="-1">Chọn trò chơi</h2>
   <div class="actions">
    <button type="button" class="lucky" id="lucky" aria-label="Chọn trò ngẫu nhiên" title="Chọn trò ngẫu nhiên" ${state.games.length?'':'disabled'}>${icon('dices',21)} <span>Ngẫu nhiên</span></button>
    ${link('#games','Xem tất cả '+icon('arrow-right',17),'','plain text-link')}
   </div>
  </div>
  <div id="home-games">${games(state.games)}</div>
 </section>`
}

// Đọc kích thước khi bố cục đổi. Mỗi lần cuộn chỉ gửi tiến độ,
// không xếp hàng các khung cũ khi GPU chậm hơn thao tác của người chơi.
function animate(host,signal,active){
 const hero=host.closest('.hero'),lucky=$('#lucky'),target=$('.ico',lucky)
 const canvas=document.createElement('canvas')
 canvas.setAttribute('aria-hidden','true')
 const state={tx:0,ty:0,progress:0,greeting:scrollY<20?1:0}
 let frame=0,waiting=true,dirty=true,measure=true,lost=false
 let worker,local,step,range=1,done=false
 const listen=(node,type,fn)=>node.addEventListener(type,fn,{signal,passive:true})

 function layout(){
   const width=host.clientWidth,height=host.clientHeight
   if(!width||!height)return false
   range=hero.offsetHeight*.83
   let extra=0,dx=0,dy=0
   if(target&&matchMedia('(min-width:696px)').matches){
     const t=target.getBoundingClientRect(),b=host.getBoundingClientRect()
     dx=(t.left+t.width/2-b.left)/width
     dy=(t.top+t.height/2-b.top)/height
     if(dx>.08&&dx<.93&&dy>1&&dy<1.8)extra=Math.ceil((dy-1)*height+40)
   }
   const pixels=width*(height+extra)
   const dpr=Math.min(devicePixelRatio||1,worker?2:1.5,Math.sqrt(1420000/pixels))
   Object.assign(state,{width,height,extra,dx,dy,dpr})
   canvas.style.height=(height+extra)+'px'
   measure=false
   return true
 }
 function draw(){
   frame=0
   if(done||lost||!active()||(measure&&!layout()))return
   state.progress=Math.min(1,Math.max(0,scrollY/range))
   dirty=false
   waiting=true
   step(state)
 }
 function request(){
   dirty=true
   if(!frame&&!done&&!waiting&&!lost&&active())frame=requestAnimationFrame(draw)
 }
 function resize(){measure=true;request()}
 function dispose(){
   if(done)return
   done=true
   cancelAnimationFrame(frame)
   observer.disconnect()
   worker?.terminate()
   local?.dispose()
   lucky.classList.remove('caught')
   canvas.remove()
 }
 function report(status){
   if(done)return
   if(status==='fallback'){
     dispose()
     host.dataset.stage='fallback'
     return
   }
   waiting=false
   lost=status==='lost'
   if(lost){
     host.dataset.stage='lost'
     lucky.classList.remove('caught')
   }
   else if(status==='start')resize()
   else{
     if(host.dataset.stage!=='ready')host.dataset.stage='ready'
     lucky.classList.toggle('caught',state.extra>0&&state.progress>=.884)
     if(dirty||status==='more')request()
   }
 }

 const observer=new ResizeObserver(resize)
 observer.observe(host)
 observer.observe(hero)
 if(target)observer.observe(target)
 listen(window,'resize',resize)
 listen(window,'scroll',request)
 listen(hero,'pointermove',event=>{
   if(event.pointerType!=='mouse'||!active())return
   const b=host.getBoundingClientRect()
   state.tx=Math.min(2,Math.max(0,2*(event.clientX-b.left)/b.width))-1
   state.ty=Math.min(2,Math.max(0,2*(event.clientY-b.top)/b.height))-1
   request()
 })
 listen(hero,'pointerleave',()=>{state.tx=state.ty=0;request()})
 listen(host,'click',()=>{state.greeting++;request()})
 signal.addEventListener('abort',dispose,{once:true})
 host.dataset.stage='loading'
 host.append(canvas)
 async function launch(){
   if(window.Worker&&window.OffscreenCanvas&&canvas.transferControlToOffscreen){
     worker=new Worker(art.scene,{type:'module',name:'BanHoi'})
     worker.onmessage=e=>report(e.data)
     worker.onerror=()=>report('fallback')
     const surface=canvas.transferControlToOffscreen()
     step=data=>worker.postMessage(data)
     worker.postMessage({canvas:surface},[surface])
   }else{
     const {createTableau}=await import(new URL(art.scene,document.baseURI))
     if(done)return
     local=createTableau(canvas,report)
     step=data=>local.frame(data)
   }
 }
 launch().catch(()=>report('fallback'))
 return request
}

// Người dùng vẫn có thể vào chơi khi chỉ có ảnh tĩnh.
function stageFor(host,signal,reduced){
 if(!window.IntersectionObserver||!window.ResizeObserver)return
 const connection=navigator.connection
 let visible=false,life,request,timer
 const active=()=>visible&&!document.hidden&&!$('#modal').open&&!signal.aborted
 function shut(){
   clearTimeout(timer)
   life?.abort()
   life=request=null
   host.dataset.stage='poster'
 }
 function sync(){
   clearTimeout(timer)
   if(signal.aborted)return
   if(reduced.matches||connection?.saveData||/^(slow-)?2g$/.test(connection?.effectiveType)){
     shut()
     return
   }
   if(!active())return
   if(life){request();return}
   // Cho trình duyệt vẽ nút và ảnh bìa trước khi nạp WebGL trên luồng chính.
   timer=setTimeout(()=>{
     if(!active())return
     life=new AbortController()
     request=animate(host,life.signal,active)
   },window.OffscreenCanvas?0:400)
 }
 const view=new IntersectionObserver(entries=>{
   visible=entries.at(-1).isIntersecting
   sync()
 })
 view.observe(host)
 document.addEventListener('visibilitychange',sync,{signal})
 $('#modal').addEventListener('close',sync,{signal})
 reduced.addEventListener('change',sync,{signal})
 connection?.addEventListener?.('change',sync,{signal})
 signal.addEventListener('abort',()=>{view.disconnect();shut()},{once:true})
}

export function start(playOptions){
 const life=new AbortController(),{signal}=life
 const reduced=matchMedia('(prefers-reduced-motion: reduce)')
 document.body.classList.add('landing')
 $('#browse-down').addEventListener('click',()=>{
    const heading=$('#choose-title')
    heading.focus({preventScroll:true})
    // Canh mép dưới bàn với thanh điều hướng, kể cả khi có dải trở lại ván.
    const top=$('.welcome-table').getBoundingClientRect().bottom-$('#header').getBoundingClientRect().bottom
    window.scrollBy({top,behavior:reduced.matches?'instant':'smooth'})
 },{signal})
 let last
 $('#lucky').addEventListener('click',()=>{
    const pool=state.games.filter(g=>g.slug!==last||state.games.length===1)
    if(!pool.length)return
    last=pool[Math.floor(Math.random()*pool.length)].slug
    playOptions(last)
 },{signal})
 const host=$('#tableau')
 stageFor(host,signal,reduced)
 return ()=>{
   life.abort()
   document.body.classList.remove('landing')
 }
}
