<div class="hero">
  <span class="eyebrow">Bàn Hội · Nhóm 5 · $when</span>
  <h1>Bốn trò chơi.<br><b>100 phiên, 35 bàn.</b></h1>
  <p>Thử tải liên tục trong 10 phút với người chơi mô phỏng. Cả bốn trò đã được chơi trọn ván qua trình duyệt.</p>
  <div class="quick"><a class="button" href="#tai">Xem số đo ↓</a><a href="#ban">Ảnh bàn chơi</a><a href="Doi-chieu.html">27 yêu cầu trong PDF</a><a href="#tep">Dữ liệu gốc</a></div>
  <img src="../public/assets/hero.svg" alt="Gấu trúc đỏ bên bàn cờ">
</div>
<div class="grid">
  <div class="card"><b class="num">$percent</b><strong>Lệnh dưới 500 ms</strong><small>Mục tiêu từ 95%</small></div>
  <div class="card"><b class="num">$p95 ms</b><strong>Phản hồi p95</strong><small>$total lệnh chơi</small></div>
  <div class="card"><b class="num">$good/360</b><strong>Lượt tải dưới 3 giây</strong><small>Chậm nhất $worst ms</small></div>
  <div class="card"><b class="num">$layout</b><strong>Tổ hợp giao diện</strong><small>12 độ rộng · 4 trình duyệt</small></div>
