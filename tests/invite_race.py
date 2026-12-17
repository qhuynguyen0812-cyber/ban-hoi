"""Giữ đúng vai trò khi số ghế thay đổi trong lúc cửa sổ mời đang mở."""
import json, secrets, sys
from layout import ART, URL, launch, sync_playwright
from multiplayer import action, click, fill, login, submitted
from playwright.sync_api import expect

def run(engine):
    if not __debug__:raise SystemExit('Cần bật assert.')
    errors=[]
    def create_link(p):
        with p.expect_response(lambda r:'op=invite' in r.url and r.request.method=='POST') as call:
            action(p,'invite-link')
        response=call.value
        if response.status==409:
            expect(p.locator('#modal .form-error')).to_contain_text('Mời xem')
            assert p.locator('#modal input[name=url]').count()==0
            return response.status,None
        assert response.status==200,response.status
        return response.status,p.locator('#modal input[name=url]').input_value()
    with sync_playwright() as pw:
        browser=launch(pw,engine)
        a,b=[browser.new_page(viewport={'width':w,'height':830},locale='vi-VN') for w in (1366,375)]
        for p in (a,b):
            p.set_default_timeout(9000)
            p.on('pageerror',lambda e:errors.append(type(e).__name__))
        try:
            login(a,'moi'+secrets.token_hex(5),secrets.token_hex(12),True)
            action(a,'create')
            fill(a,'name','Thử quyền vào phòng')
            a.locator('#modal [name=game]').select_option('chess')
            a.locator('#modal [name=access]').select_option('invite')
            fill(a,'pin',f'{secrets.randbelow(1000000):06d}')
            submitted(a,'room-options')
            a.wait_for_selector('.waiting-panel')
            code=a.locator('.code').inner_text().strip()
            base=URL+'?room='+code+'#invite/'+code+'/'
            action(a,'invite')
            _,url=create_link(a)
            assert url.startswith(base) and '/watch/' not in url
            a.keyboard.press('Escape')
            b.goto(url)
            fill(b,'name','Bình Minh')
            action(a,'invite')
            expect(a.locator('#dialog-title')).to_have_text('Mời bạn vào bàn')
            submitted(b,'join')
            b.wait_for_selector('[data-action=ready]')
            expect(a.locator('.seat.vacant')).to_have_count(0)
            full,_=create_link(a)
            print('Mời người chơi nhưng ghế cuối vừa có người, HTTP',full,flush=True)
            a.keyboard.press('Escape')
            action(a,'invite')
            expect(a.locator('#dialog-title')).to_have_text('Mời bạn xem bàn')
            action(b,'leave')
            click(b,'#confirm-ok')
            b.wait_for_url('**/#rooms')
            expect(a.locator('.seat.vacant')).to_have_count(1)
            freed,viewer=create_link(a)
            only=bool(viewer and viewer.startswith(base+'watch/'))
            print('Mời xem nhưng ghế cuối vừa trống, vé còn là vé xem',only,flush=True)
            a.keyboard.press('Escape')
            assert (full,freed,only)==(409,200,True),(full,freed,only)
            b.goto(viewer)
            expect(b.locator('[data-form=join] [type=submit]')).to_contain_text('Vào xem')
            submitted(b,'join')
            expect(b.locator('.waiting-panel')).to_contain_text('Bạn sẽ thấy bàn')
            expect(b.locator('[data-action=ready]')).to_have_count(0)
            expect(a.locator('.seat.vacant')).to_have_count(1)
            assert not errors,errors
            evidence=dict(engine=engine,version=browser.version,full=full,freed=freed,onlyWatch=only,empty=1,issues=errors)
            (ART/f'invite-race-{engine}.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
            print('Đạt',engine,'· phòng riêng giữ ghế trống sau khi khách nhận vé xem.',flush=True)
        finally:
            if a.locator('.waiting-panel [data-action=close-room]').count():
                if a.locator('#modal[open]').count():a.keyboard.press('Escape')
                action(a,'close-room')
                click(a,'#confirm-ok')
                a.wait_for_url('**/#rooms')
            browser.close()
if __name__=='__main__':run(sys.argv[1] if len(sys.argv)>1 else 'chrome')
