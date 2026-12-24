"""Kiểm tra bố cục thật, chỉ trên hồ sơ QA. Lưu ảnh trong output/playwright."""
import json
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'output/playwright'
ART.mkdir(parents=True,exist_ok=True)
CFG=json.loads((ROOT/'.local/qa/config.json').read_text('utf-8'))
URL=CFG['url']+'/'
assert URL=='http://127.0.0.1:8795/' and CFG['mail']['mode']=='preview'

def launch(p,engine):
    if engine in ['firefox','webkit']:
        return getattr(p,engine).launch()
    return p.chromium.launch(channel=engine,headless=True)

def view(page,selector,width,height=900,name=None):
    page.set_viewport_size({'width':width,'height':height})
    page.locator(selector).first.wait_for(state='visible',timeout=7500)
    page.evaluate("window.scrollTo({top:0,behavior:'instant'})")
    page.evaluate('document.fonts.ready')
    page.locator('img').evaluate_all('images=>Promise.all(images.map(img=>img.decode().catch(()=>false)))')
    # Quân cờ di chuyển qua nhiều ô. Đợi nó đáp xuống rồi đo nhãn và kiểm tra tràn.
    expect(page.locator('.moving')).to_have_count(0,timeout=3000)
    info=page.evaluate("""()=>({overflow:Math.max(0,document.documentElement.scrollWidth-document.documentElement.clientWidth),
      nav:[...document.querySelectorAll('.navigation>a,.navigation>button')].filter(el=>{
        const box=el.getBoundingClientRect()
        if(!box.width&&document.body.classList.contains('in-game')&&innerWidth<=800)return false
        if(!box.width||box.left<0||box.right>innerWidth+1||box.bottom>innerHeight+1||
           el.scrollWidth>el.clientWidth+1||el.scrollHeight>el.clientHeight+1)return true
        const range=document.createRange()
        range.selectNodeContents(el.lastChild)
        const rect=range.getBoundingClientRect()
        return rect.left<box.left-1||rect.right>box.right+1||rect.bottom>box.bottom+1||rect.height>22
      }).map(el=>el.innerText),
      broken:[...document.images].filter(x=>!x.naturalWidth).map(i=>i.src),
      buttons:[...document.querySelectorAll('button,a.button')].filter(b=>b.clientWidth&&b.scrollWidth>b.clientWidth+3).map(b=>b.innerText).slice(0,4),
      board:[...document.querySelectorAll('.chess-board,.color-table,.ludo-board,.town-board,.sky-grid,.sea-map')].map(b=>[b.offsetWidth,b.offsetHeight]),
      clipped:[...document.querySelectorAll('.lot,.seat,.color-card,.game-actions,.player-strip')].filter(b=>b.scrollWidth>b.clientWidth+5||b.scrollHeight>b.clientHeight+5).map(b=>b.className).slice(0,3)})""")
    if name: page.screenshot(path=str(ART/(name+'.png')),animations='disabled',full_page=True)
    return info

def preview(page):
    # Dùng chính hình vẽ và phông chữ của dự án để kết xuất ảnh liên kết.
    page.set_viewport_size({'width':1200,'height':630})
    page.evaluate("""()=>{document.documentElement.style.scrollbarGutter='auto'
      document.body.innerHTML='<section class="hero"><div class="hero-copy"><div class="logo"><img src="assets/logo.svg" alt=""> Bàn Hội</div><h1>Rủ hội vào bàn,<br><em>chơi ngay một ván!</em></h1><p>Boardgame trực tuyến · Nhóm 5</p></div><div class="hero-art"><img src="assets/hero.svg" alt=""></div></section>'}""")
    page.add_style_tag(content='.hero{border-radius:0;min-height:630px;box-shadow:none;padding:0 58px}.hero-art{width:51%;right:1%}.hero h1{font-size:58px}.hero p{font-size:24px;max-width:none;margin-top:36px}.logo{color:#fff9d5;font-size:46px;gap:14px;margin-bottom:36px}.logo img{width:64px;filter:drop-shadow(0 2px 0 #ffffff88)}')
    page.evaluate('document.fonts.ready')
    page.locator('img').evaluate_all('images=>Promise.all(images.map(img=>img.decode()))')
    page.screenshot(path=str(ROOT/'public/assets/share.png'),animations='disabled')
    page.reload()

def solo(page,slug):
    page.goto(URL)
    page.locator('#home-games [data-game="'+slug+'"]').click()
    page.locator('[data-form=play-options] [type=submit]').click()
    page.wait_for_selector('.play-panel.'+slug+', #main > .empty h3, #modal .form-error:not(:empty)',timeout=10000)
    assert page.locator('.play-panel.'+slug).count(), (slug,page.locator('#main').inner_text()[:300],page.locator('#modal .form-error').all_inner_texts())
    page.wait_for_selector('.connection.ok',timeout=8000)
    assert page.locator('.turn-label.mine').count()==1
    return page

