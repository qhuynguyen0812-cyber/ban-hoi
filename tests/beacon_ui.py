"""Đèn Biển · chạy bằng hồ sơ thử riêng. Không ghi cookie hoặc liên kết mời."""
from contextlib import suppress
import sys
from playwright.sync_api import sync_playwright,expect
from touch import target,ART

def run(profile,engine,people=4):
    base=target(profile,engine)
    assert people in (2,4,6)
    out=ART/'den-bien'/(engine+'-'+str(people))
    out.mkdir(exist_ok=True,parents=True)
    reports=[]
    with sync_playwright() as w:
        mobile=engine=='webkit'
        b=w.webkit.launch() if mobile else w.chromium.launch(channel='chrome')
        p=b.new_page(is_mobile=mobile,has_touch=True,viewport={'width':390,'height':844} if mobile else {'width':1366,'height':870},
            color_scheme='dark' if mobile else 'light',locale='vi-VN',reduced_motion='reduce' if mobile else 'no-preference')
        p.set_default_timeout(14000)
        p.on('pageerror',lambda x:reports.append(str(x)[:100]))
        p.on('response',lambda r:reports.append(r.status) if r.status>=400 else None)
        def tap(css):
            node=p.locator(css).first
            node.tap() if mobile else node.click()
        def size(width,height):
            p.set_viewport_size(dict(width=width,height=height))
            p.evaluate("async()=>{await document.fonts.ready;await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))}")
            assert p.evaluate("document.documentElement.scrollWidth<=innerWidth+1"),width
        def snap(file,sel):
            p.locator(sel).first.screenshot(path=out/(file+'.png'),animations='disabled')
        try:
            p.goto(base)
            expect(p.locator('#home-games .box')).to_have_count(8)
            snap('home','#home-games')
            tap('.box[data-box=den-bien] h3 a')
            expect(p.locator('.detail-head h1')).to_have_text('Đèn Biển')
            snap('detail','.detail-head')
            tap('.detail-head [data-action=play-options]')
            expect(p.locator('[data-form=play-options] [name=game]:checked')).to_have_value('den-bien')
            expect(p.locator('#capacity select')).to_have_value('4')
            p.locator('#capacity select').select_option(str(people))
            snap('play-options','#modal')
            tap('[data-form=play-options] [type=submit]')
            p.wait_for_selector('.connection.ok')
            p.wait_for_selector('.be-card:enabled')
            expect(p.locator('.be-card')).to_have_count(4)
            expect(p.locator('.board-player')).to_have_count(people)
            expect(p.locator('.be-goal')).to_have_count(1)
            mid=p.locator('.board-label').get_attribute('data-match')
            print('Đã vào bàn',people,'người',engine,'#'+mid,flush=True)
            for width,height in ([(320,568),(360,800),(390,844),(568,320),(768,1024),(1024,768),(1180,820),(1366,870)] if not mobile else [(320,568),(844,390),(390,844)]):
                size(width,height)
                snap('board-'+str(width),'.play-panel')
                assert p.evaluate("""()=>[...document.querySelectorAll('.be-card,.be-scene,.be-goal,.be-instruction,.be-supply')].every(n=>n.clientWidth>=n.scrollWidth-1)"""),width
            tap('[data-card=watch]')
            if people>2:
                expect(p.locator('.be-targets button')).to_have_count(people-1)
                snap('guard','#modal')
                tap('[data-action=be-watch]')
            p.wait_for_selector('.board-label:not([data-version="0"])')
            p.reload()
            p.wait_for_selector('.connection.ok')
            expect(p.locator('.board-label')).to_have_attribute('data-match',mid)
            expect(p.locator('.be-report')).to_contain_text('Lật bài ngày 1',timeout=20000)
            snap('report','.play-panel')
            for i,k in enumerate(['oil','net','wreck','oil','net'],start=2):
                p.wait_for_selector('.board-label[data-version="'+str(people*(i-1))+'"]',timeout=20000)
                tap('.be-card[data-card='+k+']:enabled')
            p.wait_for_selector('#modal[open] .final-box',timeout=20000)
            expect(p.locator('#modal .be-results>div')).to_have_count(people)
            snap('final','#modal')
            tap('#modal .be-finale summary')
            expect(p.locator('#modal .be-report')).to_be_visible()
            tap('#modal .be-finale summary')
            tap('#modal [data-action=dismiss]')
            tap('a.last-game')
            p.wait_for_selector('.replay .be-board')
            expect(p.locator('.be-card:enabled')).to_have_count(0)
            snap('replay','.replay .play-panel')
            p.go_back()
            p.wait_for_selector('.waiting-panel')
            print('Đạt • úp 4 loại bài, tải lại, lật 6 ngày, kết quả, xem lại',flush=True)
        except Exception:
            p.screenshot(path=out/'failed.png')
            print('Giao diện',p.locator('body').inner_text()[:560],reports[:6])
            raise
        finally:
            with suppress(Exception):
                if p.locator('#modal[open]').count():p.keyboard.press('Escape')
                if p.locator('button[data-type=resign]').count():
                    tap('button[data-type=resign]')
                    tap('#confirm-ok')
                    p.wait_for_selector('#modal[open] .final-box',timeout=48000)
                    p.keyboard.press('Escape')
                if p.locator('[data-action=close-room]').count():
                    tap('[data-action=close-room]')
                    tap('#confirm-ok')
                    p.wait_for_selector('form.filters')
            b.close()
        assert not reports,reports
if __name__=='__main__':run(sys.argv[1],sys.argv[2],int(sys.argv[3]) if len(sys.argv)>3 else 4)
