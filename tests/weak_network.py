"""Kiểm tra đồng hồ khi HTTP chậm và khả năng chơi khi chỉ WebSocket bị ngắt."""
import json,sys,time
from layout import ART,URL,launch,sync_playwright,expect
from multiplayer import action,click,submitted,fill,move,ready,say,end_dialog

def run(engine,game='chess'):
    assert game in ('chess','co-tuong')
    suffix=engine if game=='chess' else f'{game}-{engine}'
    line=('e2e4','e7e5','g1f3') if game=='chess' else ('b2b9','a9b9','h2e2')
    if not __debug__:raise SystemExit('Cần bật assert.')
    errors=[];events=[];checks={}
    with sync_playwright() as pw:
        br=launch(pw,engine)
        a=br.new_page(locale='vi-VN',viewport={'width':1280,'height':900})
        b=br.new_page(locale='vi-VN',viewport={'width':390,'height':844})
        # Giữ HTTP hoạt động và đóng riêng kênh tín hiệu của người thứ hai.
        b.route('**/lib/socket.io.min.js*',lambda route:route.fulfill(status=200,content_type='application/javascript',body='/* Không tải được kênh tín hiệu. */'))
        for p in (a,b):
            p.set_default_timeout(13000)
            p.on('pageerror',lambda e:errors.append(type(e).__name__))
            p.on('request',lambda r:events.append('play') if 'api.php?op=play' in r.url else None)
            p.goto(URL)
            p.wait_for_selector('.hero')
        def late(route):
            res=route.fetch()
            time.sleep(2.4)
            route.fulfill(response=res)
        b.route('**/api.php?op=games&probe=1',late,times=1)
        drift=b.evaluate("""async()=>{
          const ui=await import('./assets/ui.js')
          await ui.get('games')
          const t=performance.now(), start=ui.now()
          await ui.get('games',{probe:1})
          return [Math.round(performance.now()-t),Math.round(ui.now()-start-(performance.now()-t))]
        }""")
        checks['delayedMs'],checks['driftMs']=drift
        assert drift[0]>=2350
        click(a,f'#home-games [data-game={game}]')
        a.locator('[name=mode][value=quick]').check(force=True)
        submitted(a,'play-options')
        a.wait_for_selector('.waiting-panel')
        code=a.locator('.code').inner_text().strip()
        b.goto(URL+'#rooms')
        action(b,'code')
        fill(b,'code',code)
        submitted(b,'join')
        ready(a,b)
        a.wait_for_selector('.connection.ok')
        assert not b.locator('.connection.ok').count()
        checks['socketDown']=True
        expect(b.locator('.connection.backup')).to_contain_text('Dự phòng')
        # Không còn cả kênh trực tiếp lẫn khả năng đọc HTTP, dù trình duyệt vẫn báo có mạng.
        blocked=[True]
        def read_room(route):
            if blocked[0]:route.abort('connectionreset')
            else:route.continue_()
        b.route('**/api.php?op=room&*',read_room)
        expect(b.locator('.connection')).to_contain_text('Đang nối lại',timeout=7000)
        blocked[0]=False
        expect(b.locator('.connection.backup')).to_contain_text('Dự phòng',timeout=7000)
        checks['restoredHTTP']=True
        b.screenshot(path=str(ART/f'fallback-{suffix}.png'),animations='disabled')
        # Cùng gốc thời gian trên máy QA. Tách độ trễ nhận dữ liệu khỏi thời gian tự động
        # cuộn tới nút, chạm, gõ chat và đóng hai hộp thoại trên hai trang khác nhau.
        a.evaluate("""()=>{
          const fetch0=window.fetch.bind(window)
          window.started={}
          window.fetch=(input,opts)=>{
            if(opts?.method==='POST' && typeof input==='string'){
               const op=new URL(input,location.href).searchParams.get('op')
               if(['play','message'].includes(op)){
                  const kind=op==='message'?'chat':JSON.parse(opts.body)?.action?.type==='resign'?'result':'move'
                  window.started[kind]=Date.now()
               }
            }
            return fetch0(input,opts)
          }
        }""")
        b.evaluate("""()=>{
          const got=window.got={}
          new MutationObserver(()=>{
            if(!got.move && document.querySelector('[data-version="1"]'))got.move=Date.now()
            if(!got.chat && document.querySelector('#messages .msg p')?.textContent.includes('Vẫn chơi được'))got.chat=Date.now()
            if(!got.result && document.querySelector('#modal[open] .final-box'))got.result=Date.now()
          }).observe(document.body,{subtree:true,childList:true,attributes:true})
        }""")
        # Gửi ngay sau khi phía khách đọc xong bàn, lúc đang xa lần quét kế tiếp nhất.
        with b.expect_response(lambda r:'api.php?op=room&' in r.url) as read:
            b.wait_for_timeout(80)
        assert read.value.status==200
        start=time.monotonic()
        move(a,line[0])
        say(a,'Vẫn chơi được qua mạng chậm')
        b.wait_for_selector('[data-version="1"]')
        checks['moveWallMs']=round((time.monotonic()-start)*1000)
        expect(b.locator('#messages')).to_contain_text('Vẫn chơi được',timeout=9000)
        checks['chatWallMs']=round((time.monotonic()-start)*1000)
        move(b,line[1])
        a.wait_for_selector('[data-version="2"]')
        start=time.monotonic()
        click(a,'[data-type=resign]')
        click(a,'#confirm-ok')
        end_dialog(a)
        end_dialog(b)
        checks['resultWallMs']=round((time.monotonic()-start)*1000)
        assert len(events)==3 and not errors and not b.locator('.connection.ok').count()
        sent,got=a.evaluate('window.started'),b.evaluate('window.got')
        for item in ['move','chat','result']:
            checks[item+'Ms']=got[item]-sent[item]
            assert checks[item+'Ms']>=0
        checks['posts']=len(events)
        action(a,'close-room')
        click(a,'#confirm-ok')
        a.wait_for_url('**/#rooms')
        b.wait_for_url('**/#rooms')
        br.close()
    print(engine,json.dumps(checks),flush=True)
    (ART/f'fallback-{suffix}.json').write_text(json.dumps(checks,indent=2),'utf8')
    assert abs(checks['driftMs'])<250 and max(checks[k] for k in ['moveMs','chatMs','resultMs'])<3500,checks
if __name__=='__main__':run(sys.argv[1] if len(sys.argv)>1 else 'chrome',sys.argv[2] if len(sys.argv)>2 else 'chess')
