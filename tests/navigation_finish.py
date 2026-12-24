"""Hủy lần tải thay thế khi kết quả đã tới, nhưng phần tổng kết vẫn chưa trả về."""
import sys,time
from playwright.sync_api import sync_playwright,expect
from browser_log import Journal
from touch import ART,target
from navigation_return import interrupt,cancel,release

def run(engine):
    from multiplayer import action,click,fill,submitted,ready,move,end_dialog
    base=target('qa',engine)
    with sync_playwright() as pw:
        br=pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(channel='chrome')
        log=Journal(ART/f'navigation-finish-{engine}.json','qa',engine,br.version)
        a=br.new_page(locale='vi-VN',viewport={'width':390,'height':844})
        b=br.new_page(locale='vi-VN',viewport={'width':1280,'height':800})
        moves=[]
        for p in (a,b):
            log.watch(p,'chess',base)
            p.set_default_timeout(13000)
            p.on('request',lambda r:moves.append(1) if r.method=='POST' and r.url==base+'api.php?op=play' else None)
        try:
            log.step='join'
            a.goto(base)
            click(a,'#home-games [data-game=chess]')
            click(a,'[name=mode][value=quick]')
            submitted(a,'play-options')
            a.wait_for_selector('.waiting-panel')
            code=a.locator('.code').inner_text().strip()
            b.goto(base+'#rooms')
            action(b,'code')
            fill(b,'code',code)
            submitted(b,'join')
            ready(a,b)
            for p in (a,b):p.wait_for_selector('.connection.ok')
            match=a.locator('.board-label').get_attribute('data-match')
            move(a,'e2e4')
            b.wait_for_selector('.board-label[data-version="1"]')
            log.step='pending-summary'
            held=[]
            a.route('**/api.php?op=summary&*',lambda r:held.append(r),times=1)
            a.evaluate("""()=>{
              window.boxes=0
              new MutationObserver(list=>{
                for(const e of list)if(e.target.open)boxes++
              }).observe(document.querySelector('#modal'),{attributes:true,attributeFilter:['open']})
            }""")
            click(b,'[data-type=resign]')
            with a.expect_request('**/api.php?op=summary&*'):
                click(b,'#confirm-ok')
            end_dialog(b)
            assert len(held)==1
            # Lượt đọc bàn định kỳ có thể cập nhật phòng chờ trước phần tổng kết.
            a.wait_for_selector('.waiting-panel',timeout=12000)
            assert not a.locator('#modal[open] .final-box').count()
            log.step='cancel-summary'
            pending,old=interrupt(a,base)
            a.wait_for_timeout(160)
            cancel(a,pending,old)
            release(held[0])
            until=time.monotonic()+4
            while not a.locator('#modal[open] .final-box').count() and time.monotonic()<until:
                a.wait_for_timeout(40)
            boxes=a.evaluate('window.boxes')
            shown=bool(a.locator('#modal[open] .final-box').count())
            if not shown or boxes!=1:log.issue('missing-result',boxes=boxes)
            if shown:end_dialog(a)
            expect(a.locator('a.last-game')).to_have_attribute('href','#replay/'+match)
            replay=a.request.get(base+'api.php?op=replay&id='+match+'&seq=2').json()['data']
            assert replay['version']==len(replay['log'])==len(moves)==2
            assert [p['outcome'] for p in replay['people']]==['win','loss']
            a.evaluate("window.dispatchEvent(new Event('online'))")
            a.wait_for_timeout(450)
            assert a.evaluate('window.boxes')==boxes and not a.locator('.notice.bad').count()
            action(a,'close-room')
            click(a,'#confirm-ok')
            for p in (a,b):p.wait_for_url('**/#rooms')
            log.data['checks'].append(dict(step=log.step,posts=len(moves),replay=2,shown=shown,
                                         boxes=boxes,outcomes=['win','loss'],closed=True))
            print(engine,log.data['checks'],flush=True)
        except Exception as exc:
            log.issue('test',name=type(exc).__name__)
            raise
        finally:br.close()
        log.finish()

if __name__=='__main__':run(sys.argv[1])
