// Xưởng ảnh bìa Bàn Hội. Chỉ chạy khi xuất ảnh, không gửi bộ dựng này tới người chơi.
import * as T from 'three'
import xiangqiArt from '../public/assets/co-tuong.svg'
import {group,ball,mesh,round,paint,arc,ring,sparkle,shadows,cream,berry,forest} from '../web/craft.js'
import {card,pawn,die,horse} from '../web/pieces.js'
import {lightStudio} from '../web/studio.js'
import {releaseTree} from '../web/stage.js'
const sky=0x18a4f4,leaf=0x2db768,ice=0xfaf5ff,aqua=0x007f76,orange=0xffbe26
const gilt=()=>paint(0xffc74a,.277,.53)
const cylinder=(p,m,x,y,z,a,b,h,seg=32)=>mesh(p,new T.CylinderGeometry(a,b,h,seg),m,x,y,z)
const coin=(p,x,y,z,r,rx=0,rz=0)=>{
  const g=group(p,x,y,z)
  const m=gilt()
  g.rotation.set(rx,.24,rz)
  cylinder(g,m,0,0,0,.407,.407,.106)
  for(const s of [-1,1])ring(g,m,0,.059*s,0,.37,.031)
  round(g,0xd5810e,0,.063,0,.236,.017,.236,.007).rotation.y=.775
  g.scale.setScalar(r)
}
function gem(p,x,y,z,r,c,angle){
  const d=group(p,x,y,z)
  const m=paint(c,.176,.09,{flatShading:true})
  cylinder(d,m,0,.259,0,.59,1,.52,7)
  mesh(d,new T.ConeGeometry(1,1.18,7,1,true),m,0,-.59,0).rotation.x=Math.PI
  d.scale.setScalar(r);d.rotation.set(.295,.366,angle)
}
function cloud(p,x,y,z,w) {
  const a=group(p,x,y,z)
  const c=paint(ice,.85)
  for(const v of [[-.44,.025,.043,.381,.239,.267],[.373,0,0,.397,.263,.273],[0,.143,0,.426,.407,.341],[.13,-.044,.111,.449,.204,.263]]){
    ball(a,c,...v)
  }
  a.scale.setScalar(w)
}
function roof(p,w,x,y,z) {
  const a=group(p,x,y,z)
  const color=paint(0xec4128,.517)
  const deck=paint(0xa73715,.535)
  round(a,deck,0,0,0,1.82,.174,1.26,.085)
  round(a,orange,0,-.1,0,1.66,.104,1.28,.041)
  for(const s of [-1,1]){
    const panel=group(a,0,.156,s*.363)
    panel.rotation.x=s*.545
    round(panel,color,0,0,0,1.955,.117,.875,.046)
    for(let n=-5;n<=5;n++)round(panel,0xff6041,n*.184,.043,0,.064,.08,.833,.032)
  }
  round(a,orange,0,.4,0,1.979,.128,.191,.061)
  ball(a,orange,-1,.422,0,.082);ball(a,orange,1,.422,0,.082)
  a.scale.setScalar(w)
  return a
}
function house(p,x,y,z,w,stone,door=forest){
  const a=group(p,x,y,z)
  round(a,stone,0,.544,0,1.512,1.07,1.002,.091)
  round(a,cream,0,.095,0,1.603,.192,1.063,.056)
  round(a,door,0,.428,.517,.474,.783,.112,.046)
  round(a,cream,0,.051,.633,.69,.136,.38,.062)
  ball(a,orange,.116,.417,.603,.041)
  for(const s of [-1,1]){
    round(a,forest,s*.477,.633,.482,.302,.363,.115,.037)
    round(a,cream,s*.477,.635,.535,.04,.354,.042,.013)
    round(a,cream,s*.477,.426,.548,.377,.075,.122,.027)
    round(a,forest,s*.748,.599,0,.106,.32,.448,.045)
  }
  roof(a,1,0,1.105,0)
  a.scale.setScalar(w)
  return a
}
function bridge(p){
  const islands=group(p,-.045,.037,0)
  islands.rotation.x=.13
  for (const s of [-1,1]){
    const a=group(islands,1.104*s,.12*s,.056*s)
    const stone=paint(0xcf7140,.75,0,{flatShading:true})
    cylinder(a,stone,0,-.485,0,.72,.312,.84,10)
    cylinder(a,0xffb354,0,-.165,0,.764,.73,.22,10)
    cylinder(a,leaf,0,0,0,.78,.766,.175,10)
    for(let i=0;i<5;i++)ball(a,0x17a358,.359*(i-2),.083,-.347,.213,.236+i*.027,.204)
    ball(a,0x54b748,s*.512,.15,.358,.147,.226,.136)
    ball(a,0xffba20,.588*s,.305,.316,.075)
    if(s===1){
      const d=house(a,.003,.064,-.049,.681,0xffc45f,0xa32813)
      d.rotation.y=-.37
      const e=roof(a,.418,0,1.121,-.049)
      e.rotation.y=-.37
      ball(a,gilt(),0,1.358,-.06,.09,.164,.09)
    }else{
      cylinder(a,gilt(),-.083,.641,0,.046,.046,1.102)
      ball(a,gilt(),-.083,1.221,0,.077)
      round(a,berry,.249,.999,0,.616,.384,.094,.045).rotation.z=-.073
      sparkle(a,.232,.989,.057,.134)
    }
  }
  const knots=[]
  for(let i=0;i<13;i++){
    const t=i/12,x=t*1.74-.87,y=.137+Math.sin(t*Math.PI)*.325+(t-.5)*.255
    round(islands,0xd86b27,x,y,.355,.146,.123,.47,.025).rotation.z=.148+.545*Math.cos(t*Math.PI)
    if(!(i%3))for(const z of [.108,.612])cylinder(islands,0xbf2a14,x,y+.093,z,.041,.041,.33,12)
    knots.push([x,y+.237,.608])
  }
  for(const z of [.108,.608])arc(islands,berry,knots.map(([x,y])=>[x,y,z]),.046)
  cloud(p,-1.046,-.753,.376,.888);cloud(p,.833,-.719,.677,.714)
  cloud(p,-.42,-1.142,0,.422);cloud(p,-.143,.713,-1,.491)
  sparkle(p,-.374,1.071,-.51,.129)
  sparkle(p,.203,-.519,.68,.121)
  p.rotation.z=.072
}
// Hải đăng trên nền sóng và phao tròn, cùng ánh sáng với bảy hộp còn lại.
function lighthouse(p){
  const sea=group(p,0,-.43,0),navy=0x163664,white=0xfff8df,coral=0xf03b27
  cylinder(sea,0x006989,0,-.019,0,1.55,1.41,.24,60)
  cylinder(sea,0x20c3ca,0,.123,0,1.6,1.55,.162,60)
  for(const [x,z,rot] of [[-1,.96,.19],[1.22,.24,-.36],[-1.17,-.46,.36],[.19,1.37,.08]]){
    const wave=group(sea,x,.22,z)
    wave.rotation.y=rot
    for(let j=0;j<3;j++)ball(wave,white,j*.175-.18,0,.046*(j%2),.129,.058,.061)
  }
  const land=group(sea,.07,.24,-.264)
  cylinder(land,0x72647c,0,.07,0,1.061,1.204,.345,10)
  cylinder(land,0x6ab948,0,.278,0,1.02,1.09,.134,11)
  const tower=group(land,.18,.302,-.1)
  tower.rotation.y=-.32
  for(let i=0;i<5;i++)cylinder(tower,i%2?white:coral,0,.178+i*.357,0,.652-i*.059,.711-i*.059,.358)
  for(let i=0;i<2;i++){
    round(tower,navy,0,.54+i*.7,.623-i*.12,.17,.211,.08,.039)
    round(tower,0xffc337,0,.55+i*.7,.653-i*.12,.085,.116,.039,.018)
  }
  cylinder(tower,navy,0,1.839,0,.58,.48,.138,36)
  cylinder(tower,0x154981,0,1.916,0,.598,.59,.06,36)
  const light=paint(0xffb324,.3,.09,{emissive:0xffb628,emissiveIntensity:.94})
  cylinder(tower,light,0,2.198,0,.35,.36,.511)
  for(let i=0;i<6;i++){
    const a=i*Math.PI/3+.33
    cylinder(tower,navy,Math.sin(a)*.367,2.205,Math.cos(a)*.367,.033,.033,.528,9)
    cylinder(tower,navy,Math.sin(a)*.545,2.05,Math.cos(a)*.545,.022,.022,.28,9)
  }
  ring(tower,navy,0,2.167,0,.552,.022)
  cylinder(tower,navy,0,2.458,0,.461,.485,.085,36)
  cylinder(tower,coral,0,2.677,0,.096,.569,.39,36)
  ball(tower,gilt(),0,2.942,0,.112)
  for(const side of [-1,1])for(const a of [-.32,.12,.64]){
    const leaf=ball(land,side>0?0x006b52:0x069048,side*(.794+.208*a),.4,.162+a*.25,.195,.42-.25*a,.194)
    leaf.rotation.z=-side*(.58+a)
  }
  const buoy=group(sea,-.589,.719,.858)
  buoy.rotation.set(1.29,.34,.174)
  ring(buoy,white,0,0,0,.478,.147)
  for(let i=0;i<4;i++){
    const section=mesh(buoy,new T.TorusGeometry(.478,.151,16,14,.819),coral)
    section.rotation.order='YXZ'
    section.rotation.set(Math.PI/2,i*Math.PI/2,0)
  }
  for(const [x,y,z,r] of [[-1.18,1.94,-.1,.16],[1.19,2.25,0,.12],[-.83,2.39,0,.071]]){
    const star=group(p,x,y,z)
    for(const rot of [0,Math.PI/2])ball(star,0xffc535,0,0,0,r*.29,r,.045).rotation.z=rot
  }
}
function island(p){
  const a=group(p,-.25,-.179,0)
  a.rotation.y=-.405
  cylinder(a,0xe59731,0,-.398,0,1.449,1.351,.188,40)
  cylinder(a,0xffd77d,0,-.23,0,1.511,1.472,.207,40)
  ball(a,0xffd782,0,-.127,0,1.484,.11,1.479)
  for(const [x,z,w] of [[-.967,.294,.65],[1.096,.123,.72],[.983,-.641,.66]]){
    const q=group(a,x,.004,z)
    for(const s of [-1,0,1])ball(q,s?0x0cac62:0x53d236,s*.196,.257,0,.144,.35,.106).rotation.z=-.61*s
    q.scale.setScalar(w)
  }
  const palm=group(a,1.264,-.043,-.787)
  palm.rotation.z=-.193;palm.scale.set(.79,.918,.81)
  for(let i=0;i<6;i++)cylinder(palm,i%2?0xa94b11:0xcf691c,0,.149+i*.29,0,.095,.133,.291,9)
  for(let n=0;n<8;n++){
    const branch=group(palm,0,1.684,0)
    branch.rotation.set(0,n*Math.PI/4,0)
    for(let i=0;i<4;i++)ball(branch,n%2===0?0x38b234:0x05a458,.168*(i+1),.149*Math.sin(i/3*Math.PI)+.055-i**2*.035+(n%2)*.187,0,.259-.022*i,.098,.231-i*.028).rotation.z=.627-i*.587
  }
  ball(palm,0x893915,-.082,1.498,.072,.154);ball(palm,0xb9541f,.126,1.531,.073,.15)
  const wood=paint(0x973d1c,.407)
  const m=gilt()
  round(a,wood,0,.428,.123,1.914,.865,1.25,.13)
  const lid=group(a,0,.828,-.471)
  lid.rotation.x=-1.034
  for(let i=0;i<4;i++)round(lid,i%2?0x9a3d15:0xb34817,0,.197,.171+i*.267,1.865,.373,.291,.1)
  for(const s of [-1,1]){
    round(a,m,s*.769,.418,.125,.199,.932,1.285,.062)
    round(lid,m,s*.769,.196,.544,.196,.438,1.188,.069)
    for(const z of [.107,.981])ball(lid,m,s*.763,-.006,z,.056)
  }
  for(const y of [.089,.839])round(a,m,0,y,.129,1.981,.161,1.325,.067)
  round(a,0x34160b,0,.914,.123,1.654,.03,1.01,.01)
  round(a,m,0,.715,.821,.442,.489,.119,.052)
  ball(a,forest,0,.749,.888,.075,.075,.016);round(a,forest,0,.669,.888,.081,.147,.016,.008)
  for(const [x,y,z,r,c,k] of [[-.523,1.053,.328,.352,0xee294f,.391],[.002,1.143,.082,.462,0x02df8d,-.089],[.513,1.093,.47,.374,0x0088ff,-.354],[-.82,.053,1.013,.305,0x00b4ff,.781],[1.057,.079,.784,.211,berry,-.6]])gem(a,x,y,z,r,c,k)
  for(let i=0;i<3;i++)coin(a,.428,.02+i*.09,1.084,.695)
  coin(p,-1.453,.576,.512,.572,1.207,.793)
  sparkle(p,.056,1.263,.032,.132);sparkle(p,-1.169,.983,.498,.118);sparkle(p,1.342,-.393,1,.113)
  p.rotation.z=.07
}
// Dùng đúng nét chữ trên bàn chơi khi in mặt quân bìa 3D.
function xiangqi(p,shadow){
  const glyphs=new DOMParser().parseFromString(xiangqiArt,'image/svg+xml')
  const board=group(p,0,-1.053,.03)
  board.rotation.y=-.22
  round(board,0x943a18,0,-.077,0,3.29,.287,2.43,.118)
  round(board,gilt(),0,-.008,0,3.31,.071,2.45,.034)
  round(board,0xf3b357,0,.086,0,3.16,.157,2.29,.072)
  for(let i=-2;i<=2;i++)round(board,0x9b4a20,i*.693,.168,0,.026,.01,1.94,.004,1)
  for(let i=-1;i<=1;i++)round(board,0x9b4a20,0,.168,i*.928,2.79,.01,.026,.004,1)
  function piece(x,y,z,r,angle,turn,key,ink){
    const q=group(p,x,y,z)
    q.rotation.set(angle,turn,turn*.64)
    q.scale.setScalar(r)
    const profile=[[0,-.207],[.89,-.207],[.976,-.185],[1,-.115],[1,.115],[.976,.181],[.905,.211],[0,.211]]
    mesh(q,new T.LatheGeometry(profile.map(([a,b])=>new T.Vector2(a,b)),72),paint(0xffce77,.44))
    ring(q,0xb95625,0,-.074,0,.996,.021)
    ring(q,0xffedab,0,.13,0,.987,.022)
    ring(q,ink,0,.212,0,.842,.032)
    ring(q,ink,0,.212,0,.769,.011)
    const canvas=document.createElement('canvas')
    canvas.width=canvas.height=512
    const ctx=canvas.getContext('2d')
    ctx.scale(.5,.5)
    const path=new Path2D(glyphs.getElementById('xq-'+key).getAttribute('d'))
    ctx.strokeStyle=ctx.fillStyle='#'+ink.toString(16).padStart(6,'0')
    ctx.lineWidth=15;ctx.lineJoin='round';ctx.fill(path);ctx.stroke(path)
    const map=new T.CanvasTexture(canvas)
    map.colorSpace=T.SRGBColorSpace
    const seal=mesh(q,new T.PlaneGeometry(1.17,1.17),paint(0xffffff,.53,0,{map,transparent:true}),0,.215,0)
    seal.rotation.x=-Math.PI/2
  }
  const rust=0xb11910,ink=0x11392f
  shadow(p,-.416,-.862,.1,2.55,1.63,.65)
  shadow(p,.926,-.862,.5,1.78,1.65,.54)
  piece(.916,.493,-.35,.845,1.12,.32,'k',ink)
  piece(-.479,.127,.15,1.095,1.147,-.281,'K',rust)
  piece(.932,-.699,.559,.689,.015,.029,'p',ink)
  piece(.927,-.409,.599,.661,.051,-.137,'R',rust)
  sparkle(p,-1.413,1.122,-.363,.231,-.216,0xfff5c6)
  sparkle(p,1.614,1.311,-.342,.146,.21,0xffed9f)
}

