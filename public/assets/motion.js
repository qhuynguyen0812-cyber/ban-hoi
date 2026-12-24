// Chỉ diễn hoạt nước đã được máy chủ xác nhận. Không tự dự đoán kết quả.
import {$,$$} from './ui.js'

const center=el=>{
 const r=el.getBoundingClientRect()
 return [r.x+r.width/2,r.y+r.height/2]
}
function travel(el,points,hop=false){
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
 const animation=el.animate(path,{duration:Math.min(640,205+46*points.length),easing:hop?'ease-in-out':'cubic-bezier(.18,.68,.27,1)'})
 animation.onfinish=animation.oncancel=()=>layer.classList.remove('moving')
}

export function transition(prev,next){
 const a=prev?.match,b=next.match
 if(!a||!b||b.id!==a.id||b.version!==a.version+1||!Element.prototype.animate||matchMedia('(prefers-reduced-motion: reduce)').matches||document.hidden)return
 const old=a.state,fresh=b.state,action=b.log?.[0]?.action
 if(action==='roll')return ()=>{
   $$('.dice').forEach(el=>el.classList.add('toss'))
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
 if(next.slug==='chess'&&fresh.ply===old.ply+1){
   const move=fresh.last,from=move.slice(0,2),to=move.slice(2,4)
   const square=name=>$('.square-cell[data-square="'+name+'"]')
   const pos=center(square(from)),castles={e1c1:'a1d1',e1g1:'h1f1',e8c8:'a8d8',e8g8:'h8f8'}
   const src=old.board[(8-Number(from[1]))*8+from.charCodeAt(0)-97].toLowerCase()
   const rook=src==='k'&&castles[move],rookPos=rook&&center(square(rook.slice(0,2)))
   return ()=>{
     travel($('.chessman',square(to)),[pos],src==='n')
     if(rook)travel($('.chessman',square(rook.slice(2))),[rookPos])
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
 const delta={ArrowLeft:i%8?-1:0,ArrowRight:i%8===7?0:1,ArrowUp:-8,ArrowDown:8,Home:-(i%8),End:7-i%8}[e.key]
 if(delta===undefined)return
 e.preventDefault()
 squares[i+delta]?.focus()
})
