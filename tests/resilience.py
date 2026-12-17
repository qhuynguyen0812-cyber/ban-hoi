"""Kiểm tra hai thẻ chung phiên, khôi phục vé, mất mạng và việc bật/tắt dịch vụ bên ngoài trên QA."""
import json, secrets, time
from multiplayer import action, click, fill, submitted, ready, move, say, end_dialog, expect
from layout import launch, sync_playwright, URL, ART, CFG

def boot(p):
    return p.request.get(URL+'api.php?op=boot').json()['data']

def wait_browser(p,condition):
    # Dùng evaluate trực tiếp để kiểm tra trên cả trình duyệt chặn eval theo CSP.
    end=time.monotonic()+11
    while not p.evaluate(condition):
        if time.monotonic()>=end:
            raise AssertionError('Trạng thái trình duyệt chưa cập nhật')
        p.wait_for_timeout(100)

def check_read_recovery(p,room_id):
    # Chỉ can thiệp vào các yêu cầu đánh dấu ngay trong phiên QA này.
    # Một lần lỗi đường truyền được đọc lại. Hai lần lỗi phải dừng, không lặp vô hạn.
    cases={'room':0,'replay':0,'summary':0,'denied':0,'write':0}
    marker='&readTest='
    def intercept(route):
        request=route.request
        if marker in request.url:
            kind=request.url.split(marker)[-1]
        elif request.method=='POST' and 'op=play' in request.url and request.post_data_json.get('readTest')=='write':
            kind='write'
        else:
            route.continue_()
            return
        cases[kind]+=1
        if kind=='room' and cases[kind]>1:
            route.continue_()
        elif kind=='denied':
            route.fulfill(status=403,content_type='application/json',body='{"error":"QA"}')
        else:
            route.abort('connectionreset')
    pattern='**/api.php?op=*'
    p.route(pattern,intercept)
    try:
        results=p.evaluate("""async id=>{
          const {get,post}=await import('./assets/ui.js')
          const data={}
          for(const op of ['room','summary','replay','denied','write']){
             try{
                const result=op==='write'?await post('play',{readTest:op}):
                   await get(op==='denied'?'room':op,{id,readTest:op})
                data[op]=result.id
             }catch(e){data[op]=e.status||e.message}
          }
          return data
        }""",room_id)
        assert results['room']==room_id and results['denied']==403,results
        assert all(str(results[k]).startswith('Mất kết nối') for k in ('summary','replay','write')),results
        assert cases=={'room':2,'replay':2,'summary':2,'denied':1,'write':1},cases
        return cases
    finally:
        p.unroute(pattern,intercept)

