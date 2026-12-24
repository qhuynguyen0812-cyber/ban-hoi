"""Xuất báo cáo A4 từ dữ liệu đã đối chiếu. Chỉ đọc tệp cục bộ."""
from html import escape
from pathlib import Path
from hashlib import sha256
from playwright.sync_api import sync_playwright
from verify_six import ROOT,DOC,read,duels,validate
import json,sys
if not __debug__:raise SystemExit('Cần bật kiểm tra assert.')
summary=validate()
scores=duels()
ui=read('giaodien')
load=read('tai')
perf=read('trang')
atlas=read('tables')
oracle=read('oracle')
pdf=ROOT/'output/pdf/Nhom-5-Ban-Hoi-Sau-tro.pdf'
pdf.parent.mkdir(parents=True,exist_ok=True)
online=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT.parent/'Truc-tuyen.json'
names={'chess':'Cờ vua · Stockfish 19','chess-php':'Cờ vua · PHP','cau-may':'Cầu Mây','dao-ngoc':'Đảo Ngọc','sac':'Sắc màu','ludo':'Cờ cá ngựa','pho':'Phố hội'}
routes={'home':'Trang chủ','games':'Danh mục trò','rooms':'Tìm phòng','ranking':'Xếp hạng','game/chess':'Chi tiết Cờ vua','lobby':'Phòng chờ'}
links={'play':'Máy chủ xác nhận','lastSignal':'Ghế cuối nhận tín hiệu','everyoneRead':'Tất cả ghế đọc lại bàn'}
def number(x,n=0):
    return f'{x:,.{n}f}'.replace(',','_').replace('.',',').replace('_','.')
def table(header,rows,cls=''):
    return f'<table class="{cls}"><thead><tr>'+''.join('<th>'+s+'</th>' for s in header)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(value)+'</td>' for value in row)+'</tr>' for row in rows)+'</tbody></table>'
def page(n,name,content):
    return f'''<section><header><img src="../public/assets/logo.svg" alt=""> Bàn Hội <i></i> NHÓM 5 &nbsp; / &nbsp; LẬP TRÌNH WEB <em>{name}</em></header>
    <main>{content}</main><footer><b>BÀN HỘI &nbsp;·&nbsp; LẦN 4</b><span>19 THÁNG 12 NĂM 2026</span>0{n} &nbsp; / &nbsp; 04</footer></section>'''
def stats(items):
    return '<div class="stats">'+''.join(f'<div><strong>{value}</strong><span>{caption}</span></div>' for value,caption in items)+'</div>'
def comparison(g):
    s=scores[g]
    val=number(s['scorePct'],2).replace(',00','')+'%'
    return [names[g],*[number(s[k]) for k in ('games','win','draw','loss')],f'''<div class="score"><div><i style="width:{s['scorePct']}%"></i></div>{val}</div>''']
def time_row(key):
    m=load['metrics'][key]
    return [links[key],*[number(m[k],2)+' ms' for k in ('p50','p95','max')],number(m['under500'])]
def web_row(key):
    return [routes[key],*[number(perf['results'][d][key][field])+' ms' for d in ('desktop','mobile') for field in ('p95','max')]]
def public():
    if not online.exists():
        return '''<h2>Chơi qua Internet</h2><aside>Trên máy đã cấu hình Tailscale, dùng <b>Mo-cho-ban-be.cmd</b>. Giữ máy chủ bật và kết nối mạng. Hai người cùng mở bản HTTPS cổng 8443. Vé mời chơi dùng một lần trong 15 phút. Thử tải cục bộ chưa cho biết độ trễ mạng của người nhận.</aside>'''
    data=json.loads(online.read_text('utf-8'))
    assert data['https'] and data['wss'] and data['games']==6 and data['physicalDevices']==1
    assert all(data[v] for v in ('oneUse','watch','reconnect','stockfish','checkmate','seatChange'))
    assert data['players']==len(data['clients'])==2 and not data['issues']
    for k,n in [('versions',4),('sky',34),('pearls',18)]:assert data[k]==list(range(1,n+1))
    assert data['assets']==len(data['assetSHA256'])==13
    for asset,value in data['assetSHA256'].items():
        assert asset.startswith('/assets/') and Path(asset).name==asset[len('/assets/'):]
        assert sha256((ROOT/'public'/asset[1:]).read_bytes()).hexdigest()==value
    a,b=data['clients']
    return f'''<h2>Đường truyền công cộng</h2><aside>Chrome và Edge trên <b>cùng một máy</b> kết nối qua HTTPS và WebSocket bảo mật. Hai phiên nhận đủ 4 nước Cờ vua, 34 nước Cầu Mây và 18 lượt Đảo Ngọc, kể cả sau khi tải lại. Vé đã dùng bị từ chối. Cờ vua trả nước Stockfish. Hai lần mở trang đến khi sẵn sàng mất {number(a['seconds'],2)} và {number(b['seconds'],2)} giây. Máy chủ phải bật, có mạng và kết nối Tailscale.</aside>'''
