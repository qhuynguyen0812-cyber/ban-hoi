"""Làm rơi yêu cầu trước hoặc sau khi PHP lưu nước. Không gửi lại lệnh thay cho người chơi."""
import json,sys,time
from layout import ART,URL,launch,sync_playwright
from multiplayer import action,click,submitted,move,fill,end_dialog,ready,expect

def run(engine,game='chess'):
    assert game in ('chess','co-tuong')
    suffix=engine if game=='chess' else f'{game}-{engine}'
    line=('e2e4','e7e5','g1f3') if game=='chess' else ('b2b9','a9b9','h2e2')
    issues=[];errors=[];checks=[];transfers=[];notices=[];trace=[]
    def check(label,ok):
        (checks if ok else issues).append(label)
        print(('Đạt' if ok else 'Lỗi')+' • '+label,flush=True)
    with sync_playwright() as pw:
        br=launch(pw,engine)
        a=br.new_page(locale='vi-VN',viewport={'width':390,'height':844})
        b=br.new_page(locale='vi-VN',viewport={'width':1280,'height':800})
        for page in (a,b):
            page.set_default_timeout(11000)
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.on('request',lambda r:trace.append(r.method) if 'api.php?op=play' in r.url else None)
            page.goto(URL)
            page.wait_for_selector('.hero')
        click(a,f'#home-games [data-game={game}]')
        a.locator('[name=mode][value=quick]').check(force=True)
        submitted(a,'play-options')
        a.wait_for_selector('.waiting-panel')
        code=a.locator('.code').inner_text().strip()
        b.goto(URL+'#rooms')
        b.locator('[data-action=code]').first.click()
        fill(b,'code',code)
        submitted(b,'join')
        ready(a,b)
        for p in (a,b):p.wait_for_selector('.connection.ok')
        room=int(a.url.split('/')[-1])
        match=int(a.locator('.board-label').get_attribute('data-match'))
        def db(p):
            response=p.request.get(URL+f'api.php?op=room&id={room}')
            assert response.ok
            return response.json()['data']['match']
        def recorded(route):
            response=route.fetch()
            assert response.ok
            ack=response.json()['data']
            transfers.append({'state':'saved','version':ack['version']})
            route.abort('connectionreset')
        def blocked(route):
            transfers.append({'state':'not-sent'})
            route.abort('connectionreset')
        pattern='**/api.php?op=play'
        try:
            a.route(pattern,recorded,times=1)
            move(a,line[0])
            for p in [a,b]:expect(p.locator('.board-label')).to_have_attribute('data-version','1')
            a.wait_for_timeout(450)
            notices.extend(a.locator('.notice.bad').all_text_contents())
            check('Mất phản hồi sau khi đã lưu không báo người chơi đi lại',not notices and len(trace)==1 and db(b)['version']==1)
            a.screenshot(path=str(ART/f'confirmed-{suffix}.png'),animations='disabled')
            b.route(pattern,blocked,times=1)
            move(b,line[1])
            b.locator('.notice.bad').wait_for()
            check('Yêu cầu chưa tới máy chủ giữ nguyên lượt và báo lỗi',db(a)['version']==1 and len(trace)==2 and b.locator('.turn-label.mine').count()==1)
            move(b,line[1])
            for p in [a,b]:expect(p.locator('.board-label')).to_have_attribute('data-version','2')
            a.context.set_offline(True)
            a.evaluate("window.dispatchEvent(new Event('offline'))")
            a.wait_for_timeout(300)
            a.screenshot(path=str(ART/f'offline-{suffix}.png'),animations='disabled')
            check('Báo ngoại tuyến ngay tại bàn, khác trạng thái chờ WebSocket',a.locator('.connection').count() and any(t in a.locator('.connection').inner_text().lower() for t in ['ngoại tuyến','mất mạng','mất kết nối']))
            a.context.set_offline(False)
            a.evaluate("window.dispatchEvent(new Event('online'))")
            a.wait_for_selector('.connection.ok')
            check('Nối mạng giữ bàn và lượt cũ',db(a)['version']==2 and db(a)['id']==match)
            move(a,line[2])
            expect(b.locator('.board-label')).to_have_attribute('data-version','3')
            # Xác nhận về chậm sau khi cả hai vừa thấy hộp kết quả qua Socket.IO.
            b.route(pattern,recorded,times=1)
            click(b,'[data-type=resign]')
            click(b,'#confirm-ok')
            for p in (a,b):p.locator('#modal[open] .final-box').wait_for()
            b.wait_for_timeout(450)
            check('Đầu hàng đã ghi không để lỗi kết nối trong hộp kết quả',not b.locator('#modal .form-error').inner_text() and len(trace)==5)
            for p in [a,b]:end_dialog(p)
            rep=a.request.get(URL+f'api.php?op=replay&id={match}&seq=4').json()['data']
            check('Hai trình duyệt, một kết quả, bốn lệnh đã lưu',rep['version']==4 and len(rep['log'])==4 and [p['outcome'] for p in rep['people']]==['win','loss'])
            assert transfers==[{'state':'saved','version':1},{'state':'not-sent'},{'state':'saved','version':4}],transfers
            check('Không tự gửi lại lệnh',trace==['POST']*5)
        finally:
            for p in (a,b):
                p.context.set_offline(False)
                p.unroute(pattern)
            if a.locator('.waiting-panel').count():
                action(a,'close-room');click(a,'#confirm-ok')
                a.wait_for_url('**/#rooms')
            br.close()
            data=dict(checks=checks,issues=issues,errors=errors,transfers=transfers,engine=engine,match=match,posts=len(trace),notices=notices)
            (ART/f'loss-{suffix}.json').write_text(json.dumps(data,indent=2,ensure_ascii=False),'utf8')
        assert not errors and not issues, data
if __name__=='__main__':run(sys.argv[1] if len(sys.argv)>1 else 'chrome',sys.argv[2] if len(sys.argv)>2 else 'chess')