function chess(p,shadow) {
  p.rotation.set(.068,.219,-.082)
  const y=-.948
  round(p,gilt(),0,y-.08,0,2.711,.19,2.412,.081)
  for(let i=-1;i<=1;i++)for(let j=-1;j<=1;j++){
    round(p,(i+j)%2?0x0b7754:0xffedc8,i*.869,y+.071,j*.761,.861,.109,.763,.029)
  }
  for(const [f,m,x,z,s]of [[horse,0xfff5da,-.036,-.196,1.282],[pawn,0x004d3b,-.981,.762,.806],[pawn,0x06835c,.936,.421,.916]]){
    f(p,m,x,y+.128,z,s)
    shadow(p,x,y+.133,z,s*1.684,s*1.686,.794)
  }
  sparkle(p,-1.255,.519,0,.162,.14,0xfff4dc)
  sparkle(p,.963,.867,-.169,.198,.21,0xfff4dc)
}
function colors(p) {
  const q=group(p,0,.079,0)
  q.rotation.set(-.116,-.343,.156)
  for(let i=-1;i<=1;i++){
    const k=card(q,i*.716,-.096*i**2,i*.053,i===-1?'#fdb720':i?'#008bf1':'#ed3830',Math.abs(i))
    k.rotation.z=-i*.513;k.rotation.y=-i*.075
    k.position.z=i===0?.157:-.01
    k.scale.setScalar(1.457)
  }
  coin(p,-1.249,-.828,1.097,.682,1.545,-.677)
  sparkle(p,-1.325,.927,.405,.164,-.208,cream)
  sparkle(p,1.188,-.905,1.112,.178,.08,0xffeb89)
}
function race(p,shadow){
  const a=group(p,0,-.983,0)
  a.rotation.set(.018,-.477,.134)
  round(a,0xedaa5e,0,-.052,0,2.784,.267,2.784,.128)
  round(a,cream,0,.084,0,2.793,.223,2.793,.107)
  for(const [x,z,m] of [[1,1,berry],[-1,1,sky],[-1,-1,leaf],[1,-1,orange]]){
    round(a,m,x*.659,.201,z*.661,1.219,.044,1.219,.023)
    ring(a,cream,x*.657,.227,z*.664,.471,.039)
    if(z<0)continue
    const v=horse(a,m,x*.648,.241,z*.654,x>0?.701:.862)
    v.rotation.y=.704
    shadow(a,x*.648,.234,z*.654,1.24,1.244,.489)
  }
  const dice=die(p,.574,1.108,-.191,1.206)
  dice.rotation.set(.789,-.26,-.323,'YXZ')
  sparkle(p,1.318,.24,.379,.157);sparkle(p,-.947,1,-.313,.145,.107,cream)
}
function town(p){
  const a=group(p,-.073,-.85,0)
  a.rotation.set(.049,-.631,.068)
  round(a,0xd08544,0,.019,0,2.523,.254,2.514,.11)
  round(a,0x6db64e,0,.155,0,2.545,.212,2.535,.1)
  house(a,.048,.248,-.288,1.389,0xffbf35)
  for(let i=-1;i<=1;i++)round(a,0xffd590,.022,.272,.458+i*.314+.329,.64,.088,.265,.04)
  for(const s of [-1,1]){
    cylinder(a,0x823815,-.943*s,.513,.854,.055,.072,.552,12)
    ball(a,0x008455,-.943*s,.929,.846,.313,.536,.282)
    ball(a,0x3ebb42,-.686*s,.489,.871,.277,.198,.289)
  }
  for(const [x,z,h] of [[1.293,.309,3],[1.489,.851,2],[1.083,1.122,1]])
    for(let i=0;i<h;i++)coin(a,x,.082+.117*i,z,.958)
  coin(p,-1.199,.882,.546,.874,1.017,.508)
  sparkle(p,.985,.889,.205,.169,.159,cream)
}
// Vignette của sảnh chờ. Bóng, góc máy và vật liệu dùng chung với sáu bìa.
function lobby(p,shadow){
  const g=group(p,0,-.937,0)
  g.rotation.y=.204
  round(g,0xc16523,0,.071,0,2.94,.236,1.99,.115)
  round(g,gilt(),0,.168,0,2.874,.13,1.923,.06)
  round(g,forest,0,.246,0,2.80,.112,1.85,.056)
  for(let i=0;i<4;i++)for(let j=0;j<3;j++){
    if((i+j)%2)round(g,cream,(i-1.5)*.67,.301,(j-1)*.59,.661,.022,.58,.01,1)
  }
  for(const [x,z,r,c] of [[-.633,-.25,1.22,berry],[.534,.21,1.04,0x11a995]]){
    shadow(g,x,.332,z,1.53*r,1.43*r,.53)
    pawn(g,c,x,.316,z,r)
  }
  const chat=group(p,.403,1.222,0)
  chat.rotation.z=.13
  round(chat,0xffbb24,0,0,0,1.22,.727,.361,.166)
  const arrow=mesh(chat,new T.ConeGeometry(.165,.366,3),0xffbb24,-.162,-.381,0)
  arrow.rotation.z=2.86
  for(let i=-1;i<=1;i++)ball(chat,forest,i*.294,0,.184,.079,.079,.044)
  sparkle(p,-1.334,.817,.12,.204,-.19)
  sparkle(p,1.372,.559,.237,.15,.08)
}

