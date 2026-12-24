// Hình học theo đơn vị của bàn chơi. Trục y hướng lên, mặt nhân vật hướng về +z.
import * as T from 'three'
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js'

export const cream = 0xffedce, rust = 0xe75317, fur = 0xff7025, cocoa = 0x532721,
  forest = 0x075342, gold = 0xffb735, sun = 0xffaf0a, berry = 0xe82b22
export function paint(color, roughness = .53, metalness = 0, options = {}) {
  if (color?.isMaterial) return color
  return new T.MeshStandardMaterial({ color, roughness, metalness, ...options })
}
export function at(parent, child, x = 0, y = 0, z = 0) {
  child.position.set(x, y, z)
  parent.add(child)
  return child
}
export function group(parent, ...xyz) {
  return at(parent, new T.Group(), ...xyz)
}
export function mesh(parent, geometry, material, ...xyz) {
  return at(parent, new T.Mesh(geometry, paint(material)), ...xyz)
}
export function ball(p, m, x,y,z, w,h = w,d = w, n = 24) {
  const b = mesh(p, new T.SphereGeometry(1,n,Math.round(n*.65)),m,x,y,z)
  b.scale.set(w,h,d)
  return b
}
export function round(p, m, x,y,z, w,h,d,r,subdiv = 3) {
  return mesh(p,new RoundedBoxGeometry(w,h,d,subdiv,r),m,x,y,z)
}
export function turn(p, m, profile, x = 0,y = 0,z = 0, n = 44) {
  return mesh(p,new T.LatheGeometry(profile.map(([a,b])=>new T.Vector2(a,b)),n),m,x,y,z)
}
export function ring(p,m,x,y,z,r,thickness) {
  const b = mesh(p,new T.TorusGeometry(r,thickness,9,44),m,x,y,z)
  b.rotation.x = Math.PI/2
  return b
}
export function relief(p, m, path, x,y,z, depth, bevel = .03) {
  const geom = new T.ExtrudeGeometry(path, {depth, bevelSegments:4, bevelThickness:bevel,
    bevelSize:bevel, steps:1, curveSegments:11})
  geom.translate(0,0,-depth/2)
  return mesh(p,geom,m,x,y,z)
}
export function arc(p,m,points,r, closed = false) {
  const curve = new T.CatmullRomCurve3(points.map(v=>new T.Vector3(...v)),closed)
  const a = mesh(p,new T.TubeGeometry(curve, Math.max(12, points.length*3), r, 10, closed),m)
  if(!closed) for(const v of [points[0], points.at(-1)]) ball(p,m,...v,r,r,r,12)
  return a
}
// Vẽ nét in trực tiếp lên bề mặt để góc nghiêng vẫn có phối cảnh.
export function ink(w,h,draw) {
  const canvas=typeof document==='undefined'?new OffscreenCanvas(w,h):document.createElement('canvas')
  canvas.width=w;canvas.height=h
  const ctx=canvas.getContext('2d')
  draw(ctx,w,h)
  const texture=new T.CanvasTexture(canvas)
  texture.colorSpace = T.SRGBColorSpace
  texture.anisotropy=4
  return texture
}
export function patch(p,texture,x,y,z,w,h,properties={}) {
  const m=new T.MeshBasicMaterial({map:texture,transparent:true,depthWrite:false,toneMapped:false,...properties})
  const b=mesh(p,new T.PlaneGeometry(w,h),m,x,y,z)
  b.rotation.x=-Math.PI/2
  return b
}
// Bóng tiếp xúc đi theo mặt bàn, tách khỏi chuyển động của camera.
export function shadows() {
  const map=ink(128,128,c=>{
    const grad=c.createRadialGradient(64,64,0,64,64,64)
    for(const [s,v] of [[0,1],[.24,.79],[.5,.35],[.76,.072],[1,0]])grad.addColorStop(s,'rgba(255,255,255,'+v+')')
    c.fillStyle=grad;c.fillRect(0,0,128,128)
  })
  return (p,x,y,z,w,h,opacity=.48,color=0x260906)=>{
    const shadow=patch(p,map,x,y,z,w,h,{color,opacity})
    shadow.renderOrder=1
    return shadow
  }
}
export function tint(geo,fn) {
  const pos=geo.attributes.position
  const rgb=[]
  for(let i=0;i<pos.count;i++) {
    const v=fn(pos.getX(i),pos.getY(i),pos.getZ(i),i)
    rgb.push(...(Array.isArray(v)?v:[v,v,v]))
  }
  geo.setAttribute('color',new T.Float32BufferAttribute(rgb,3))
  return geo
}
export function sparkle(p,x,y,z,size,angle=0,color=0xffcd48){
  const path=new T.Shape()
  path.moveTo(0,1)
  path.bezierCurveTo(.09,.37,.18,.18,.73,0)
  path.bezierCurveTo(.18,-.18,.09,-.37,0,-1)
  path.bezierCurveTo(-.09,-.37,-.18,-.18,-.73,0)
  path.bezierCurveTo(-.18,.18,-.09,.37,0,1)
  const obj=relief(p,paint(color,.27,.26),path,x,y,z,.15,.065)
  obj.rotation.set(-.17,.12,angle);obj.scale.setScalar(size)
  return obj
}
