"""Hai ghế độc lập trên QA. Chơi bằng bàn phím, chuột và cảm ứng."""
import json,re,sys
from layout import ART,URL,launch,sync_playwright,expect,view,solo,quit_game
from multiplayer import action,click,fill,submitted,ready,end_dialog
from full_games import read

def cell(page,square):
    return page.locator('[data-square="'+square+'"]')

def loaded(p):
    p.wait_for_selector('.xq-board')
    expect(p.locator('.xq-board .square-cell')).to_have_count(90)
    expect(p.locator('.xq-board .xq-man')).to_have_count(32)
    p.wait_for_function("""()=>[...document.querySelectorAll('.xq-man use')].every(x=>x.getBBox().width>0)""")

def aligned(p,m):
    expect(p.locator('.moving')).to_have_count(0)
    got=p.locator('.xq-board').evaluate("""board=>{
        let data=Array(90).fill('.')
        for(const el of board.children){
            const [x,y]=el.dataset.square
            const img=el.querySelector('use')
            if(img)data[(9-y)*9+x.charCodeAt(0)-97]=img.getAttribute('href').split('-').pop()
        }
        return data.join('')
    }""")
    assert got==m['state']['board'],(got,m['state']['board'])

def run(engine):
    assert URL=='http://127.0.0.1:8795/' and __debug__
    issues=[]
    checks=[]
    root=ART/('xiangqi-'+engine)
    root.mkdir(parents=True,exist_ok=True)
    def good(name):
        checks.append(name)
        print('Đạt •',name,flush=True)
    with sync_playwright() as pw:
        br=launch(pw,engine)
        a=br.new_page(locale='vi-VN',viewport={'width':1366,'height':850})
        b=br.new_page(locale='vi-VN',viewport={'width':390,'height':844},has_touch=True,is_mobile=True,
                      reduced_motion='reduce',color_scheme='dark')
        try:
            for p in (a,b):
                p.set_default_timeout(13000)
                p.on('pageerror',lambda e:issues.append(str(e)))
                p.on('response',lambda r:issues.append(r.status) if r.status>=400 and not (r.status in (403,404) and 'op=room&' in r.url) else None)
                p.goto(URL)
                p.wait_for_selector('#home-games .box[data-box=co-tuong]')
            click(a,'#home-games [data-game=co-tuong]')
            click(a,'[name=mode][value=quick]')
            submitted(a,'play-options')
            a.wait_for_selector('.waiting-panel')
            rid=int(a.url.rsplit('/',1)[1])
            code=a.locator('.code').inner_text().strip()
            b.goto(URL+'#rooms')
            action(b,'code')
            fill(b,'code',code)
            submitted(b,'join')
            b.wait_for_selector('[data-action=ready]')
            ready(a,b)
            for p in (a,b):loaded(p)
            expect(a.locator('.xq-note')).to_contain_text('Chọn quân')
            expect(b.locator('.xq-note')).to_have_text('Đỏ đi trước')
            initial=read(a,rid)
            mid=initial['id']
            assert initial['me']==0 and read(b,rid)['me']==1
            assert cell(a,'a9').bounding_box()['x']<cell(a,'i9').bounding_box()['x']
            assert cell(b,'a9').bounding_box()['x']>cell(b,'i9').bounding_box()['x']
            for width,height in [(320,568),(360,740),(430,932),(768,1024),(844,390),(390,844)]:
                result=view(b,'.play-panel',width,height)
                assert not any(v for k,v in result.items() if k!='board'),(width,result)
                b.locator('.play-panel').screenshot(path=root/('mobile-'+str(width)+'.png'),animations='disabled')
            good('90 giao điểm, hai hướng bàn, đủ chữ, 6 khổ cảm ứng')
            cell(a,'b2').focus()
            for key,sq in [('ArrowUp','b3'),('Home','a3'),('ArrowLeft','a3'),('End','i3'),('ArrowRight','i3'),('ArrowDown','i2'),('Home','a2'),('ArrowRight','b2')]:
                a.keyboard.press(key)
                expect(cell(a,sq)).to_be_focused()
            a.keyboard.press('Enter')
            assert a.locator('.legal').count()==len([m for m in initial['state']['legal'] if m.startswith('b2')])
            expect(a.locator('.xq-note')).to_contain_text('Pháo đỏ')
            a.screenshot(path=root/'desktop.png')
            action(a,'flip')
            assert cell(a,'a9').bounding_box()['x']>cell(a,'i9').bounding_box()['x']
            expect(cell(a,'b9')).to_have_class(re.compile(r'\blegal\b'))
            action(a,'flip')
            good('Bàn phím 9 cột, chọn Pháo, xoay khi đang chọn')
            a.evaluate("""()=>{
              const native=window.fetch
              window.ackSent=false
              window.sent=0
              window.fetch=async(...args)=>{
                if(String(args[0]).includes('op=play')){
                  window.sent++
                  await new Promise(r=>setTimeout(r,900))
                  window.ackSent=true
                }
                return native(...args)
              }
            }""")
            cell(a,'b9').click()
            a.wait_for_selector('.xq-board[data-sending=b2b9]')
            expect(a.locator('.board-label')).to_have_attribute('data-version','0')
            assert a.locator('.xq-board button:enabled').count()==0
            expect(cell(a,'b9').locator('.xq-man.vermilion')).to_have_count(1)
            assert a.evaluate('!window.ackSent && window.sent===1')
            for p in (a,b):p.wait_for_selector('.board-label[data-version="1"]')
            assert read(a,rid)['state']['last']=='b2b9'
            aligned(a,read(a,rid))
            aligned(b,read(b,rid))
            good('Phản hồi tức thì khi giữ yêu cầu 900 ms, khóa lệnh trùng, PHP xác nhận')
            b.locator('[data-action=piece-labels]').tap()
            expect(b.locator('.xq-board.vietnamese')).to_have_count(1)
            cell(b,'a9').tap()
            expect(b.locator('.xq-note')).to_contain_text('Xe đen')
            b.locator('.play-panel').screenshot(path=root/'vietnamese.png')
            cell(b,'b9').tap()
            assert b.locator('.moving').count()==0
            for p in (a,b):p.wait_for_selector('.board-label[data-version="2"]')
            b.reload()
            b.wait_for_selector('.xq-board.vietnamese')
            aligned(b,read(a,rid))
            assert read(b,rid)['me']==1
            good('Chạm bắt quân, giảm chuyển động, tải lại đúng bàn và giữ tên Việt')
            click(a,'[data-type=offer]')
            click(b,'[data-type=accept]')
            for p in (a,b):
                expect(p.locator('.final-box')).to_contain_text('Hai bên đồng ý hòa')
                end_dialog(p)
            action(a,'close-room')
            click(a,'#confirm-ok')
            for p in (a,b):p.wait_for_url('**/#rooms')
            a.goto(URL+'#replay/'+str(mid)+'?seq=1')
            a.wait_for_selector('.replay .xq-board')
            expect(cell(a,'b9').locator('.vermilion')).to_have_count(1)
            assert not a.locator('.replay .square-cell:enabled').count()
            action(a,'flip')
            click(a,'[data-action=seek][data-seq="2"]')
            expect(cell(a,'b9').locator('.ink')).to_have_count(1)
            click(a,'[data-action=seek][data-seq="0"]')
            expect(a.locator('.replay .xq-note')).to_have_text('Đỏ đi trước')
            good('Xin hòa, đóng phòng, xem lại từng nước và xoay khi xem')
            solo(b,'co-tuong')
            room=int(b.url.rsplit('/',1)[1])
            cell(b,'h2').tap()
            cell(b,'e2').tap()
            b.wait_for_selector('.board-label[data-version="2"] .turn-label.mine')
            reply=read(b,room)
            assert reply['state']['lastBotEngine'] in ['fairy-stockfish','php']
            aligned(b,reply)
            b.screenshot(path=root/'bot.png')
            quit_game(b)
            good('Khách đấu máy, nhận nước bằng Socket.IO và đầu hàng')
        except BaseException:
            for i,p in enumerate((a,b)):
                try:p.screenshot(path=root/f'error-{i}.png',timeout=4000)
                except Exception:pass
            print('Lỗi trình duyệt',issues,flush=True)
            raise
        finally:
            for p in (a,b):
                try:
                    if p.locator('[data-type=resign]').count():quit_game(p)
                    elif p.locator('.waiting-panel [data-action=close-room]').count():
                        action(p,'close-room')
                        click(p,'#confirm-ok')
                        p.wait_for_url('**/#rooms',timeout=3000)
                except Exception:pass
            br.close()
        (root/'result.json').write_text(json.dumps(dict(engine=engine,checks=checks,issues=issues),ensure_ascii=False,indent=2),encoding='utf8')
        assert not issues,issues

if __name__=='__main__':run(sys.argv[1] if len(sys.argv)>1 else 'chrome')
