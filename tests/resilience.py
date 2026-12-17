"""Kiểm tra hai thẻ chung phiên, khôi phục vé, mất mạng và việc bật/tắt dịch vụ bên ngoài trên QA."""
import json, secrets, time
from multiplayer import action, click, fill, submitted, ready, move, say, end_dialog, expect
from layout import launch, sync_playwright, URL, ART, CFG

def boot(p):
    return p.request.get(URL+'api.php?op=boot').json()['data']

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
        a=ctx.new_page()
        other=ctx.new_page()
        b=guest.new_page()
        for p in (a,other,b):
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
        a.wait_for_function("async()=>!!(await (await fetch('api.php?op=boot')).json()).data.user")
        assert response==[200],response
        assert boot(a)['user']['id']==uid
        done('Hai thẻ làm mới đồng thời chỉ xoay mã một lần và tiếp tục ván')
        guest.set_offline(True)
        b.wait_for_function('!navigator.onLine')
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
        click(a,'[data-type=offer]')
        click(b,'[data-type=accept]')
        end_dialog(a)
        end_dialog(b)
        action(a,'close-room')
        click(a,'#confirm-ok')
        a.wait_for_url('**/#rooms')
        action(a,'account')
        action(a,'logout')
        other.wait_for_selector('.auth-actions')
        assert not boot(other)['user']
        done('Đăng xuất ở một thẻ kết thúc phiên hiển thị ở thẻ còn lại')
        data={'checks':checks,'browser':'Chrome '+br.version,'recoveryMs':restored,'externalRequests':len(foreign),'issues':issues}
        assert not issues and not foreign,data
        (ART/'resilience.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
        print(data)
        br.close()
if __name__=='__main__':run()
