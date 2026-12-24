"""Kiểm màu thực của tên người chơi và liên kết khi đổi giao diện liên tiếp."""
from layout import ART,URL,launch,sync_playwright
import json,sys

def run(engine):
    if not __debug__ or URL!='http://127.0.0.1:8795/':raise SystemExit('Chỉ thử trên QA.')
    batches=[];errors=[]
    with sync_playwright() as pw:
        br=launch(pw,engine)
        for preference in ['reduce','no-preference']:
            p=br.new_page(viewport={'width':1366,'height':800},locale='vi-VN',reduced_motion=preference)
            p.on('pageerror',lambda e:errors.append(type(e).__name__))
            p.goto(URL+'#ranking')
            p.wait_for_selector('.ranking a.rank-line .grow strong',timeout=9000)
            p.evaluate('document.fonts.ready')
            for n in range(16):
                mode='dark' if n%2==0 else 'light'
                width=360 if (n//2)%2==0 else 1366
                p.set_viewport_size({'width':width,'height':800})
                obs=p.evaluate(r"""async mode=>{
                    const {theme}=await import('./assets/ui.js')
                    const names=[...document.querySelectorAll('.rank-line .grow strong')]
                    const links=[...document.querySelectorAll('footer .actions a')]
                    const ratio=(f,b)=>{
                      const y=c=>c.match(/\d+/g).slice(0,3).reduce((v,a,i)=>{
                        let x=Number(a)/255
                        return v+[.2126,.7152,.0722][i]*(x<=.04045?x/12.92:((x+.055)/1.055)**2.4)
                      },0)
                      return (Math.max(y(f),y(b))+.05)/(Math.min(y(f),y(b))+.05)
                    }
                    const metrics=()=>{
                      const swatches=[]
                      for(let [all,label,owner] of [[names,'ink','.panel'],[links,'muted','footer']]){
                        const expected=getComputedStyle(document.documentElement).getPropertyValue('--'+label).trim()
                        const ref=document.createElement('span')
                        ref.style.color=expected
                        document.body.append(ref)
                        const key=getComputedStyle(ref).color
                        ref.remove()
                        for(let el of all){
                          const fg=getComputedStyle(el).color
                          const bg=getComputedStyle(el.closest(owner)).backgroundColor
                          swatches.push({same:fg===key,ratio:ratio(fg,bg)})
                        }
                      }
                      return {mismatch:swatches.filter(s=>!s.same).length,minRatio:Math.round(100*Math.min(...swatches.map(x=>x.ratio)))/100}
                    }
                    theme(mode)
                    const capture=[]
                    for(let i=0;i<3;i++){
                      await new Promise(ok=>requestAnimationFrame(()=>ok()))
                      capture.push(metrics())
                    }
                    return {mode:document.documentElement.dataset.bsTheme,names:names.length,links:links.length,frames:capture}
                }""",mode)
                assert obs['mode']==mode and obs['names']>0 and obs['links']>=3,obs
                batches.append(dict(width=width,motion=preference,**obs))
            p.close()
        br.close()
    result=dict(engine=engine,errors=errors,switches=len(batches),data=batches)
    (ART/('theme-'+engine+'.json')).write_text(json.dumps(result,indent=1)+'\n','utf8')
    wrong=[(i,j,f) for i,b in enumerate(batches) for j,f in enumerate(b['frames']) if f['mismatch'] or f['minRatio']<4.5]
    print(engine,len(batches),'lần đổi nền,',sum(len(o['frames']) for o in batches),'khung hình, lỗi',wrong[:4],flush=True)
    assert not errors and not wrong

if __name__=='__main__':run(sys.argv[1] if len(sys.argv)>1 else 'chrome')
