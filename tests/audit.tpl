<style>
.audit{margin:0}.audit+.audit{margin-top:51px;padding-top:38px;border-top:1px solid var(--line)}
.audit h1{font-size:clamp(30px,3.6vw,50px);text-wrap:balance}.audit .num{font-size:clamp(22px,3vw,35px)}
.audit .hero p{max-width:52ch}.audit p,.audit small,.audit strong{overflow-wrap:anywhere}
.audit .shot{border-radius:16px}.audit .shot img{aspect-ratio:390/758}
.audit .tip{font-size:15px}.audit .part,.audit .eyebrow{line-height:1.35}
.audit .topics{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:15px;margin:16px 0}
.topics article{padding:19px;border-radius:17px;border:1px solid var(--line);background:#fffefa}
.topics h3{font-size:19px;margin:0 0 8px}.topics p{font-size:15px}.audit .row{margin:16px 0 0;color:var(--muted);font-size:13px}
.audit .note{padding:15px 19px;background:#fff1d3;color:#633d13;border-left:4px solid #e6a330;border-radius:0 12px 12px 0;font-size:15px;margin:18px 0}
.audit .sources{margin:16px 0}.audit .byline{margin:6px 0 14px}.audit .shot span{padding:11px 14px}
@media screen and (max-width:640px){.audit .topics{grid-template-columns:1fr}.audit .num{font-size:21px}.audit .hero h1{font-size:30px}.audit .shot span{padding:8px}.audit .hero p{font-size:14px}}
@media print{
 @page{size:A4;margin:13mm 14mm}
 html,body{background:#fff}
 .audit{position:relative;height:269mm;break-after:page;margin:0;padding:0}
 .audit:last-child{break-after:auto}.audit+.audit{margin:0;padding:0;border:0}
 .audit .row{position:absolute;inset:auto 0 0;margin:0;padding-top:7px;border-top:1px solid #cdded1;font-size:8.2pt}
 .audit .part,.audit .eyebrow{font-size:8pt}.audit .hero{padding:22px 39% 22px 24px;border-radius:17px}
 .audit .hero h1{font-size:23pt;line-height:1.12;margin:8px 0 10px}.audit .hero p{font-size:9.4pt;line-height:1.43}
 .audit .num{font-size:16.4pt}.audit .grid{gap:10px;margin:13px 0}.audit .card{border-radius:12px;padding:10px}
 .audit .card small,.audit .card strong,.audit .shot span{font-size:8.5pt}.audit .shot span{padding:8px 9px}
 .audit h2{font-size:18pt;margin:7px 0 10px}.audit h3{font-size:13pt;margin:17px 0 6px}
 .audit p{font-size:10pt;line-height:1.5}.audit .tip,.audit .note{font-size:9.3pt;line-height:1.48;margin:13px 0;padding:11px 13px}
 .audit .topics{gap:10px;margin:10px 0}.topics article{border-radius:12px;padding:12px}.topics h3{font-size:11.4pt;margin:0 0 6px}
 .topics p{font-size:9.2pt;line-height:1.46}.audit .byline{font-size:8.5pt}
 .audit .tab{margin:13px 0}.audit th,.audit td{font-size:9pt;padding:6px 8px}
}
</style>
<section class="audit" id="tong-quan">
<div class="hero">
<span class="eyebrow">Nhóm 5 · Lập trình web · 18.12.2026</span>
<h1>Bàn Hội<br><b>Kiểm thử phiên bản<br>chơi trực tuyến</b></h1>
<p>Hai người có thể mở cùng một phòng bằng liên kết, chơi đến khi có kết quả và xem lại nước đi. Sau khi cài, có thể trình diễn trên lớp bằng hai trình duyệt trên cùng máy khi mất Internet.</p>
<img src="../public/assets/hero.svg" alt="Linh vật Bàn Hội và bàn cờ">
</div>
<div class="grid">
<div class="card"><span class="num">4 / 4</span><strong>Trò chơi</strong><small>Hoàn thành ván qua giao diện</small></div>
<div class="card"><span class="num">$events</span><strong>Lệnh trong 7 ván</strong><small>Khớp nhật ký MySQL từng ghế</small></div>
<div class="card"><span class="num">100</span><strong>Phiên đồng thời</strong><small>35 bàn trong 10 phút tại máy</small></div>
<div class="card"><span class="num">$fast / 360</span><strong>Lượt tải dưới 3 giây</strong><small>Hai kích thước, mạng mô phỏng</small></div>
</div>
<h2>Bốn bàn trên màn hình hẹp</h2>
<div class="grid">
<a class="shot" href="ra-soat/co.png"><img src="ra-soat/co.png" alt="Bàn cờ vua trên giao diện tối"><span>Cờ vua<small>Hai đồng hồ</small></span></a>
<a class="shot" href="ra-soat/bai.png"><img src="ra-soat/bai.png" alt="Bàn bài khi tên người chơi dài"><span>Sắc màu<small>Bài riêng từng ghế</small></span></a>
<a class="shot" href="ra-soat/ngua.png"><img src="ra-soat/ngua.png" alt="Đường đi và chuồng ngựa"><span>Cờ cá ngựa<small>Chọn ngựa sau khi tung</small></span></a>
<a class="shot" href="ra-soat/pho.png"><img src="ra-soat/pho.png" alt="Bàn 40 ô và quân tại Bến Gió"><span>Phố hội<small>Giá và quân tách hàng</small></span></a>
</div>
<aside class="tip"><b>Trình bày trên lớp.</b> Mở <b>Mo-Ban-Hoi.cmd</b> trên máy đã cài. Dùng Chrome và cửa sổ riêng tư của Edge để tạo hai phiên. Thử Cờ vua với bốn nước f2–f3, e7–e5, g2–g4, d8–h4. Tải lại sau nước thứ hai, kiểm tra chiếu hết ở hai phía rồi mở lịch sử.</aside>
<aside class="note"><b>Ranh giới đề tài.</b> Nhóm ưu tiên ghép bàn trực tuyến và cho khách chơi thử. PDF còn yêu cầu hẹn theo thời gian, địa điểm, duyệt người tham gia và đánh giá từng người sau buổi gặp. Các mục này dành cho phần mở rộng. Đánh giá trò chơi và Elo phục vụ mục đích riêng.</aside>
<div class="sources"><a href="Bat-dau.html">Kịch bản trình diễn</a><a href="Doi-chieu.html">Đối chiếu 27 yêu cầu</a><a href="Van-hanh.html">Cài đặt và vận hành</a><a href="Bao-cao.html">Số liệu đợt trước</a></div>
<div class="row"><b>BÀN HỘI · NHÓM 5</b><span>PHẠM VI VÀ TRÌNH DIỄN &nbsp; 01 / 03</span></div>
</section>
<section class="audit" id="luat">
<span class="part">01 / Luật chơi và đồng bộ</span>
<h2>Bảy ván đối chiếu từng ghế với MySQL</h2>
<p>Playwright bấm nút trên trình duyệt. Bốn ván có máy chơi cùng, ba ván dùng nhiều phiên người chơi. Trong $events lệnh đã ghi, máy thực hiện $bots lệnh. Phép đối chiếu kiểm tra thứ tự phiên bản, loại thao tác, tổng số lệnh từng ghế và kết quả cuối ván.</p>
$games
<div class="sources"><a href="ra-soat/van.json">Bảy biên bản trình duyệt</a><a href="ra-soat/mysql-van.json">Số đếm từ MySQL</a><a href="ra-soat/luat.json">Đối chiếu cờ vua</a><a href="ra-soat/may-chu.json">10 nhóm kiểm tra máy chủ</a></div>
<h3>Các lỗi đã sửa và kiểm tra lại</h3>
<div class="topics">
<article><h3>Đồng hồ theo lượt</h3><p>Tung rồi chọn ngựa, mua, xây hay bán trong cùng lượt đều giữ nguyên hạn. Lượt thưởng có giờ mới. Hết giờ ở Phố hội, máy chủ xử lý nốt bước bắt buộc và không tự trả phí ra trạm.</p></article>
<article><h3>Cờ vua khi hết giờ</h3><p>Sửa cách xét khả năng chiếu hết khi còn tượng cùng màu ô. Đối chiếu $oracle thế với thư viện chess 1.11.2, khớp nước đi hợp lệ, trạng thái chiếu và đánh giá quân còn lại của hai bên.</p></article>
<article><h3>Ghế máy và vé khán giả</h3><p>Máy ngồi đúng ghế đã chọn. Khi số ghế thay đổi trong lúc mời, vé xem vẫn chỉ để xem và vé chơi bị từ chối nếu bàn đầy. Ở bàn sáu người, $secret lần kiểm tra đều giữ kín bài của ghế khác.</p></article>
<article><h3>Mất mạng và xem lại</h3><p>Phản hồi ván cũ đến muộn không đổi quân đang chọn. Đồng bộ lại sau $network ms trong lần thử ngắt mạng. Cả người chơi và khán giả đều thấy kết quả hòa khi trở lại. Chỉ người chơi được xem lại.</p></article>
</div>
<h3>Màn hình và thao tác</h3>
<div class="byline">$engines</div>
<p>Đã kiểm tra $views tổ hợp trang và kích thước, $nav lần điều hướng, cùng $lots cách đặt 1–4 quân trên 40 ô Phố hội dựng trong trình duyệt. Cả bốn trình duyệt đều thực hiện được nhập thành, bắt tốt qua đường, phong mã và lặp thế ba lần.</p>
<p>Trên Chrome và WebKit mô phỏng cảm ứng, $taps lần chạm ở bốn trò kiểm tra gửi tin, đổi chiều màn hình, thao tác trên bàn và tải lại. Mỗi ván vẫn giữ đúng mã cùng tin nhắn.</p>
<aside class="tip">Trong 30 lượt quét sáng và tối, axe-core $axe không báo vi phạm tự động. Đo thêm $backgrounds vị trí ở $reviews lượt cần xem lại, gồm các lá bài mẫu. Chữ thường đạt ít nhất $small trên 1. Trong 48 phép đo nền đặc, mức thấp nhất là $contrast trên 1. Các phép thử chỉ bao quát một phần khả năng tiếp cận.</aside>
<div class="sources"><a href="ra-soat/giao-dien.json">Thiết bị mô phỏng và phép thử</a><a href="ra-soat/nen-chu.json">Đo chữ trên nền</a><a href="ra-soat/phong-ma.png">Ảnh sau khi phong mã</a></div>
<div class="row"><b>BÀN HỘI · NHÓM 5</b><span>LUẬT VÀ GIAO DIỆN &nbsp; 02 / 03</span></div>
</section>
<section class="audit" id="hieu-nang">
<span class="part">02 / Hiệu năng và triển khai</span>
<h2>100 phiên trên cùng máy chủ</h2>
<div class="byline">$second · Giờ Việt Nam · 10 thành viên và 90 khách</div>
<p>Trong 600 giây, 35 phòng thực hiện $count lệnh thuộc $matchCount ván. Nhật ký MySQL khớp với CSV theo mã ván, thứ tự và loại thao tác. Mỗi lệnh có một mã riêng. Có $measured lần kiểm tra dữ liệu bài trên từng ghế trong quá trình đo.</p>
$timings
<p><b>$rate% lệnh được xác nhận dưới 500 ms.</b> Cột p95 là thời gian mà ít nhất 95% mẫu không vượt quá. Đơn vị là mili giây. Các phiên HTTP và Socket.IO độc lập chạy trên cùng máy với máy chủ. Thời gian đo gồm cả độ trễ của máy phát tải.</p>
<p class="screen">Lần đo đầu với 100 phiên, trước khi sửa cách cấp vé mời và mở kết nối, ghi $pastCount lệnh trong $pastMatches ván. PHP xác nhận 95% lệnh trong $pastP95 ms. Phép đo trên dùng bản sau khi sửa, với cùng số phiên và thời gian.</p>
<div class="sources"><a href="ra-soat/tai-truoc.json">Đợt đầu</a><a href="ra-soat/lenh-truoc.csv">CSV đợt đầu</a><a href="ra-soat/mysql-tai-truoc.json">MySQL đợt đầu</a><a href="ra-soat/tai.json">Thống kê tải</a><a href="ra-soat/lenh.csv">Từng lệnh CSV</a><a href="ra-soat/mysql-tai.json">Đối chiếu MySQL</a></div>
<h3>360 lần mở trang với bộ nhớ đệm tắt</h3>
<div class="byline">$first · Chrome · 1.366 × 768 và 390 × 844</div>
<p>Đo mỗi tổ hợp 30 lần với mạng mô phỏng 10 Mb/s xuống, 2 Mb/s lên, trễ 50 ms. Đợi nội dung, ảnh, phông chữ, hai khung hình và kết nối Socket.IO ở phòng chờ. Lâu nhất là $worst ms.</p>
$loads
<p><b>Ba đợt trước.</b> Sau 292 mẫu, lượt mở chi tiết Cờ vua thứ 25 hết hạn ở $failMs ms, còn $pending tài nguyên chờ tải, chưa rõ nguyên nhân. Hai đợt sau có $priorFast/360 và $middleFast/360 lượt dưới 3 giây. Lượt chậm nhất mỗi đợt mất $priorMax và $middleMax ms.</p>
<p class="screen">Đợt bị gián đoạn bắt đầu lúc $previous, mẫu đã hoàn thành lâu nhất là $previousMax ms. Lần gián đoạn xảy ra trên máy tính. Đợt kế tiếp có một lần mở trang chủ trên màn hình di động vượt 3 giây. Các đợt độc lập giữ nguyên từng mẫu, không chạy bù. Bảng dùng lần đo sau khi sửa kết nối. Các phép thử 100 phiên được thực hiện riêng.</p>
<div class="sources"><a href="ra-soat/gian-doan.json">Đợt gián đoạn</a><a href="ra-soat/mau-gian-doan.jsonl">292 mẫu thô</a><a href="ra-soat/trang-truoc.json">Đợt kế tiếp</a><a href="ra-soat/mau-truoc.jsonl">360 mẫu đợt kế tiếp</a><a href="ra-soat/trang-sau-ve.json">Sau sửa vé</a><a href="ra-soat/mau-sau-ve.jsonl">360 mẫu sau sửa vé</a><a href="ra-soat/trang.json">Đợt mới nhất</a><a href="ra-soat/luot-tai.jsonl">360 mẫu thô</a><a href="ra-soat/mang.json">Kiểm tra bản Internet</a></div>
<h3>Phạm vi xác minh qua Internet</h3>
<p>Hai khách trên cùng máy dùng Chrome và Edge qua HTTPS và WebSocket. Trang sẵn sàng sau $chrome và $edge giây. Cả hai thấy chiếu hết dù tải lại sau nước thứ hai. Edge từng báo đóng kết nối sớm. Sau khi sửa, cả bốn tình huống mạng chậm tại máy và lần chơi qua Internet đều không còn cảnh báo.</p>
<p class="screen">Khi thử tại máy và giữ chậm kết nối 1,3 giây, Edge báo lỗi nếu khách chọn chơi ngay trên trang chủ, nhập tên khách hoặc đăng nhập từ lời mời trước khi kết nối mở xong. Phiên bản mới dùng vé mới nhất trước lần xác thực đầu tiên. Bỏ qua lời mời vẫn mở được trang chủ. Khách nhận được cả tin nhắn gửi trong lúc chờ kết nối. Lần cảnh báo trên Internet thiếu mốc thời gian để khẳng định cùng nguyên nhân.</p>
<p class="screen">Phép thử qua Internet đo từ lúc mở trang đến khi đủ bốn thẻ trò chơi, ảnh, phông chữ và kênh trực tiếp. Cả hai dùng trình duyệt trên một máy qua địa chỉ IP công cộng của tên miền. Sau khi khách rời phòng, vé đã dùng bị từ chối và vé xem vẫn chỉ cho phép xem. Số lần thử ít, tốc độ mạng thực có thể thay đổi. Khi trình diễn trên lớp, nên mở bản đã cài tại máy.</p>
<div class="sources"><a href="ra-soat/mang-truoc.json">Ghi nhận cảnh báo Edge</a><a href="ra-soat/mang-sau-ve.json">Lần thử sau khi sửa vé</a><a href="ra-soat/ket-noi-cham.json">Bốn tình huống mạng chậm</a><a href="ra-soat/moc-ket-noi.json">Mốc kết nối khi chơi qua Internet</a></div>
<aside class="note"><b>Khi mời bạn từ xa.</b> Giữ máy chủ bật, có Internet và Tailscale. Bản chia sẻ tắt OAuth, chặn quản trị và chỉ tạo thư xem trước. Chưa thử SMTP thật, đăng mạng xã hội hay điện thoại vật lý.</aside>
<p class="screen">Để kiểm tra lại số liệu ngoại tuyến, chạy <code>python -X utf8 tests/audit.py</code> từ thư mục ứng dụng. Các báo cáo cũ được lưu riêng để đối chiếu.</p>
<div class="row"><b>BÀN HỘI · NHÓM 5</b><span>HIỆU NĂNG VÀ GIỚI HẠN &nbsp; 03 / 03</span></div>
</section>