css="""
@page{size:A4;margin:0}
:root{--ink:#153b37;--green:#046348;--muted:#435e57;--line:#cbded4;--pale:#edf6ef;--tan:#fcf4d9}
*{box-sizing:border-box}
body{margin:0;font:10.45pt/1.45 'Segoe UI',sans-serif;color:var(--ink);font-variant-numeric:tabular-nums;print-color-adjust:exact;-webkit-print-color-adjust:exact}
section{width:210mm;height:296.8mm;padding:12mm 14mm 13mm;position:relative;break-after:page}
section:last-child{break-after:auto}
header,footer{display:flex;align-items:center;color:var(--green);gap:9px}
header{font-size:9pt;letter-spacing:1px;font-weight:800;line-height:30px;padding-bottom:15px;border-bottom:1px solid var(--line);margin-bottom:17px}
header img{width:29px;height:29px}header i{height:14px;width:1px;background:#abc5b8;margin:0 3px}
header em{margin-left:auto;font-style:normal;color:var(--muted);font-weight:600;font-size:9pt;letter-spacing:0}
footer{position:absolute;bottom:10mm;left:14mm;right:14mm;justify-content:space-between;border-top:1px solid var(--line);padding-top:10px;font-size:8.2pt;letter-spacing:1.1px;font-weight:700}
footer span{color:var(--muted);font-weight:500}
h1,h2,h3,p,figure{margin:0}
h1{font-size:25pt;line-height:1.16;letter-spacing:-1px;font-weight:780}
h2{font-size:14.4pt;line-height:1.2;margin:20px 0 9px;letter-spacing:-.25px}
h3{font-size:12pt;line-height:1.25;margin:0 0 6px;color:var(--green)}
p{margin:7px 0 0;text-wrap:pretty}
b,strong{font-weight:700}
.hero{background:linear-gradient(120deg,#054e3b,#00664d);color:white;border-radius:18px;position:relative;padding:23px 249px 23px 23px;overflow:hidden}
.hero h1{font-size:24pt}.hero p{color:#ebfff3}.hero img{position:absolute;right:-3px;top:0;width:240px;height:100%;object-fit:contain}
.hero strong{color:#ffdc71}
.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:9px;margin:14px 0 18px}
.stats>div{background:var(--pale);padding:11px 13px 10px;border-radius:11px}
.stats strong{display:block;font-size:18pt;color:var(--green);line-height:1.15;margin-bottom:3px}
.stats span{font-size:9.4pt;color:var(--muted)}
table{border-collapse:separate;border-spacing:0;font-size:10pt;width:100%;border:1px solid var(--line);border-radius:11px;overflow:hidden}
th,td{padding:7px 10px;text-align:right;line-height:1.3}
th:first-child,td:first-child{text-align:left}td:first-child{font-weight:650}
th{font-size:9.4pt;background:#0a604a;color:#fff}
tbody tr+tr td{border-top:1px solid #deebe3}
tbody tr:nth-child(even){background:#f6f9f5}
.score{display:flex;gap:8px;align-items:center;justify-content:space-between;font-weight:750;color:#05503d;min-width:130px}
.score>div{background:#dcebe2;width:70px;height:8px;border-radius:4px;overflow:hidden}
.score i{height:100%;display:block;background:#128262;border-radius:4px}
.note{color:var(--muted);font-size:9.45pt;margin-top:10px}
aside{padding:13px 16px;line-height:1.43;background:var(--tan);border-radius:10px;margin:12px 0 0}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin:16px 0}
.cols article{border-radius:14px;border:1px solid var(--line);padding:14px}
figure{border-radius:14px;overflow:hidden;border:1px solid var(--line)}
figure img{display:block;width:100%;height:384px;object-fit:cover;object-position:50% 16.8%}
figure+figure img{object-position:50% 20.1%}
section:first-of-type td{padding:9px 10px}
section:first-of-type .hero{padding-block:26px}
section:nth-of-type(3) .strategies td{padding:7px 10px}
section:nth-of-type(3) p{line-height:1.39}
section:nth-of-type(4) h2{margin-top:15px}
section:nth-of-type(4) aside{font-size:10pt;margin-top:8px;padding:10px 14px}
figcaption{padding:13px 15px 16px}figcaption h2{font-size:16.5pt;margin:0 0 4px}figcaption b{font-size:9.3pt;color:#076047}
.strategies td{text-align:left;vertical-align:top;padding:9px 11px;line-height:1.38}
.strategies td:first-child{width:127px;color:#075640}.strategies th{text-align:left}
.compact td,.compact th{padding:5px 10px;font-size:9.6pt}
table+p{margin-top:10px}
"""
first=page(1,'Đối chứng sức chơi',f'''
<div class="hero"><h1>Sáu trò chơi<br><strong>Thử sức với Cao thủ</strong></h1>
<p>Chọn <b>Chơi với máy</b> để vào ngay mức mạnh nhất. Đổi sang <b>Tập chơi</b> khi muốn làm quen. Các ván này giữ nguyên Elo.</p>
<img src="../public/assets/hero.svg" alt=""></div>
{stats([(str(scores['chess']['win'])+' / '+str(scores['chess']['games']),'ván Cờ vua thắng với Stockfish'),(number(summary['duels']),'ván đối chứng đổi bên'),(str(summary['tactics']),'kiểm tra chiến thuật đạt')])}
<h2>Kết quả khi gặp máy Tập chơi</h2>
{table(['Trò và động cơ','Ván','Thắng','Hòa','Thua','Tỷ lệ điểm'],[comparison(g) for g in names])}
<p class="note">Mỗi lần thắng được 1 điểm, hòa được 0,5 điểm. Tỷ lệ điểm bằng tổng điểm chia số ván. Cờ vua vượt mục tiêu trên 70% điểm qua ít nhất 20 ván. Máy PHP được thử riêng khi không dùng Stockfish.</p>
<h2>Cách so sánh</h2>
<p>Hai lượt trong mỗi cặp bắt đầu từ cùng một thế, sau đó đổi bên. Đối thủ dùng cách đánh cũ ở bốn trò đầu và chiến thuật cơ bản ở hai trò mới. Bộ thử tách nguồn ngẫu nhiên của bàn khỏi nguồn dùng để chọn nước. Cờ vua có 12 thế mở đầu ở loạt Stockfish.</p>
<p>Chênh lệch nhỏ nhất ở Đảo Ngọc và Sắc màu. Xúc xắc và cách chia bài vẫn có ảnh hưởng lớn. Các số này đo ván hai người với một đối thủ xác định, chưa so với người chơi hay bàn đông hơn.</p>
<aside><b>Hiểu đúng hai mức Elo.</b> Câu lạc bộ và Thi đấu đặt mục tiêu 1.600 và 2.200 cho Stockfish 19. Những mức này chưa được hiệu chuẩn với kỳ thủ. Cao thủ dùng tối đa 110.000 nút tìm kiếm hoặc 180 ms mỗi nước, chưa tính thời gian mở máy và chờ lượt.</aside>
''')
second=page(2,'Hai trò chơi mới',f'''
<h1>Nối đảo trên mây, lặn tìm ngọc</h1>
<p>Hai bàn do Bàn Hội thiết kế đều có bản chơi trực tuyến và bản A4. In một mặt hai tờ trong tệp <b>Ban-Hoi-Hai-ban-choi.pdf</b>. Dùng bút chì cho Cầu Mây và cắt 20 thẻ để chơi Đảo Ngọc.</p>
<div class="cols">
<figure><img src="sau-tro/cau-may.png" alt=""><figcaption><h2>Cầu Mây</h2><b>2 NGƯỜI &nbsp;·&nbsp; BÀN 6 × 6</b>
<p>Đặt cờ ở đảo liền kề hoặc tốn 1 gió để bay qua một ô. Đèn vàng cho 4 điểm. Nối hai cờ cùng màu được thêm 2 điểm mỗi trục.</p>
<p>Cứ đủ bốn cờ mới, người vừa đặt được đi tiếp nếu còn đường. Khi cả hai hết đường, bên có nhiều điểm hơn thắng.</p></figcaption></figure>
<figure><img src="sau-tro/dao-ngoc.png" alt=""><figcaption><h2>Đảo Ngọc</h2><b>2–6 NGƯỜI &nbsp;·&nbsp; 6, 9 HOẶC 12 VÒNG</b>
<p>Lặn ở một trong ba bãi dùng chung hoặc về bến giữ điểm. Gặp xoáy sẽ mất số ngọc còn trên thuyền. Kho vẫn an toàn.</p>
<p>Gom đủ ba màu được thưởng 5 điểm và tự cất. Thành công ở vòng cuối cũng tự cất. Người nhiều điểm nhất trong kho thắng.</p></figcaption></figure>
</div>
<h2>Kiểm tra luật và phòng riêng</h2>
<p><b>Cầu Mây</b> đã qua 1.200 ván mô phỏng với 40.800 nước trên 589 bố cục. Hai ghế thắng lần lượt 509 và 446 ván, còn 245 ván hòa. Mẫu này kiểm tra luật, chưa xác nhận cân bằng tuyệt đối.</p>
<p><b>Đảo Ngọc</b> đã qua 3.000 ván với 108.000 lượt từ 2 đến 6 ghế. Bộ thử kiểm 300 trường hợp mặt xúc xắc theo bãi và bậc sóng, cả hai phía của ngưỡng xoáy.</p>
<aside>Hai phòng riêng đã chạy đủ 34 nước nối đảo và 12 lượt lặn hoặc về bến. Khán giả nhận đủ 46 lượt. Bộ thử còn kiểm tra vé chơi, vé xem, chat, bàn phím, tải lại, bản in và xem lại ván.</aside>
''')
strategies=[
 ['Cờ vua','Máy PHP tìm được nước Hậu d8–h4 chiếu hết. Stockfish nhận thế cờ do PHP dựng. PHP đối chiếu nước gợi ý với danh sách hợp lệ.'],
 ['Cầu Mây','Tranh đèn vàng, tính cả nước trả lời, hai hướng nối cầu, gió và lượt thưởng.'],
 ['Đảo Ngọc','Tính khả năng thành công và gặp xoáy trong tối đa bốn lượt. Biết cất điểm khi đã đủ thắng hoặc chọn bãi duy nhất có thể lật ngược kết quả.'],
 ['Sắc màu','Tìm chuỗi đánh hết bài. Đổi toàn bộ bài kín và đảo chồng rút trong ca thử vẫn cho cùng quyết định. Máy chỉ mô phỏng từ dữ liệu ghế được xem.'],
 ['Cờ cá ngựa','Đá ngựa đối thủ sắp về đích và ưu tiên đưa quân cuối cùng về chuồng. Máy chọn lệnh tung rồi mới nhận kết quả.'],
 ['Phố hội','Cân nhắc số lượt còn lại và khả năng thu tiền thuê, tránh mua đất khi đối thủ không còn lượt ghé. Biết bán đúng đất để trả nợ.']]
