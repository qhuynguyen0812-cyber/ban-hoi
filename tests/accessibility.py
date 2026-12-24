"""Kiểm tra tên nút, nhãn, độ tương phản qua axe-core trên bản QA."""
from layout import ART, URL, launch, solo, quit_game, sync_playwright
from multiplayer import action
from pathlib import Path
import json,os
axe=Path(os.environ['AXE_JS']).resolve()
assert axe.is_file() and axe.name in ('axe.js','axe.min.js')
checks=[]
contrasts={}
def board_contrast(p):
    # axe không tự quyết được một số màu trộn. Đọc màu đã tính bằng canvas sRGB.
    return p.evaluate("""async()=>{
      const {palette}=await import('./assets/boards.js')
      const node=document.createElement('div')
      node.style.cssText='position:fixed;left:-1000px;top:0;width:560px'
      document.body.append(node)
      const ctx=document.createElement('canvas').getContext('2d',{willReadFrequently:true})
      const lightness=css=>{
        ctx.clearRect(0,0,1,1)
        ctx.fillStyle=css
        ctx.fillRect(0,0,1,1)
        const [r,g,b,a]=ctx.getImageData(0,0,1,1).data
        if(a!==255)throw Error('Cần nền đặc cho phép thử này')
        const linear=c=>c<=.04045?c/12.92:((c+.055)/1.055)**2.4
        return .2126*linear(r/255)+.7152*linear(g/255)+.0722*linear(b/255)
      }
      const result=[]
      function test(label,html,color){
        node.style.setProperty('--team',color)
        node.innerHTML=html
        const style=getComputedStyle(node.querySelector('[data-target]'))
        const a=lightness(style.color),b=lightness(style.backgroundColor)
        const ratio=(Math.max(a,b)+.05)/(Math.min(a,b)+.05)
        result.push({label,color,ratio:Math.round(ratio*100)/100,ok:ratio>=4.5})
      }
      try{
        for(const color of palette){
          test('Số người chơi','<div class="board-player"><b data-target>1</b></div>',color)
        }
        for(const color of palette.slice(0,4)){
          test('Quân về đích','<b class="home-count" data-target>1</b>',color)
          test('Số quân trên đất','<div class="lot"><i data-target style="background:var(--team)">1</i></div>',color)
          test('Chủ đất','<div class="lot"><span class="district" data-target>1</span></div>',color)
        }
        for(const state of ['','shade','last','shade last','selected','shade selected']){
          test('Tọa độ cờ vua','<button class="square-cell '+state+'" data-target>8</button>',state)
        }
      }finally{node.remove()}
      return result
    }""")

with sync_playwright() as pw:
    br=launch(pw,'chrome')
    p=br.new_page(viewport={'width':1366,'height':800},locale='vi-VN',reduced_motion='reduce')
    p.add_init_script(path=axe)
    p.set_default_timeout(11000)
    def scan(page,selector):
        p.locator(selector).first.wait_for()
        p.evaluate('document.fonts.ready')
        for mode,w in [('light',1366),('dark',360)]:
            p.set_viewport_size({'width':w,'height':800})
            p.evaluate('t=>document.documentElement.dataset.bsTheme=t',mode)
            p.evaluate('()=>new Promise(f=>requestAnimationFrame(()=>requestAnimationFrame(()=>f(true))))')
            # Chờ CSS chuyển màu xong, tránh so chữ của giao diện cũ với nền mới.
            p.evaluate('()=>Promise.all(document.getAnimations().filter(a=>a instanceof CSSTransition).map(a=>a.finished.catch(()=>{})))')
            if page=='chess':contrasts[mode]=board_contrast(p)
            data=p.evaluate("""async()=>{const r=await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']},resultTypes:['violations','incomplete']})
            return {version:r.testEngine.version,passed:r.passes.length,review:r.incomplete.map(t=>({id:t.id,targets:t.nodes.map(n=>n.target.join(' '))})),issues:r.violations.map(v=>({id:v.id,n:v.nodes.length,impact:v.impact,nodes:v.nodes.map(n=>[n.target.join(' '),n.failureSummary])}))}}""")
            checks.append({'page':page,'mode':mode,'width':w,**data})
            print(page,mode,[(c['id'],c['n']) for c in data['issues']],flush=True)
            (ART/'accessibility.json').write_text(json.dumps(checks,ensure_ascii=False,indent=1),encoding='utf8')
    for route,sel in [('home','.hero'),('rooms','.filters'),('games','.gamegrid'),('game/pho','.detail-head'),('ranking','.ranking'),('search','form.filters'),('guide','.prose'),('contact','.prose')]:
        p.goto(URL+'#'+route)
        scan(route,sel)
    p.goto(URL+'#home')
    p.wait_for_selector('.hero')
    for op in ('login','register','play-options'):
        action(p,op)
        scan(op,'#modal[open] form')
        p.keyboard.press('Escape')
    for slug in ('pho','chess','sac','ludo','cau-may','dao-ngoc'):
        solo(p,slug)
        scan(slug,'.play-panel')
        quit_game(p)
    br.close()
(ART/'board-contrast.json').write_text(json.dumps(contrasts,ensure_ascii=False,indent=1)+'\n',encoding='utf8')
assert len(contrasts)==2 and all(len(items)==24 for items in contrasts.values())
assert all(t['ok'] for items in contrasts.values() for t in items),contrasts
print('Đạt 48 kiểm tra độ tương phản chữ và số trên nền đặc.')
assert not any(c['issues'] for c in checks), 'Cần xem các mục trong accessibility.json'
