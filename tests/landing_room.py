"""Thử hai phiên khách riêng, sảnh cập nhật trực tiếp và đóng phòng của chính bài thử."""
from contextlib import suppress
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from touch import target
import sys

def run(profile='trial'):
    base=target(profile,'chrome')
    errors=[]
    def step(page,name):
        page.locator(f'[data-action="{name}"]:visible').first.click()
    def confirm(page,name):
        step(page,name)
        page.locator('#confirm-ok').click()
        page.wait_for_selector('form.filters')
    def response(res):
        if res.status>=400:
            errors.append([parse_qs(urlsplit(res.url).query).get('op',['asset'])[0],res.status])
    with sync_playwright() as pw:
        b=pw.chromium.launch(channel='chrome')
        w=pw.webkit.launch()
        host=b.new_page(locale='vi-VN',viewport=dict(width=1366,height=768))
        guest=w.new_page(locale='vi-VN',viewport=dict(width=390,height=844),is_mobile=True,has_touch=True)
        try:
            for p in [host,guest]:
                p.on('response',response)
                p.on('pageerror',lambda e:errors.append(type(e).__name__))
                p.set_default_timeout(14500)
                p.goto(base)
                p.wait_for_selector('.shelf .box:nth-child(6)')
                p.wait_for_function("async()=>(await import('./assets/ui.js')).state.live")
            box=guest.locator('#home-games [data-box=chess]')
            before=box.locator('.meta a').inner_text().strip()
            assert before.startswith('0 '),'Chỉ thử ghép khi không có bàn cờ vua mở trên hồ sơ thử.'
            guest.locator('#home-filter [data-game=chess]').click()
            expect(guest.locator('#home-filter [data-game=chess]')).to_have_attribute('aria-pressed','true')
            focus=box.locator('.box-start')
            focus.focus()
            guest.evaluate("window.held=document.activeElement")
            host.locator('.box-start[data-game=chess]').click()
            host.locator('label').filter(has_text='Ghép nhanh').first.click()
            host.locator('[data-form=play-options] [type=submit]').click()
            host.wait_for_selector('.waiting-panel')
            code=host.locator('.code').inner_text().strip()
            assert len(code)==6 and code.isdigit()
            guest.wait_for_function("""()=>document.querySelector('[data-box=chess] .meta a')?.textContent.trim().startsWith('1 ')""",timeout=9000)
            assert guest.evaluate('document.activeElement===held && held.isConnected')
            assert guest.locator('#home-filter [data-game=chess].selected').count()==1
            guest.wait_for_selector('#home-rooms .room-line')
            print('Đạt · Socket cập nhật số phòng, giữ nút đang chọn và bộ lọc',flush=True)
            guest.locator('.hero .ghost').click()
            guest.locator('[data-form=join] input[name=code]').fill(code)
            guest.locator('[data-form=join] [type=submit]').click()
            guest.wait_for_selector('.waiting-panel')
            guest.locator('[name=body]').fill('Chào bàn thử')
            guest.locator('.message-form button').click()
            host.wait_for_selector('#messages .msg:not(.own) p')
            assert 'Chào bàn thử' in host.locator('#messages').inner_text()
            step(guest,'ready')
            step(host,'start')
            for p in (host,guest):
                p.wait_for_selector('.chess-board')
                p.wait_for_selector('.connection.ok')
            for p,move in [(host,'f2f3'),(guest,'e7e5'),(host,'g2g4'),(guest,'d8h4')]:
                p.wait_for_selector('.turn-label.mine')
                p.locator('[data-square="'+move[:2]+'"]').click()
                p.locator('.legal[data-square="'+move[2:]+'"]').click()
            for p in (host,guest):
                p.wait_for_selector('#modal .final-box')
                assert 'Chiếu hết' in p.locator('#modal .final-box').inner_text()
                p.keyboard.press('Escape')
                p.wait_for_selector('.waiting-panel')
            print('Đạt · hai khách dùng mã phòng, nhắn tin và cùng thấy chiếu hết',flush=True)
            confirm(guest,'leave')
            confirm(host,'close-room')
            for p in (host,guest):
                assert p.context.request.get(base+'api.php?op=pulse').json()['data']['room'] is None
            assert not errors,errors
            print('Đạt · rời và đóng phòng, không có lỗi HTTP',flush=True)
        finally:
            for p,action in [(guest,'leave'),(host,'close-room')]:
                with suppress(Exception):
                    if not '#room/' in p.url: continue
                    if p.locator('#modal[open]').count():p.keyboard.press('Escape')
                    if p.locator('[data-type=resign]:enabled').count():
                        p.locator('[data-type=resign]').click()
                        p.locator('#confirm-ok').click()
                        p.wait_for_selector('#modal .final-box')
                        p.keyboard.press('Escape')
                    if p.locator('[data-action="'+action+'"]').count():confirm(p,action)
            w.close()
            b.close()
if __name__=='__main__':run(sys.argv[1] if len(sys.argv)>1 else 'trial')
