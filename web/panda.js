import * as T from 'three'
import {group,ball,relief,mesh,paint,ring,ink,cream,fur,rust,cocoa,forest} from './craft.js'

// Gương mặt được vẽ trong hệ tọa độ cục bộ của đầu, theo đúng mảng lông của linh vật.
function markings() {
  return ink(1024,768,(c,w,h)=>{
    c.translate(w/2,h/2);c.scale(w/4,-h/3)
    const bg=c.createLinearGradient(0,1.35,0,-.4)
    bg.addColorStop(0,'#ff8e36');bg.addColorStop(.7,'#ff651c');bg.addColorStop(1,'#ee4b13')
    c.fillStyle=bg;c.fillRect(-2,-1.5,4,3)
    for(const s of [-1,1]){
      c.save();c.scale(s,1)
      c.fillStyle='#fff1d7'
      c.beginPath();c.moveTo(-.01,-.12)
      c.bezierCurveTo(.2,-.15,.34,.06,.46,.15)
      c.bezierCurveTo(.76,.42,1.1,.34,1.31,.035)
      c.bezierCurveTo(1.45,-.18,1.72,-.18,2,-.035)
      c.lineTo(2,-1.5);c.lineTo(-.01,-1.5);c.fill()
      c.fillStyle='#843423'
      c.beginPath();c.moveTo(.415,-.16)
      c.bezierCurveTo(.45,.065,.65,.199,.839,.199)
      c.bezierCurveTo(1.056,.199,1.22,.05,1.288,-.108)
      c.bezierCurveTo(1.338,-.251,1.3,-.312,1.48,-.39)
      c.bezierCurveTo(1.11,-.411,1.005,-.642,.878,-.836)
      c.bezierCurveTo(.82,-.50,.596,-.44,.415,-.16);c.fill()
      c.fillStyle='#ff8757';c.beginPath();c.ellipse(1.251,-.394,.157,.08,-.15,0,2*Math.PI);c.fill()
      // Bóng tiếp xúc quanh mắt và mõm.
      for(const [x,y,r,opacity] of [[.78,-.10,.28,.72],[.82,.408,.30,.32],[0,-.47,.69,.2]]){
        c.save();c.translate(x,y);if(y>.2)c.scale(1,.52)
        const gr=c.createRadialGradient(0,0,.02,0,0,r)
        gr.addColorStop(0,'rgba(75,18,8,'+opacity+')');gr.addColorStop(1,'rgba(75,18,8,0)')
        c.fillStyle=gr;c.fillRect(-r,-r,r*2,r*2);c.restore()
      }
      c.restore()
    }
  })
}
function ear(p,sign) {
  const e=group(p,1.22*sign,.89,-.12)
  e.rotation.set(-.18,sign*.39,-sign*.57)
  const shape=new T.Shape()
  shape.moveTo(0,.82)
  shape.bezierCurveTo(.16,.82,.678,.041,.63,-.35)
  shape.bezierCurveTo(.602,-.73,-.602,-.73,-.63,-.35)
  shape.bezierCurveTo(-.678,.041,-.16,.82,0,.82)
  relief(e,rust,shape,0,0,-.091,.164,.155)
  relief(e,cream,shape,0,0,.128,.124,.099).scale.set(.96,1,1)
  relief(e,0x833a2c,shape,0,-.047,.236,.076,.065).scale.set(.71,.71,1)
  relief(e,0xe37356,shape,0,-.194,.302,.04,.042).scale.set(.47,.44,1)
}
function face(top) {
  const head=group(top,.196,.897,-.717)
  head.rotation.order='YXZ'
  head.rotation.set(-.229,-.188,.112)
  const geo=new T.SphereGeometry(1,88,60)
  const {position,uv}=geo.attributes
  for(let i=0;i<position.count;i++){
    let x=position.getX(i),y=position.getY(i),z=position.getZ(i)
    x*=1.726*(1-.106*y+.078*Math.exp(-((y+.29)**2)*9))
    y*=1.378
    z*=1.265
    position.setXYZ(i,x,y,z)
    uv.setXY(i,.5+x/4,.5+y/3)
  }
  geo.computeVertexNormals()
  const base=paint(0xffffff,.64,0,{map:markings()})
  mesh(head,geo,base)
  const glint = new T.MeshBasicMaterial({color:0xfffdf0,toneMapped:false})
  const iris = paint(0x240e09,.339)
  const pupil = paint(0x160d0d,.26)
  const eyes=[]
  for(const s of [-1,1]){
    ear(head,s)
    const eye=group(head,.767*s,-.075,1.15)
    eye.rotation.y=s*.27
    eyes.push(eye)
    ball(eye,iris,0,0,0,.179,.217,.121)
    ball(eye,pupil,-.008,.024,.047,.161,.172,.096)
    ball(eye,glint,-.051,.083,.13,.053,.053,.015,16)
    ball(eye,glint,.047,-.034,.139,.016,.016,.009,12)
    const brow=group(head,s*.86,.446,.956)
    brow.rotation.set(-.27,s*.37,-s*.25)
    ball(brow,cream,0,0,0,.262,.109,.088)
    // Túm lông hai bên má cũng có độ dày khi nhìn nghiêng.
    const tuft = new T.Shape()
    tuft.moveTo(0,.16);tuft.quadraticCurveTo(.29,.09,.546,.15)
    tuft.quadraticCurveTo(.33,-.24,0,-.39)
    const t=relief(head,fur,tuft,1.475*s,-.11,.02,.165,.059)
    t.scale.x=s
    const v=relief(head,cream,tuft,1.426*s,-.372,.066,.12,.049)
    v.scale.set(s*.91,.973,.964)
  }
  // Chỏm lông trên đỉnh đầu.
  for(const [x,scale]of [[-.23,1],[.118,.81]]){
    const spike=new T.Shape()
    spike.moveTo(-.22,-.12);spike.quadraticCurveTo(-.07,.14,-.22,.379)
    spike.quadraticCurveTo(.052,.32,.267,-.105)
    relief(head,0xff7e25,spike,x,1.15,.055,.15,.066).scale.setScalar(scale)
  }
  const muzzle=group(head,0,-.39,1.145)
  muzzle.rotation.x=.21
  // Mõm, nụ cười và lưỡi bám theo độ cong của hàm.
  ball(muzzle,0xfff1d6,0,-.08,-.03,.632,.513,.21)
  const smile=new T.Shape()
  smile.moveTo(-.359,.016)
  smile.bezierCurveTo(-.196,-.037,.14,-.042,.359,.016)
  smile.bezierCurveTo(.307,-.4,-.292,-.4,-.359,.016)
  relief(muzzle,0x482018,smile,0,-.095,.169,.04,.024)
  const tongue=new T.Shape()
  tongue.moveTo(-.222,.002)
  tongue.bezierCurveTo(-.123,.096,.151,.086,.222,.014)
  tongue.bezierCurveTo(.13,-.136,-.154,-.127,-.222,.002)
  relief(muzzle,0xf86259,tongue,0,-.309,.209,.009,.009)
  for(const s of [-1,1])ball(muzzle,0xfff6de,s*.179,.046,.12,.277,.204,.148)
  const nose=new T.Shape()
  nose.moveTo(0,-.09)
  nose.bezierCurveTo(.038,-.09,.178,.019,.157,.079)
  nose.bezierCurveTo(.141,.134,-.141,.134,-.157,.079)
  nose.bezierCurveTo(-.178,.019,-.038,-.09,0,-.09)
  relief(muzzle,paint(0x2b1513,.264),nose,0,.184,.252,.062,.043)
  return {head,eyes}
}
function tail(top){
  const base=group(top,1.1,-1.123,-1.35)
  const curve = new T.CatmullRomCurve3([
    [0,0,0],[1.04,.032,0],[1.815,.223,.237],[2.18,.62,.383],[2.234,1.234,.59],[1.917,1.726,.601]
  ].map(a=>new T.Vector3(...a)))
  const mat = paint(0xffffff,.6,0,{vertexColors:true})
  const n=77,seg=24
  const geo=new T.TubeGeometry(curve,n,1,seg,false)
  const {position}=geo.attributes
  const rgb=[]
  const bands=[0xe0441c,0xff922e,0xb63513,0xff7b18,0xbf3614,0xff8b28,0xffe2ad].map(i=>new T.Color(i))
  for(let j=0;j<=n;j++){
    const t=j/n
    const v=curve.getPointAt(t)
    const radius=(.35+.28*Math.sin(t*2.38))*Math.sqrt(Math.min(1,Math.max(.0001,1-(Math.max(0,(t-.813)/.187))**2)))
    const col=bands[Math.floor(j/(n+1)*7)]
    for(let k=0;k<=seg;k++){
      const i=j*(seg+1)+k
      const l=new T.Vector3().fromBufferAttribute(position,i).sub(v).multiplyScalar(radius).add(v)
      position.setXYZ(i,l.x,l.y,l.z)
      rgb.push(...col.toArray())
    }
  }
  geo.setAttribute('color',new T.Float32BufferAttribute(rgb,3));geo.computeVertexNormals()
  mesh(base,geo,mat)
  return base
}
export function panda(scene) {
  const top=group(scene)
  const green = paint(0x009a68,.7)
  const pad=0xff9374
  const tailRoot=tail(top)
  ball(top,green,.29,-.986,-1.19,1.536,1.137,.83)
  ball(top,0x00694d,.246,-.337,-.967,1.422,.471,.889)
  const collar=ring(top,0xffd066,.22,-.341,-.605,.846,.077)
  collar.scale.set(1.21,1,1);collar.rotation.z=.017
  const hand=group(top,-2.104,-.149,.139)
  ball(top,green,-1.35,-.734,-.417,.921,.47,.507).rotation.set(.24,.32,-.26)
  hand.rotation.set(-.484,-.334,.327)
  ball(hand,forest,0,-.451,0,.51,.224,.38)
  ball(hand,cream,0,-.32,0,.543,.147,.399)
  ball(hand,cocoa,0,.029,0,.485,.404,.29)
  for(let i=-1;i<=1;i++){
    const finger=group(hand,i*.303,.337-Math.abs(i)*.081,.056)
    finger.rotation.z=-i*.393
    ball(finger,cocoa,0,0,0,.179,.268,.193)
    ball(finger,pad,0,.075,.164,.084,.107,.032,16)
  }
  ball(hand,cocoa,.43,.023,.056,.152,.234,.164).rotation.z=-.766
  ball(hand,pad,0,.013,.27,.223,.153,.055)
  ball(top,green,1.586,-.924,-.259,.834,.512,.593).rotation.y=-.58
  const sleeve=group(top,1.85,-1.083,.15)
  sleeve.rotation.set(-.108,.283,.116)
  ball(sleeve,forest,0,0,.032,.587,.514,.345)
  ball(sleeve,cream,0,0,.166,.543,.481,.291)
  ball(sleeve,cocoa,0,-.013,.466,.499,.388,.425)
  for(const i of [-1,0,1])ball(sleeve,cocoa,i*.284,-.098,.656-Math.abs(i)*.047,.202,.271,.227)
  return {...face(top),hand,tail:tailRoot}
}
