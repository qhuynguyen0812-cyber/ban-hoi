"""Đối chiếu hiện diện thực tế với chữ Mất mạng ở bàn xếp hạng khi chưa có nước mới."""
from layout import ART,URL,launch,sync_playwright,expect
from multiplayer import click,action,openpage,login,submitted,move
import json,secrets,sys,time

def run(engine):
    if not __debug__ or URL!='http://127.0.0.1:8795/':raise SystemExit('Chỉ chạy trên QA')
    errors=[];report={}
    with sync_playwright() as pw:
        br=launch(pw,engine)
        a=br.new_page(viewport={'width':390,'height':844},locale='vi-VN')
        b=br.new_page(viewport={'width':1366,'height':800},locale='vi-VN')
        try:
            for p in (a,b):
                p.set_default_timeout(12000)
                p.on('pageerror',lambda e: errors.append(type(e).__name__))
                login(p,'thuhang'+secrets.token_hex(5),secrets.token_hex(13),True)
                openpage(p,'ranking','[data-action=play-options][data-mode=ranked]')
                click(p,'[data-action=play-options][data-mode=ranked]')
                submitted(p,'play-options')
                if p is a:p.wait_for_selector('[data-action=cancel]')
            for p in (a,b):
                p.wait_for_selector('.chess-board')
                p.wait_for_selector('.connection.ok')
            room=int(a.url.split('/')[-1])
            def snapshot():
                res=a.request.get(URL+'api.php?op=room&id='+str(room))
                assert res.ok
                return res.json()['data']['match']
            data=snapshot()
            assert data['me']==0 and data['version']==0
            report['match']=data['id']
            # Mất cả hai kênh. Quay lại trước mốc 25 giây của phòng và 30 giây của trận.
            b.context.set_offline(True)
            b.evaluate("window.dispatchEvent(new Event('offline'))")
            away=time.monotonic()
            players=a.locator('.player-strip')
            expect(players).to_contain_text('Mất mạng',timeout=23000)
            report['absentMs']=round((time.monotonic()-away)*1000)
            state=snapshot()
            assert state['people'][1]['disconnected_at'] and state['version']==0
            reconnected=time.monotonic()
            b.context.set_offline(False)
            b.evaluate("window.dispatchEvent(new Event('online'))")
            b.wait_for_selector('.connection.ok')
            while time.monotonic()-reconnected<9:
                state=snapshot()
                if not state['people'][1]['disconnected_at'] and 'Mất mạng' not in players.inner_text():break
                a.wait_for_timeout(200)
            report['refreshMs']=round((time.monotonic()-reconnected)*1000)
            report['dbBack']=not state['people'][1]['disconnected_at']
            report['uiBack']='Mất mạng' not in players.inner_text()
            report['noNewMove']=state['version']==0
            a.screenshot(path=str(ART/f'presence-{engine}.png'),animations='disabled')
            move(a,'e2e4')
            b.wait_for_selector('[data-version="1"]')
            move(b,'e7e5')
            a.wait_for_selector('[data-version="2"]')
            click(a,'[data-type=resign]')
            click(a,'#confirm-ok')
            for p in (a,b):
                p.wait_for_url('**/#result/*')
                p.wait_for_selector('.final-box')
            report['played']=True
            report['errors']=errors
            print(json.dumps(report,ensure_ascii=False),flush=True)
            (ART/f'presence-{engine}.json').write_text(json.dumps(report,indent=2),'utf8')
            assert all(report[k] for k in ('dbBack','uiBack','noNewMove','played')) and not errors
        finally:
            b.context.set_offline(False)
            br.close()
if __name__=='__main__':run(sys.argv[1] if len(sys.argv)>1 else 'chrome')
