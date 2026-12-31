// Cờ vua và Cờ tướng có thể vẽ trước nước đã nằm trong danh sách hợp lệ của máy chủ.
// Hoạt ảnh không thay đổi lượt, đồng hồ hay kết quả ván.
import {$,$$,clockGame} from './ui.js'

const center=el=>{
 const r=el.getBoundingClientRect()
 return [r.x+r.width/2,r.y+r.height/2]
}
function travel(el,points,hop=false,duration=Math.min(640,205+46*points.length)){
 if(!el||!points.length)return
 const end=center(el),frames=[]
 const route=[...points,end]
 for(let i=0;i<route.length-1;i++){
  const [x,y]=route[i], [nx,ny]=route[i+1]
  if(hop)frames.push([x,y],[(x+nx)/2,(y+ny)/2-Math.min(15,Math.hypot(nx-x,ny-y)*.26)])
  else frames.push([x,y])
 }
 frames.push(end)
 const path=frames.map(([x,y])=>({transform:`translate(${x-end[0]}px, ${y-end[1]}px)`}))
 const layer=el.closest('.lot,.square-cell,.corral')||el
 layer.classList.add('moving')
 const animation=el.animate(path,{duration,easing:hop?'ease-in-out':'cubic-bezier(.18,.68,.27,1)'})
 animation.onfinish=animation.oncancel=()=>layer.classList.remove('moving')
 return animation
}

const canAnimate=()=>Element.prototype.animate&&!matchMedia('(prefers-reduced-motion: reduce)').matches&&!document.hidden
const square=name=>$('.chess-board [data-square="'+name+'"]')
const chessIndex=name=>(8-Number(name[1]))*8+name.charCodeAt(0)-97
const xqIndex=name=>(9-Number(name[1]))*9+name.charCodeAt(0)-97
const castles={e1c1:'a1d1',e1g1:'h1f1',e8c8:'a8d8',e8g8:'h8f8'}
function chessPath(s,move){
 const index=s.board.length===90?xqIndex:chessIndex
 const from=move.slice(0,2),to=move.slice(2,4),piece=s.board[index(from)].toLowerCase()
 return {from,to,piece,index,rook:index===chessIndex&&piece==='k'?castles[move]:null}
}
// Chỉ đổi hình quân trên bản sao. PHP đã gửi các ô hợp lệ và ô bắt tốt qua đường.
export function chessPreview(s,move){
 const {from,to,piece,rook,index}=chessPath(s,move)
 const cells=[...s.board],target=index(to)
 cells[target]=index===chessIndex&&move[4]?(s.turn?move[4]:move[4].toUpperCase()):cells[index(from)]
 cells[index(from)]='.'
 if(index===chessIndex&&piece==='p'&&target===s.ep)cells[target+(s.turn?-8:8)]='.'
 if(rook){
   cells[index(rook.slice(2))]=cells[index(rook)]
   cells[index(rook)]='.'
 }
 return {...s,board:cells.join(''),last:move,check:false}
}
// Dùng lại quân đã vẽ để bắt đầu trượt ngay và không nhân đôi khi nhận xác nhận.
export function placeChess(s,move){
 const {from,to,rook}=chessPath(s,move)
 const place=(a,b)=>{
   const start=square(a),end=square(b),man=start&&$('.chessman',start)
   if(!man||!end)return
   man.getAnimations?.().forEach(animation=>animation.cancel())
   $('.chessman',end)?.remove()
   if(end.moveBefore)end.moveBefore(man,end.firstChild)
   else end.prepend(man)
 }
 place(from,to)
 if(rook)place(rook.slice(0,2),rook.slice(2))
}
export function animateChess(s,move,local=false){
 if(!canAnimate())return
 const {from,to,piece,rook}=chessPath(s,move)
 const slide=(a,b,hop=false)=>{
   const start=square(a),end=square(b)
   if(!start||!end)return
   const animation=travel($('.chessman',end),[center(start)],hop,local?125:170)
   // Neo vào khung đang hiển thị để quân bắt đầu dịch chuyển ngay khung tới.
   if(local&&animation&&document.timeline?.currentTime!=null)animation.startTime=document.timeline.currentTime
 }
 slide(from,to,piece==='n')
 if(rook)slide(rook.slice(0,2),rook.slice(2))
}

