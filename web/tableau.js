import {createStage,releaseTree} from './stage.js'
import {lightStudio} from './studio.js'
import {group,shadows,sparkle} from './craft.js'
import {panda} from './panda.js'
import {die,card,board} from './pieces.js'

const clamp=x=>Math.max(0,Math.min(1,x))
const smooth=x=>x*x*(3-2*x)
const tau=2*Math.PI

function sceneAtTable({scene,camera,renderer}){
  const studio=lightStudio(scene,renderer,{intensity:.59,exposureCards:.86})
  const world=group(scene),shadow=shadows()
  const bear=panda(world)
  const deck=board(world,shadow)
  const dice=die(world,-2.643,1.431,.52,1.108)
  const rest=[-.341,-.435,-.339]
  dice.rotation.set(...rest,"YXZ")
  const red=card(world,3.131,1.714,-.321,'#ff3923')
  const blue=card(world,2.673,1.924,-.728,'#1678cc',1)
  red.rotation.set(-.21,-.5,-.548);blue.rotation.set(-.313,-.32,-.057)
  red.scale.setScalar(.819);blue.scale.setScalar(.819)
  const stars=[sparkle(world,-2.12,2.479,.05,.183,-.09),sparkle(world,-3.51,.103,.09,.157,-.145),
    sparkle(world,3.899,2.498,-.123,.189,.156),sparkle(world,2.868,-1.027,1.29,.154,.244)]
  world.traverse(o=>{
    if(o.isMesh&&!o.material.transparent){
      o.castShadow=true
      o.receiveShadow=true
    }
  })
  const point=dice.position.clone()
  let x=0,y=0,hello=0,start=-Infinity
  return {
    update(dt,state){
      const {progress:s,tx,ty,greeting}=state
      const p=smooth(s)
      const k=1-Math.exp(-11*dt)
      x+=(tx-x)*k
      y+=(ty-y)*k
      const settling=Math.abs(tx-x)+Math.abs(ty-y)>.001
      if(!settling){x=tx;y=ty}
      const now=performance.now()
      if(hello!==greeting){
        hello=greeting
        start=hello&&s<.05?now:-Infinity
      }
      const t=clamp((now-start)/1320)
      const arc=Math.sin(Math.PI*t)*(1-p)
      const leap=Math.sin(Math.PI*p)

      // Máy quay vòng cung, nâng dần góc nhìn về phía các quân trên bàn.
      const yaw=.68*p-.072*x
      const angle=.3068+.45*p-.021*y
      const radius=(12.051+1.21*p+.09*leap)/Math.min(1,camera.aspect/1.5)
      const center=-.16-.56*p
      camera.position.set(radius*Math.cos(angle)*Math.sin(yaw),
        center+radius*Math.sin(angle),radius*Math.cos(angle)*Math.cos(yaw))
      camera.lookAt(0,center,0)
      bear.head.rotation.set(-.229+.067*y+.151*p-.04*arc,-.188+.189*x+.277*p,
        .112+.044*x-.091*arc-.133*p)
      bear.hand.rotation.z=.327+.314*arc*Math.sin(t*tau*2)+.34*leap
      bear.hand.position.y=-.149+.12*arc+.123*leap
      bear.tail.rotation.z=.08*arc-.16*p-.032*x
      const blink=Math.max(0,1-Math.abs(t-.563)*13)
      for(const eye of bear.eyes)eye.scale.y=1-.93*smooth(blink)
      dice.rotation.set(rest[0]+tau*(smooth(t)-1+p),rest[1]+tau*p+.165*x,rest[2]+leap*.65-.192*arc,'YXZ')
      dice.position.set(-2.643-.21*arc-.45*leap+.092*x,1.431+.403*arc-1.588*p+.438*leap,.52+.62*p)
      throwDie(state,dice,camera,point)
      red.rotation.z=-.548-.209*leap-.104*arc-.049*x
      blue.rotation.z=-.057+.141*leap+.046*arc+.03*x
      red.position.x=3.131+.27*leap
      red.position.y=1.714-.106*y-.378*p
      blue.position.y=1.924-.053*y
      stars.forEach((star,i)=>{star.rotation.y=.12+Math.PI*(arc*.27+p)*(i%2?-1:1)})
      deck.pieces.forEach((piece,i)=>{
        const at=clamp((s-.12-i*.102)*2.16)
        piece.position.y=.002+Math.sin(at*Math.PI)*(.467+.129*i)
      })
      return settling||t<1
    },
    dispose(){releaseTree(scene);studio.dispose()}
  }
}

// Xúc xắc tiến đến tâm biểu tượng Ngẫu nhiên theo đường cong trong khung hình.
// Dùng cùng camera cho cả bàn lẫn xúc xắc, kể cả khi đổi kích thước lúc cuộn.
function throwDie({width:w,height:h,extra,dx,dy,progress},dice,camera,point){
  if(!extra){
    if(camera.view?.enabled)camera.clearViewOffset()
    dice.visible=true
    dice.scale.setScalar(1.108)
    return
  }
  // Nới đáy khung hình trong suốt, giữ nguyên tỉ lệ và góc nhìn của bàn.
  const t=clamp(progress/.92)
  const lift=h*.088*Math.sin(Math.PI*progress)
  camera.setViewOffset(w,h,0,-lift,w,h+extra)
  dice.visible=t<1
  if(!dice.visible||!t){
    dice.scale.setScalar(1.108)
    return
  }
  camera.updateMatrixWorld()
  point.copy(dice.position).project(camera)
  const sx=(point.x+1)*.5,sy=(1-point.y)*.5*(h+extra)/h
  const u=1-t
  const x=sx*u*u*u+.053*3*u*u*t+.076*3*u*t*t+dx*t*t*t
  const y=sy*u*u*u+.39*3*u*u*t+(dy+.061)*3*u*t*t+dy*t*t*t-.112*Math.sin(2*Math.PI*t)**2
  const z=point.z
  point.set(x*2-1,1-2*y*h/(h+extra),z).unproject(camera)
  const q=1-.37*Math.sin(Math.PI*t)
  dice.position.copy(camera.position).lerp(point,q)
  dice.scale.setScalar(q*1.108*(1-.61*smooth(t))*(1-smooth(clamp((t-.84)/.16))))
}

export const createTableau=(canvas,report)=>createStage(canvas,sceneAtTable,report)

// Cùng một tệp đã đóng gói dùng được trên hai luồng, chỉ tải một lần.
if(typeof document==='undefined'){
  let stage
  self.onmessage=({data})=>{
    if(data.canvas)stage=createTableau(data.canvas,value=>self.postMessage(value))
    else stage?.frame(data)
  }
}
