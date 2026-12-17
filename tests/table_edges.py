"""Phòng có ghế trống xen giữa, lời mời xem, giao diện hẹp và trạng thái cập nhật."""
from layout import ART, URL, launch, sync_playwright, view
from multiplayer import action, click, submitted, fill
from playwright.sync_api import expect
import json,sys

def run(engine):
    issues=[]
    checks=[]
    def check(ok,label):
        print('Đạt' if ok else 'Lỗi', label, flush=True)
        (checks if ok else issues).append(label)
    with sync_playwright() as pw:
        br=launch(pw,engine)
        def page(w,h):
            p=br.new_page(viewport={'width':w,'height':h},locale='vi-VN',has_touch=w<500)
            p.set_default_timeout(7500)
            p.on('pageerror',lambda e:issues.append(str(e)))
            p.on('response',lambda r:issues.append('HTTP '+str(r.status)) if r.status>=400 and not (r.status in (403,404) and 'op=room&' in r.url) else None)
            return p
        a=page(1366,768)
        b=page(320,568)
        w=page(375,667)
        try:
            a.goto(URL)
            click(a,'#home-games [data-game="sac"]')
            click(a,'[name=mode][value=quick]')
            a.locator('#modal select[name=capacity]').select_option('4')
            fill(a,'name','Minh' * 8)
            submitted(a,'play-options')
            a.wait_for_selector('.waiting-panel')
            def invite(p):
                action(a,'invite')
                action(a,'invite-link')
                href=a.locator('#modal input[name=url]').input_value()
                assert href.startswith(URL+'?room=')
                a.keyboard.press('Escape')
                p.goto(href)
                p.wait_for_selector('[data-form=join]')
            invite(b)
            check(not b.locator('[name=watch]').is_checked(),'Mời người chơi vào bàn đang chờ')
            fill(b,'name','Nắng' * 8)
            submitted(b,'join')
            b.wait_for_selector('[data-action=ready]')
            expect(a.locator('.seat.vacant')).to_have_count(2)
            a.locator('.seat').nth(3).locator('[data-action=bot]').click()
            expect(a.locator('.seat.vacant')).to_have_count(1)
            check(a.locator('.seat').nth(3).locator('[data-action=kick]').count()==1,'Bấm ghế 4 thì máy ngồi đúng ghế 4, để trống ghế 3')
            info=view(b,'.waiting-panel',320,568,name='edges-'+engine+'-lobby')
            check(not any(info.values()),'Phòng chờ với hai tên dài ở 320 px')
            check(b.locator('.chat>.line').evaluate('el=>el.offsetHeight<=56'),'Tiêu đề chat và nút về bàn ở cùng một dòng trên màn 320 px')
            action(b,'ready')
            expect(a.locator('[data-action=start]')).to_be_enabled()
            action(a,'start')
            for p in (a,b):p.wait_for_selector('.play-panel.sac')
            invite(w)
            check(w.locator('[name=watch][type=hidden][value="1"]').count()==1,'Lời mời trong ván chỉ cho phép xem')
            expect(w.locator('[data-form=join] [type=submit]')).to_contain_text('Vào xem')
            submitted(w,'join')
            w.wait_for_selector('.play-panel.sac')
            check(w.locator('.hand,.message-form,.playable,[data-type=resign]').count()==0,'Khán giả không thấy bài, không điều khiển hay nhắn gợi ý')
            for width,height in [(320,568),(360,640),(390,844),(568,320),(768,1024),(820,390),(1024,768),(1366,768)]:
                v=view(b,'.play-panel.sac',width,height,name='edges-'+engine+'-play' if width==320 else None)
                over=b.evaluate("""()=>[...document.querySelectorAll('.turn-clock,.board-label,.player-strip,.play-panel,.table-heading,.table-controls,.turn-label,.hand-head')].filter(x=>x.scrollWidth>x.clientWidth+1 || (x.scrollHeight>x.clientHeight+2 && getComputedStyle(x).overflowY!=='visible')).map(x=>[x.className,x.scrollWidth-x.clientWidth,x.scrollHeight-x.clientHeight])""")
                if b.locator('.board-label').evaluate('el=>el.offsetHeight>40'):over.append('Đồng hồ xuống hàng')
                check(not any(x for k,x in v.items() if k!='board') and not over,'Bàn bài với tên dài ở '+str(width)+' px '+str(over))
            action(w,'leave')
            click(w,'#confirm-ok')
            w.wait_for_url('**/#rooms')
            click(b,'[data-type=resign]')
            click(b,'#confirm-ok')
            b.wait_for_selector('.board-player.out')
            action(b,'leave')
            click(b,'#confirm-ok')
            b.wait_for_url('**/#rooms')
            click(a,'[data-type=resign]')
            click(a,'#confirm-ok')
            a.wait_for_selector('#modal .final-box')
            a.keyboard.press('Escape')
            a.wait_for_selector('.waiting-panel')
            action(a,'close-room')
            click(a,'#confirm-ok')
            a.wait_for_url('**/#rooms')
        finally:
            br.close()
    (ART/('edges-'+engine+'.json')).write_text(json.dumps(dict(checks=checks,issues=issues),ensure_ascii=False,indent=2),encoding='utf-8')
    assert not issues,issues
if __name__=='__main__':run(sys.argv[1] if len(sys.argv)>1 else 'chrome')
