"""Kiểm tra riêng chữ trên các nền mà axe-core không tự phân tích được. Chỉ đo trên máy QA."""
import io, json, re
from PIL import Image
import numpy as np
if not __debug__:raise SystemExit('Cần bật assert để kiểm tra.')
from layout import ART, URL, launch, solo, quit_game, sync_playwright
from multiplayer import action
checks=json.loads((ART/'accessibility.json').read_text('utf8'))
targets={(c['page'],c['mode']):[t for d in c['review'] if d['id']=='color-contrast' for t in d['targets']] for c in checks}
folder=ART/'backgrounds'
folder.mkdir(exist_ok=True)
results=[]
def lum(x):
    v=x/255.
    y=np.where(v<.04045,v/12.92,((v+.055)/1.055)**2.4)
    return (y*[.2126,.7152,.0722]).sum(axis=-1)
def inspect(p,page,mode):
    relevant=targets[page,mode]
    if not relevant:return
    if page=='sac':
        # Bài ngẫu nhiên có thể không có đủ màu hoặc chỉ có biểu tượng.
        # Dựng các mẫu cố định bằng phần tử thật, chỉ trên DOM của phiên thử.
        p.evaluate("""()=>{
          const hand=document.querySelector('.hand'), item=hand.querySelector('.color-card')
          const sample=(el,suit,n,label)=>{
            el.className='color-card suit-'+suit+(el.tagName==='BUTTON'?' playable':'')
            if(el.tagName==='BUTTON')el.disabled=false
            el.querySelector('b').textContent=n
            el.querySelector('small').textContent=label
            return el
          }
          hand.replaceChildren(...[['g','8','Lá'],['r','3','Đào'],['b','7','Sóng'],['y','2','Nắng'],['wild','+4','Bão +4']]
            .map(row=>sample(item.cloneNode(true),...row)))
          sample(document.querySelector('.color-center .color-card'),'b','7','Sóng')
        }""")
        relevant=['.deck > b','.deck > small','.active-suit > small','.centered','.color-card > b','.color-card > small']
    w=1366 if mode=='light' else 360
    p.set_viewport_size({'width':w,'height':800})
    p.evaluate("t=>{document.documentElement.dataset.bsTheme=t; document.querySelectorAll('#modal[open] input:not([type=checkbox],[type=radio],[type=hidden])').forEach(el=>{el.value=el.type==='email'?'ab@example.test':'KiemTra1234'})}",mode)
    p.evaluate("()=>window.scrollTo(0,0)")
    p.evaluate('document.fonts.ready')
    p.evaluate("()=>Promise.all([...document.images].map(i=>i.decode()))")
    # Thanh cố định xuất hiện giữa ảnh toàn trang của Chrome, che nhãn sau khi ghép ảnh.
    extra='.navigation{visibility:hidden!important}' if page=='search' and mode=='dark' else ''
    style=p.add_style_tag(content="*{animation:none!important;transition:none!important;caret-color:transparent!important}"+extra)
    p.evaluate('()=>new Promise(f=>requestAnimationFrame(()=>requestAnimationFrame(()=>f(true))))')
    rects=p.evaluate("""sels=>{
       const data=[],seen=new Set(),scope=document.querySelector('#modal[open]')||document
       for(const sel of sels){
         const group=[...scope.querySelectorAll(sel)].filter(el=>el.offsetWidth&&el.offsetHeight)
         if(!group.length)data.push({sel,status:'missing'})
         for(const el of group){
           if(seen.has(el))continue
           seen.add(el)
           const cs=getComputedStyle(el)
           const big=parseFloat(cs.fontSize)>=(parseFloat(cs.fontWeight)>=700?18.67:24)
           const direct=[...el.childNodes].filter(n=>n.nodeType===3 && n.textContent.trim())
           let boxes=direct.flatMap(t=>{const r=document.createRange();r.selectNodeContents(t);return [...r.getClientRects()]})
           if(!boxes.length && /INPUT|SELECT/.test(el.tagName))boxes=[el.getBoundingClientRect()]
           const style=[...el.closest('.color-card')?.classList||[]].find(c=>c.startsWith('suit-'))
           let effects=false
           for(let a=el;a;a=a.parentElement){
             const style=getComputedStyle(a)
             if(style.opacity!=='1'||style.filter!=='none'||style.mixBlendMode!=='normal')effects=true
           }
           data.push({sel,style,big,fg:cs.color,effects,disabled:!!el.closest(':disabled'),boxes:boxes.map(b=>[Math.floor(b.x),Math.floor(b.y),Math.ceil(b.right),Math.ceil(b.bottom)])})
         }
       }
       return data
    }""",relevant)
    def shot(color=''):
        probe=None
        if color:probe=p.add_style_tag(content='*{-webkit-text-fill-color:'+color+'!important}')
        png=p.screenshot(full_page=True,animations='disabled')
        if not color:(folder/f'{page}-{mode}.png').write_bytes(png)
        if probe:probe.evaluate('(el)=>el.remove()')
        with Image.open(io.BytesIO(png)) as im:return np.array(im.convert('RGB'))
    shot()
    bg=shot('transparent')
    white=shot('white')
    black=shot('black')
    style.evaluate('(el)=>el.remove()')
    assert bg.shape==white.shape==black.shape
    for r in rects:
        vals=[]
        for x,y,u,v in r.pop('boxes',[]):
            if u<=0 or v<=0:continue
            sl=np.s_[max(0,y):v,max(0,x):u]
            a=(white[sl].astype(float)-black[sl].astype(float)).mean(axis=-1)/255.
            mask=a>.4
            if mask.sum()<3:continue
            under=bg[sl][mask].astype(float)
            # Dùng hai ảnh mực trắng và đen để tìm vị trí nét chữ.
            # Đo màu CSS gốc trên nền khi giấu chữ để loại viền khử răng cưa.
            fg=re.fullmatch(r'rgb\((\d+), (\d+), (\d+)\)',r['fg'])
            if not fg or r['effects']:continue
            l1=lum(under)
            l2=lum(np.array(fg.groups(),dtype=float))
            vals.extend((np.maximum(l1,l2)+.05)/(np.minimum(l1,l2)+.05))
        r.update(page=page,mode=mode,samples=len(vals))
        if vals:
            ratio=float(np.min(vals))
            r.update(ratio=round(ratio,3),median=round(float(np.median(vals)),2),status='ok' if ratio>=(3 if r['big'] else 4.5) else 'review')
        else:r.setdefault('status','no-ink')
        results.append(r)
        if r['status']!='ok':print(r,flush=True)
    (folder/'review.json').write_text(json.dumps(results,ensure_ascii=False,indent=1),encoding='utf8')
    print(page,mode,len(rects),flush=True)
