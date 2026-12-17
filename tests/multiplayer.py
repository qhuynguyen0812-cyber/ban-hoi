"""Chạy các luồng người dùng trên ba trình duyệt và một phiên quản trị riêng."""
import json,os,re,secrets,time
from layout import ROOT,ART,URL,launch,sync_playwright,view
from playwright.sync_api import expect

def click(p,selector):
    p.locator(selector).first.click()

def action(p,op):
    click(p,f'[data-action="{op}"]:visible')

def fill(p,name,val,scope='#modal[open] '):
    p.locator(scope+'[name="'+name+'"]').fill(val)

def submitted(p,op):
    click(p,'[data-form="'+op+'"] button[type=submit]')
    if p.locator('#modal[open] [data-form="'+op+'"]').count():
        p.locator('#modal[open] [data-form="'+op+'"]').wait_for(state='hidden',timeout=6000)

def openpage(p,route,tag):
    p.goto(URL+'#'+route)
    p.locator(tag).first.wait_for()

def login(p,user,pw,new=False):
    p.goto(URL)
    op='register' if new else 'login'
    action(p,op)
    fill(p,'username',user)
    fill(p,'password',pw)
    if new:fill(p,'repeat',pw)
    submitted(p,op)
    p.wait_for_selector('button.profile-toggle')
    expect(p.locator('#account-list')).to_contain_text('@'+user)
    return int(p.locator('#account-list a[href^="#profile/"]').get_attribute('href').split('/')[-1])

def capture(p,name):
    info=view(p,'#main',p.viewport_size['width'],p.viewport_size['height'],name='ui-'+name)
    assert not info['overflow'] and not info['broken'] and not info['clipped'],(name,info)

def say(p,body):
    fill(p,'body',body,'#chat ')
    click(p,'.message-form button')
    p.locator('#messages .own').filter(has_text=body).last.wait_for()

def ready(a,b):
    action(b,'ready')
    expect(a.locator('[data-action=start]')).to_be_enabled()
    action(a,'start')
    for page in [a,b]:
        page.wait_for_selector('.chess-board')

def move(p,uci):
    p.wait_for_selector('.turn-label.mine')
    click(p,'[data-square="'+uci[:2]+'"]')
    click(p,'.legal[data-square="'+uci[2:]+'"]')

def end_dialog(p):
    p.wait_for_selector('#modal[open] .final-box')
    click(p,'#modal .modal-top button')
    p.wait_for_selector('.waiting-panel')