export function transition(prev,next){
 const a=prev?.match,b=next.match
 if(!a||!b||b.id!==a.id||b.version!==a.version+1)return
 const old=a.state,fresh=b.state,action=b.log?.[0]?.action
 if(clockGame(next.slug)&&fresh.ply===old.ply+1){
   // Nếu máy chủ đã xác nhận nước đang trượt, giữ nguyên hoạt ảnh đó.
   if($('.chess-board')?.dataset.sending===fresh.last)return
   placeChess(old,fresh.last)
   return ()=>animateChess(old,fresh.last)
 }
 if(!canAnimate())return
 if(next.slug==='den-bien'&&fresh.day!==old.day)return ()=>{
   $$('.be-report .be-results>div').forEach((card,i)=>card.animate([
     {transform:'perspective(460px) rotateY(-75deg)',opacity:.24},
     {transform:'perspective(460px) rotateY(0)',opacity:1}
   ],{duration:280,delay:i*35,fill:'backwards',easing:'ease-out'}))
   const level=s=>Math.min(100,100*s.oil/s.target)+'%'
   $('.be-meter i')?.animate([{width:level(old)},{width:level(fresh)}],{duration:470,easing:'ease-out'})
 }
 if(action==='roll')return ()=>{
   $$('.dice').forEach(el=>{
     el.classList.add('toss')
     el.addEventListener('animationend',()=>el.classList.remove('toss'),{once:true})
   })
   if(next.slug==='pho')walkTown(old,fresh)
 }
 if(next.slug==='cau-may'&&action==='bridge'){
   const {from,cell,far}=fresh.last
   const start=center($('.sky-tile[data-cell="'+from+'"]'))
   return ()=>travel($('.sky-tile[data-cell="'+cell+'"] .sky-flag'),[start],far)
 }
 if(next.slug==='dao-ngoc'&&['bank','dive'].includes(action)){
   return ()=>{
     const {hit,banked,reef}=fresh.last
     const node=hit?$('.sea-map'):banked?$('.shipyard'):$('.reef[data-reef="'+reef+'"] .reef-gem')
     const frames=hit?['none','translateX(-5px)','translateX(5px)','translateX(-2px)','none']:
       ['scale(1)','scale('+(banked?'1.018':'1.19')+')','scale(1)']
     node?.animate(frames.map(transform=>({transform})),{duration:350,easing:'ease-out'})
   }
 }
 if(next.slug==='sac'){
   return ()=>{
     if(action==='card'){
       const face=$('.color-center .color-card')
       face?.animate([{transform:'translateY(34px) rotate(-9deg) scale(.76)',opacity:.4},{transform:'rotate(5deg)'}],{duration:235,easing:'ease-out'})
     }
     const drawn=fresh.hand.length-old.hand.length
     if(drawn>0){
       $$('.hand .color-card').slice(-drawn).forEach((el,i)=>el.animate(
        [{transform:'translateY(-15px) scale(.88)',opacity:.3},{transform:'none'}],
        {duration:210,delay:50*i,easing:'ease-out',fill:'backwards'}))
     }
   }
 }
 if(next.slug==='ludo'){
   if(action!=='horse')return
   const changed=$$('[data-pony]').filter(el=>{
     const [p,k]=el.dataset.pony.split('-')
     return old.horses[p][k]!==fresh.horses[p][k]
   }).map(el=>[el.dataset.pony,center(el)])
   return ()=>{
     for(const [ref,from] of changed){
       const target=$('[data-pony="'+ref+'"]')||$('[data-home="'+ref.split('-')[0]+'"]')
       const [p,k]=ref.split('-').map(Number)
       const points=[from]
       // Khi đi qua góc, ngựa bám theo đường đua rồi rẽ vào chuồng riêng.
       for(let step=old.horses[p][k]+1;step<fresh.horses[p][k];step++){
         const lane=step<52?$('[data-track="'+((fresh.starts[p]+step)%52)+'"]'):$('[data-lane="'+p+'-'+step+'"]')
         if(lane)points.push(center(lane))
       }
       travel(target,points,true)
     }
   }
 }
}

function walkTown(old,fresh){
   const i=old.turn,from=old.pos[i],dest=fresh.pos[i]
   if(from===dest)return
   const steps=(dest+40-from)%40
   const path=steps>12?[from]:Array.from({length:steps},(_,k)=>(from+k)%40)
   travel($('.lot [data-token="'+i+'"]'),path.map(j=>center($('.lot[data-lot="'+j+'"]'))),true)
}

// Khi rê chuột hoặc dùng bàn phím, đánh dấu đúng cờ xuất phát mà PHP đã chọn.
function lightOrigin(e){
 if(e.pointerType && e.pointerType!=='mouse')return
 const tile=e.target.closest?.('.sky-tile:enabled')
 if(!tile || tile.contains(e.relatedTarget))return
 const grid=tile.closest('.sky-grid')
 const origin=grid.querySelector('[data-cell="'+tile.dataset.from+'"]')
 grid.querySelector('.route-origin')?.classList.remove('route-origin')
 if(e.type==='focusin'||e.type==='pointerover')origin?.classList.add('route-origin')
}
for(const name of ['pointerover','pointerout','focusin','focusout'])document.addEventListener(name,lightOrigin)

// Giữ Tab như bình thường. Các phím mũi tên bỏ qua đích không thể chọn.
function islandKey(e){
 const sky=e.target.matches('.sky-tile:enabled')
 const cells=sky?$$('.sky-tile'):$$('.reef')
 const width=sky?6:3
 const start=cells.indexOf(e.target)
 const step={ArrowRight:1,ArrowLeft:-1,ArrowDown:width,ArrowUp:-width}[e.key]
 if(!step)return
 e.preventDefault()
 for(let i=start+step;cells[i];i+=step){
   if(Math.abs(step)===1&&Math.floor(i/width)!==Math.floor(start/width))break
   if(!cells[i].disabled){cells[i].focus();break}
 }
}

function focusSquare(el){
 const active=$('.chess-board .square-cell[tabindex="0"]')
 if(active)active.tabIndex=-1
 el.tabIndex=0
}
document.addEventListener('focusin',e=>{
 if(e.target.matches('.chess-board .square-cell'))focusSquare(e.target)
})
document.addEventListener('keydown',e=>{
 if(e.altKey||e.ctrlKey||e.metaKey)return
 if(e.target.matches('.sky-tile:enabled,.reef:enabled'))return islandKey(e)
 if(!e.target.matches('.chess-board .square-cell'))return
 const squares=$$('.chess-board .square-cell'),i=squares.indexOf(e.target)
 const cols=Number(e.target.parentElement.dataset.cols)||8,x=i%cols
 const delta={ArrowLeft:x?-1:0,ArrowRight:x===cols-1?0:1,ArrowUp:-cols,ArrowDown:cols,Home:-x,End:cols-1-x}[e.key]
 if(delta===undefined)return
 e.preventDefault()
 squares[i+delta]?.focus()
})
