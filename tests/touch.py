"""Dùng sự kiện chạm thật của Playwright trên màn hình di động mô phỏng, chỉ với QA và trial."""
from pathlib import Path
import json,sys
from playwright.sync_api import expect,sync_playwright

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'output/playwright'
BOARDS={'chess':'.chess-board','sac':'.color-table','ludo':'.ludo-board','pho':'.town-board'}

def run(profile,engine):
    if not __debug__ or profile not in ('qa','trial') or engine not in ('chrome','webkit'):
        raise SystemExit('Cần hồ sơ qa hoặc trial, Chrome hoặc WebKit và bật assert.')
    config=json.loads((ROOT/'.local'/profile/'config.json').read_text('utf-8-sig'))
    port=8795 if profile=='qa' else 8805
    base=f'http://127.0.0.1:{port}/'
    assert config['url']==base[:-1] and config['originSocket']==f'http://127.0.0.1:{port+1}'
    assert config['db']['host']=='127.0.0.1' and config['db']['port']==port+24572
    assert config['mail']['mode']=='preview' and not config.get('friendsOnly')
    ART.mkdir(parents=True,exist_ok=True)
    checks=[]
    issues=[]
    with sync_playwright() as pw:
        br=pw.chromium.launch(channel='chrome') if engine=='chrome' else pw.webkit.launch()
        version=br.version
        for slug,board in BOARDS.items():
            page=br.new_page(is_mobile=True,has_touch=True,locale='vi-VN',device_scale_factor=2,
                viewport={'width':360,'height':800},color_scheme='dark' if slug in ('chess','pho') else 'light')
            page.set_default_timeout(11000)
            page.on('pageerror',lambda e:issues.append(type(e).__name__))
            page.on('response',lambda r:issues.append(r.status) if r.status>=500 else None)
            page.on('request',lambda r:issues.append('external') if r.url.startswith('http') and not r.url.startswith(base) else None)
            # WebKit trên Windows báo maxTouchPoints=0 kể cả khi phát sự kiện chạm.
            # Đếm cặp sự kiện của trình duyệt, kể cả sau khi tải lại trang.
            page.add_init_script("""(() => {
                const counts={down:0,up:0}
                window.testTouch=counts
                for(const key of ['down','up']) addEventListener('pointer'+key,event=>{
                    if(event.isTrusted && event.pointerType==='touch')counts[key]++
                },true)
            })()""")
            taps=[]
            sizes=[]
            match=None
            def tap(selector):
                before=page.evaluate('window.testTouch')
                page.locator(selector).first.tap()
                after=page.evaluate('window.testTouch')
                assert all(after[k]==before[k]+1 for k in ('down','up')),(engine,slug,selector,before,after)
                taps.append(selector)
            def action(name):
                tap(f'[data-action="{name}"]:visible')
            def size(w,h):
                page.set_viewport_size({'width':w,'height':h})
                page.evaluate('document.fonts.ready')
                page.evaluate('new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve(true))))')
                # Máy có thể đi đúng lúc xoay. Tìm và đo cùng khung hình trước khi DOM đổi.
                dimensions=page.evaluate("""selector=>{
                  const el=document.querySelector(selector),root=document.documentElement
                  const rect=el.getBoundingClientRect()
                  return [root.clientWidth,root.scrollWidth,Math.round(rect.left),Math.round(rect.right),matchMedia('(pointer: coarse)').matches]
                }""",board)
                width,full,left,right,coarse=dimensions
                assert width==full==w and 0<=left<right<=w and right-left>=w*.36 and coarse,(slug,w,dimensions)
                sizes.append([w,h])
            def play(selector):
                with page.expect_response(lambda r:r.request.method=='POST' and r.url==base+'api.php?op=play') as res:
                    tap(selector)
                assert res.value.status==200,(engine,slug,selector,res.value.status)
                return res.value.json()['data']
            try:
                page.goto(base)
                tap(f'#home-games button[data-game="{slug}"]')
                expect(page.locator('[data-form=play-options] input[value=solo]')).to_be_checked()
                tap('[data-form=play-options] [type=submit]')
                page.wait_for_selector('.connection.ok')
                page.wait_for_selector('.turn-label.mine')
                match=int(page.locator('.board-label').get_attribute('data-match'))
                assert 'room/' in page.url and match>0
                size(360,800)
                action('to-chat')
                field=page.locator('.message-form [name=body]')
                tap('.message-form [name=body]')
                field.fill('Chào bàn chơi 🎲')
                tap('.message-form button')
                expect(page.locator('#messages .own p')).to_contain_text('Chào bàn chơi 🎲')
                action('to-board')
                size(800,360)
                if slug=='chess':
                    action('flip')
                    tap('[data-square=e2]')
                    first=play('[data-square=e4].legal')
                elif slug=='sac':
                    first=play('.deck')
                elif slug=='ludo':
                    first=play('button[data-type=roll]')
                else:
                    tap('[data-lot="1"]')
                    expect(page.locator('#modal[open] .lot-info')).to_contain_text('Chợ Gốm')
                    tap('#modal[open] [data-action=dismiss]')
                    first=play('button[data-type=roll]')
                assert first['version']==1 and first['match']==match
                page.wait_for_selector('.board-label:not([data-version="0"])')
                size(320,568)
                size(568,320)
                size(390,844)
                assert int(page.locator('.board-label').get_attribute('data-match'))==match
                page.reload()
                page.wait_for_selector('.connection.ok')
                expect(page.locator('.board-label')).to_have_attribute('data-match',str(match))
                expect(page.locator('#messages .own p')).to_contain_text('Chào bàn chơi 🎲')
                page.wait_for_selector('.turn-label.mine',timeout=52000)
                tap('button[data-type=resign]')
                last=play('#confirm-ok')
                assert last['match']==match and last['finished'] and last['version']>1
                page.wait_for_selector('#modal[open] .final-box')
                tap('#modal[open] [data-action=dismiss]')
                page.wait_for_selector('.waiting-panel')
                expect(page.locator('a.last-game')).to_have_attribute('href','#replay/'+str(match))
                action('close-room')
                tap('#confirm-ok')
                page.wait_for_url('**/#rooms')
                checks.append(dict(slug=slug,sizes=sizes,taps=len(taps),first=first['version'],last=last['version'],
                                   chat=True,reload=True,closed=True))
                print('Đạt',engine,slug,len(taps),'lần chạm, giữ ván và tin nhắn sau khi đổi chiều rồi tải lại.',flush=True)
            except Exception:
                page.screenshot(path=str(ART/f'touch-error-{engine}-{slug}.png'),animations='disabled')
                print('Thao tác ngay trước lỗi',engine,slug,taps[-3:],sizes,flush=True)
                raise
            finally:
                # Mỗi trang có cookie riêng và chỉ tạo một phòng chơi với máy.
                if match and page.locator('.board-label').count() and page.locator('.board-label').get_attribute('data-match')==str(match):
                    if page.locator('#modal[open]').count():page.keyboard.press('Escape')
                    if page.locator('button[data-type=resign]:enabled').count():
                        page.locator('button[data-type=resign]').click()
                        page.locator('#confirm-ok').click()
                        page.wait_for_selector('#modal[open] .final-box')
                if page.locator('#modal[open] .final-box').count():page.keyboard.press('Escape')
                if page.locator('.waiting-panel [data-action=close-room]').count():
                    page.locator('[data-action=close-room]').click()
                    page.locator('#confirm-ok').click()
                    page.wait_for_url('**/#rooms')
                page.close()
        br.close()
        assert not issues,issues
        output=dict(profile=profile,engine=engine,version=version,checks=checks,issues=issues)
        (ART/f'touch-{engine}.json').write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n','utf-8')

if __name__=='__main__':
    run(sys.argv[1] if len(sys.argv)>1 else 'qa',sys.argv[2] if len(sys.argv)>2 else 'chrome')