function trophy(p){
  const metal=paint(0xffab19,.255,.42)
  const g=group(p,.014,-1.419,0)
  g.rotation.set(.116,-.217,-.108,'YXZ')
  round(g,0x114d42,0,.122,0,1.38,.283,1,.099)
  round(g,gilt(),0,.277,0,1.257,.076,.908,.038)
  round(g,cream,0,.153,.497,.706,.161,.041,.018)
  for(let i=-1;i<=1;i++)ball(g,forest,i*.131,.159,.525,.033)
  const profile=[[0,.303],[.493,.303],[.508,.369],[.418,.44],[.241,.494],[.171,.572],[.17,.788],[.274,.838],[.277,.926],[.376,.962],[.559,1.08],[.729,1.296],[.845,1.613],[.903,2.19],[.868,2.242],[.78,2.207],[.771,2.009],[.712,1.647],[.603,1.424],[.428,1.223],[.29,1.158],[0,1.122]]
  mesh(g,new T.LatheGeometry(profile.map(([a,b])=>new T.Vector2(a,b)),64),metal)
  ring(g,gilt(),0,2.202,0,.87,.078)
  ring(g,gilt(),0,.884,0,.265,.056)
  for(const s of [-1,1]){
    arc(g,metal,[[.82*s,1.896,0],[1.309*s,2.022,0],[1.297*s,1.535,0],[1.034*s,1.245,0],[.574*s,1.155,0]],.104)
    sparkle(p,1.482*s,-.882*s,.225,.203,s*.189)
  }
  const coin=group(g,0,1.642,.84)
  coin.rotation.x=.164
  cylinder(coin,forest,0,0,0,.431,.431,.068).rotation.x=Math.PI/2
  const stamp=group(coin,0,0,.09)
  stamp.rotation.z=-.339
  round(stamp,cream,0,0,0,.483,.483,.116,.058)
  for(const i of [-1,0,1])ball(stamp,forest,.132*i,.132*i,.059,.046,.046,.023)
  sparkle(p,1.488,.77,.22,.155,.195)
}

