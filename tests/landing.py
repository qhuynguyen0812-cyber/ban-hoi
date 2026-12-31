"""Kiểm tra hành vi của sảnh và cảnh 3D. Chỉ đọc trên qa/trial, không cần dữ liệu riêng."""
import sys
from playwright.sync_api import sync_playwright,expect
from touch import target

def run(profile,engine):
    base=target(profile,engine)
    failures=[]
    with sync_playwright() as pw:
        b=pw.chromium.launch(channel='chrome') if engine=='chrome' else pw.webkit.launch()
        def browser_page(**kw):
            p=b.new_page(locale='vi-VN',viewport={'width':1366,'height':768},**kw)
            p.set_default_timeout(12500)
            p.on('pageerror',lambda e:failures.append(type(e).__name__))
            p.on('response',lambda r:failures.append(r.status) if r.status>=400 else None)
            p.add_init_script("""(()=>{
                window.csp=[]
                document.addEventListener('securitypolicyviolation',e=>csp.push(e.violatedDirective))
            })()""")
            return p
        def stage(p,mode):
            p.wait_for_selector('#tableau[data-stage="'+mode+'"]',timeout=18000)
            assert p.evaluate('window.csp')==[]
        def check_buttons(p):
            p.locator('.hero .ghost').click()
            expect(p.locator('[data-form=join] input[name=code]')).to_be_visible()
            p.keyboard.press('Escape')
            p.locator('.welcome-table .sun').click()
            expect(p.locator('[data-form=play-options] [type=submit]')).to_be_visible()
            p.keyboard.press('Escape')
        p=browser_page(reduced_motion='reduce')
        p.goto(base+'#games')
        p.wait_for_selector('.gamegrid')
        assert not p.evaluate("performance.getEntriesByType('resource').some(r=>/tableau[.]js|ban-hoi[.]webp/.test(r.name))")
        p.locator('.navigation [href="#home"]').click()
        stage(p,'poster')
        assert p.locator('.shelf .box').count()==8
        assert not p.evaluate("performance.getEntriesByType('resource').some(r=>/tableau[.]js/.test(r.name))")
        check_buttons(p)
        p.locator('#browse-down').click()
        expect(p.locator('#choose-title')).to_be_focused()
        assert p.evaluate("""()=>{const rect=s=>document.querySelector(s).getBoundingClientRect()
            const header=rect('#header').bottom
            return rect('#browse-down').bottom<=header && rect('#choose-title').top>=header
        }"""),'Nút cuộn phải khuất hẳn sau thanh đầu trang và tiêu đề phải hiện trọn.'
        p.keyboard.press('Tab')
        expect(p.locator('#lucky')).to_be_focused()
        last=None
        for _ in range(8):
            p.locator('#lucky').click()
            selected=p.locator('[data-form=play-options] input[name=game]:checked').input_value()
            assert selected and selected!=last
            last=selected
            p.keyboard.press('Escape')
        filters=p.locator('#home-filter button')
        expect(filters).to_have_count(9)
        for i in [1,2,3,4,5,6,7,8,0]:
            with p.expect_response(lambda r:'api.php?op=rooms' in r.url) as res:
                filters.nth(i).click()
            assert res.value.ok
            expect(filters.nth(i)).to_have_attribute('aria-pressed','true')
            expect(p.locator('#home-filter .selected')).to_have_count(1)
            expect(p.locator('#home-filter button[aria-pressed=true]')).to_have_count(1)
            slug=filters.nth(i).get_attribute('data-game')
            expect(p.locator('#home-rooms')).to_have_attribute('data-filter',slug)
            if slug and p.locator('#home-rooms .empty').count():
                for mode in ['solo','quick']:
                    p.locator('#home-rooms [data-mode='+mode+']').click()
                    expect(p.locator('#modal input[name=game]:checked')).to_have_value(slug)
                    expect(p.locator('#modal input[name=mode]:checked')).to_have_value(mode)
                    p.keyboard.press('Escape')
        # Mất kết nối khi lọc phải khôi phục lựa chọn tương ứng với danh sách cũ.
        p.route('**/api.php?op=rooms&*',lambda route:route.abort('connectionreset'),times=1)
        filters.nth(2).click()
        expect(p.locator('.notice.bad')).to_be_visible()
        expect(filters.first).to_have_attribute('aria-pressed','true')
        expect(p.locator('#home-rooms')).to_have_attribute('data-filter','')
        expect(p.locator('#home-rooms[aria-busy]')).to_have_count(0)
        p.locator('#searchbox input').fill('Đảo Ngọc')
        p.locator('#suggest a[href="#game/dao-ngoc"]').click()
        p.wait_for_selector('.detail-head')
        assert not p.locator('#tableau').count()
        p.locator('.navigation [href="#home"]').click()
        stage(p,'poster')
        for w,h in [(320,568),(360,640),(375,667),(390,844),(667,375),(844,390),(768,1024),(1024,600),(1211,790),(1366,768),(1440,900),(1536,864),(1920,1080)]:
            p.set_viewport_size(dict(width=w,height=h))
            p.evaluate("scrollTo({top:0,behavior:'instant'})")
            p.evaluate('document.fonts.ready')
            assert p.evaluate("""()=>{const root=document.documentElement,rect=s=>document.querySelector(s).getBoundingClientRect()
               const nav=rect('.navigation'),end=nav.top>innerHeight/2?nav.top:innerHeight
               const visible=s=>{const r=rect(s);return r.bottom<=end+.5 && r.width>0 && r.left>=0 && r.right<=innerWidth+.5}
               const art=rect('.box-art'),play=rect('.box-controls')
               return play.right<=art.left+art.width*.07+1&&
                   root.scrollWidth<=root.clientWidth+1&&visible('.hero .sun')&&visible('.hero .ghost')&&
                   (innerHeight<560||visible('.box-controls'))
            }"""),(engine,w,h)
            if w<=390:
                p.locator('.hero .sun').click()
                p.wait_for_selector('dialog[open]')
                assert p.evaluate("""()=>{const r=s=>document.querySelector('[data-form=play-options] '+s).getBoundingClientRect()
                   const a=r('#capacity select'),b=r('#bot-field select'),c=r('button[type=submit]')
                   return a.right<b.left && Math.max(a.bottom,b.bottom)<=c.top+1 && c.bottom<=innerHeight+1
                }"""),('dialog',w,h)
                p.keyboard.press('Escape')
        print('Đạt',engine,'· giảm chuyển động, sảnh, mã phòng, chọn ngẫu nhiên, tìm kiếm, 13 kích thước',flush=True)
        p.close()

        p=browser_page()
        p.goto(base)
        stage(p,'ready')
        expect(p.locator('#tableau canvas')).to_have_count(1)
        p.wait_for_timeout(1500)
        for frac,button in [(.8,'#lucky.caught'),(0,'#lucky:not(.caught)')]:
            p.evaluate("f=>scrollTo({top:Math.round(document.querySelector('.hero').offsetHeight*f),behavior:'instant'})",frac)
            p.wait_for_selector(button)
        for w,h in [(1366,768),(390,844),(844,390),(1366,768)]:
            p.set_viewport_size(dict(width=w,height=h))
            p.evaluate("scrollTo({top:0,behavior:'instant'})")
            p.wait_for_function("""()=>{const c=document.querySelector('#tableau canvas'), b=c?.parentElement
                return c&&Math.abs(c.width-b.clientWidth)<2&&c.height>=b.clientHeight-1}""")
            for frac in [.27,.6,.85,.36,0]:
                p.evaluate("f=>scrollTo({top:Math.round(document.querySelector('.hero').offsetHeight*f),behavior:'instant'})",frac)
                p.wait_for_timeout(70)
                assert p.locator('#tableau').get_attribute('data-stage')=='ready'
        assert p.evaluate("performance.getEntriesByType('resource').filter(r=>r.name.includes('/lib/tableau.js')).length")<=1
        for _ in range(2):
            p.emulate_media(reduced_motion='reduce')
            stage(p,'poster')
            assert not p.locator('#tableau canvas').count()
            p.emulate_media(reduced_motion='no-preference')
            stage(p,'ready')
            expect(p.locator('#tableau canvas')).to_have_count(1)
        for _ in range(3):
            p.locator('.navigation [href="#games"]').click()
            p.wait_for_selector('.gamegrid:not(.shelf .gamegrid)')
            expect(p.locator('#tableau')).to_have_count(0)
            p.locator('.navigation [href="#home"]').click()
            p.wait_for_selector('#tableau')
        stage(p,'ready')
        assert p.locator('#tableau canvas').count()==1
        check_buttons(p)
        p.close()
        print('Đạt',engine,'· đổi kích thước, cuộn hai chiều, đổi chế độ chuyển động và quay về sảnh',flush=True)

        p=browser_page()
        p.add_init_script("Object.defineProperty(window,'OffscreenCanvas',{value:undefined,configurable:true})")
        p.goto(base)
        stage(p,'ready')
        has_loss=p.evaluate("""()=>{const gl=document.querySelector('#tableau canvas').getContext('webgl2')
            window.restoreExt=gl?.getExtension('WEBGL_lose_context')
            if(!window.restoreExt)return false
            restoreExt.loseContext()
            return true
        }""")
        if has_loss:
            stage(p,'lost')
            expect(p.locator('#tableau img')).to_be_visible()
            p.wait_for_timeout(160)
            p.evaluate("restoreExt.restoreContext()")
            stage(p,'ready')
        p.close()

        p=browser_page()
        p.add_init_script("""(()=>{
           Object.defineProperty(window,'OffscreenCanvas',{value:undefined,configurable:true})
           const original=HTMLCanvasElement.prototype.getContext
           HTMLCanvasElement.prototype.getContext=function(key,...a){return key==='webgl2'?null:original.call(this,key,...a)}
        })()""")
        p.goto(base)
        stage(p,'fallback')
        expect(p.locator('#tableau img')).to_be_visible()
        check_buttons(p)
        p.close()
        p=browser_page()
        p.add_init_script("Object.defineProperty(navigator,'connection',{value:{saveData:true}})")
        p.goto(base)
        stage(p,'poster')
        check_buttons(p)
        assert not p.evaluate("performance.getEntriesByType('resource').some(r=>/tableau[.]js/.test(r.name))")
        p.close()
        if engine=='chrome':
            p=browser_page()
            held=[]
            p.route('**/lib/tableau.js*',lambda r:held.append(r))
            p.goto(base,wait_until='domcontentloaded')
            stage(p,'loading')
            expect(p.locator('#tableau img')).to_be_visible()
            check_buttons(p)
            assert len(held)==1
            held[0].continue_()
            stage(p,'ready')
            p.close()
        b.close()
        assert not failures,failures
        print('Đạt',engine,'· khôi phục WebGL' if has_loss else 'Thiếu WEBGL_lose_context', '· không có WebGL vẫn mở được hộp chơi')

if __name__=='__main__':run(sys.argv[1],sys.argv[2])
