"""Kiểm tra hủy tải trang, quay lại bàn và đồng bộ hai người trên QA."""
from playwright.sync_api import expect,sync_playwright,Error
import sys,time
from browser_log import Journal
from touch import ART,target

def interrupt(page,base):
    """Giữ yêu cầu lấy trang kế tiếp, để bàn hiện tại có thời gian nhận tín hiệu."""
    old=page.evaluate('performance.timeOrigin')
    pending=[]
    page.route(base,lambda r:pending.append(r),times=1)
    page.evaluate('setTimeout(()=>location.reload(),0)')
    deadline=time.monotonic()+6
    while not pending and time.monotonic()<deadline:page.wait_for_timeout(25)
    assert len(pending)==1 and pending[0].request.is_navigation_request()
    return pending[0],old

def cancel(page,route,old):
    with page.expect_event('requestfailed',predicate=lambda q:q==route.request):
        route.abort('aborted')
    assert old==page.evaluate('performance.timeOrigin')

def release(route):
    # Playwright 1.40 cần giải phóng route đang giữ kể cả khi mạng đã hủy.
    # Bản mới tự giải phóng khi nhận requestfailed.
    try:route.abort('aborted')
    except Error as exc:
        if not route.request.failure or not str(exc).endswith('Route is already handled!'):raise

def run(engine):
    from multiplayer import action,click,fill,submitted,ready,move,say,end_dialog
    base=target('qa',engine)
    with sync_playwright() as pw:
        br=pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(channel=engine)
        a=br.new_page(locale='vi-VN',viewport={'width':390,'height':844})
        b=br.new_page(locale='vi-VN',viewport={'width':1280,'height':800})
        log=Journal(ART/f'navigation-return-{engine}.json','qa',engine,br.version)
        posts=[]
        for p in [a,b]:
            p.set_default_timeout(12000)
            log.watch(p,'chess',base)
            p.on('request',lambda r:posts.append(r.method) if r.url==base+'api.php?op=play' else None)
        def passed(**extra):
            log.data['checks'].append(dict(step=log.step,posts=len(posts),**extra))
            log.save()
            print(engine,log.step,extra,flush=True)
        try:
            log.step='cancel-boot'
            # Khởi động lại khi trình duyệt ngắt cả lần đọc boot đầu và lần tải thay thế.
            held=[]
            a.route('**/api.php?op=boot*',lambda r:held.append(r),times=1)
            with a.expect_request('**/api.php?op=boot*') as boot:
                a.goto(base)
            # Playwright có thể báo request trước khi chạy hàm giữ route.
            # Đợi đúng GET khởi động rồi mới tạo lần tải thay thế.
            end=time.monotonic()+4
            while not held and time.monotonic()<end:a.wait_for_timeout(10)
            assert len(held)==1 and held[0].request.url==boot.value.url and boot.value.method=='GET'
            pending,old=interrupt(a,base)
            assert not held[0].request.is_navigation_request() and pending is not held[0]
            cancel(a,pending,old)
            assert held[0].request.failure
            release(held[0])
            a.wait_for_selector('.hero')
            assert not a.locator('.notice.bad').count()
            passed(recovered=True)
            log.step='join'
            click(a,'#home-games [data-game=chess]')
            click(a,'[name=mode][value=quick]')
            submitted(a,'play-options')
            a.wait_for_selector('.waiting-panel')
            code=a.locator('.code').inner_text().strip()
            b.goto(base+'#rooms')
            action(b,'code')
            fill(b,'code',code)
            submitted(b,'join')
            ready(a,b)
            for p in [a,b]:p.wait_for_selector('.connection.ok')
            room=a.url.split('/')[-1]
            board=a.locator('.board-label')
            match=board.get_attribute('data-match')
            def same(n):
                a.wait_for_selector('.connection.ok')
                expect(board).to_have_attribute('data-match',match)
                expect(board).to_have_attribute('data-version',str(n))
                expect(b.locator('.board-label')).to_have_attribute('data-version',str(n))
                assert len(posts)==n
                assert not a.locator('.notice.bad').count()
            same(0)
            passed(connected=True)
            log.step='cancel-during-chat'
            draft=a.locator('.message-form input')
            draft.fill('Tin chưa gửi')
            pending,old=interrupt(a,base)
            say(b,'Đang đợi đối thủ')
            cancel(a,pending,old)
            expect(a.locator('#messages .msg p')).to_have_text('Đang đợi đối thủ')
            expect(draft).to_have_value('Tin chưa gửi')
            same(0)
            passed(chat=True,draft=True)
            move(a,'e2e4')
            same(1)
            log.step='cancel-during-reply'
            pending,old=interrupt(a,base)
            move(b,'e7e5')
            b.wait_for_selector('.board-label[data-version="2"]')
            a.wait_for_timeout(180)
            cancel(a,pending,old)
            same(2)
            expect(draft).to_have_value('Tin chưa gửi')
            passed(sameMatch=True,version=2)
            log.step='back'
            old=a.evaluate('performance.timeOrigin')
            a.goto('about:blank')
            say(b,'Chào khi quay lại')
            a.go_back()
            same(2)
            expect(a.locator('#messages .msg p')).to_have_count(2)
            expect(a.locator('#messages .msg p').last).to_have_text('Chào khi quay lại')
            passed(sameMatch=True,chat=True,sameDocument=old==a.evaluate('performance.timeOrigin'))
            # Quay lại có thể tải hẳn trang mới. Thử riêng cặp sự kiện khi trình duyệt giữ trang cũ.
            log.step='cached-events'
            result=a.evaluate("""async id=>{
                const {get}=await import('./assets/ui.js')
                const event=name=>new PageTransitionEvent(name,{persisted:true})
                dispatchEvent(event('pagehide'))
                let stopped
                try{await get('room',{id})}catch(e){stopped=e.name}
                dispatchEvent(event('pageshow'))
                return [stopped,(await get('room',{id})).match.version]
            }""",room)
            assert result==['AbortError',2],result
            same(2)
            passed(simulated=True,blocked=result[0],restoredVersion=result[1])
            log.step='retry'
            # Mất lần đọc đầu khi vẫn ở bàn. Phải thử đúng một lần nữa.
            reads=[]
            def fail_once(route):
                reads.append('request')
                if len(reads)==1:route.abort('connectionreset')
                else:route.continue_()
            pattern='**/api.php?op=room&*probe=1'
            a.route(pattern,fail_once)
            version=a.evaluate("""async id=>{
                const {get}=await import('./assets/ui.js')
                return (await get('room',{id,probe:1})).match.version
            }""",room)
            assert version==2 and len(reads)==2
            a.unroute(pattern,fail_once)
            passed(tries=len(reads),version=version)
            log.step='finish'
            move(a,'g1f3')
            same(3)
            click(b,'[data-type=resign]')
            click(b,'#confirm-ok')
            for p in [a,b]:end_dialog(p)
            replay=a.request.get(base+'api.php?op=replay&id='+match+'&seq=4').json()['data']
            assert replay['version']==len(replay['log'])==4 and posts==['POST']*4
            action(a,'close-room')
            click(a,'#confirm-ok')
            for p in [a,b]:p.wait_for_url('**/#rooms')
            passed(replay=len(replay['log']),closed=True)
        except Exception as exc:
            log.issue('test',name=type(exc).__name__)
            raise
        finally:
            br.close()
        log.finish()

if __name__=='__main__':run(sys.argv[1])