def pair(p,name):
    for mode in ('light','dark'):inspect(p,name,mode)
with sync_playwright() as pw:
    b=launch(pw,'chrome')
    p=b.new_page(viewport={'width':1366,'height':800},locale='vi-VN',reduced_motion='reduce')
    p.set_default_timeout(16000)
    for route,sel in [('home','.hero'),('rooms','.filters'),('games','.gamegrid'),('ranking','.ranking'),('search','form.filters')]:
        p.goto(URL+'#'+route);p.locator(sel).first.wait_for()
        pair(p,route)
    p.goto(URL+'#home');p.wait_for_selector('.hero')
    for op in ('login','register','play-options'):
        action(p,op)
        p.locator('#modal[open] form').first.wait_for()
        pair(p,op)
        p.keyboard.press('Escape')
    for game in ('pho','chess','sac','ludo','cau-may','dao-ngoc','co-tuong','den-bien'):
        if not any(targets.get((game,mode)) for mode in ('light','dark')):continue
        solo(p,game)
        try:pair(p,game)
        finally:quit_game(p)
    b.close()
print('Đã xem',len(results),'vị trí',sum(r['status']=='ok' for r in results),'đạt',flush=True)
assert {(r['page'],r['mode']) for r in results}=={k for k,v in targets.items() if v}
assert results and all(r['status']=='ok' for r in results), 'Cần xem ảnh và review.json trong output/playwright/backgrounds'
