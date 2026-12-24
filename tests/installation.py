"""Thử bản cài qua giao diện. Chỉ cho phép dữ liệu QA hoặc trial, không gửi email."""
from pathlib import Path
from email import policy
from email.parser import BytesParser
import json, re, secrets, sys, time
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
PROFILE = sys.argv[1] if len(sys.argv)>1 else 'trial'
if PROFILE not in ('trial','qa') or not __debug__:
    raise SystemExit('Chỉ chạy trên trial hoặc qa, cần bật assert.')
DATA=ROOT/'.local'/PROFILE
cfg=json.loads((DATA/'config.json').read_text('utf-8-sig'))
port=8805 if PROFILE=='trial' else 8795
URL=f'http://127.0.0.1:{port}/'
assert cfg['url']==URL[:-1] and cfg['originSocket']==f'http://127.0.0.1:{port+1}'
assert cfg['mail']['mode']=='preview' and cfg['db']['host']=='127.0.0.1' and cfg['db']['port']==(33377 if PROFILE=='trial' else 33367)
assert len(cfg['secret'])>=48 and (DATA/'QUAN-TRI.txt').is_file() and not (DATA/'setup.sql').exists()
assert not any(p['secret'] for p in cfg['oauth'].values())
ART=ROOT/'output'/'installation'
ART.mkdir(parents=True,exist_ok=True)
checks=[]
errors=[]
outside=[]
def passed(item):
    checks.append(item)
    print('Đạt ·',item,flush=True)

def page(browser,width):
    p=browser.new_page(locale='vi-VN',viewport={'width':width,'height':860})
    p.set_default_timeout(12000)
    def offline(route):
        # Quy trình này chỉ tải trang và thư dựng trên máy.
        if route.request.url.startswith((URL,cfg['originSocket']+'/',(DATA/'thu-thu').as_uri()+'/')):
            route.continue_()
        else:
            outside.append(route.request.resource_type)
            route.abort()
    p.route('**/*',offline)
    p.on('pageerror', lambda e: errors.append(type(e).__name__))
    p.on('response', lambda r:errors.append(r.status) if r.status>=500 else None)
    p.goto(URL)
    expect(p.locator('#home-games .game-card')).to_have_count(6)
    return p

def act(p,key):
    p.locator(f'[data-action="{key}"]:visible').first.click()
def form(p,key,**values):
    el=p.locator(f'form[data-form="{key}"]')
    for name,value in values.items():
        el.locator(f'[name="{name}"]').fill(value)
    with p.expect_response(lambda r:r.request.method=='POST' and r.url.startswith(URL+'api.php?op=')) as call:
        el.locator('button[type=submit]').click()
    assert call.value.status==200,(key,call.value.status)
def mail_link(p,kind,address):
    start=time.monotonic()
    while time.monotonic()-start<12:
        for html in sorted((DATA/'thu-thu').glob('*-'+kind+'.html'),key=lambda p:p.stat().st_mtime,reverse=True)[:10]:
            message=html.with_name(html.name.split('-')[0]+'.eml')
            if not message.is_file():continue
            email=BytesParser(policy=policy.default).parsebytes(message.read_bytes())
            if str(email['to'])!=address:continue
            assert email.get_body(('plain',)) and email.get_body(('html',))
            p.goto(html.as_uri())
            link=p.locator('a').first
            assert re.fullmatch(re.escape(URL+'#'+kind+'/')+r'[\w-]{43}',link.get_attribute('href'))
            link.click()
            p.locator(f'form[data-form="{kind}"]').wait_for()
            return
        time.sleep(.15)
    raise AssertionError('Chưa nhận được thư thử '+kind)

