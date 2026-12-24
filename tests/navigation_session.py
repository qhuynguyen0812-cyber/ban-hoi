"""Hủy tải trang khi phiên đã gia hạn nhưng dữ liệu khởi động mới chưa trở về."""
import hashlib,sys,time
from playwright.sync_api import sync_playwright,expect
from browser_log import Journal
from touch import ART,target
from navigation_return import interrupt,cancel,release

def run(profile,engine):
    base=target(profile,engine)
    with sync_playwright() as pw:
        br=pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(channel='chrome')
        log=Journal(ART/f'navigation-session-{engine}.json',profile,engine,br.version)
        p=br.new_page(locale='vi-VN',viewport={'width':390,'height':844})
        p.set_default_timeout(12000)
        log.watch(p,'chess',base)
        refresh=[]
        moves=[]
        held=[]
        def response(r):
            if r.url==base+'api.php?op=refresh':refresh.append(r.status)
            if r.url==base+'api.php?op=play':moves.append(r.status)
        def hold(r):
            if refresh and not held:held.append(r)
            else:r.continue_()
        p.on('response',response)
        try:
            p.goto(base)
            p.locator('#home-games button[data-game=chess]').click()
            p.locator('[data-form=play-options] [type=submit]').click()
            p.wait_for_selector('.connection.ok')
            p.wait_for_selector('.turn-label.mine')
            match=p.locator('.board-label').get_attribute('data-match')
            room=p.url
            p.goto('about:blank')
            # Chỉ bỏ cookie truy cập của trình duyệt thử, giữ lại phiên gia hạn.
            name='bh_'+hashlib.sha256(base.rstrip('/').encode()).hexdigest()[:10]+'_access'
            p.context.add_cookies([dict(name=name,url=base,value='',expires=int(time.time())-1,httpOnly=True)])
            log.step='cancel-after-renewal'
            p.route('**/api.php?op=boot*',hold)
            p.goto(room)
            until=time.monotonic()+8
            while not held and time.monotonic()<until:p.wait_for_timeout(25)
            assert refresh==[200] and len(held)==1
            pending,old=interrupt(p,base)
            p.wait_for_timeout(180)
            cancel(p,pending,old)
            release(held[0])
            until=time.monotonic()+4
            while not p.locator('.board-label').count() and time.monotonic()<until:p.wait_for_timeout(40)
            ok=bool(p.locator('.board-label').count() and p.locator('.board-label').get_attribute('data-match')==match)
            if not ok:log.issue('lost-session')
            if p.locator('.notice.bad').count():log.issue('notice')
            assert refresh==[200] and not moves
            log.data['checks'].append(dict(step=log.step,refresh=refresh,sameMatch=ok,sameDocument=True,posts=0))
            log.save()
            print(engine,log.data['checks'],flush=True)
            if not ok:p.reload()
            p.wait_for_selector('.turn-label.mine')
            expect(p.locator('.board-label')).to_have_attribute('data-match',match)
            log.step='close'
            p.locator('[data-type=resign]').click()
            p.locator('#confirm-ok').click()
            p.wait_for_selector('#modal[open] .final-box')
            p.locator('#modal[open] [data-action=dismiss]').first.click()
            p.locator('.waiting-panel [data-action=close-room]').click()
            p.locator('#confirm-ok').click()
            p.wait_for_url('**/#rooms')
            p.wait_for_selector('form.filters')
            assert moves==[200] and refresh==[200]
            log.data['checks'].append(dict(step=log.step,posts=len(moves),closed=True))
        except Exception as exc:
            log.issue('test',name=type(exc).__name__)
            raise
        finally:br.close()
        log.finish()

if __name__=='__main__':run(sys.argv[1],sys.argv[2])
