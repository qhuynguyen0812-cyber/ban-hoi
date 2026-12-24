import * as T from 'three'
import {group,mesh,ball,paint,round,turn,relief,ring,arc,ink,cream,forest,sun,berry} from './craft.js'

const brass=()=>paint(0xf4ad3e,.34,.62)
function base(parent,color,r=.39){
  const p=group(parent)
  turn(p,color,[[0,0],[.39,0],[.426,.025],[.43,.075],[.414,.123],[.384,.151],[.377,.183],[.321,.224],[0,.227]])
  ring(p,brass(),0,.059,0,.423,.016)
  p.scale.setScalar(r/.43)
  return p
}
export function pawn(parent,color,x,y,z,size=1){
  const p=group(parent,x,y,z)
  const m=paint(color,.32)
  base(p,m,.43)
  turn(p,m,[[.336,.205],[.26,.262],[.213,.341],[.163,.527],[.149,.65],[.197,.687],[.217,.717],[.204,.76],[.168,.782],[0,.793]])
  ring(p,brass(),0,.694,0,.199,.027)
  ball(p,m,0,.984,0,.303,.314,.303,32)
  p.scale.setScalar(size)
  return p
}
export function horse(parent,color,x,y,z,size=1){
  const p=group(parent,x,y,z)
  const m=paint(color,.37)
  base(p,m,.544)
  turn(p,m,[[.39,.21],[.404,.3],[.47,.345],[.478,.405],[.45,.445],[0,.45]])
  ring(p,brass(),0,.34,0,.443,.022)
  const shape=new T.Shape()
  shape.moveTo(-.369,.444)
  shape.bezierCurveTo(-.347,.688,.008,.88,-.082,1.134)
  shape.lineTo(-.322,1.042)
  shape.lineTo(-.474,.933)
  shape.quadraticCurveTo(-.578,.914,-.661,1.072)
  shape.quadraticCurveTo(-.714,1.141,-.637,1.229)
  shape.lineTo(-.37,1.548)
  shape.lineTo(-.314,1.823)
  shape.lineTo(-.177,1.712)
  shape.quadraticCurveTo(.504,1.62,.363,.444)
  shape.closePath()
  relief(p,m,shape,0,0,0,.287,.084)
  const mane=new T.Shape()
  mane.moveTo(-.225,1.657)
  mane.lineTo(-.044,1.838)
  mane.quadraticCurveTo(.583,1.49,.404,.587)
  mane.lineTo(.303,.653)
  mane.bezierCurveTo(.375,1.11,.226,1.562,-.224,1.651)
  relief(p,brass(),mane,0,0,0,.155,.032)
  for(const sign of [1,-1]){
    ball(p,forest,-.291,1.428,.228*sign,.043,.043,.021,16)
    ball(p,forest,-.576,1.129,.226*sign,.029,.023,.013,12)
    arc(p,brass(),[[-.471,1.405,.225*sign],[-.422,1.258,.24*sign],[-.292,1.07,.22*sign]],.022)
    arc(p,brass(),[[-.398,1.203,.227*sign],[-.096,1.26,.237*sign],[.022,1.522,.231*sign],[.072,1.567,.19*sign]],.021)
    ball(p,brass(),-.407,1.203,sign*.235,.049,.049,.033,16)
  }
  p.rotation.y=.173
  p.scale.setScalar(size)
  return p
}
export function die(p,x,y,z,size=1){
  const a=group(p,x,y,z)
  round(a,paint(sun,.328),0,0,0,1,1,1,.154,6)
  const faces=[[0,0,0,3],[0,Math.PI/2,0,2],[0,-Math.PI/2,0,5],[0,Math.PI,0,4],[-Math.PI/2,0,0,1],[Math.PI/2,0,0,6]]
  const dots=paint(0x12362d,.46)
  const bevel=paint(0xda7309,.45)
  const points=[]
  for(const [u,v,w,n]of faces){
    const rotation=new T.Euler(u,v,w)
    const pips=[]
    if(n%2===1)pips.push([0,0])
    if(n>=2)pips.push([-1,-1],[1,1])
    if(n>=4)pips.push([1,-1],[-1,1])
    if(n===6)pips.push([-1,0],[1,0])
    for(const [i,j]of pips){
      const mat=new T.Matrix4().makeRotationFromEuler(rotation)
      const local=new T.Vector3(.238*i,.238*j,.5).applyEuler(rotation)
      mat.setPosition(local);points.push(mat)
    }
  }
  const rim=new T.InstancedMesh(new T.TorusGeometry(.093,.011,6,24),bevel,points.length)
  const dot=new T.InstancedMesh(new T.CircleGeometry(.09,28).translate(0,0,.001),dots,points.length)
  points.forEach((v,i)=>{rim.setMatrixAt(i,v);dot.setMatrixAt(i,v)})
  a.add(rim,dot)
  a.scale.setScalar(size)
  return a
}
export function card(p,x,y,z,color,mode=0) {
  const q=group(p,x,y,z)
  const shape=new T.Shape()
  shape.moveTo(-.45,-.81);shape.lineTo(.45,-.81)
  shape.quadraticCurveTo(.568,-.81,.568,-.692)
  shape.lineTo(.568,.692);shape.quadraticCurveTo(.568,.81,.45,.81)
  shape.lineTo(-.45,.81);shape.quadraticCurveTo(-.568,.81,-.568,.692)
  shape.lineTo(-.568,-.692);shape.quadraticCurveTo(-.568,-.81,-.45,-.81)
  relief(q,cream,shape,0,0,0,.035,.018)
  const pattern=ink(280,400,(c,w,h)=>{
    c.fillStyle=color;c.fillRect(0,0,w,h)
    c.strokeStyle='#ffeab5';c.fillStyle='#fff1c8';c.lineWidth=4
    c.beginPath();c.roundRect(10,10,w-20,h-20,22);c.stroke()
    c.translate(w/2,h/2)
    const mark=new Path2D(mode?'M-42 -5 L0 -60 L42 -5 L0 50Z':'M11 -67 L-46 9 L-7 9 L-13 67 L47 -11 L10 -11Z')
    for(const [a,b,k]of [[0,0,1.6],[-91,-141,.46],[91,141,.46]]){
      c.save();c.translate(a,b);c.scale(k,k);c.fill(mark);c.restore()
    }
    c.lineWidth=3;c.beginPath();c.arc(0,0,105,0,2*Math.PI);c.stroke()
  })
  const front=mesh(q,new T.ShapeGeometry(shape),paint(0xffffff,.53,0,{map:pattern}),0,0,.037)
  const uv=front.geometry.attributes.uv
  for(let i=0;i<uv.count;i++)uv.setXY(i,.5+uv.getX(i)/1.136,.5+uv.getY(i)/1.62)
  return q
}
export function board(parent,shadow) {
  const g=group(parent,-.06,-1.27,.244)
  g.rotation.set(.088,.422,-.068)
  const border=paint(0x963711,.44)
  round(g,border,0,-.179,0,4.74,.33,4.74,.105)
  round(g,brass(),0,-.142,0,4.755,.075,4.755,.037)
  round(g,paint(0xc36625,.42),0,-.072,0,4.77,.135,4.77,.062)
  round(g,brass(),0,-.012,0,4.546,.044,4.546,.019)
  const squares=ink(896,896,(c,w)=>{
    const unit=w/8
    for(let r=0;r<8;r++)for(let col=0;col<8;col++){
      c.fillStyle=(r+col)%2?'#11755a':'#ffebbb'
      c.fillRect(unit*col,unit*r,unit,unit)
    }
    const grad=c.createLinearGradient(0,0,0,w)
    grad.addColorStop(0,'#210b0894');grad.addColorStop(.72,'#290c0500')
    c.fillStyle=grad;c.fillRect(0,0,w,w)
  })
  const grid=mesh(g,new T.PlaneGeometry(4.45,4.45),paint(0xffffff,.57,0,{map:squares}),0,.015,0)
  grid.rotation.x=-Math.PI/2
  for(const s of [1,-1])for(const t of [1,-1])ball(g,brass(),2.273*s,0,2.273*t,.058,.024,.058,16)
  const deck=group(g,0,.018,0)
  shadow(deck,-.184,.006,-1.2,5.13,2.61,.51)
  shadow(deck,1.689,.006,1.114,1.9,1.68,.79)
  const figures=[
    [pawn,berry,-1.385,.28,.979],
    [horse,cream,.251,1.406,.961],
    [pawn,0x008568,-.833,1.39,.716]
  ]
  const pieces=[]
  for(const [build,m,x,z,s] of figures){
    const b=build(deck,m,x,.002,z,s)
    const r=(build===horse?1.73:1.39)*s
    shadow(deck,x,.008,z,r,r,.94)
    shadow(deck,x+.088,.004,z-.15,r*1.49,r*1.41,.53)
    pieces.push(b)
  }
  return {board:g,pieces}
}
