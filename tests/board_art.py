"""So màu bộ quân đang dùng với tệp gốc và SVG nhúng độc lập trên QA."""
import io
import sys
from itertools import combinations
from PIL import Image, ImageChops, ImageStat
from layout import URL, launch, sync_playwright

# Có trình duyệt vẫn trả về đủ đường nét của <use> nhưng bỏ mất lớp màu chuyển.
SPRITES = {
    'pieces.svg?v=2': ['p','r','n','b','q','k'],
    'pony.svg': ['horse'],
    'sky-tokens.svg': ['cloud','wind','gold','flag'],
    'jewels.svg': ['pearl-0','pearl-1','pearl-2'],
}
SIDE = 128

def pixels(node):
    with Image.open(io.BytesIO(node.screenshot(animations='disabled'))) as im:
        return im.convert('RGB')

def run(engine):
    assert __debug__ and URL=='http://127.0.0.1:8795/'
    assert engine in ('chrome','msedge','firefox','webkit')
    errors=[]
    with sync_playwright() as pw:
        browser=launch(pw,engine)
        p=browser.new_page(viewport={'width':1100,'height':600},reduced_motion='reduce')
        p.on('pageerror',lambda e:errors.append(str(e)[:120]))
        p.on('response',lambda r:errors.append(r.status) if r.status>=400 else None)
        p.goto(URL)
        p.wait_for_selector('#home-games')
        p.evaluate("""()=>{
            const test=document.createElement('div')
            test.id='board-art'
            test.style.cssText='position:fixed;inset:0 auto auto 0;display:flex;background:#345457;color:#ed5745;z-index:10000'
            document.body.append(test)
        }""")
        bar=p.locator('#board-art')
        for file,ids in SPRITES.items():
            for inline in (False,True):
                bar.evaluate("""async (bar,[file,ids,size,inline])=>{
                    const path='assets/'+file
                    let defs=''
                    if(inline){
                        const response=await fetch(path)
                        if(!response.ok)throw Error(path)
                        const source=await response.text()
                        const svg=new DOMParser().parseFromString(source,'image/svg+xml').documentElement
                        defs='<svg width="0" height="0" style="position:absolute">'+svg.innerHTML.replaceAll('url(/'+path+'#','url(#')+'</svg>'
                    }
                    const paint=file.startsWith('pieces.')?'fill="#103b37" stroke="#051d21" stroke-width="3.85"':''
                    bar.innerHTML=defs+ids.map(id=>'<svg width="'+size+'" height="'+size+'" '+paint+'><use href="'+(inline?'':path)+'#'+id+'"/></svg>').join('')
                }""",[file,ids,SIDE,inline])
                p.wait_for_function("""([n,size])=>{
                    const uses=[...document.querySelectorAll('#board-art > svg[height="'+size+'"] > use')]
                    return uses.length===n && uses.every(el=>el.getBBox().width>0)
                }""",arg=[len(ids),SIDE],timeout=7000)
                if not inline:
                    original=pixels(bar)
                else:
                    reference=pixels(bar)
            assert original.size==reference.size==(len(ids)*SIDE,SIDE)
            diff=ImageChops.difference(original,reference)
            for j,name in enumerate(ids):
                part=(j*SIDE,0,(j+1)*SIDE,SIDE)
                delta=max(ImageStat.Stat(diff.crop(part)).mean)
                assert delta<1.5,(engine,file,name,round(delta,2))
            # Cùng các hình nhưng lấy trực tiếp từ bộ định nghĩa mà trang thực sử dụng.
            bar.evaluate("""(bar,[file,ids])=>{
                const prefix='#bh-'+file.split('.')[0]+'-'
                const uses=[...bar.querySelectorAll('svg[height]:not([height="0"]) > use')]
                if(uses.length!==ids.length)throw Error('Thiếu hình kiểm tra')
                uses.forEach((node,i)=>node.setAttribute('href',prefix+ids[i]))
                bar.querySelector('svg[height="0"]').remove()
                if(uses.some(node=>node.getBBox().width===0))throw Error('Chậm nét '+file)
            }""",[file,ids])
            mounted=pixels(bar)
            assert mounted.size==reference.size
            diff=ImageChops.difference(mounted,reference)
            for j,name in enumerate(ids):
                delta=max(ImageStat.Stat(diff.crop((j*SIDE,0,(j+1)*SIDE,SIDE))).mean)
                assert delta<1.5,(engine,'board-symbols',file,name,round(delta,2))
            print(engine,file,len(ids),'hình đạt')
        assert p.evaluate("""()=>{
            const root=document.getElementById('board-symbols')
            const ids=[...root.querySelectorAll('[id]')].map(el=>el.id)
            return new Set(ids).size===ids.length &&
                [...'KABNRCPkabnrcp'].every(k=>root.querySelector('#bh-co-tuong-xq-'+k)?.getTotalLength()>0)
        }""")
        bar.evaluate("""async bar=>{
            bar.innerHTML=['sun','shoal','mist','moon'].map(weather=>
                '<img src="assets/den-bien.svg?v=2#'+weather+'" width="240" height="123" alt="">'
            ).join('')
            await Promise.all([...bar.children].map(img=>img.decode()))
        }""")
        days=pixels(bar)
        colors=[days.getpixel((240*i+40,12)) for i in range(4)]
        assert all(max(abs(a-b) for a,b in zip(x,y))>15 for x,y in combinations(colors,2)),colors
        print(engine,'Đủ bốn cảnh thời tiết, không lặp ảnh bìa.')
        browser.close()
    assert not errors,errors

if __name__=='__main__':
    run(sys.argv[1] if len(sys.argv)>1 else 'chrome')
