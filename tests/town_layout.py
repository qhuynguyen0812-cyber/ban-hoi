"""Kiểm tra giá, tên, vị trí của 1–4 quân ở đủ 40 ô, không ghi vị trí giả lên máy chủ."""
from layout import URL, ART, sync_playwright, launch, solo, quit_game
from full_games import read
import sys,json

def run(engine):
    with sync_playwright() as pw:
        br=launch(pw,engine)
        p=br.new_page(viewport={'width':1366,'height':900},locale='vi-VN')
        p.set_default_timeout(12000)
        solo(p,'pho')
        m=read(p,int(p.url.rsplit('/',1)[1]))
        p.evaluate('document.fonts.ready')
        # Bản sao để hiển thị cục bộ. Không gửi lệnh thay đổi ván.
        checks=0
        issues=[]
        for width in (320,390,568,620,768,851,980,1024,1366,1600):
            p.set_viewport_size({'width':width,'height':1120 if width>1366 else 900})
            metrics=p.evaluate("""async m=>{
                const {board}=await import('./assets/boards.js')
                const s=m.state,root=document.querySelector('.play-panel')
                m.people=[0,1,2,3].map(i=>({...m.people[0],seat_no:i+1,display_name:'Bạn '+(i+1)}))
                s.jail=[0,0,0,0];s.coins=[1500,1500,1500,1500];s.n=4
                s.owner=s.map.map((x,i)=>x.cost?i%4:null)
                s.level=s.map.map(x=>x.cost?3:0)
                const issues=[],boxes=[]
                const overlap=(a,b)=>Math.min(a.right,b.right)-Math.max(a.left,b.left)>0.8&&Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>0.8
                const problem=(n,k,msg)=>{if(issues.length<8)issues.push([n,k,msg])}
                for(let n=1;n<=4;n++){
                    // Dùng cùng dãy quân cho 40 ô để kiểm tra mọi nhãn đất và ô sự kiện.
                    s.pos=Array(4).fill(0)
                    s.out=[0,1,2,3].slice(n)
                    root.innerHTML=board('pho',m,true)
                    const row=root.querySelector('.lot>div')
                    const lots=root.querySelectorAll('.lot')
                    for(const lot of lots){
                        lot.classList.add('has-token')
                        lot.classList.toggle('crowded',n>2)
                        lot.querySelector('div').innerHTML=row.innerHTML
                    }
                    for(const [i,lot] of lots.entries()){
                        const box=lot.getBoundingClientRect()
                        const tokens=[...lot.querySelectorAll('i[data-token]')]
                        const fields=[...lot.querySelectorAll('.lot-name,small,.district,.ico')].filter(t=>t.offsetWidth||t.getBoundingClientRect().width)
                        if(tokens.length!==n||lot.scrollWidth>lot.clientWidth+1||lot.scrollHeight>lot.clientHeight+1)problem(n,i,'Tràn ô')
                        const all=[...tokens,...fields]
                        for(const [j,x] of all.entries()){
                            const a=x.getBoundingClientRect()
                            if(a.left<box.left-.8||a.right>box.right+.8||a.top<box.top-.8||a.bottom>box.bottom+.8)problem(n,i,x.tagName+' ngoài ô')
                            if(all.slice(j+1).some(y=>overlap(a,y.getBoundingClientRect())))problem(n,i,x.tagName+' đè nhãn')
                        }
                        boxes.push(box.width)
                    }
                }
                return {checks:boxes.length,issues}
            }""",m)
            checks+=metrics['checks']
            if metrics['issues']:issues.append([width,metrics['issues']])
            if width in [320,1366]:p.locator('.town-board').screenshot(path=ART/f'lot-{engine}-{width}.png')
        p.reload()
        p.wait_for_selector('.town-board')
        p.locator('[data-lot="0"]').click()
        assert 'Bạn' in p.locator('.lot-visitors').inner_text()
        p.keyboard.press('Escape')
        quit_game(p)
        br.close()
    report={'engine':engine,'checks':checks,'issues':issues}
    print(engine,checks,'lỗi',len(issues),issues[:1])
    (ART/f'lot-{engine}.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    assert not issues
if __name__=='__main__':run(sys.argv[1] if len(sys.argv)>1 else 'chrome')
