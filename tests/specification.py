"""Đối chiếu đúng bản ZIP Nhóm 5 trên bản QA tách biệt. Chạy từ thư mục BanHoi."""
import hashlib,os,re,secrets,json,time,subprocess
from pathlib import Path
from datetime import datetime,timezone
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
D=Path(__file__).resolve().parents[1]
data=D/'.local/qa'
cfg=json.loads((data/'config.json').read_text('utf-8-sig'))
base='http://127.0.0.1:8795'
if not __debug__ or cfg['url']!=base or cfg['originSocket']!='http://127.0.0.1:8796' or cfg['db']['host']!='127.0.0.1' or cfg['db']['port']!=33367 or cfg['mail']['mode']!='preview':raise SystemExit('Chỉ chạy QA')
out=D/'output'/'specification'
out.mkdir(parents=True,exist_ok=True)
tests=[]
notes={}
def good(msg):
    tests.append(msg)
    print('OK',len(tests),msg,flush=True)
def shot(p,nom):
    p.evaluate('document.fonts.ready')
    p.screenshot(path=str(out/(nom+'.png')),full_page=True,animations='disabled')
def mail(email,kind):
    for attempt in range(70):
        for f in (data/'thu-thu').glob('*-'+kind+'.html'):
            eml=f.with_name(f.name.split('-')[0]+'.eml')
            if eml.exists() and email in eml.read_text('utf-8'):
                return re.search('#'+kind+r'/([\w-]{43})',f.read_text('utf-8')).group(1)
        time.sleep(.15)
    raise AssertionError('Thư xem trước')
def test_timeout(uid,kind,token):
    # Chỉ thay hạn một mã mà phép thử này vừa tạo trong CSDL QA. Không đọc hay ghi mã rõ vào báo cáo.
    cli=r"""namespace BanHoi;
    require 'src/bootstrap.php';
    if(config('db')['host']!=='127.0.0.1'||config('db')['port']!==33367||config('url')!=='http://127.0.0.1:8795'||config('mail')['mode']!=='preview')exit(31);
    $a=decode(stream_get_contents(STDIN));
    $uid=(int)$a['id'];
    $row=row('SELECT username,password_hash FROM users WHERE id=?',[$uid]);
    if(!preg_match('/^doichieu[a-f0-9]{10}$/D',$row['username']) || password_get_info($row['password_hash'])['algoName']!=='bcrypt')exit(32);
    $r=$a['kind']==='reset';
    $table=$r?'account_tokens':'invitations';
    $clause=$r?"user_id=? AND purpose='reset_password'":"sender_id=?";
    $args=[$uid,hex2bin($a['hash'])];
    $cond=$clause.' AND token_hash=? AND used_at IS NULL AND expires_at>NOW(3)';
    $left=val("SELECT TIMESTAMPDIFF(SECOND,NOW(3),expires_at) FROM $table WHERE $cond",$args);
    if(!is_int($left)||$left<=0||query("UPDATE $table SET expires_at=NOW(3)-INTERVAL 1 SECOND WHERE $cond",$args)->rowCount()!==1)exit(33);
    echo $left;"""
    cmd=[str(D/'.local/php/php.exe'),'-r',cli]
    r=subprocess.run(cmd,cwd=D,input=json.dumps(dict(id=uid,kind=kind,hash=hashlib.sha256(token.encode()).hexdigest())),env={**os.environ,'BANHOI_DATA':str(data)},text=True,capture_output=True)
    assert r.returncode==0,('QA expiry',r.returncode)
    seconds=int(r.stdout)
    full=1800 if kind=='reset' else 900
    assert full-25<=seconds<=full,seconds
    notes[kind+'RemainingSeconds']=seconds
