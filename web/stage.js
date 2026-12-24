// Dùng chung cho OffscreenCanvas và canvas thường. DOM chỉ gửi thông số khung hình.
import {WebGLRenderer,PerspectiveCamera,Scene,SRGBColorSpace,NeutralToneMapping} from 'three'

export function createStage(canvas,setup,report){
  const lifetime=new AbortController()
  const {signal}=lifetime
  let renderer,camera,scene,content,error,lost=false,previous=0,view
  const onScreen=typeof document!=='undefined'
  // Trên trình duyệt thiếu OffscreenCanvas, nhường lượt cho sự kiện giữa các bước khởi tạo.
  const pause=()=>onScreen?new Promise(resolve=>setTimeout(resolve,0)):Promise.resolve()

  function release(){
    try{content?.dispose()}
    finally{
      renderer?.dispose()
      renderer=content=scene=camera=view=null
      previous=0
    }
  }
  function fail(){
    if(signal.aborted)return
    try{dispose()}finally{report('fallback')}
  }
  function dispose(){
    if(signal.aborted)return
    lifetime.abort()
    release()
  }
  async function init(){
    const context=canvas.getContext('webgl2',{alpha:true,antialias:true,premultipliedAlpha:true})
    if(!context)return fail()
    error=null
    renderer=new WebGLRenderer({canvas,context,alpha:true,antialias:true})
    renderer.outputColorSpace=SRGBColorSpace
    renderer.toneMapping=NeutralToneMapping
    renderer.toneMappingExposure=1.17
    renderer.setClearColor(0,0)
    renderer.debug.onShaderError=()=>{error=true}
    const current=renderer
    await pause()
    if(renderer!==current)return
    scene=new Scene()
    camera=new PerspectiveCamera(31,1,.05,100)
    content=setup({scene,camera,renderer})
    await pause()
    if(renderer!==current)return
    if(error)fail()
    else report('start')
  }
  function start(){
    if(signal.aborted)return
    lost=false
    init().catch(fail)
  }
  function frame(state){
    if(signal.aborted||lost||!content)return
    try{
      const {width,height,extra,dpr}=state
      if(view?.width!==width||view?.height!==height||view?.extra!==extra||view?.dpr!==dpr){
        renderer.setDrawingBufferSize(width,height+extra,dpr)
        camera.aspect=width/height
        camera.updateProjectionMatrix()
        view={width,height,extra,dpr}
      }
      const now=performance.now()
      const dt=previous?Math.min(.05,(now-previous)*.001):1/60
      const more=content.update(dt,state)
      previous=more?now:0
      renderer.render(scene,camera)
      if(error)return fail()
      if(!lost)report(more?'more':'idle')
    }catch{fail()}
  }
  canvas.addEventListener('webglcontextlost',event=>{
    event.preventDefault()
    lost=true
    // Giải phóng bộ đệm cũ trước khi trình duyệt cấp lại ngữ cảnh.
    try{release();report('lost')}catch{fail()}
  },{signal})
  canvas.addEventListener('webglcontextrestored',()=>{if(lost)start()},{signal})
  start()
  return {frame,dispose}
}

// Use only on subtrees wholly owned by this component. Dispose shared caches at their owner.
export function releaseTree(root){
  const resources=new Set();
  root.traverse(o=>{
    if(o.isInstancedMesh)resources.add(o);
    if(o.isSkinnedMesh&&o.skeleton)resources.add(o.skeleton);
    if(o.geometry)resources.add(o.geometry);
    for(const m of [o.material].flat().filter(Boolean)){
      resources.add(m);
      for(const v of Object.values(m))if(v?.isTexture)resources.add(v);
      for(const u of Object.values(m.uniforms||{}))if(u.value?.isTexture)resources.add(u.value);
    }
  });
  for(const resource of resources)resource.dispose();
  root.clear();
}
