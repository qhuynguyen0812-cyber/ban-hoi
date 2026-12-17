"""Vào phòng ngay khi WebSocket còn chậm. Chỉ chuyển tiếp cổng Socket.IO của QA qua loopback."""
import json, secrets, select, socket, socketserver, threading, time
from layout import ART, CFG, URL, launch, sync_playwright, expect
from multiplayer import action, click, fill, login, move, ready, submitted, end_dialog, say
from resilience import wait_browser

DELAY_MS=1300

class Delay(socketserver.BaseRequestHandler):
    def handle(self):
        if self.client_address[0]!='127.0.0.1':return
        time.sleep(DELAY_MS/1000)
        # Đợi thao tác cần kiểm tra hoàn tất, kể cả khi máy chạy trình duyệt đang chậm.
        if not self.server.allow.wait(timeout=12):return
        try:
            with socket.create_connection(('127.0.0.1',8796),timeout=4) as upstream:
                while True:
                    readable,_,_=select.select([self.request,upstream],[],[],35)
                    if not readable:return
                    for src in readable:
                        data=src.recv(16384)
                        if not data:return
                        (upstream if src is self.request else self.request).sendall(data)
        except OSError:
            return

def run():
    if not __debug__ or URL!='http://127.0.0.1:8795/' or CFG['originSocket']!='http://127.0.0.1:8796':
        raise SystemExit('Chỉ chạy trên QA cục bộ với assert.')
    assert CFG['db']['port']==33367 and CFG['mail']['mode']=='preview'
    checks,issues,scenarios=[],[],{}
    with socketserver.ThreadingTCPServer(('127.0.0.1',0),Delay) as bridge,sync_playwright() as pw:
        bridge.daemon_threads=True
        bridge.allow=threading.Event()
        threading.Thread(target=bridge.serve_forever,daemon=True).start()
        chrome=launch(pw,'chrome')
        edge=pw.chromium.launch(channel='msedge',args=[
            '--host-resolver-rules=MAP 127.0.0.1:8796 127.0.0.1:'+str(bridge.server_address[1])])
        def page(label):
            bridge.allow.clear()
            p=edge.new_page(locale='vi-VN',viewport={'width':390,'height':844})
            p.set_default_timeout(11000)
            started=time.monotonic()
            events=scenarios[label]=[]
            def mark(kind):
                events.append([round(1000*(time.monotonic()-started)),kind])
            def problem(kind):
                issues.append([label,kind])
                mark('error')
            def track(ws):
                if not ws.url.startswith('ws://127.0.0.1:8796/socket.io/?'):problem('outside')
                mark('open')
                def frame(f):
                    if not isinstance(f,str):return
                    if f.startswith('0{'):mark('welcome')
                    if f.startswith('42["chat"'):mark('chat')
                    if f.startswith('42["match"'):mark('match')
                ws.on('framereceived',frame)
                ws.on('socketerror',lambda e:problem('closed before opening' if 'before the connection is established' in str(e) else 'socket error'))
                ws.on('close',lambda *_:mark('closed'))
            def request(req):
                if req.method=='POST':
                    for op in ['guest','login','join','ready','play','leave']:
                        if req.url==URL+'api.php?op='+op:mark(op)
            p.on('websocket',track)
            p.on('request',request)
            p.on('pageerror',lambda e:problem(type(e).__name__))
            return p,mark
        def live(p,role):
            wait_browser(p,"""async()=>{const s=(await import('./assets/ui.js')).state
              return s.live && s.socket?.connected && s.socketIdentity===s.user?.id}""")
            assert p.evaluate("async()=>(await import('./assets/ui.js')).state.user?.role||'anonymous'")==role
        def done(label):
            checks.append(label)
            print('Đạt ·',label,flush=True)
        def invite():
            action(a,'invite')
            action(a,'invite-link')
            link=a.locator('#modal input[name=url]').input_value()
            assert link.startswith(URL+'?room=') and '#invite/' in link and '/watch/' not in link
            a.keyboard.press('Escape')
            return link
        def leave(p):
            action(p,'leave')
            click(p,'#confirm-ok')
            p.wait_for_url('**/#rooms')
            expect(a.locator('.seat.vacant')).to_have_count(1)
        a=chrome.new_page(locale='vi-VN')
        a.set_default_timeout(11000)
        try:
            name,pwd='kenh'+secrets.token_hex(5),secrets.token_hex(12)
            account=chrome.new_page(locale='vi-VN')
            login(account,name,pwd,True)
            account.close()
            login(a,'ban'+secrets.token_hex(5),secrets.token_hex(12),True)
            action(a,'create')
            fill(a,'name','Thử mạng chậm')
            a.locator('#modal [name=game]').select_option('chess')
            a.locator('#modal [name=access]').select_option('invite')
            fill(a,'pin',f'{secrets.randbelow(1000000):06d}')
            submitted(a,'room-options')
            a.wait_for_selector('.waiting-panel')
            link=invite()
            b,mark=page('guest')
            b.goto(link,wait_until='domcontentloaded')
            fill(b,'name','Khách vào ngay')
            submitted(b,'join')
            b.wait_for_selector('.chat-empty')
            assert not b.locator('.connection.ok').count()
            say(a,'Chào mừng đến bàn')
            assert not b.locator('.connection.ok').count()
            mark('chatStored')
            bridge.allow.set()
            b.wait_for_selector('.connection.ok')
            expect(b.locator('#messages .msg p')).to_have_text('Chào mừng đến bàn',timeout=3000)
            live(b,'guest')
            expect(a.locator('.seat.vacant')).to_have_count(0)
            ready(a,b)
            move(a,'e2e4')
            expect(b.locator('.board-label')).to_have_attribute('data-version','1')
            move(b,'e7e5')
            expect(a.locator('.board-label')).to_have_attribute('data-version','2')
            click(a,'[data-type=resign]')
            click(a,'#confirm-ok')
            for p in (a,b):end_dialog(p)
            leave(b)
            b.close()
            done('Khách nhận tin nhắn gửi khi đang kết nối, đồng bộ hai nước cờ và thấy kết quả.')
            link=invite()
            c,mark=page('cancel')
            c.goto(link,wait_until='domcontentloaded')
            c.wait_for_selector('[data-form=join]')
            c.keyboard.press('Escape')
            click(c,'#header .logo')
            c.wait_for_selector('#home-games')
            mark('home')
            bridge.allow.set()
            live(c,'anonymous')
            c.close()
            done('Bỏ qua lời mời và mở trang chủ vẫn nhận kết nối trực tiếp.')
            d,mark=page('member')
            d.goto(link,wait_until='domcontentloaded')
            click(d,'[data-form=join] [data-action=login]')
            fill(d,'username',name)
            fill(d,'password',pwd)
            submitted(d,'login')
            d.wait_for_selector('[data-form=join]')
            submitted(d,'join')
            bridge.allow.set()
            d.wait_for_selector('.connection.ok')
            live(d,'member')
            expect(d.locator('#account-list')).to_contain_text('@'+name)
            expect(a.locator('.seat.vacant')).to_have_count(0)
            say(a,'Xin chào thành viên')
            expect(d.locator('#messages .msg p').last).to_have_text('Xin chào thành viên',timeout=3000)
            leave(d)
            d.close()
            done('Đăng nhập từ lời mời quay lại đúng phòng, đúng tài khoản.')
            e,mark=page('home')
            e.goto(URL,wait_until='domcontentloaded')
            e.wait_for_selector('#home-games')
            action(e,'login')
            action(e,'guest')
            submitted(e,'guest')
            e.wait_for_selector('.profile-toggle')
            bridge.allow.set()
            live(e,'guest')
            e.close()
            done('Đổi sang khách khi trang chủ vừa mở.')
            print(scenarios,issues,flush=True)
            assert not issues,issues
            for label,events in scenarios.items():
                ops=[kind for ms,kind in events]
                assert ops.count('open')==ops.count('welcome')==1,(label,events)
                assert events[ops.index('welcome')][0]-events[ops.index('open')][0]>=DELAY_MS-200
                if label!='cancel':
                    assert ops.index('open')<ops.index('login' if label=='member' else 'guest')<ops.index('welcome')
                if label=='guest':assert 'match' in ops and ops.index('chatStored')<ops.index('welcome')
                if label=='member':assert 'chat' in ops
            data=dict(version=edge.version,minimumDelayMs=DELAY_MS,checks=checks,scenarios=scenarios,issues=issues)
            (ART/'invite-socket.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n','utf8')
        finally:
            bridge.allow.set()
            if a.locator('.waiting-panel [data-action=close-room]').count():
                if a.locator('#modal[open]').count():a.keyboard.press('Escape')
                action(a,'close-room')
                click(a,'#confirm-ok')
                a.wait_for_url('**/#rooms')
            edge.close()
            chrome.close()
            bridge.shutdown()

if __name__=='__main__':run()