def run():
    errors=[]
    checks=[]
    def done(t):
        checks.append(t)
        print('OK',t,flush=True)
    with sync_playwright() as pw:
        chrome=launch(pw,'chrome');edge=launch(pw,'msedge');fox=launch(pw,'firefox')
        pages=[]
        for which,width in [(chrome,1440),(edge,390),(fox,768),(chrome,1280)]:
            ctx=which.new_context(viewport={'width':width,'height':900},locale='vi-VN')
            p=ctx.new_page()
            p.set_default_timeout(10000)
            p.on('pageerror',lambda exc:errors.append(str(exc)))
            def response(r,p=p):
                if r.status<400:return
                # Sau khi đóng bàn, trình khách có thể nhận 404 cho phòng cũ.
                if r.status in (403,404) and 'op=room&' in r.url:return
                errors.append((r.status,r.url.split('?op=')[-1].split('&')[0][:40]))
            p.on('response',response)
            pages.append(p)
        a,b,w,admin=pages
        name='tin'+secrets.token_hex(4);peer='nga'+secrets.token_hex(4)
        password=secrets.token_hex(12)
        try:
            aid=login(a,name,password,True)
            bid=login(b,peer,secrets.token_hex(12),True)
            assert aid!=bid
            action(a,'account')
            click(a,'#account-list a[href^="#profile/"]')
            action(a,'edit-profile')
            fill(a,'name','Minh An')
            fill(a,'country','vn')
            fill(a,'bio','Mình thích cờ <b>vua</b> & chơi cùng bạn bè.')
            click(a,'.faces label:nth-child(2)')
            a.locator('select[name=experience]').select_option('regular')
            a.locator('input[name=favorites][value=chess]').check()
            a.locator('input[name=favorites][value=pho]').check()
            submitted(a,'profile.save')
            expect(a.locator('.profile-head h1')).to_have_text('Minh An')
            expect(a.locator('.profile-head p')).to_contain_text('<b>vua</b>')
            assert a.locator('.profile-head p b').count()==0
            expect(a.locator('.interests')).to_contain_text('Chơi thường xuyên')
            expect(a.locator('.interests a')).to_have_count(2)
            capture(a,'profile')
            openpage(b,'settings','.settings-page')
            b.locator('select[name=theme]').select_option('dark')
            b.locator('input[name=sound_on]').uncheck()
            submitted(b,'preferences')
            expect(b.locator('html')).to_have_attribute('data-bs-theme','dark')
            b.reload()
            b.wait_for_selector('.settings-page')
            assert not b.locator('input[name=sound_on]').is_checked()
            capture(b,'settings-mobile')
            done('Tài khoản, hồ sơ, hiển thị an toàn và tùy chọn sau tải lại')
            a.locator('#searchbox input').fill(peer)
            click(a,'#suggest a[href="#profile/'+str(bid)+'"]')
            action(a,'friend')
            openpage(b,'friends','[data-op=accept]')
            click(b,'[data-op=accept]')
            click(b,'a[href="#dm/'+str(aid)+'"]')
            openpage(a,'dm/'+str(bid),'#chat')
            say(a,'Chào Nga 🎲')
            expect(b.locator('#messages')).to_contain_text('Chào Nga 🎲')
            click(b,'[data-action=react][data-text="👍"]')
            expect(a.locator('#messages')).to_contain_text('👍')
            capture(b,'dm-mobile')
            done('Gợi ý tìm kiếm, kết bạn, tin riêng và biểu cảm đồng bộ')
            openpage(a,'rooms','form.filters')
            action(a,'create')
            fill(a,'name','Bàn cờ đầu giờ')
            a.locator('#modal [name=game]').select_option('chess')
            a.locator('#modal [name=access]').select_option('pin')
            fill(a,'pin','014672')
            a.locator('#modal [name=seconds]').select_option('60')
            submitted(a,'room-options')
            a.wait_for_selector('.waiting-panel')
            code=a.locator('.code').inner_text().strip()
            assert re.fullmatch(r'\d{6}',code)
            action(a,'invite')
            action(a,'invite-link')
            link=a.locator('#modal input[name=url]').input_value()
            assert link.startswith(URL+'?room='+code+'#invite/'+code+'/')
            a.keyboard.press('Escape')
            b.goto(link)
            b.wait_for_selector('[data-form=join]')
            assert b.locator('meta[property="og:title"]').get_attribute('content')=='Một lời mời từ Bàn Hội'
            assert b.locator('input[name=pin]').count()==0
            submitted(b,'join')
            b.wait_for_selector('[data-action=ready]')
            openpage(w,'rooms','form.filters')
            action(w,'code')
            fill(w,'code',code);fill(w,'pin','014672')
            fill(w,'name','Khán giả')
            w.locator('#modal input[name=watch]').check()
            submitted(w,'join')
            w.wait_for_selector('.waiting-panel')
            assert not w.locator('.message-form').count()
            assert not w.locator('[data-action=ready],[data-action=start]').count()
            say(b,'Chúc bạn may mắn!')
            expect(a.locator('#messages')).to_contain_text('Chúc bạn may mắn!')
            expect(w.locator('#messages')).to_contain_text('Chúc bạn may mắn!')
            expect(a.locator('[data-action=start]')).to_be_disabled()
            capture(a,'lobby');capture(b,'lobby-mobile')
            done('Phòng riêng, liên kết mời, mã sáu số, chat và khán giả')
            ready(a,b)
            w.wait_for_selector('.chess-board')
            assert w.locator('.square-cell:enabled').count()==0
            assert w.locator('[data-type=resign]').count()==0
            a.locator('.square-cell[tabindex="0"]').focus()
            a.keyboard.press('ArrowRight')
            expect(a.locator('.square-cell:focus')).to_have_attribute('data-square','f2')
            a.keyboard.press('Space')
            a.keyboard.press('ArrowUp')
            expect(a.locator('.square-cell:focus')).to_have_attribute('data-square','f3')
            a.keyboard.press('Enter')
            move(b,'e7e5')
            a.reload()
            a.wait_for_selector('.board-label[data-version="2"]')
            move(a,'g2g4')
            w.wait_for_selector('.board-label[data-version="3"]')
            capture(b,'before-mate-mobile')
            capture(w,'spectator-tablet')
            move(b,'d8h4')
            for page in (a,b,w):
                page.wait_for_selector('#modal[open] .final-box')
                expect(page.locator('.final-box')).to_contain_text('Chiếu hết')
            expect(b.locator('.final-box h2')).to_have_text('Bạn thắng!')
            expect(a.locator('.final-box h2')).to_contain_text('Bạn thua')
            assert not w.locator('#modal a[href^="#replay/"]').count()
            for page in (a,b,w):end_dialog(page)
            done('Hai trình duyệt chơi đến chiếu hết, tải lại giữa ván, người xem thấy kết quả')
            ready(a,b)
            action(a,'flip')
            click(a,'[data-type=offer]')
            click(b,'[data-type=accept]')
            expect(a.locator('#modal[open] .final-box h2')).to_have_text('Ván hòa')
            for page in (a,b,w):end_dialog(page)
            action(w,'leave');click(w,'#confirm-ok')
            w.wait_for_url('**/#rooms')
            action(a,'close-room');click(a,'#confirm-ok')
            for page in (a,b):page.wait_for_url('**/#rooms')
            done('Chơi lại, xin hòa, đồng ý, rời và đóng phòng')
            for page in (a,b):
                openpage(page,'ranking','[data-action=play-options][data-mode=ranked]')
                click(page,'[data-action=play-options][data-mode=ranked]')
                submitted(page,'play-options')
                if page is a:page.wait_for_selector('[data-action=cancel]')
            for page in (a,b):page.wait_for_selector('.chess-board')
            click(a,'[data-type=resign]');click(a,'#confirm-ok')
            for page in (a,b):
                page.wait_for_url('**/#result/*')
                page.wait_for_selector('.final-box')
            expect(b.locator('main')).to_contain_text('1.216 Elo')
            expect(a.locator('main')).to_contain_text('1.184 Elo')
            done('Ghép hạng thời gian thực và cộng trừ Elo')
            openpage(a,'game/chess','.detail-head')
            action(a,'review')
            click(a,'.star-choice label:nth-child(4)')
            rev='Chơi cờ rất vui '+name
            fill(a,'body',rev)
            submitted(a,'comment')
            a.locator('.comment').filter(has_text=rev).first.wait_for()
            openpage(b,'game/chess','.detail-head')
            block=b.locator('.comment').filter(has_text=rev).first
            block.locator('[data-action=like]').click()
            block.locator('[data-action=like].pale').wait_for()
            block.locator('[data-action=reply]').click()
            fill(b,'body','Hẹn chơi lại nhé!')
            submitted(b,'comment')
            b.locator('.comment.reply').filter(has_text='Hẹn chơi lại nhé!').first.wait_for()
            capture(b,'review')
            done('Đánh giá, thích và trả lời')
            openpage(a,'contact','[data-action=support]')
            action(a,'support')
            ticket='Kiểm tra phản hồi '+name
            fill(a,'body',ticket)
            submitted(a,'support')
            user,pw0=[s.split(': ',1)[1] for s in (ROOT/'.local/qa/QUAN-TRI.txt').read_text(encoding='utf-8-sig').splitlines()[:2]]
            login(admin,user,pw0)
            openpage(admin,'admin','.chart')
            assert admin.locator('.chart>div').count()==14
            capture(admin,'admin')
            openpage(admin,'admin/reports','.admin-row')
            admin.locator('.admin-row').filter(has_text=ticket).locator('[data-value=resolved]').click()
            fill(admin,'reply','Nhóm đã nhận phản hồi của bạn.')
            fill(admin,'reason','Kiểm thử hỗ trợ')
            submitted(admin,'admin')
            openpage(a,'inbox','.inbox-row')
            expect(a.locator('main')).to_contain_text('Nhóm đã nhận phản hồi của bạn.')
            action(a,'read-all')
            expect(a.locator('#unread')).to_be_hidden()
            done('Báo lỗi, quản trị trả lời, biểu đồ 14 ngày và thông báo')
            assert not errors,errors
            report={'checks':checks,'issues':errors,'versions':{b.browser_type.name+str(i):b.version for i,b in enumerate((chrome,edge,fox))}}
            (ART/'multiplayer.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        except Exception:
            for i,p in enumerate(pages):
                print(i,p.url.split('?')[0].split('#invite')[0],p.locator('.notice,.form-error').all_inner_texts()[:3])
                if not p.locator('[type=password]:visible').count() and not p.locator('[name=url]:visible').count():
                    p.screenshot(path=str(ART/f'e2e-failed-{i}.png'),animations='disabled')
            print('Lỗi trang',errors)
            raise
        finally:
            for browser in (chrome,edge,fox):browser.close()

if __name__=='__main__':run()
