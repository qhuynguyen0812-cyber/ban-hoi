"""Kiểm tra bộ đếm sảnh bằng hai trình duyệt độc lập trên QA không có người khác."""
import json, secrets, sys, time
from layout import URL, launch, sync_playwright, expect

def run(engine):
    if not __debug__ or URL!='http://127.0.0.1:8795/':
        raise SystemExit('Chỉ chạy trên QA.')
    errors=[]
    report={}
    with sync_playwright() as pw:
        browser=launch(pw,engine)
        def new(width=1366):
            return browser.new_context(locale='vi-VN', reduced_motion='reduce',
                viewport={'width':width,'height':844},is_mobile=width<500,has_touch=width<500)
        def home(ctx):
            p=ctx.new_page()
            p.on('pageerror',lambda e:errors.append(type(e).__name__))
            p.set_default_timeout(12000)
            with p.expect_response('**/api.php?op=boot*') as loaded:
                p.goto(URL)
            p.wait_for_selector('#stats')
            return p,loaded.value.json()['data']['home']['stats']
        def count(p,n,timeout=9500):
            expect(p.locator('#stats b').first).to_have_text(str(n),timeout=timeout)
        def read(p):
            return p.evaluate("""async()=> (await import('./assets/ui.js')).get('stats')""")
        def join(p,op,data):
            p.evaluate("""async ([op,body])=>{await (await import('./assets/ui.js')).post(op,body)}""",[op,data])
            p.reload()
            p.wait_for_selector('.profile-toggle')
        def logout(p):
            p.locator('.profile-toggle').click()
            p.locator('[data-action=logout]').click()
            p.wait_for_selector('.auth-actions')
        try:
            viewer,start=home(new())
            assert start['online']==start['playing']==0,'Dùng hồ sơ QA trống, đợi người chơi thử khác rời sảnh.'
            count(viewer,0)
            guest=new(390)
            a,_=home(guest)
            join(a,'guest',{'name':'QA '+secrets.token_hex(4)})
            count(a,1)
            expect(a.locator('#stats')).to_contain_text('(bạn)')
            begin=time.monotonic()
            count(viewer,1)
            report['joinMs']=round(1000*(time.monotonic()-begin))
            assert read(viewer)=={'online':1,'playing':0,'includesMe':False}
            assert read(a)['includesMe'] is True
            # Giữ một phản hồi cũ của sảnh quan sát đến khi tài khoản thứ hai đã vào.
            viewer.evaluate("""async()=>{
                const original=window.fetch
                let ready
                const held=new Promise(resolve=>ready=resolve)
                window.fetch=async(...args)=>{
                    if(!String(args[0]).includes('op=stats'))return original(...args)
                    window.fetch=original
                    const res=await original(...args)
                    return new Promise(resolve=>{
                        window.releaseStats=()=>resolve(res)
                        ready()
                    })
                }
                window.dispatchEvent(new Event('online'))
                await Promise.race([held,new Promise((_,fail)=>setTimeout(()=>fail(Error('Thiếu lần đọc số liệu')),6000))])
            }""")
            other,snapshot=home(guest)
            assert snapshot['online']==1 and snapshot['includesMe']
            other.close()
            count(a,1)
            a.locator('.online-count').tap()
            expect(a.locator('dialog[open]')).to_contain_text('25 giây')
            a.keyboard.press('Escape')
            # Một tài khoản trên hai thiết bị, cộng thêm một người chơi khách.
            member,_=home(new())
            credentials={'username':'truc'+secrets.token_hex(5),'password':secrets.token_hex(14)}
            join(member,'register',credentials)
            second,_=home(new())
            join(second,'login',credentials)
            count(member,2)
            count(second,2)
            viewer.evaluate("window.dispatchEvent(new Event('online'))")
            count(viewer,2)
            viewer.evaluate("window.releaseStats()")
            viewer.wait_for_timeout(150)
            count(viewer,2,400)
            report['lateResponse']=True
            count(a,2)
            expect(a.locator('#stats')).to_contain_text('gồm bạn')
            assert read(a)['online']==2
            logout(member)
            assert read(viewer)['online']==2
            logout(second)
            assert read(viewer)['online']==1
            count(second,1)
            count(a,1)
            member.context.close()
            second.context.close()
            report['tabsAndDevices']=True
            # Ngắt mạng không được giữ lại số cũ như thể vẫn đang kết nối.
            viewer.evaluate("window.dispatchEvent(new Event('offline'))")
            expect(viewer.locator('#stats b')).to_have_count(0)
            viewer.evaluate("window.dispatchEvent(new Event('online'))")
            count(viewer,1)
            report['reconnect']=True
            # Đóng trình duyệt mà không đăng xuất thành viên. Phiên còn hạn
            # nhưng sau 25 giây không được giữ chỗ cho lần đăng nhập kế tiếp.
            dormant,_=home(new())
            join(dormant,'login',credentials)
            count(viewer,2)
            dormant.context.close()
            # Thẻ sảnh ẩn không tự duy trì trạng thái trực tuyến vô hạn.
            a.evaluate("""()=>{
                Object.defineProperty(document,'hidden',{configurable:true,value:true})
                document.dispatchEvent(new Event('visibilitychange'))
            }""")
            count(viewer,0,34000)
            # Khi nối lại mạng, thẻ sảnh vẫn đang ẩn không được tự báo có mặt.
            hidden_pulses=[]
            a.on('request',lambda r:hidden_pulses.append(1) if 'op=pulse' in r.url else None)
            a.evaluate("window.dispatchEvent(new Event('online'))")
            a.wait_for_timeout(350)
            assert not hidden_pulses and read(viewer)['online']==0
            report['hiddenReconnect']=True
            a.evaluate("""()=>{
                delete document.hidden
                document.dispatchEvent(new Event('visibilitychange'))
            }""")
            count(a,1,4000)
            count(viewer,1)
            report['visibility']=True
            # Đóng tab cuối mà không đăng xuất. Giữ cookie QA để quay lại.
            a.close()
            left=time.monotonic()
            count(viewer,0,34000)
            report['expiryMs']=round(1000*(time.monotonic()-left))
            back,snapshot=home(guest)
            assert snapshot['online']==1 and snapshot['includesMe'],'Ngay phản hồi đầu tiên phải có người vừa quay lại.'
            count(back,1)
            count(viewer,1)
            report['returnAtBoot']=True
            logout(back)
            assert read(viewer)['online']==0
            count(back,0)
            count(viewer,0)
            current,_=home(new())
            join(current,'login',credentials)
            count(current,1)
            current.evaluate("""async()=>{await (await import('./assets/ui.js')).post('refresh',{})}""")
            assert read(current)=={'online':1,'playing':0,'includesMe':True}
            report['refresh']=True
            logout(current)
            assert read(viewer)['online']==0,'Phiên cũ đã im lặng vẫn bị tính'
            report['idleDevice']=True
            assert not errors,errors
            report['logout']=True
            print(engine,json.dumps(report,ensure_ascii=False),flush=True)
        finally:
            browser.close()

if __name__=='__main__':run(sys.argv[1] if len(sys.argv)>1 else 'chrome')