def main():
    with sync_playwright() as pw:
        b=pw.chromium.launch(channel='chrome')
        edge=pw.chromium.launch(channel='msedge')
        a=page(b,1366)
        other=page(edge,390)
        version=[b.version,edge.version]
        http=a.context.request
        assert http.get(URL+'health.php').json()['ok']
        assert http.get(cfg['originSocket']+'/health').text()=='banhoi-ws'
        boot=http.get(URL+'api.php?op=boot').json()['data']
        assert not boot['providers'] and not boot['user'] and len(boot['games'])==6
        passed('Sáu trò, PHP, MySQL và Socket.IO sẵn sàng')
        user='thu'+secrets.token_hex(6)
        address=user+'@example.test'
        password=secrets.token_hex(16)
        act(a,'register')
        form(a,'register',username=user,email=address,password=password,repeat=password)
        a.locator('button.profile-toggle').wait_for()
        a.goto(URL+'#settings')
        expect(a.locator('input[name=newsletter]')).to_be_disabled()
        mail_link(a,'verify',address)
        form(a,'verify')
        a.wait_for_url('**/#home')
        a.goto(URL+'#settings')
        expect(a.locator('input[name=newsletter]')).to_be_enabled()
        expect(a.locator('.settings-page')).to_contain_text('Đã xác thực')
        passed('Đăng ký, thư chào HTML và EML, xác thực và mở tùy chọn nhận thư')
        act(a,'account')
        act(a,'logout')
        act(a,'login')
        act(a,'forgot')
        form(a,'forgot',email=address)
        mail_link(a,'reset',address)
        newpass=secrets.token_hex(16)
        form(a,'reset',password=newpass,repeat=newpass)
        a.wait_for_url('**/#home')
        form(a,'login',username=user,password=newpass)
        expect(a.locator('#account-list')).to_contain_text('@'+user)
        assert '#reset/' not in a.url
        passed('Quên mật khẩu, mở nút trong thư thử và đăng nhập bằng mật khẩu mới')
        a.locator('#home-games [data-game=chess]').first.click()
        a.locator('label').filter(has_text='Ghép nhanh').first.click()
        a.locator('[data-form=play-options] [type=submit]').click()
        a.locator('.waiting-panel').wait_for()
        code=a.locator('.code').inner_text().strip()
        assert re.fullmatch(r'[0-9]{6}',code)
        other.goto(URL+'#rooms')
        act(other,'code')
        form(other,'join',code=code,name='Người chơi thử')
        act(other,'ready')
        act(a,'start')
        for p in (a,other):
            p.locator('.chess-board').wait_for()
            p.locator('.connection.ok').wait_for()
        for p,move in ((a,'f2f3'),(other,'e7e5'),(a,'g2g4'),(other,'d8h4')):
            p.locator('.turn-label.mine').wait_for()
            p.locator('[data-square="'+move[:2]+'"]').click()
            p.locator('.legal[data-square="'+move[2:]+'"]').click()
        for p in (a,other):
            expect(p.locator('#modal .final-box')).to_contain_text('Chiếu hết')
        passed('Thành viên và khách vào bằng mã phòng, sẵn sàng và cùng thấy chiếu hết sau 4 lượt')
        a.locator('#modal .modal-top button').click()
        a.locator('.waiting-panel').wait_for()
        act(a,'close-room')
        a.locator('#confirm-ok').click()
        a.wait_for_url('**/#rooms')
        assert http.get(URL+'api.php?op=pulse').json()['data']['room'] is None
        history=http.get(URL+'api.php?op=history').json()['data']
        assert history['total']==1
        passfile=(DATA/'QUAN-TRI.txt').read_text('utf-8').splitlines()
        admin=page(b,1280)
        act(admin,'login')
        form(admin,'login',username=passfile[0].split(': ')[1],password=passfile[1].split(': ')[1])
        admin.locator('button.profile-toggle').wait_for()
        admin.goto(URL+'#admin')
        expect(admin.locator('#main')).to_contain_text('Quản trị')
        expect(admin.locator('.chart>div')).to_have_count(14)
        assert admin.context.request.get(URL+'api.php?op=admin&type=overview').ok
        passed('Đóng phòng, lưu lịch sử và mở bảng quản trị riêng')
        # Kiểm tra cả hai đường đi bằng cùng một ván trên bản cài sạch và bản nâng cấp.
        a.goto(URL+'#home')
        a.locator('#home-games [data-game=chess][data-action=play-options]').click()
        dialog=a.locator('form[data-form=play-options]')
        expect(dialog.locator('[name=botLevel]')).to_have_value('expert')
        expect(dialog.locator('[name=botLevel] option')).to_have_count(4 if boot['stockfish'] else 2)
        dialog.locator('[type=submit]').click()
        a.locator('.chess-board').wait_for()
        a.locator('[data-square=e2]').click()
        a.locator('.legal[data-square=e4]').click()
        a.locator('.board-label[data-version="2"]').wait_for()
        bot='Stockfish' if boot['stockfish'] else 'PHP'
        expect(a.locator('#table-head')).to_contain_text('Cao thủ ('+bot+')')
        a.locator('button[data-type=resign]').click()
        a.locator('#confirm-ok').click()
        a.locator('#modal .final-box').wait_for()
        a.locator('#modal .modal-top button').click()
        a.locator('.waiting-panel').wait_for()
        act(a,'close-room')
        a.locator('#confirm-ok').click()
        a.wait_for_url('**/#rooms')
        assert http.get(URL+'api.php?op=pulse').json()['data']['room'] is None
        passed('Cờ vua dùng mặc định Cao thủ, trả nước bằng '+bot+' và đóng phòng')
        assert not outside and not errors,(outside,errors)
        b.close()
        edge.close()
    data=dict(profile=PROFILE,versions=version,checks=checks,externalRequests=len(outside),issues=errors,mail='preview')
    (ART/(PROFILE+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n','utf-8')

if __name__=='__main__':main()
