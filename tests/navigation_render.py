"""Safari iPhone có thể tải lại từ trình duyệt mà chỉ phát pagehide lúc rời tài liệu.
Mô phỏng chuỗi khung hình, không dùng dữ liệu người chơi hay thay mã ứng dụng.
"""
from playwright.sync_api import sync_playwright
from browser_log import Journal
from touch import ART,target
import sys

IOS="""(()=>{
 if(!navigator.maxTouchPoints)Object.defineProperty(navigator,'maxTouchPoints',{value:5})
 const supports=CSS.supports.bind(CSS)
 CSS.supports=(...a)=>a[0]==='-webkit-touch-callout'&&a[1]==='none'||supports(...a)
})()"""
SCRIPT="""async()=>{
 const {get}=await import('./assets/ui.js')
 const orig=window.fetch,raf=window.requestAnimationFrame,caf=window.cancelAnimationFrame
 const pending=new Map()
 let id=0,sent=0
 const draws=async()=>{
   const batch=[...pending.values()]
   pending.clear()
   for(const fn of batch)fn(performance.now())
   await new Promise(r=>setTimeout(r,10))
 }
 const record={},call=()=>get('games').then(()=> 'ok',e=>e.name)
 try{
   window.fetch=function(src,opts){
     if(opts?.method==='GET'&&src.includes('op=games'))sent++
     return orig.apply(this,arguments)
   }
   window.requestAnimationFrame=fn=>{pending.set(++id,fn);return id}
   window.cancelAnimationFrame=n=>pending.delete(n)
   const a=call()
   await draws()
   record.afterOne=sent
   await new Promise(r=>setTimeout(r,160))
   record.during=sent
   await draws()
   record.cancel=await a
   record.sent=sent
   const b=call()
   await draws()
   window.dispatchEvent(new PageTransitionEvent('pagehide',{persisted:true}))
   record.leaving=await b
   await draws()
   record.hidden=sent
   window.dispatchEvent(new PageTransitionEvent('pageshow',{persisted:true}))
   const c=call()
   await draws();await draws()
   record.back=await c
   record.total=sent
   return record
 }finally{
   window.fetch=orig
   window.requestAnimationFrame=raf
   window.cancelAnimationFrame=caf
   for(const fn of pending.values())raf(fn)
 }
}"""

def run(profile,engine):
    base=target(profile,engine)
    with sync_playwright() as pw:
        br=pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(channel='chrome')
        log=Journal(ART/f'navigation-render-{engine}.json',profile,engine,br.version)
        try:
            page=br.new_page(locale='vi-VN',viewport={'width':375,'height':679},is_mobile=True,has_touch=True)
            page.add_init_script(IOS)
            log.watch(page,None,base)
            page.goto(base)
            page.wait_for_selector('#home-games .game-card')
            assert page.evaluate("navigator.maxTouchPoints>0&&CSS.supports('-webkit-touch-callout','none')")
            log.step='external-reload'
            result=page.evaluate(SCRIPT)
            log.data['checks'].append(result)
            print(engine,br.version,result,flush=True)
            if result!=dict(afterOne=0,during=0,cancel='ok',sent=1,leaving='AbortError',hidden=1,back='ok',total=2):
                log.issue('late-or-stuck')
        finally:br.close()
        log.finish()

if __name__=='__main__':run(sys.argv[1],sys.argv[2])
