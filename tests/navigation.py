"""Phản hồi xem lại đến trễ phải nhường chỗ cho ván đang chơi."""
from layout import ART, URL, launch, sync_playwright, solo, quit_game
from multiplayer import action, click, end_dialog
from playwright.sync_api import expect
import json,sys
def run(engine='chrome'):
    issues=[]
    with sync_playwright() as pw:
        br=launch(pw,engine)
        p=br.new_page(viewport={'width':390,'height':844},locale='vi-VN')
        p.set_default_timeout(9000)
        p.on('pageerror',lambda err:issues.append(str(err)))
        p.on('response',lambda r:issues.append(r.status) if r.status>=400 else None)
        solo(p,'chess')
        next_room=p.url
        last_game=p.locator('.board-label').get_attribute('data-match')
        click(p,'[data-type=resign]')
        click(p,'#confirm-ok')
        end_dialog(p)
        delayed=[]
        def intercept(route):
            delayed.append(route)
        p.route('**/api.php?op=replay&*',intercept)
        with p.expect_request('**/api.php?op=replay&*'):
            click(p,'a.last-game')
        p.wait_for_url('**/#replay/*')
        p.goto(next_room)
        action(p,'start')
        p.wait_for_selector('.play-panel.chess')
        assert p.locator('.board-label').get_attribute('data-match')!=last_game
        assert delayed
        with p.expect_response('**/api.php?op=replay&*') as received:
            delayed[0].continue_()
        assert received.value.json()['data']['id']==int(last_game)
        p.unroute('**/api.php?op=replay&*',intercept)
        p.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(true))))')
        click(p,'[data-square=e2]')
        count=p.locator('.legal[data-square=e4]').count()
        if count!=1:issues.append('Nước đi bị vô hiệu sau phản hồi ván cũ')
        if count:
            click(p,'.legal[data-square=e4]')
            p.wait_for_selector('.board-label[data-version="1"]')
            p.wait_for_selector('.board-label[data-version="2"]')
            quit_game(p)
        report={'browser':engine,'initial':int(last_game),'legal':count,'issues':issues}
        print(report)
        (ART/('navigation-'+engine+'.json')).write_text(json.dumps(report,ensure_ascii=False),encoding='utf8')
        br.close()
        assert not issues
if __name__=='__main__':run(sys.argv[1] if len(sys.argv)>1 else 'chrome')
