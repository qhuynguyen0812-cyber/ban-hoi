"""Hủy tải trang sớm hoặc muộn trong lúc đợi đọc lại phòng sau lỗi mạng."""
import sys,time
from playwright.sync_api import sync_playwright,expect
from browser_log import Journal
from touch import target,ART

# Sau khi mất lượt đọc phòng đầu tiên, canh lần tải trang vào đúng lúc
# ứng dụng hẹn đọc lại. Không thay độ trễ, kết quả PHP hay callback của ứng dụng.
CLOCK="""room=>{
 const schedule=window.setTimeout
 const start=performance.now()
 window.attemptTrace=[]
 const mark=step=>attemptTrace.push([step,Math.round(performance.now()-start)])
 addEventListener('beforeunload',()=>{
    mark('leaving')
    requestAnimationFrame(()=>mark('frame'))
 },{once:true})
 addEventListener('reads-resumed',()=>mark('resume'),{once:true})
 window.setTimeout=function(fn,ms,...args){
   if(ms!==100)return schedule.call(this,fn,ms,...args)
   window.setTimeout=schedule
   mark('wait')
   const id=schedule.call(this,()=>{mark('retry');fn(...args)},ms)
   location.reload()
   return id
 }
 location.hash='#room/'+room
}"""

def run(profile,engine):
    base=target(profile,engine)
    with sync_playwright() as pw:
        br=pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(channel='chrome')
        p=br.new_page(locale='vi-VN',viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
        p.set_default_timeout(14000)
        log=Journal(ART/f'navigation-retry-{engine}.json',profile,engine,br.version)
        log.watch(p,'chess',base)
        moves=[]
        p.on('request',lambda r:moves.append(1) if r.url==base+'api.php?op=play' and r.method=='POST' else None)
        try:
            p.goto(base)
            p.locator('#home-games button[data-game=chess]').tap()
            p.locator('[data-form=play-options] [type=submit]').tap()
            p.wait_for_selector('.connection.ok')
            p.wait_for_selector('.turn-label.mine')
            room=p.url.split('/')[-1]
            match=p.locator('.board-label').get_attribute('data-match')
            assert room.isdigit() and match.isdigit()
            for delay in (0,300):
                log.step='cancel-early' if not delay else 'cancel-late'
                p.goto(base+'#rooms')
                p.wait_for_selector('form.filters')
                p.wait_for_timeout(220)
                started=p.evaluate('performance.timeOrigin')
                def stop(r):
                    assert r.request.is_navigation_request()
                    if delay:time.sleep(delay/1000)
                    r.abort('aborted')
                p.route(base,stop,times=1)
                p.route('**/api.php?op=room&*',lambda r:r.abort('connectionreset'),times=1)
                with p.expect_event('requestfailed',predicate=lambda q:q.is_navigation_request(),timeout=7000):
                    p.evaluate(CLOCK,room)
                until=time.monotonic()+4
                while not p.evaluate("""()=>['retry','frame'].every(n=>attemptTrace.some(x=>x[0]===n))""") and time.monotonic()<until:
                    p.wait_for_timeout(25)
                timeline=p.evaluate('attemptTrace')
                labels=[s[0] for s in timeline]
                assert started==p.evaluate('performance.timeOrigin') and labels[:2]==['wait','leaving']
                if not delay:assert labels.index('frame')<labels.index('retry'),timeline
                restored=p.locator('.board-label[data-version="0"]')
                until=time.monotonic()+3
                while not restored.count() and time.monotonic()<until:p.wait_for_timeout(50)
                ok=bool(restored.count() and restored.get_attribute('data-match')==match)
                if not ok:log.issue('not-restored')
                if p.locator('.notice.bad').count():log.issue('notice')
                assert not moves
                log.data['checks'].append(dict(step=log.step,sameMatch=ok,sameDocument=True,
                                             events=timeline,posts=len(moves)))
                log.save()
                print(engine,log.step,ok,timeline,flush=True)
                if not ok:p.reload()
                p.wait_for_selector('.turn-label.mine')
                expect(restored).to_have_attribute('data-match',match)
            log.step='close'
            p.locator('button[data-type=resign]').tap()
            p.locator('#confirm-ok').tap()
            p.wait_for_selector('#modal[open] .final-box')
            p.locator('#modal[open] [data-action=dismiss]').first.tap()
            p.locator('.waiting-panel [data-action=close-room]').tap()
            p.locator('#confirm-ok').tap()
            p.wait_for_url('**/#rooms')
            p.wait_for_selector('form.filters')
            assert len(moves)==1
            log.data['checks'].append(dict(step='close',posts=len(moves),closed=True))
        except Exception as exc:
            log.issue('test',name=type(exc).__name__)
            raise
        finally:br.close()
        log.finish()

if __name__=='__main__':run(sys.argv[1],sys.argv[2])