export function cover(key){
  const renderer=new T.WebGLRenderer({alpha:true,antialias:true,preserveDrawingBuffer:true})
  renderer.toneMapping=T.NeutralToneMapping;renderer.toneMappingExposure=1.134
  renderer.setSize(864,736)
  renderer.setClearColor(0,0)
  const scene=new T.Scene(),world=group(scene),studio=lightStudio(scene,renderer,{intensity:.704})
  const camera=new T.PerspectiveCamera(24,864/736,.1,40)
  const [fn,r,y]={lobby:[lobby,8.326,.251],trophy:[trophy,8.844,.006],'cau-may':[bridge,9.052,.237],'dao-ngoc':[island,9.526,.368],'den-bien':[lighthouse,10.8,1.11],'co-tuong':[xiangqi,9.596,.006],chess:[chess,9.237,.046],sac:[colors,8.716,.025],ludo:[race,10.245,.145],pho:[town,9.442,.042]}[key]
  fn(world,shadows())
  camera.position.set(0,r*.31+y,r*.95);camera.lookAt(0,y,0)
  scene.traverse(o=>{if(o.isMesh&&!o.material.transparent)o.castShadow=o.receiveShadow=true})
  renderer.render(scene,camera)
  const result=renderer.domElement.toDataURL('image/webp',.916)
  releaseTree(scene);studio.dispose();renderer.dispose();renderer.forceContextLoss()
  return result
}