def quit_game(page):
    if page.locator('button[data-type=resign]').count():
        page.locator('button[data-type=resign]').click()
        page.locator('#confirm-ok').click()
    page.wait_for_selector('#modal .final-box',timeout=8000)
    page.locator('#modal .modal-top [data-action=dismiss]').click()
    page.wait_for_selector('.waiting-panel')
    page.locator('[data-action=close-room]').click()
    page.locator('#confirm-ok').click()
    page.wait_for_url('**/#rooms')

def nav_edges(page,issues,kind):
    # Kiểm tra cả hai phía của mốc đổi bố cục, kể cả thanh dưới khi chưa đăng nhập.
    checks=[320,355,356,390,391,620,621,800,801,850,880,881,980,981,1090,1091,1160,1161,1440]
    for w in checks:
        page.set_viewport_size({'width':w,'height':844})
        page.evaluate('document.fonts.ready')
        problem=page.evaluate("""()=>{
            const nav=[...document.querySelectorAll('.navigation>a,.navigation>button')]
            const head=[...document.querySelectorAll('#header .logo,#header .headend input,#header .headend button,#header .headend>a')].filter(b=>b.offsetWidth&&!b.closest('#account-list,#suggest'))
            const errors=[]
            if(nav.length!==5||!nav.find(n=>n.dataset.action==='create'))errors.push('5 mục')
            if(!head.some(x=>x.matches('[data-action=account],[data-action=login]')))errors.push('Tài khoản')
            const boxes=[]
            for(const el of [...nav,...head]){
              const rect=el.getBoundingClientRect()
              const key=el.dataset.action||el.getAttribute('aria-label')||el.innerText
              if(rect.left<-.5||rect.right>innerWidth+.5||rect.bottom>innerHeight+.5||rect.width<1)errors.push(key+' ngoài khung')
              if(nav.includes(el)){
                 const r=document.createRange()
                 r.selectNodeContents(el.lastChild)
                 const t=r.getBoundingClientRect()
                 if(t.height>22||t.left<rect.left-1||t.right>rect.right+1)errors.push(key+' bị ngắt')
              }
              const hit=document.elementFromPoint(rect.x+rect.width/2,rect.y+rect.height/2)
              if(!el.contains(hit))errors.push(key+' bị che')
              if(boxes.some(b=>rect.left+1<b.right&&rect.right>b.left+1&&rect.top+1<b.bottom&&rect.bottom>b.top+1))errors.push(key+' chồng')
              boxes.push(rect)
            }
            return errors
        }""")
        if problem:issues.append((kind,w,problem))
    return len(checks)

def inspect_layout(engine='chrome',og=False,skip_play=False):
    issues=[]
    widths=[320,360,390,412,620,768,800,851,980,1024,1200,1440]
    with sync_playwright() as p:
        browser=launch(p,engine)
        c=browser.new_context(viewport={'width':1440,'height':900},locale='vi-VN',color_scheme='light')
        page=c.new_page()
        page.set_default_timeout(10000)
        page.on('pageerror',lambda e:issues.append(str(e)))
        page.on('response',lambda r:issues.append((r.status,r.url.split('?')[0])) if r.status>=400 else None)
        page.goto(URL)
        page.wait_for_selector('.hero')
        if og:preview(page)
        nav_count=nav_edges(page,issues,'Trước đăng nhập')
        for route,sel in [('home','.hero'),('rooms','.filters'),('games','.gamegrid'),('game/pho','.detail-head'),('game/cau-may','.detail-head'),('game/dao-ngoc','.detail-head'),('ranking','.ranking'),('search','form.filters'),('guide','.prose'),('contact','.prose')]:
            page.goto(URL+'#'+route)
            page.wait_for_selector(sel)
            for w in widths:
                name=engine+'-'+route.replace('/','-')+'-'+str(w) if w in (390,1440) else None
                v=view(page,sel,w,name=name)
                if any(v.values()):issues.append((route,w,v))
        if not skip_play:
            for slug in ('pho','chess','sac','ludo','cau-may','dao-ngoc'):
                page.set_viewport_size({'width':1440,'height':900})
                solo(page,slug)
                for w in widths:
                    v=view(page,'.play-panel',w,844 if w<=620 else 900,name=engine+'-'+slug+'-'+str(w) if w in (390,1440) else None)
                    if w in (390,1440): print(slug,w,v)
                    if any(x for k,x in v.items() if k!='board'):issues.append((slug,w,v))
                quit_game(page)
            page.wait_for_selector('form.filters')
            page.wait_for_selector('.profile-toggle')
            nav_count+=nav_edges(page,issues,'Đã có tài khoản khách')
        browser.close()
    report={'engine':engine,'version':browser.version,'widths':widths,'pages':10,'boards':0 if skip_play else 6,'navChecks':nav_count,'issues':issues}
    (ART/('layout-'+engine+'.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(engine,'vấn đề',len(issues),issues[:8])
    assert not issues

if __name__=='__main__':
    inspect_layout(sys.argv[1] if len(sys.argv)>1 else 'chrome','--share' in sys.argv,'--pages-only' in sys.argv)
