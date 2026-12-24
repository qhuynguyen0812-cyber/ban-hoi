"""Ba thẻ QA cùng chia sẻ ghế. Chỉ bỏ cookie truy cập của trình duyệt thử."""
from layout import ART,URL,launch,sync_playwright,expect
from multiplayer import click,action,submitted,fill,ready,move,end_dialog
from full_games import read
from urllib.parse import parse_qs,urlsplit
import hashlib,json,sys,time

def run(engine):
    if not __debug__ or URL!='http://127.0.0.1:8795/':raise SystemExit('Chỉ chạy trên QA.')
    errors=[];renewals=[];moves=[];tabs=[];closed=False
    with sync_playwright() as pw:
        br=launch(pw,engine)
        ctx=br.new_context(locale='vi-VN',viewport={'width':1024,'height':800})
        def watch(page):
            page.set_default_timeout(12500)
            page.on('pageerror',lambda e: errors.append(type(e).__name__))
            def response(r):
                name=parse_qs(urlsplit(r.url).query).get('op',[''])[0]
                if name=='refresh':renewals.append(r.status)
                if name=='play':moves.append(r.status)
                # Chỉ bỏ qua lần đọc phòng đã đóng khi dọn bàn.
                if r.status>=400 and not (closed and name=='room' and r.status in (403,404)):
                    errors.append([name,r.status])
            page.on('response',response)
            return page
        a=watch(ctx.new_page());tabs.append(a)
        b=watch(br.new_page(locale='vi-VN',viewport={'width':390,'height':844}))
        try:
            a.goto(URL)
            click(a,'#home-games [data-game=chess]')
            click(a,'[name=mode][value=quick]')
            submitted(a,'play-options')
            a.wait_for_selector('.waiting-panel')
            room=int(a.url.split('/')[-1])
            code=a.locator('.code').inner_text().strip()
            b.goto(URL+'#rooms')
            action(b,'code');fill(b,'code',code);submitted(b,'join')
            b.wait_for_selector('.waiting-panel')
            for i in range(2):
                p=watch(ctx.new_page())
                p.goto(a.url)
                p.wait_for_selector('.waiting-panel')
                tabs.append(p)
            ready(a,b)
            for p in tabs:
                p.wait_for_selector('.connection.ok')
                p.wait_for_selector('.board-label[data-version="0"]')
                assert p.evaluate('!!navigator.locks')
            first=read(a,room)
            assert first['me']==0 and len(first['people'])==2
            mid=first['id']
            move(a,'e2e4')
            for p in tabs+[b]:p.wait_for_selector('.board-label[data-version="1"]')
            # Tải lại cả ba thẻ sau khi cookie 15 phút mất, giữ nguyên phiên làm mới.
            # Ván dài trong tables.py kiểm tra độc lập đồng hồ thật.
            for p in tabs:p.goto('about:blank')
            name='bh_'+hashlib.sha256(URL.rstrip('/').encode()).hexdigest()[:10]+'_access'
            ctx.add_cookies([dict(name=name,url=URL,value='',expires=int(time.time())-1,httpOnly=True)])
            dest=URL+'#room/'+str(room)
            for p in tabs:p.goto(dest,wait_until='commit')
            for p in tabs:
                p.wait_for_selector('.connection.ok')
                p.wait_for_selector('.board-label[data-version="1"]')
                assert read(p,room)['id']==mid and read(p,room)['me']==0
            assert renewals==[200],renewals
            # Mất cả mạng rồi vào lại với 3 thẻ, đối thủ đã đánh nước mới.
            ctx.set_offline(True)
            for p in tabs:p.evaluate("window.dispatchEvent(new Event('offline'))")
            move(b,'e7e5')
            b.wait_for_selector('.board-label[data-version="2"]')
            ctx.set_offline(False)
            for p in tabs:p.evaluate("window.dispatchEvent(new Event('online'))")
            for p in tabs:
                p.wait_for_selector('.connection.ok')
                p.wait_for_selector('.board-label[data-version="2"]')
            move(tabs[2],'g1f3')
            for p in tabs+[b]:p.wait_for_selector('.board-label[data-version="3"]')
            click(b,'[data-type=resign]');click(b,'#confirm-ok')
            for p in tabs+[b]:
                p.wait_for_selector('#modal[open] .final-box')
                assert not p.locator('.notice.bad').count()
            q=b.request.get(URL+f'api.php?op=replay&id={mid}&seq=4').json()['data']
            assert q['version']==len(q['log'])==4
            assert [p['outcome'] for p in q['people']]==['win','loss']
            assert moves==[200]*4 and renewals==[200] and not errors,(moves,renewals,errors)
            for p in tabs+[b]:end_dialog(p)
            closed=True
            action(a,'close-room');click(a,'#confirm-ok')
            a.wait_for_url('**/#rooms')
            data=dict(engine=engine,version=br.version,tabs=len(tabs),match=mid,refresh=renewals,play=moves,
                      offlineVersion=2,final=q['version'],errors=errors)
            (ART/f'tabs-{engine}.json').write_text(json.dumps(data,indent=2)+'\n','utf8')
            print(data,flush=True)
        finally:
            ctx.set_offline(False)
            if not closed and not a.is_closed():
                print('Giải phóng phòng thử',errors,renewals,moves,flush=True)
                try:
                    if b.locator('[data-type=resign]').count():
                        click(b,'[data-type=resign]');click(b,'#confirm-ok')
                    if not a.url.startswith(URL+'#room/'):a.goto(URL+'#room/'+str(room))
                    if a.locator('#modal[open] .final-box').count():end_dialog(a)
                    if a.locator('.waiting-panel').count():
                        action(a,'close-room');click(a,'#confirm-ok')
                        a.wait_for_url('**/#rooms')
                except Exception as exc:print('Cần kiểm tra QA',type(exc).__name__,flush=True)
            br.close()

if __name__=='__main__':run(sys.argv[1] if len(sys.argv)>1 else 'chrome')