class Session:
    def __init__(self,b,width=1366):
        self.p=b.new_page(viewport={'width':width,'height':864},locale='vi-VN')
        self.p.set_default_timeout(8400)
        self.p.on('pageerror',lambda e:problems.append(type(e).__name__))
        self.p.on('request',lambda r:problems.append('external') if urlsplit(r.url).scheme in ['http','https'] and urlsplit(r.url).hostname!='127.0.0.1' else None)
        self.c=self.p.context.request
        self.csrf=self.get('boot')['csrf']
    def get(self,op,**a):
        r=self.c.get(base+'/api.php?op='+op,params=a)
        assert r.status==200,(op,r.status)
        return r.json()['data']
    def post(self,op,values=None,status=200):
        r=self.c.post(base+'/api.php?op='+op,data=values or {},headers={'Origin':base,'X-CSRF':self.csrf})
        assert r.status==status,(op,r.status,status)
        return r.json().get('data')
    def view(self,route,sel):
        self.p.goto(base+'/#'+route)
        self.p.locator(sel).first.wait_for()
        return self.p
def check_home(session,count):
    # Đối chiếu thẻ trò và danh sách cả khi trở về trang chủ mà không tải lại tab.
    info=session.get('home')
    assert len(info['rooms'])==info['stats']['waiting']==count
    assert sum(g['rooms'] for g in info['games'])==count
    assert next(g['rooms'] for g in info['games'] if g['slug']=='ludo')==count
    page=session.view('home','#home-games .game-card')
    expect(page.locator('#home-rooms .room-line')).to_have_count(count)
    card=page.locator('#home-games .game-card').filter(has_text='Cờ cá ngựa')
    expect(card.locator('.meta span').last).to_have_text(str(count)+' phòng mở')
    notes.setdefault('openLudo',[]).append(count)
    return page
