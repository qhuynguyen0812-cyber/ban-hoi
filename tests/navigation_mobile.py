"""Kiểm tra chuỗi tín hiệu đo trên Safari iPhone. Đây là mô phỏng, chỉ đọc hồ sơ QA/trial."""
from playwright.sync_api import sync_playwright
from touch import ART,target
from browser_log import Journal
import sys

# Tái hiện riêng thứ tự sự kiện. Dùng GET công khai, không tạo tài khoản hoặc phòng.
# Mỗi lần chặn đều đối chiếu với yêu cầu thật ở trạng thái đang hoạt động.
SCRIPT="""async()=>{
 const {get}=await import('./assets/ui.js')
 const nav=window.navigation
 const step=()=>new Promise(resolve=>requestAnimationFrame(resolve))
 let total=0,reopened=0
 const original=window.fetch
 const counted=(src,options)=>{
   if(options?.method==='GET'&&/op=games|op=home/.test(src))total++
   return original(src,options)
 }
 const resume=()=>reopened++
 const call=async()=>{
   try{await get('games');return 'ok'}catch(e){return e.name}
 }
 const go=(same=false,download=null,cancel=false)=>{
   const e=new Event('navigate',{cancelable:true})
   Object.defineProperties(e,{destination:{value:{sameDocument:same}},downloadRequest:{value:download},navigationType:{value:same?'push':'reload'}})
   if(cancel)e.preventDefault()
   nav.dispatchEvent(e)
 }
 window.fetch=counted
 window.addEventListener('reads-resumed',resume)
 try{
   const results={}
   go(true);results.hash=await call()
   go(false,'rules.pdf');results.download=await call()
   go(false,null,true);results.prevented=await call()
   results.before=total
   go()
   results.start=await call()
   await step()
   results.frame=await call()
   results.departing=total-results.before
   // Trên iPhone, khung đầu vẫn có thể xuất hiện. Khi hủy tải, khung sau mới trở lại.
   await step()
   results.after=await call()
   results.resumed=reopened
   go();await step()
   window.dispatchEvent(new PageTransitionEvent('pagehide',{persisted:true}))
   await step();await step()
   results.hidden=await call()
   window.dispatchEvent(new PageTransitionEvent('pageshow',{persisted:true}))
   results.restored=await call()
   go();await step();go();await step()
   results.overlap=await call()
   await step()
   results.last=await call()
   return results
 } finally{
   window.fetch=original
   window.removeEventListener('reads-resumed',resume)
 }
}"""

def test(profile,engine):
    base=target(profile,engine)
    with sync_playwright() as pw:
        br=pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(channel='chrome')
        log=Journal(ART/f'navigation-mobile-{engine}.json',profile,engine,br.version)
        try:
            p=br.new_page(viewport={'width':375,'height':679},locale='vi-VN',has_touch=True,is_mobile=True)
            log.watch(p,None,base)
            p.add_init_script("if(!window.navigation) Object.defineProperty(window,'navigation',{value:new EventTarget()})")
            p.goto(base)
            p.wait_for_selector('#home-games .game-card')
            log.step='navigate-only'
            data=p.evaluate(SCRIPT)
            log.data['checks'].append(data)
            log.save()
            print(engine,br.version,data,flush=True)
            for key in ['hash','download','prevented','after','restored','last']:
                if data[key]!='ok':log.issue('stuck',phase=key)
            for key in ['start','frame','hidden','overlap']:
                if data[key]!='AbortError':log.issue('late-read',phase=key)
            if data['before']!=3 or data['departing']!=0 or data['resumed']!=1:log.issue('count')
        finally:
            br.close()
        log.finish()

if __name__=='__main__':test(sys.argv[1],sys.argv[2])