</div>
<aside class="tip">Đo trên một máy Windows, dùng máy chủ QA và dữ liệu riêng. Mỗi người chơi mô phỏng có một phiên HTTP và một kết nối Socket.IO độc lập. Các lượt đo thời gian tải trang được chạy riêng. Không có người thật bên ngoài, thiết bị di động vật lý hay lưu lượng Internet trong phép đo.</aside>
<section id="tai">
<span class="part">01 · Tải đồng thời</span>
<h2>$loadtitle</h2>
<p>10 thành viên và 90 khách cùng chơi trong $duration giây. Cả $samples lần lấy mẫu đều đủ 100 kết nối. Đã thay $renew kết nối. MySQL ghi đủ $total lệnh riêng biệt trong $matches ván. Số thứ tự và loại lệnh khớp từng dòng CSV.</p>
<figure class="chart" tabindex="0">
<figcaption><b>Thời gian p95 (ms) trong 10 phút</b><span class="legend"><span>PHP xác nhận</span><span>Đọc lại trạng thái</span></span></figcaption>
$chart
<figcaption>Trục ngang tính theo phút. Mỗi điểm tổng hợp 30 giây. <span class="screen">Trên máy tính, trỏ vào từng điểm để đọc số đo.</span></figcaption>
</figure>
$timings
<p>Thời gian tính bằng mili giây từ khi gửi lệnh. p50 là trung vị. p95 cho biết 95% mẫu có thời gian không vượt quá mốc đó. Cột cuối là tỷ lệ mẫu dưới 500 ms. Mục tiêu 95% áp dụng chung cho xác nhận lệnh chơi. $slowgames</p>
<p>Tín hiệu tới ghế cuối phản ánh việc Socket.IO báo thay đổi. Mốc đọc lại trạng thái bao gồm thời gian chờ tín hiệu và đọc lại phòng ở tất cả các ghế. Riêng khi kết thúc ván, ghế đầu kiểm tra kết quả và ghế cuối đọc bước phát lại cuối cùng.</p>
$bygame
<p>Mỗi bàn gửi lệnh hợp lệ cách nhau 1,7–2,3 giây và gửi tin nhắn sau mỗi 19 lệnh. Hết ván thì chơi tiếp ván mới. Cột cuối chỉ đếm ván kết thúc trong 10 phút. Ván dài được kiểm tra riêng ở mục 03. Phép đo loại trừ các lệnh đóng bàn sau khi hết giờ.</p>
<div class="byline">Windows x64 · $cpu · $threads luồng · $ram GiB RAM · Node $node</div>
<div class="sources"><a href="minh-chung/tai.json">Báo cáo 100 phiên</a><a href="minh-chung/lenh.csv">Từng lệnh trong CSV</a><a href="minh-chung/doi-soat-tai.json">Đối soát MySQL</a><a href="../tests/load.mjs">Mã đo</a><a href="../tests/verify_load.py">Mã đối soát</a></div>
$earlier
</section>
<section id="trang">
<span class="part">02 · Tốc độ hiển thị</span>
<h2>$good/360 lượt tải dưới 3 giây</h2>
<p>Mỗi trang có 30 lần tải mới trên Chrome cho từng kích thước 1.366 × 768 và 390 × 844. Trình duyệt tắt bộ nhớ đệm và mô phỏng mạng tải xuống 10 Mb/s, tải lên 2 Mb/s, độ trễ 50 ms. Không giới hạn CPU. Mọi số trong bảng tính bằng mili giây.</p>
$bypage
<p>Phép đo kết thúc khi nội dung chính hiển thị, ảnh giải mã xong, phông chữ sẵn sàng và trình duyệt vẽ thêm hai khung hình. Phòng chờ còn phải kết nối Socket.IO. Mốc p95 cao nhất trong 12 nhóm là $slowest ms.</p>
<p>Hai lần trước dừng ở mẫu 16 và 281 khi Chrome chờ quá 12 giây. Chưa xác định nguyên nhân. Lần đo trên giữ nguyên hạn, mở lại Chrome sau mỗi 60 lượt.</p>
<details class="screen"><summary>Lịch sử tải trang và thử nghiệm tải sớm</summary>
$pagehistory
<p>Thời gian lớn nhất chỉ tính các lượt đã hoàn tất. Lượt hết hạn không có số đo hoàn chỉnh. Chrome dừng khi mở Xếp hạng ở lượt 16 và khi mở chi tiết Cờ vua ở lượt 281. Ở lần sau có hai lượt phòng chờ chậm, mất 3.018 và 5.046 ms. <a href="minh-chung/lich-su-tai-trang.json">Mở biên bản</a></p>
<p>Thử riêng 24 lượt cho mỗi phương án. Bản gốc có 24 lượt dưới 3 giây. Bản tải sớm JavaScript và phông chữ có 22 lượt dưới 3 giây, chậm nhất 16.273 ms. Hai lượt thử ngắn chưa đủ để quy nguyên nhân. Bản bàn giao giữ cách tải ban đầu. <a href="minh-chung/thu-tai-som.json">Xem thử nghiệm</a></p>
</details>
<div class="byline sources"><a href="minh-chung/trang.json">Kết quả theo trang</a><a href="minh-chung/luot-tai.jsonl">360 lần tải</a><a href="../tests/performance.py">Cách đo</a></div>
</section>
<section id="ban">
<span class="part">03 · Ván đấu trên trình duyệt</span>
<h2>Từ lúc ngồi vào bàn đến khi xem lại</h2>
<p>Ảnh chụp màn hình hẹp trong các phiên thử tự động. <span class="screen">Mở từng ảnh để xem cả bàn, điều khiển và phần trò chuyện.</span> Mã phòng trên ảnh là mã tạm của những bàn kiểm thử đã kết thúc.</p>
$shots
<h3>Chơi nhiều người qua các phiên riêng</h3>
<p>Playwright điều khiển từng ghế bằng phiên trình duyệt riêng. Các ván này không có ghế máy. <span class="screen">Bấm tên trò để xem tệp kiểm tra.</span></p>
$live
<p>Riêng Sắc màu có $privacy lần đối chiếu quyền thấy bài giữa sáu người. Khi đo tải, chương trình đã kiểm tra thêm $hands lượt đọc bài. Máy chủ giữ kín bộ bài và các tay bài khác.</p>
<h3>Chơi trọn ván với máy</h3>
$bots
<p>Bảy ván dài khớp $recorded lệnh trong MySQL, tính cả lượt của máy. <span class="screen">Ở ván Sắc màu sáu người, $extras thao tác báo lá cuối hoặc chọn màu nằm trong các lệnh đánh bài. <a href="minh-chung/doi-soat-van.json">Đối chiếu từng ghế</a> · <a href="../tests/verify_games.py">Mã kiểm tra</a>.</span> Đã thử lịch sử, xem lại, tự phát và dừng. Số lệnh tùy kết quả gieo xúc xắc và xào bài.</p>
<div class="layout"><h3>Bố cục và trình duyệt</h3>
<p>Kiểm tra 8 trang và 4 bàn ở các độ rộng $widths px. Thử riêng thanh điều hướng ở 19 độ rộng trước và sau khi vào vai khách. Không phát hiện tràn ngang, ảnh hỏng, nút bị cắt hay lỗi JavaScript theo tiêu chí của bộ thử. WebKit là bộ máy trình duyệt được Playwright điều khiển trên Windows.</p>
<div class="byline versions">$versions</div></div>
</section>
<section id="kiemtra">
<span class="part">04 · Tài khoản và máy chủ</span>
<h2>Chơi cùng bạn, mất mạng và quay lại</h2>
<div class="twocol">
<article class="card"><h3>Luồng sử dụng</h3>$flows<p class="screen"><a href="minh-chung/multiplayer.json">Mở kết quả nhiều trình duyệt</a></p></article>
<article class="card"><h3>Khôi phục phiên</h3>$recover<p>Trong lần bật mạng lại trên Chrome, giao diện đã hiện đủ nước đi và tin nhắn sau $recovery giây.</p><p class="screen"><a href="minh-chung/resilience.json">Mở kết quả khôi phục</a></p></article>
</div>
<h3>10 nhóm kiểm thử máy chủ và $syntax tệp kiểm tra cú pháp</h3>
<p class="screen">Bấm từng hàng để xem các điều kiện đã kiểm tra, gồm luật đặc biệt, thời gian tự đi, chuyển ghế cho máy, xếp hạng khi ngắt mạng, hạn liên kết, thư thử và quyền quản trị.</p>
<div class="screen">$tests</div>
<div class="paper">$checktable</div>
</section>
<section id="tep">
<span class="part">05 · Dữ liệu và giới hạn</span>
<h2>Đối chiếu trước khi trình bày</h2>
<div class="sources"><a href="minh-chung/may-chu.json">Máy chủ</a><a href="minh-chung/tai.json">Sức tải</a><a href="minh-chung/lenh.csv">Lệnh chơi</a><a href="minh-chung/trang.json">Tốc độ trang</a><a href="minh-chung/luot-tai.jsonl">Mẫu tải trang</a><a href="Doi-chieu.html">Đối chiếu đặc tả</a><a href="Van-hanh.html">Chạy lại kiểm thử</a></div>
<ul>
<li>Chỉ chơi trên máy đã khởi động Bàn Hội. Chưa đo qua Internet hoặc trên nhiều máy chủ.</li>
<li>Thư HTML và EML lưu cục bộ. Google và Facebook dùng phản hồi mô phỏng. Chưa kiểm chứng SMTP, OAuth hoặc chia sẻ mạng xã hội thật.</li>
<li>Sắc màu và Phố hội dùng luật và hình vẽ riêng. Lịch hẹn, địa điểm, duyệt người tham dự và đánh giá sau buổi gặp thuộc phần mở rộng.</li>
</ul>
</section>