problems=[]
with sync_playwright() as pw:
    b=pw.chromium.launch(channel='chrome')
    host,guest,third,anon=(Session(b,w) for w in (1366,390,1024,1366))
    if anon.get('rooms')['total']!=0:raise SystemExit('Cần hồ sơ QA không có phòng đang mở')
    p=check_home(anon,0)
    notes['createIfEmpty']=p.locator('nav.navigation [data-action=create]:visible').count()
    assert notes['createIfEmpty']==1
    assert p.locator('#home-games .game-card').count()==6 and p.locator('#searchbox input').is_visible()
    good('Trang chủ khi trống có tìm kiếm, sáu trò và danh sách phòng')
    games=anon.get('games')
    assert len(games)==6
    for g in games:
        assert all(g[k] for k in ['name','image_url','summary','instructions','genre','difficulty','duration_min','min_players','max_players'])
        p=anon.view('game/'+g['slug'],'.detail-head')
        expect(p.locator('.detail-head h1')).to_have_text(g['name'])
        expect(p.locator('.detail-head')).to_contain_text(g['genre'])
        expect(p.locator('.detail-head')).to_contain_text(str(g['duration_min'])+' phút')
        expect(p.locator('.detail-head')).to_contain_text(['','Dễ','Vừa','Khó'][g['difficulty']])
        expect(p.locator('.detail-head')).to_contain_text(str(g['max_players'])+' người')
        expect(p.locator('.detail-head')).to_contain_text(g['summary'])
        expect(p.locator('.detail-body .prose')).to_contain_text(g['instructions'].split('\n')[0])
        assert p.locator('.detail-head img').evaluate('el=>el.decode().then(()=>el.naturalWidth>0)')
    good('Khách mở đủ sáu trang trò chơi, tải ảnh và xem đủ thông tin danh mục')
    uname='doichieu'+secrets.token_hex(5)
    email=uname+'@example.test'
    pwd=secrets.token_hex(12)
    nickname='Người tổ chức '+uname[-6:]
    u=host.post('register',dict(username=uname,password=pwd,email=email,name=nickname))
    host.post('verify',dict(token=mail(email,'verify')))
    anon.post('forgot',dict(email=email))
    token=mail(email,'reset')
    test_timeout(u['id'],'reset',token)
    anon.post('reset',dict(token=token,password=secrets.token_hex(11)),410)
    assert host.get('boot')['user']['id']==u['id']
    good('Mật khẩu bcrypt và mã khôi phục lưu dạng băm, hạn 30 phút. Quá hạn trả 410')
    guest.post('guest',{'name':'Khách dự bàn'})
    third.post('guest',{'name':'Người thứ ba'})
    opt=dict(game='ludo',name='Chiều thứ bảy',capacity=3,seconds=45,access='public')
    anon.post('create',opt,401)
    guest.post('create',opt,403)
    guest.post('comment',dict(game='ludo',do='new',stars=5,body='Bài thử'),403)
    guest.post('ranked',dict(game='chess',capacity=2),403)
    host.post('create',{**opt,'capacity':5},422)
    good('Chặn khách tạo tùy chỉnh, đánh giá, đấu hạng và từ chối sức chứa vượt mức của trò')
    p=host.view('rooms','form.filters')
    notes['activeFilters']=p.locator('form.filters [name]').evaluate_all('els=>els.map(e=>e.name)')
    p.locator('nav.navigation button[data-action=create]').click()
    form=p.locator('form[data-form=room-options]')
    expect(form).to_be_visible()
    notes['createFields']=form.locator('[name]').evaluate_all('els=>els.map(e=>e.name)')
    p.keyboard.press('Escape')
    room=host.post('create',opt)
    try:
        obj=host.get('room',**room)
        code=obj['code']
        assert len(obj['seats'])==1 and obj['seats'][0]['user_id']==u['id']
        assert anon.get('rooms',q='Cờ cá ngựa',players=3,state='waiting',access='public')['total']==1
        assert anon.get('rooms',q='Cờ vua')['total']==0
        assert anon.get('rooms',q='chiều thứ bảy')['total']==1
        assert anon.get('rooms',game='ludo',players=2)['total']==0
        assert len(anon.get('home')['rooms'])==1
        good('Tìm theo tên bàn, trò, sức chứa, trạng thái và quyền vào. Chủ đã chiếm một ghế')
        p=check_home(anon,1)
        assert 'Chiều thứ bảy' in p.locator('#home-rooms').inner_text()
        notes['createIfWaiting']=p.locator('nav.navigation [data-action=create]:visible').count()
        notes['desktopNav']=p.locator('nav.navigation > *').all_inner_texts()
        assert notes['createIfWaiting']==notes['createIfEmpty']==1
        good('Thanh điều hướng luôn có Tạo phòng dù danh sách trống hoặc có bàn')
        shot(p,'trang-chu-co-phong')
        p.locator('#searchbox [name=q]').fill('Chiều thứ bảy')
        expect(p.locator('#suggest')).to_contain_text('Chiều thứ bảy')
        p.locator('#searchbox [name=q]').fill('Cờ cá ngựa')
        expect(p.locator('#suggest')).to_contain_text('Cờ cá ngựa')
        p.locator('#searchbox [name=q]').fill(nickname)
        expect(p.locator('#suggest')).to_contain_text(uname)
        good('Gợi ý tìm thấy trò, phòng và người có tên hiển thị tiếng Việt')
        p=anon.view('rooms','form.filters')
        p.locator('form.filters [name=q]').fill('Cờ cá ngựa')
        p.locator('form.filters [name=players]').select_option('3')
        p.locator('form.filters [type=submit]').click()
        p.wait_for_url('**/#rooms?*')
        expect(p.locator('article.room-line')).to_have_count(1)
        expect(p.locator('article.room-line')).to_contain_text('1/3')
        p.locator('form.filters [name=players]').select_option('2')
        p.locator('form.filters [type=submit]').click()
        expect(p.locator('article.room-line')).to_have_count(0)
        notes['capacity3free2foundForPlayers2']=False
        good('Bàn 1/3 còn 2 chỗ xuất hiện với sức chứa 3 và biến mất khi lọc 2')
        p.locator('form.filters [name=players]').select_option('')
        p.locator('form.filters [name=free]').select_option('2')
        p.locator('form.filters [type=submit]').click()
        expect(p.locator('article.room-line')).to_have_count(1)
        assert 'free=2' in p.url
        expect(p.locator('article.room-line')).to_contain_text('Còn 2 chỗ')
        p.reload()
        expect(p.locator('form.filters [name=free]')).to_have_value('2')
        expect(p.locator('article.room-line')).to_have_count(1)
        good('Chọn 2 chỗ trống thấy đúng bàn 1/3 sau cả khi tải lại')
        shot(p,'tim-phong-1366')
        p=guest.view('rooms?free=2','article.room-line')
        expect(p.locator('.room-status')).to_be_visible()
        expect(p.locator('.room-status')).to_contain_text('Đang chờ · Còn 2 chỗ')
        expect(p.locator('article.room-line')).to_contain_text('1/3')
        shot(p,'tim-phong-390')
        token=host.post('invite',room)['url'].rsplit('/',1)[1]
        test_timeout(u['id'],'invite',token)
        guest.post('join',dict(code=code,token=token),403)
        good('Vé mời lưu băm, hạn 15 phút. Vé đã hết hạn trả 403')
        for _ in range(3): guest.post('join',dict(code=code))
        assert len(host.get('room',**room)['seats'])==2
        guest.post('message',dict(room=room['id'],body='Mình đã vào bàn.'))
        assert host.get('messages',room=room['id'])['items'][0]['body']=='Mình đã vào bàn.'
        good('Khách có tên tạm vào ngay, nhắn tin được, gửi yêu cầu ba lần vẫn chỉ một ghế')
        guest.post('close',room,403)
        guest.post('settings',{**opt,**room},403)
        third.post('message',dict(room=room['id'],body='Người ngoài'),403)
        good('Chặn người không phải chủ đóng hoặc sửa bàn, chặn người ngoài gửi tin')
        stale=host.post('invite',room)['url'].rsplit('/',1)[1]
        host.post('settings',{**opt,**room,'name':'Chiều thứ bảy vui','capacity':2,'spectators':False})
        third.post('join',dict(code=code,token=stale),403)
        third.post('join',dict(code=code),409)
        assert anon.get('rooms',state='full')['total']==1 and anon.get('rooms',state='waiting')['total']==0
        check_home(anon,0)
        third.post('watch',dict(code=code),403)
        p=third.view('rooms?state=full','article.room-line')
        for w in (1366,390,320):
            p.set_viewport_size(dict(width=w,height=844))
            expect(p.locator('.room-line .no-watch')).to_contain_text('Không nhận')
            expect(p.locator('.room-line')).not_to_contain_text('Đã đóng')
            expect(p.locator('.room-line')).to_contain_text('Đủ người')
            assert not p.locator('.room-line button').count()
            assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
        # Thanh điều hướng cố định nằm dưới màn hình. Thử cuộn tới kết quả như người dùng.
        p.locator('article.room-line').evaluate("el=>el.scrollIntoView({block:'center',behavior:'instant'})")
        assert p.evaluate("document.querySelector('.room-status').getBoundingClientRect().bottom<=document.querySelector('nav.navigation').getBoundingClientRect().top")
        p.screenshot(path=str(out/'day-phong-320.png'),animations='disabled')
        good('Phòng đầy 2/2 vô hiệu vé cũ, chặn người mới và báo rõ khi không nhận khán giả')
        guest.post('leave',room)
        assert anon.get('rooms',state='waiting')['items'][0]['occupied']==1
        expect(anon.p.locator('#home-rooms .room-line')).to_have_count(1)
        check_home(anon,1)
        good('Rời trước ván sẽ trả ghế và đưa phòng từ đầy về đang chờ')
    finally:
        host.post('close',room)
    assert anon.get('rooms',q=code)['total']==0
    guest.post('join',dict(code=code),404)
    expect(anon.p.locator('#home-rooms .room-line')).to_have_count(0)
    check_home(anon,0)
    good('Phòng đã đóng không xuất hiện trong kết quả và từ chối mã cũ')
    assert notes['openLudo']==[0,1,0,1,0]
    good('Thẻ trò và danh sách khớp số bàn chờ khi tạo, đủ người, trả ghế và đóng phòng')
    assert not problems,problems
    b.close()
report=dict(at=datetime.now(timezone.utc).isoformat(),checks=tests,observations=notes,issues=problems)
(out/'doi-chieu.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf-8')
print(json.dumps(notes,ensure_ascii=False))