third=page(3,'Luật, giao diện và dữ liệu',f'''
<h1>Máy đánh theo luật của bàn</h1>
<p>PHP kiểm tra lượt, thời hạn, hành động và kết quả. Socket.IO báo thay đổi để từng ghế đọc lại dữ liệu được phép xem. Khi tính nước, máy không khóa bản ghi của ván. Trước khi áp dụng, máy chủ kiểm tra lại phiên bản ván, ghế và quyền điều khiển.</p>
{stats([(number(oracle['positions']),'thế Cờ vua đối chiếu'),(number(summary['events']),'lệnh khớp theo ghế'),(number(summary['layouts']),'bố cục trình duyệt')])}
{table(['Trò','Chiến thuật và tình huống đã thử'],strategies,'strategies')}
<h2>Đối chiếu độc lập</h2>
<p>Đã kiểm cú pháp {summary['syntax']} tệp PHP hoặc JavaScript và chạy {len(read('api')['checks'])} bộ kiểm thử. Không phát hiện sai khác với python-chess {escape(oracle['oracle'])} trong mẫu về nước hợp lệ, chiếu hay thiếu lực. Nhật ký MySQL khớp 6 ván với máy và 5 ván nhiều người, gồm {summary['bots']} lệnh máy. Có cả bàn 6 ghế.</p>
<p>Chrome, Edge, Firefox và WebKit đã qua 12 chiều rộng từ 320 đến 1.440 px, với 10 trang và 6 bàn chơi. Chrome và WebKit còn thử cảm ứng mô phỏng trên cả sáu bàn. Có 34 lượt quét axe-core, 48 kiểm tra trên nền đặc và {summary['backgrounds']} điểm kiểm tra chữ trên nền pha màu. Chưa thử hết mọi thiết bị và trình đọc màn hình.</p>
<aside><b>Nâng cấp từ 005 lên 006.</b> Bản thử giữ nguyên người dùng, điểm, huy hiệu, phòng, ghế, ván và 4 sự kiện của ván đã chơi. Khởi động lại không tạo trùng. Khi thiếu Stockfish, giao diện vẫn nhận nước Cao thủ từ PHP.</aside>
<h2>Phạm vi môn học</h2>
<p>Ứng dụng ưu tiên ghép phòng trực tuyến, cho khách chơi thử. Lịch hẹn tại địa điểm, duyệt người tham gia và đánh giá sau buổi hẹn được tách riêng. Mở <b>docs/Doi-chieu.html</b> để xem từng mục trong 27 yêu cầu của bản đặc tả.</p>
''')
responses=[t['ms'] for t in atlas['replies']]
signals=[t['signalMs'] for t in atlas['human']]
samples=[s for item in perf['results'].values() for s in item.values()]
fourth=page(4,'Thử tải và đường truyền',f'''
<h1>100 phiên tại 35 bàn chơi</h1>
<p>Trong 10 phút, 10 thành viên và 90 khách duy trì 100 phiên HTTP và Socket.IO trên cùng máy Windows. Có đủ sáu trò. Các lệnh trong khoảng đo khớp với {number(read('mysql')['matches'])} ván ở MySQL.</p>
{stats([(number(summary['commands']),'lệnh riêng biệt'),(number(load['metrics']['play']['p95'],2)+' ms','p95 xác nhận lệnh'),(str(sum(s['under3000'] for s in samples))+' / 360','lượt tải dưới 3 giây')])}
{table(['Mốc tính từ khi gửi','Trung vị','p95','Cao nhất','Dưới 500 ms'],[time_row(k) for k in links])}
<p class="note">Ít nhất 95% mẫu không vượt thời gian p95. Bài này dùng phiên mô phỏng trên máy thử, chưa đo 100 người qua Internet hoặc 100 động cơ Cờ vua đồng thời.</p>
<h2>Khi 12 bàn cùng gọi máy Cờ vua</h2>
<p>Hai bàn đầu hàng dừng đúng lúc. {sum(r['engine']=='stockfish' for r in atlas['replies'])}/10 bàn còn lại nhận nước Stockfish sau {number(min(responses)/1000,2)}–{number(max(responses)/1000,2)} giây, kể cả lúc khởi động. Bàn thứ 13 gồm hai người chơi thử nhận đủ bốn tín hiệu trong {min(signals)}–{max(signals)} ms mỗi tín hiệu.</p>
<h2>Tải trang từ đầu trên Chrome</h2>
<p class="note">Tắt bộ nhớ đệm. Mạng mô phỏng trễ 50 ms, tải xuống 10 Mbps và tải lên 2 Mbps. Mỗi trang đo 30 lần mỗi cỡ, chờ nội dung, ảnh, phông chữ và hai khung hình. Phòng chờ còn cần kết nối trực tiếp.</p>
<div style="height:10px"></div>
{table(['Trang','p95 · 1.366 px','Cao nhất','p95 · 390 px','Cao nhất'],[web_row(k) for k in routes],'compact')}
{public()}
<p class="note">Mở <b>docs/Sau-tro.html</b> để xem biên bản từng ván, dữ liệu từng lệnh và hướng dẫn kiểm tra lại.</p>
''')
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='chrome')
    p=browser.new_page(viewport={'width':794,'height':1123},locale='vi-VN')
    failures=[]
    p.on('requestfailed',lambda r:failures.append(r.url))
    p.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file:') else r.abort())
    p.goto((DOC/'Sau-tro.html').as_uri())
    p.emulate_media(media='print')
    p.set_content(f'<!doctype html><html lang="vi"><meta charset="utf-8"><title>Nhóm 5 · Bàn Hội · Sáu trò và sức máy</title><style>{css}</style><body>'+first+second+third+fourth+'</body></html>')
    p.evaluate('document.fonts.ready')
    p.locator('img').evaluate_all('list=>Promise.all(list.map(e=>e.decode()))')
    margins=p.locator('section').evaluate_all("""items=>items.map(e=>[
        Math.floor(e.querySelector('footer').getBoundingClientRect().top-e.querySelector('main').getBoundingClientRect().bottom),
        e.scrollWidth-e.clientWidth])""")
    print('Khoảng cách chân trang và tràn ngang',margins)
    assert len(margins)==4 and not failures
    assert all(space>=8 and over==0 for space,over in margins),margins
    p.pdf(path=str(pdf),format='A4',print_background=True,prefer_css_page_size=True)
    browser.close()
print('Xuất',pdf.name,'·',pdf.stat().st_size,'byte')
