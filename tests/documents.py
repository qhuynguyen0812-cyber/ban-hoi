"""Kiểm tra tài liệu ngoại tuyến và in báo cáo A4. Không cần bật Bàn Hội."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from urllib.parse import urlsplit, unquote
from urllib.request import url2pathname
import sys

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'output'/'playwright'
DOC=ROOT/'docs'
PAGES=[ROOT/'Doc-truoc.html',*(DOC/(f+'.html') for f in ('Bao-cao','Doi-chieu','Bat-dau','Van-hanh','API','Ra-soat','Sau-tro','Kiem-chung'))]
PDF=ROOT/'output'/'pdf'/'Nhom-5-Ban-Hoi-Kiem-thu.pdf'
PROFILES=(320,390,640,720,910,1024,1366)
def check_docs(page):
    ids={}
    local=set()
    for path in PAGES:
        page.goto(path.as_uri())
        page.evaluate('document.fonts.ready')
        page.locator('img').evaluate_all('imgs => Promise.all(imgs.map(i=>i.decode()))')
        ids[path]=set(page.locator('[id]').evaluate_all('a=>a.map(i=>i.id)'))
        assert page.locator('h1').count()==1
        if path.stem=='Ra-soat':
            assert page.locator('section.audit').count()==3
            assert page.locator('.shot img').count()==4
            assert page.locator('nav a[aria-current][href="Ra-soat.html"]').count()==1
            assert [table.locator('tbody tr').count() for table in page.locator('table').all()]==[7,3,6]
            assert '$' not in page.locator('body').inner_text()
            assert 'gián đoạn' in page.locator('#hieu-nang').inner_text()
        if path.stem=='Kiem-chung':
            assert page.locator('nav a[aria-current][href="Kiem-chung.html"]').count()==1
            assert page.locator('a[href^="kiem-chung/"]').count()>=20
            assert '100 phiên' in page.locator('article').inner_text()
            assert 'Lần 5' in page.locator('h1').inner_text()
            assert page.locator('table').count()>=4
        if path.stem=='Sau-tro':
            assert page.locator('nav a[aria-current][href="Sau-tro.html"]').count()==1
            assert [t.locator('tbody tr').count() for t in page.locator('table').all()]==[7,6,3,6]
            assert page.locator('a[href^="sau-tro/"]').count()>=20
            assert '100 phiên' in page.locator('article').inner_text()
        if path.stem=='Bao-cao':
            assert page.locator('.chart circle').count()==40
            assert page.locator('.shot img').count()==4
            assert page.locator('#kiemtra details').count()==10
            page.locator('details').evaluate_all('ds=>ds.forEach(d=>d.open=true)')
        if path.stem=='Doi-chieu':
            assert page.locator('section').count()==5
            assert page.locator('article[id]').evaluate_all('es=>es.map(x=>x.id)')==[
                f'm{section}-{i:02d}' for section,n in [(2,11),(3,5),(4,5),(5,6)] for i in range(1,n+1)]
            report=page.locator('body').inner_text()
            assert 'sáu trò nổi bật' in report and '768 tổ hợp' in report and '19 nhóm máy chủ' in report
            assert page.locator('article em').count()==27
            assert [page.locator('article em.'+c).count() for c in ('ok','part','other','missing','external')]==[6,16,2,1,2]
            assert '$' not in page.locator('body').inner_text()
            assert page.locator('article a.proof').count()==27
            for value,count in [('missing',1),('other',2),('part',16),('ok',6),('external',2),('',27)]:
                page.locator('#result-filter').select_option(value)
                assert page.locator('article:visible').count()==count
                assert page.locator('#result-count').inner_text()==f'{count} / 27 yêu cầu'
            page.locator('#result-filter').select_option('missing')
            page.evaluate("window.dispatchEvent(new Event('beforeprint'))")
            assert page.locator('article:visible').count()==27
            page.evaluate("window.dispatchEvent(new Event('afterprint'))")
            assert page.locator('article:visible').count()==1
            page.locator('nav [href="#phan-1"]').click()
            assert page.locator('article:visible').count()==27
            page.evaluate("window.scrollTo(0,0)")
        for link in page.evaluate('''()=>[...document.querySelectorAll('[href],[src]')].map(x=>x.href||x.src)'''):
            parts=urlsplit(link)
            if parts.scheme=='http':
                assert parts.hostname=='127.0.0.1' and parts.port in (8785,8786,8795,8805),link
                continue
            assert parts.scheme=='file' and not parts.netloc,link
            target=Path(url2pathname(parts.path)).resolve()
            assert target.is_relative_to(ROOT) and target.is_file(),(path,link)
            local.add((target,unquote(parts.fragment)))
        for width in PROFILES:
            page.set_viewport_size({'width':width,'height':844 if width<700 else 920})
            issues=page.evaluate('''()=>({
              page:document.documentElement.scrollWidth-document.documentElement.clientWidth,
              clips:[...document.querySelectorAll('h1,h2,h3,nav,.card,.shot,.sheet,pre,.hero,li,p')].filter(el=>el.clientWidth&&el.scrollWidth>el.clientWidth+2).map(el=>el.tagName+' '+el.className),
              broken:[...document.images].filter(i=>!i.complete||!i.naturalWidth).map(i=>i.src)
            })''')
            assert not any(issues.values()),(path.name,width,issues)
            if width in (390,1366):page.screenshot(path=str(ART/f'doc-{path.stem}-{width}.png'))
    for target,frag in local:
        if frag:assert frag in ids[target],(target.name,frag)
    print(f'{len(PAGES)*len(PROFILES)} bố cục và {len(local)} đích liên kết cục bộ đều đạt.')

def print_audit(page):
    pdf=PDF.with_name('Nhom-5-Ban-Hoi-Ra-soat.pdf')
    pdf.parent.mkdir(parents=True,exist_ok=True)
    page.goto((DOC/'Ra-soat.html').as_uri())
    page.emulate_media(media='print')
    page.set_viewport_size({'width':794,'height':1123})
    page.evaluate("document.querySelectorAll('a').forEach(a=>a.removeAttribute('href'))")
    page.evaluate('document.fonts.ready')
    page.locator('img').evaluate_all('imgs=>Promise.all(imgs.map(i=>i.decode()))')
    # Đo đúng chiều rộng in sau khi trừ lề 14 mm hai bên.
    page.add_style_tag(content='main.report{width:182mm}')
    gaps=page.locator('section.audit').evaluate_all("""pages=>pages.map(s=>{
        const foot=s.querySelector('.row').getBoundingClientRect()
        const last=Math.max(...[...s.children].filter(el=>!el.matches('.row')&&el.offsetHeight).map(el=>el.getBoundingClientRect().bottom))
        return Math.floor(foot.top-last)
    })""")
    print('Khoảng cách còn lại trước chân trang rà soát',gaps)
    assert len(gaps)==3 and min(gaps)>=4,gaps
    page.pdf(path=str(pdf),format='A4',prefer_css_page_size=True,print_background=True)
    print('Đã xuất',pdf.name)

def print_report(page):
    PDF.parent.mkdir(parents=True,exist_ok=True)
    page.goto((DOC/'Bao-cao.html').as_uri())
    page.emulate_media(media='print')
    page.set_viewport_size({'width':794,'height':1123})
    page.add_style_tag(path=str(ROOT/'tests/report-print.css'))
    # Bốn tờ lấy số liệu từ cùng một HTML. Không đưa đường dẫn ổ đĩa vào liên kết PDF.
    page.evaluate('''()=>{
        const one=s=>document.querySelector(s)
        const front=document.createElement('div')
        front.className='first'
        one('.report').prepend(front)
        front.append(one('.hero'),one('.report > .grid'),one('.tip'))
        const label=document.createElement('div')
        label.innerHTML='<h2>Bốn bàn chơi trên màn hình hẹp</h2><p>Ảnh từ các ván thử điều khiển qua trình duyệt. Mã phòng trên ảnh chỉ dùng trong môi trường kiểm thử.</p>'
        front.append(label,one('#ban .grid'))
        one('#ban > p').remove()
        one('#kiemtra').append(one('#ban .layout'))
        const footer=document.createElement('div')
        footer.className='tip'
        footer.textContent='Bản HTML trong docs/Bao-cao.html có ảnh đầy đủ và dữ liệu từng lệnh. Để trình diễn, mở Mo-Ban-Hoi.cmd rồi vào http://127.0.0.1:8785/ trên chính máy đó.'
        front.append(footer)
        one('#tai .byline').classList.add('machine')
        const earlier=one('#tai details')
        if(earlier){
            earlier.open=true
            earlier.querySelector(':scope > p:last-child')?.remove()
        }
        one('#tep h2').textContent='Giới hạn của lần kiểm thử'
        document.querySelectorAll('a').forEach(a=>a.removeAttribute('href'))
        document.querySelectorAll('.sources,.screen,header,footer,.quick').forEach(x=>x.remove())
        document.title='Bàn Hội · Nhóm 5 · Báo cáo kiểm thử'
    }''')
    page.evaluate('document.fonts.ready')
    page.locator('img').evaluate_all('imgs=>Promise.all(imgs.map(i=>i.decode()))')
    sizes=page.evaluate("""()=>[...document.querySelectorAll('main>div,main>section')].map(x=>[x.id||x.className,x.offsetHeight,x.scrollWidth])""")
    print('Chiều cao và chiều rộng khi in',sizes)
    page.pdf(path=str(PDF),format='A4',prefer_css_page_size=True,print_background=True,
        display_header_footer=True,header_template='<div></div>',footer_template="""
        <div style="display:flex;justify-content:space-between;margin:0 14mm 2mm;width:100%;font:9px Arial;color:#435e55;border-top:1px solid #ccddd3;padding-top:7px">
        <b>BÀN HỘI &nbsp; / &nbsp; NHÓM 5</b><span>KIỂM THỬ ỨNG DỤNG WEB</span>
        <span>Trang <b class="pageNumber"></b> / <span class="totalPages"></span></span></div>""")
    print('Đã xuất',PDF.name)

def print_spec(page):
    path=PDF.with_name('Nhom-5-Ban-Hoi-Doi-chieu.pdf')
    page.goto((DOC/'Doi-chieu.html').as_uri())
    page.emulate_media(media='print')
    page.set_viewport_size({'width':794,'height':1123})
    page.evaluate("()=>document.querySelectorAll('a').forEach(a=>a.removeAttribute('href'))")
    page.evaluate('document.fonts.ready')
    page.locator('img').evaluate_all('imgs=>Promise.all(imgs.map(i=>i.decode()))')
    assert page.locator('.picker').is_hidden() and page.locator('article:visible').count()==27
    sizes=page.locator('section').evaluate_all("""els=>els.map(s=>[
        s.id,s.offsetHeight,s.scrollWidth,
        Math.round(s.querySelector('footer').getBoundingClientRect().top-
          s.querySelector('footer').previousElementSibling.getBoundingClientRect().bottom)
        ])""")
    print('Kích thước và khoảng cách trước chân trang',sizes)
    page.pdf(path=str(path),format='A4',prefer_css_page_size=True,print_background=True)
    assert len(sizes)==5 and all(h<=1122 and w<=795 and gap>=0 for _,h,w,gap in sizes)
    print('Đã xuất',path.name)

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Cần bật assert khi kiểm tra tài liệu.')
    ART.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome')
        page=browser.new_page(locale='vi-VN')
        errors=[]
        page.on('pageerror',lambda err:errors.append(str(err)))
        page.on('requestfailed',lambda req:errors.append(req.url))
        page.route('**/*',lambda route:route.continue_() if route.request.url.startswith('file:') else route.abort())
        check_docs(page)
        if '--pdf' in sys.argv:
            print_report(page)
        if '--pdf' in sys.argv or '--spec' in sys.argv:
            PDF.parent.mkdir(parents=True,exist_ok=True)
            print_spec(page)
        if '--pdf' in sys.argv or '--audit' in sys.argv:
            print_audit(page)
        assert not errors,errors
        browser.close()
