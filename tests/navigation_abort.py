"""Chặn đọc khi trình duyệt không cung cấp lý do hủy. Chỉ chạy trên QA hoặc trial."""
from playwright.sync_api import sync_playwright
from browser_log import Journal
from touch import ART,target
import sys

TEST="""async()=>{
 const {get}=await import('./assets/ui.js')
 const proto=AbortSignal.prototype,desc=Object.getOwnPropertyDescriptor(proto,'reason')
 const original=window.fetch
 let sent=0
 const label=promise=>promise.then(()=>'ok',e=>e?.name||'missing')
 const transition=event=>dispatchEvent(new PageTransitionEvent(event,{persisted:true}))
 try{
   Object.defineProperty(proto,'reason',{configurable:true,get(){return undefined}})
   window.fetch=function(input,options){
      if(options?.method==='GET')sent++
      return original.apply(this,arguments)
   }
   const started=label(get('games'))
   transition('pagehide')
   const earlier=sent
   const inFlight=await started
   const afterHide=await label(get('games'))
   const late=sent-earlier
   transition('pageshow')
   const restored=await label(get('games'))
   return {inFlight,afterHide,late,restored}
 }finally{
   window.fetch=original
   if(desc)Object.defineProperty(proto,'reason',desc)
   else delete proto.reason
 }
}"""

def run(profile,engine):
    base=target(profile,engine)
    with sync_playwright() as pw:
        br=pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(channel='chrome')
        log=Journal(ART/f'navigation-abort-{engine}.json',profile,engine,br.version)
        try:
            p=br.new_page(locale='vi-VN',viewport={'width':375,'height':679})
            log.watch(p,None,base)
            p.goto(base)
            p.wait_for_selector('#home-games .game-card')
            log.step='missing-abort-reason'
            result=p.evaluate(TEST)
            log.data['checks'].append(result)
            print(engine,br.version,result,flush=True)
            if result!=dict(inFlight='AbortError',afterHide='AbortError',late=0,restored='ok'):
                log.issue('invalid-abort')
        finally:br.close()
        log.finish()

if __name__=='__main__':run(sys.argv[1],sys.argv[2])