def run():
    issues,checks,foreign=[],[],[]
    assert CFG['mail']['mode']=='preview' and not any(x.get('id') for x in CFG['oauth'].values())
    def done(label):
        print('Đạt • '+label,flush=True)
        checks.append(label)
    with sync_playwright() as pw:
        br=launch(pw,'chrome')
        ctx=br.new_context(locale='vi-VN',viewport={'width':1366,'height':800})
        guest=br.new_context(locale='vi-VN',viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
        watcher=br.new_context(locale='vi-VN',viewport={'width':768,'height':920})
        a=ctx.new_page()
        other=ctx.new_page()
        b=guest.new_page()
        w=watcher.new_page()
        for p in (a,other,b,w):
            p.set_default_timeout(11000)
            p.on('pageerror',lambda ex:issues.append(str(ex)))
            p.on('request',lambda r:foreign.append('ngoài máy') if r.url.startswith('http') and not r.url.startswith(URL) else None)
            p.goto(URL)
            p.wait_for_selector('.hero')
        assert boot(a)['providers']==[]
        action(a,'login')
        assert not a.locator('[data-action=social]').count()
        action(a,'guest')
        fill(a,'name','Chim sẻ')
        submitted(a,'guest')
        expect(other.locator('#account-list')).to_contain_text('Chim sẻ')
        uid=boot(a)['user']['id']
        click(a,'#home-games [data-game=chess]')
        a.locator('input[value=quick]').check(force=True)
        submitted(a,'play-options')
        a.wait_for_selector('.waiting-panel')
        room=boot(a)['room']
        assert room and room['state']=='waiting'
        action(a,'account')
        action(a,'register')
        name='bay'+secrets.token_hex(5)
        secret=secrets.token_hex(12)
        for k,v in [('username',name),('password',secret),('repeat',secret)]:fill(a,k,v)
        submitted(a,'register')
        expect(other.locator('#account-list')).to_contain_text('@'+name)
        a.wait_for_selector('.waiting-panel')
        user=boot(a)
        assert user['user']['id']==uid and user['user']['role']=='member' and user['room']['id']==room['id']
        done('Khách đăng ký khi đang giữ ghế, thẻ thứ hai cập nhật đúng tài khoản và phòng')
        action(a,'invite')
        action(a,'invite-link')
        invite=a.locator('#modal input[name=url]').input_value()
        assert invite.startswith(URL+'?room=') and '#invite/' in invite
        assert a.locator('#modal a[target=_blank]').count()==0
        click(a,'#modal .modal-top button')
        b.goto(invite)
        b.wait_for_selector('[data-form=join]')
        submitted(b,'join')
        b.wait_for_selector('.waiting-panel')
        assert 'invite' not in b.url and '?room=' not in b.url
        done('Liên kết mời mở trong phiên riêng, xóa vé khỏi thanh địa chỉ, OAuth và chia sẻ ra ngoài tắt')
        ready(a,b)
        for p in [a,b]:p.wait_for_selector('.connection.ok')
        # Khán giả có vé riêng, không đọc được lịch sử nước đi.
        action(a,'invite')
        action(a,'invite-link')
        view_link=a.locator('#modal input[name=url]').input_value()
        assert '/watch/' in view_link
        click(a,'#modal .modal-top button')
        w.goto(view_link)
        w.wait_for_selector('[data-form=join]')
        submitted(w,'join')
        w.wait_for_selector('.chess-board')
        w.wait_for_selector('.connection.ok')
        assert not w.locator('.message-form,[data-type=resign]').count()
        # Mô phỏng JWT ngắn hạn hết hạn. Không sửa hoặc in dữ liệu đăng nhập thật.
        cookies=ctx.cookies()
        keep=[c for c in cookies if not c['name'].endswith('_access')]
        assert len(keep)==len(cookies)-1
        ctx.clear_cookies()
        ctx.add_cookies(keep)
        assert boot(a)['user'] is None
        response=[]
        for p in (a,other):
            p.on('response',lambda r:response.append(r.status) if 'op=refresh' in r.url else None)
            p.evaluate("()=>window.dispatchEvent(new Event('online'))")
        expect(a.locator('.board-label')).to_be_visible()
        wait_browser(a,"async()=>!!(await (await fetch('api.php?op=boot')).json()).data.user")
        assert response==[200],response
        assert boot(a)['user']['id']==uid
        done('Hai thẻ làm mới đồng thời chỉ xoay mã một lần và tiếp tục ván')
        attempts=check_read_recovery(a,room['id'])
        done('Đọc lại một lần khi rớt kết nối, không lặp lỗi 403 hoặc tự gửi lại nước đi')
        guest.set_offline(True)
        wait_browser(b,'!navigator.onLine')
        move(a,'e2e4')
        a.wait_for_selector('[data-version="1"]')
        say(a,'Đợi bạn quay lại nhé!')
        t=time.monotonic()
        guest.set_offline(False)
        b.wait_for_selector('.connection.ok')
        b.wait_for_selector('[data-version="1"]')
        expect(b.locator('#messages')).to_contain_text('Đợi bạn quay lại nhé!',timeout=10000)
        restored=round((time.monotonic()-t)*1000)
        move(b,'e7e5')
        a.wait_for_selector('[data-version="2"]')
        a.reload()
        a.wait_for_selector('[data-version="2"]')
        assert boot(a)['room']['id']==room['id']
        done('Trở lại sau mất mạng, đồng bộ cả nước đi lẫn chat, tải lại vẫn ngồi đúng ghế')
        # Khách mất cả kênh HTTP và WebSocket đúng lúc chủ phòng chấp nhận hòa.
        # Sau 1.e4 e5 đến lượt trắng. Chuyển lượt trước khi đen xin hòa.
        move(a,'g1f3')
        b.wait_for_selector('[data-version="3"]')
        click(b,'[data-type=offer]')
        a.wait_for_selector('[data-type=accept]')
        w.wait_for_selector('[data-version="4"]')
        for p,session in [(b,guest),(w,watcher)]:
            p.evaluate("async()=>{const {state}=await import('./assets/ui.js'); state.socket.io.engine.close()}")
            session.set_offline(True)
            wait_browser(p,'!navigator.onLine')
            expect(p.locator('.connection.ok')).to_have_count(0)
        click(a,'[data-type=accept]')
        end_dialog(a)
        expect(b.locator('#modal[open] .final-box')).to_have_count(0)
        guest.set_offline(False)
        b.wait_for_selector('.connection.ok')
        b.wait_for_selector('#modal[open] .final-box')
        expect(b.locator('#modal .final-box')).to_contain_text('Hòa',ignore_case=True)
        end_dialog(b)
        assert boot(b)['room']['state']=='waiting'
        done('Ván hòa khi khách mất mạng, kết nối lại thấy đúng kết quả và trở về phòng chờ')
        expect(w.locator('#modal[open] .final-box')).to_have_count(0)
        watcher.set_offline(False)
        w.wait_for_selector('.connection.ok')
        w.wait_for_selector('.waiting-panel')
        expect(w.locator('#modal[open] .final-box')).to_contain_text('Hòa',ignore_case=True,timeout=10000)
        assert not w.locator('#modal a[href^="#replay/"]').count()
        end_dialog(w)
        assert not w.locator('.message-form,.last-game').count()
        done('Khán giả mất mạng lúc hòa vẫn thấy kết quả khi trở lại, không có quyền xem lại')
        action(w,'leave')
        click(w,'#confirm-ok')
        w.wait_for_url('**/#rooms')
        action(a,'close-room')
        click(a,'#confirm-ok')
        a.wait_for_url('**/#rooms')
        action(a,'account')
        action(a,'logout')
        other.wait_for_selector('.auth-actions')
        assert not boot(other)['user']
        done('Đăng xuất ở một thẻ kết thúc phiên hiển thị ở thẻ còn lại')
        data={'checks':checks,'browser':'Chrome '+br.version,'recoveryMs':restored,'externalRequests':len(foreign),'issues':issues}
        data['httpAttempts']=attempts
        assert not issues and not foreign,data
        (ART/'resilience.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
        print(data)
        br.close()
if __name__=='__main__':run()
