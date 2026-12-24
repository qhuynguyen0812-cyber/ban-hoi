"""Đi từ trang chủ đến bàn cờ rồi đóng phòng chỉ bằng bàn phím trên QA."""
from layout import ART,URL,launch,sync_playwright,expect
import json,sys

def run(engine):
    if not __debug__ or URL!='http://127.0.0.1:8795/':raise SystemExit('Chỉ thử trên QA.')
    issues=[];steps=[];sent=[]
    with sync_playwright() as pw:
        br=launch(pw,engine)
        p=br.new_page(locale='vi-VN',viewport={'width':1280,'height':800},reduced_motion='reduce')
        p.set_default_timeout(12500)
        p.on('pageerror',lambda e:issues.append(type(e).__name__))
        def response(r):
            if r.url.endswith('api.php?op=play'):sent.append(r.status)
            if r.status>=400:issues.append(r.status)
        p.on('response',response)
        p.goto(URL)
        p.wait_for_selector('#home-games [data-game=chess]')
        assert p.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches")
        def press(target,key='Enter',n=55):
            p.locator(target).first.wait_for()
            for i in range(n+1):
                active=p.evaluate("""selector=>{
                  const el=document.activeElement, b=el.getBoundingClientRect()
                  return {same:el.matches(selector),sized:b.width>0&&b.height>0,visible:el.matches(':focus-visible')}
                }""",target)
                if active['same']:
                    assert active['sized'] and active['visible'],(target,active)
                    steps.append([target,i,key])
                    print('Phím',key,'tại',target,'sau',i,'lần Tab',flush=True)
                    p.keyboard.press(key)
                    return
                p.keyboard.press('Tab')
            raise AssertionError('Chưa tới '+target)
        try:
            press('#skip',n=2)
            expect(p.locator('#main')).to_be_focused()
            press('#home-games button[data-game=chess]')
            p.wait_for_selector('form[data-form=play-options]')
            assert p.locator('[name=mode][value=solo]').is_checked()
            press('[data-form=play-options] button[type=submit]')
            p.wait_for_selector('.turn-label.mine')
            press('.square-cell[data-square=e2]','Space')
            p.keyboard.press('ArrowUp')
            p.keyboard.press('ArrowUp')
            expect(p.locator('.square-cell.legal[data-square=e4]')).to_be_focused()
            p.keyboard.press('Enter')
            p.wait_for_selector('.board-label[data-version="2"]',timeout=16000)
            expect(p.locator('.turn-label.mine')).to_be_visible()
            assert p.locator('.moving').count()==0
            press('button[data-type=resign]')
            press('#confirm-ok')
            p.wait_for_selector('#modal[open] .final-box')
            p.keyboard.press('Escape')
            p.wait_for_selector('.waiting-panel')
            expect(p.locator('.waiting-panel h2')).to_be_focused()
            press('[data-action=close-room]')
            press('#confirm-ok')
            p.wait_for_url('**/#rooms')
            assert sent==[200,200] and not issues,(sent,issues)
            result=dict(engine=engine,version=br.version,steps=steps,actions=sent,issues=issues,
                        move='e2e4',afterBot=2,reduced=True,closed=True)
            (ART/f'keys-{engine}.json').write_text(json.dumps(result,indent=2)+'\n','utf8')
            print('Đạt · Đi e2–e4, nhận nước máy, đầu hàng và đóng bàn chỉ bằng phím.',flush=True)
        finally:
            if '#room/' in p.url:
                # Chỉ dọn phòng khách thử do thẻ này tạo nếu một bước kiểm tra thất bại.
                if p.locator('#modal[open]').count():p.keyboard.press('Escape')
                if p.locator('button[data-type=resign]').count():
                    p.locator('button[data-type=resign]').click()
                    p.locator('#confirm-ok').click()
                    p.wait_for_selector('#modal .final-box')
                    p.keyboard.press('Escape')
                if p.locator('[data-action=close-room]').count():
                    p.locator('[data-action=close-room]').click()
                    p.locator('#confirm-ok').click()
                    p.wait_for_url('**/#rooms')
            br.close()

if __name__=='__main__':run(sys.argv[1] if len(sys.argv)>1 else 'chrome')
