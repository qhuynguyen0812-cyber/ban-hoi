// Local procedural studio for a small object near the origin, without an HDR download.
import {PCFShadowMap,Scene,Mesh,MeshBasicMaterial,DoubleSide,PlaneGeometry,Color,PMREMGenerator,DirectionalLight} from 'three';
export function lightStudio(scene,renderer,{intensity=1,exposureCards=1}={}){
  let target;
  const initial=scene.environment,baseIntensity=scene.environmentIntensity;
  const lights=[];
  function light(x,y,z,color,power){
    const l=new DirectionalLight(color,power);
    l.position.set(x,y,z);lights.push(l);scene.add(l);
  }
  light(-5,8,4.5,0xfff1db,2.47);
  light(3.6,4,-4,0xffe6c7,3.35);
  light(3,1,6,0xbfe3fe,.33);
  light(-4,1,-4,0xffe1a7,1.86);
  const key=lights[0];
  key.castShadow=true;
  key.shadow.mapSize.set(1024,1024);
  key.shadow.radius=4;
  key.shadow.bias=-.00045;
  key.shadow.normalBias=.012;
  Object.assign(key.shadow.camera,{left:-4.8,right:4.8,bottom:-4,top:4,near:1,far:23});
  key.shadow.camera.updateProjectionMatrix();
  renderer.shadowMap.enabled=true;
  renderer.shadowMap.type=PCFShadowMap;
  function restore(){
    target?.dispose();
    const room=new Scene(),panels=[],pg=new PlaneGeometry(1,1);
    room.background=new Color(.065,.07,.078);
    function panel(x,y,z,w,h,gain,tint=0xffffff,twist=0){
      const paint=new MeshBasicMaterial({color:new Color(tint).multiplyScalar(gain*exposureCards),side:DoubleSide,toneMapped:false});
      panels.push(paint);
      const p=new Mesh(pg,paint);p.position.set(x,y,z);p.lookAt(0,0,0);
      p.rotateZ(twist);p.scale.set(w,h,1);room.add(p);
    }
    panel(-4,5,3,6,4,5,0xfff6ed,.15);
    panel(3,5,-3,5,3,4.8,0xfffdfa);
    panel(5,1,2,1.1,6,4.2,0xd5e5ff);
    panel(-5,.2,-3,1.4,5.4,3.1);
    panel(.15,-4.8,1.9,7,5,.57,0xeee9df);
    panel(-.8,.75,5,4.8,.5,1.7,0xffffff,-.06);
    panel(-4,-.89,2,4,3.0,1.85,0xeaeefc,-.24);
    panel(-3.1,-3.7,1.4,5,1.05,3.87,0xfff3df,-.19);
    const pmrem=new PMREMGenerator(renderer);
    try{
      target=pmrem.fromScene(room,.025,.15,30,{size:128});
      scene.environment=target.texture;scene.environmentIntensity=intensity;
    }finally{pmrem.dispose();pg.dispose();panels.forEach(m=>m.dispose())}
  }
  restore();
  return {restore,dispose(){
    if(scene.environment===target?.texture){
      scene.environment=initial;scene.environmentIntensity=baseIntensity;
    }
    target?.dispose();lights.forEach(l=>{l.removeFromParent();l.dispose()});
  }};
}
