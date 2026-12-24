# Sáu trò và độ khó của máy

**Bàn Hội · Nhóm 5 · Lần 4 · 19/12/2026**

Chọn **Chơi với máy → Cao thủ → Tiếp tục** để thử mức mặc định. Cả sáu trò có mức **Tập chơi**. Khi đã cài Stockfish 19, Cờ vua có thêm **Câu lạc bộ** và **Thi đấu**. Chủ phòng có thể đổi độ khó trong lúc chờ. Ván có máy không tăng hoặc giảm điểm xếp hạng.

[Luật sáu trò](Bat-dau.html) · [Hai bàn in A4](../public/assets/ban-choi.pdf) · [Hộp chọn độ khó](sau-tro/menu.png) · [Bàn Cờ vua](sau-tro/chess.png)

## Máy mới mạnh đến đâu?

Máy Cao thủ Cờ vua dùng Stockfish 19 đạt **100%** trong **24 ván** đổi màu, vượt mục tiêu trên 70% điểm qua ít nhất 20 ván. PHP dựng thế cờ và kiểm tra nước trả về. Khi Stockfish chưa sẵn sàng, máy PHP tự tìm nước bằng cách tính cả nước đáp trả và các chuỗi bắt quân.

| Trò và động cơ | Ván | Thắng | Hòa | Thua | Điểm |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Cờ vua · Stockfish 19](sau-tro/chess.json) | 24 | 24 | 0 | 0 | 100% |
| [Cờ vua · PHP](sau-tro/chess-php.json) | 20 | 20 | 0 | 0 | 100% |
| [Cầu Mây](sau-tro/cau-may.json) | 110 | 104 | 4 | 2 | 96,36% |
| [Đảo Ngọc](sau-tro/dao-ngoc.json) | 2.400 | 1.281 | 33 | 1.086 | 54,06% |
| [Sắc màu](sau-tro/sac.json) | 2.400 | 1.321 | 0 | 1.079 | 55,04% |
| [Cờ cá ngựa](sau-tro/ludo.json) | 2.400 | 1.404 | 0 | 996 | 58,50% |
| [Phố hội](sau-tro/pho.json) | 2.400 | 1.791 | 2 | 607 | 74,67% |

Bấm tên trò trong bảng để xem từng cặp ván. Mỗi thế mở đầu được chơi hai lần. Máy Cao thủ đổi ghế ở lượt thứ hai. Một ván thắng tính 1 điểm, hòa tính 0,5 điểm. Tỷ lệ trên là tổng điểm chia số ván. Đối thủ là máy Tập chơi, dùng cách đánh cũ ở bốn trò ban đầu và chiến thuật cơ bản ở hai trò mới.

Máy thử tách nguồn ngẫu nhiên dùng để chia bài, tạo bàn hoặc tung xúc xắc khỏi nguồn ngẫu nhiên dùng để chọn nước. Hai lượt đổi ghế bắt đầu từ cùng cấu hình và cùng hạt giống. Sau khi chọn các hành động khác nhau, diễn biến có thể khác nhau. Các phép đối chứng đều có **hai ghế**. Tỷ lệ này chỉ mô tả sức máy so với đối thủ đã chọn, chưa đo tỷ lệ thắng trước người hoặc ở bàn nhiều người.

Mức 1.600 và 2.200 là mục tiêu điều chỉnh sức chơi của Stockfish qua UCI. Chưa hiệu chuẩn Elo với kỳ thủ. Mức Cao thủ yêu cầu tối đa 110.000 nút tìm kiếm hoặc 180 mili giây tính nước. Khởi động, chờ lượt và truyền tin mất thêm thời gian. Trên giao diện, xem chữ **Stockfish** hoặc **PHP** sau khi máy đi để biết động cơ thực sự đã trả nước.

## Máy quyết định thế nào?

| Trò | Ví dụ chiến thuật đã kiểm tra |
| --- | --- |
| Cờ vua | Máy PHP tìm nước Hậu d8–h4 chiếu hết. Đối chiếu 21.281 thế cờ với python-chess 1.11.2, không phát hiện sai khác trong mẫu về nước hợp lệ, chiếu và thiếu lực. |
| [Cầu Mây](sau-tro/cau-may.png) | Tính trước nước của đối thủ, ưu tiên đèn vàng khi hai bên cùng tranh được. Tính cả nối hai trục, lượt thưởng và trường hợp hết đường. |
| [Đảo Ngọc](sau-tro/dao-ngoc.png) | Xét cả hai khả năng thành công và gặp xoáy trong tối đa bốn lượt. Về bến khi đã đủ thắng, chọn Vực Sâu khi cần 7 điểm hoặc lấy đúng màu còn thiếu để nhận 5 điểm. |
| Sắc màu | Tìm chuỗi đánh hết bài. Mô phỏng các cách chia từ thông tin công khai và bài của chính mình. Đổi toàn bộ bài kín và đảo chồng rút trong ca thử vẫn cho cùng quyết định. |
| Cờ cá ngựa | Xét nguy cơ bị đá, chặn ngựa sắp về đích của đối thủ và ưu tiên nước đưa quân cuối cùng về chuồng. |
| Phố hội | Ước tính cơ hội thu tiền thuê, ngừng mua khi đối thủ hết lượt ghé đất, bán đúng đất để trả nợ. |

Ở Sắc màu và Đảo Ngọc, lợi thế đo được nhỏ hơn Cầu Mây. Chia bài và kết quả lặn vẫn ảnh hưởng lớn. Máy không được xem trước kết quả gieo. Cả hai mức cùng dùng một bộ luật PHP, cùng xác suất và cùng đồng hồ. Khi người đang chơi mất kết nối, máy thay tạm ở bàn thường dùng mức cơ bản. Bàn xếp hạng không thêm máy.

[Kiểm tra chiến thuật và API](sau-tro/api.json) · [Đối chiếu Cờ vua](sau-tro/oracle.json) · [Kịch bản đấu đổi bên](../tests/strength.php)

## Hai bàn mới

**Cầu Mây** dành cho hai người. Hai điểm xuất phát đối xứng ở A1 và F6. Tranh đèn vàng, dùng gió vượt cờ, nối cầu để lấy thêm điểm. Sau mỗi bốn cờ mới, người vừa đặt được chơi thêm nếu còn đường. Bộ thử chạy 1.200 ván, 40.800 nước trên 589 bố cục. Kết quả thắng của hai ghế lần lượt là 509 và 446 ván, hòa 245 ván. Mẫu này dùng để thử luật và nhánh kết thúc, chưa đủ kết luận hai ghế cân bằng tuyệt đối.

**Đảo Ngọc** dành cho 2–6 người. Ba bãi lặn dùng chung có mức thưởng và nguy cơ thay đổi theo lựa chọn của cả bàn. Về bến để giữ điểm hoặc gom đủ ba màu để tự cất. Bộ thử chạy 3.000 ván, 108.000 lượt và kiểm 300 trường hợp mặt xúc xắc theo bãi và bậc sóng.

Trong hai phòng riêng, người xem theo dõi đủ 46 nước, gồm 34 nước Cầu Mây và 12 lượt Đảo Ngọc ở cấu hình 6 vòng. Hai bàn đều kiểm tra vé vào chơi, vé xem, chat, bàn phím, tải lại, tệp in và xem lại ván. Để chơi trực tiếp, in một mặt hai tờ A4 rồi cắt 20 thẻ ở trang Đảo Ngọc.

[Nhật ký mô phỏng](sau-tro/luat.txt) · [Bàn chơi để in](../public/assets/ban-choi.pdf) · [Dữ liệu giao diện](sau-tro/giaodien.json)

## Luật, giao diện và dữ liệu

- **Máy chủ** đã qua 14 bộ kiểm thử. Cả 63 tệp PHP và JavaScript được kiểm tra đều đúng cú pháp. Trong đó có 20 kiểm tra chiến thuật. Xác thực quyền, phiên, lệnh trùng và sai lượt diễn ra tại PHP. Socket.IO chuyển tín hiệu để các ghế đọc lại dữ liệu được phép xem.
- **Trình duyệt** đã qua 768 tổ hợp bố cục trên Chrome, Edge, Firefox và WebKit ở 12 chiều rộng từ 320 đến 1.440 px. Chrome và WebKit còn kiểm thao tác chạm trên cả sáu trò. Đây là trình duyệt có mô phỏng kích thước màn hình và cảm ứng.
- **Ván chơi** gồm sáu ván với máy và năm ván nhiều người, có bàn Đảo Ngọc và Sắc màu đủ sáu ghế. 1.552 lệnh, trong đó 242 lệnh máy, khớp từng ghế với nhật ký MySQL. Các phiên chơi kiểm tra tải lại, vé mời, đổi kết nối và quyền xem.
- **Độ dễ đọc** được kiểm qua 34 lượt quét axe-core. Không ghi nhận vi phạm tự động. Kiểm tra riêng 48 màu nền đặc và 178 vị trí chữ trên nền ảnh hoặc nền pha màu. Chưa kiểm đủ mọi tổ hợp màu, trình đọc màn hình và thiết bị thật.
- **Nâng cấp** đã thử từ 005 lên 006. Giữ nguyên người dùng, điểm, huy hiệu, phòng, ván, ghế và bốn sự kiện của ván cũ. Khởi động lại giữ nguyên dữ liệu và danh mục sáu trò. Thử thêm đường dự phòng PHP khi chưa cài Stockfish.

[Đối chiếu 16 tình huống](sau-tro/doi-chieu.json) · [Nâng cấp thử](sau-tro/nang-cap.json) · [Kết quả theo ghế](sau-tro/giaodien.json)

## Tốc độ trên máy kiểm thử

Bài tải chạy 10 phút, có 10 tài khoản và 90 khách, mỗi phiên dùng HTTP và Socket.IO riêng. Tổng cộng 35 bàn gồm 12 Cờ vua, 10 Cầu Mây, 4 Sắc màu, 4 Cờ cá ngựa, 3 Phố hội và 2 Đảo Ngọc. Cả 100 phiên duy trì kết nối. Đối chiếu 10.458 lệnh thuộc 176 ván với MySQL, không thiếu hoặc trùng lệnh trong mẫu. Phân vị 95% (p95) là thời gian mà ít nhất 95% mẫu không vượt quá.

| Từ lúc gửi lệnh đến khi | Trung vị | p95 | Chậm nhất | Dưới 500 ms |
| --- | ---: | ---: | ---: | ---: |
| PHP xác nhận | 22,94 ms | 59,85 ms | 282,65 ms | 10.458 |
| Ghế cuối nhận tín hiệu | 65,92 ms | 111,79 ms | 314,11 ms | 10.458 |
| Tất cả ghế đọc lại ván | 90,06 ms | 148,27 ms | 345,18 ms | 10.458 |

Bài đo tách riêng **12 bàn Cờ vua cùng đấu máy**. Hai người đầu hàng khi đang chờ, cả hai ván dừng đúng lệnh thứ hai. 10 trên 10 bàn còn lại nhận nước Stockfish. Thời gian từ khi gửi lượt đầu đến lúc kiểm tra thấy nước đáp từ 3,34 đến 5,55 giây. Cùng lúc đó, hai phiên ở bàn thứ 13 chơi đến chiếu hết sau bốn nước. Mỗi tín hiệu tới trong 32–69 ms. Đây là một đợt mở máy đồng loạt.

Bài tải trang dùng Chrome, tắt bộ nhớ đệm, độ trễ mô phỏng 50 ms, tải xuống 10 Mbps và tải lên 2 Mbps. Mỗi trang chạy 30 lần ở 1.366 × 768 và 30 lần ở 390 × 844. Đo đến khi có nội dung, ảnh, phông chữ và hai khung hình. Phòng chờ còn cần kết nối trực tiếp. Có 360 trong 360 lượt dưới 3 giây, lâu nhất 993 ms.

| Trang | p95 máy tính | p95 màn hình hẹp |
| --- | ---: | ---: |
| Trang chủ | 939 ms | 854 ms |
| Danh mục trò | 818 ms | 809 ms |
| Tìm phòng | 789 ms | 799 ms |
| Xếp hạng | 836 ms | 787 ms |
| Chi tiết Cờ vua | 795 ms | 774 ms |
| Phòng chờ | 819 ms | 818 ms |

Máy chủ và máy tạo tải cùng chạy trên một máy Windows. Bài 100 phiên dùng chương trình gửi lệnh, không mở 100 trình duyệt đồ họa. Tốc độ qua Internet còn phụ thuộc thiết bị và đường truyền. Kết quả này chưa xác nhận 100 người chơi qua Internet hoặc 100 máy Cờ vua đồng thời.

[Tải 100 phiên](sau-tro/tai.json) · [CSV từng lệnh](sau-tro/lenh.csv) · [Đối chiếu MySQL](sau-tro/mysql.json) · [Bàn máy đồng thời](sau-tro/tables.json) · [Tốc độ tải trang](sau-tro/trang.json) · [360 mẫu](sau-tro/luot-tai.jsonl)

## Kiểm tra lại

Ở thư mục chứa `Mo-Ban-Hoi.cmd`, chạy `python -X utf8 tests/verify_six.py` để đối chiếu các biên bản đi kèm. Không cần mở máy chủ khi chỉ đối chiếu. Để chạy lại các trận, khởi động hồ sơ `qa` theo [hướng dẫn vận hành](Van-hanh.html) rồi dùng PowerShell.

```powershell
$env:BANHOI_DATA = Join-Path $PWD '.local/qa'
.\.local\php\php.exe tests/tactics.php
.\.local\php\php.exe tests/islands.php --long
.\.local\php\php.exe tests/strength.php chess 12 51912
.\.local\php\php.exe tests/strength.php chess 10 51912 --php
.\.local\php\php.exe tests/strength.php cau-may 55 51912
foreach ($game in 'sac','ludo','pho','dao-ngoc') {
    .\.local\php\php.exe tests/strength.php $game 1200 763217
}
node tests/bot_tables.mjs
```

Các số ngay sau tên trò là số cặp đấu và hạt giống. Stockfish cần được cài để thử động cơ này. Thời gian thực thi và lựa chọn nước có thể thay đổi theo máy. Kết quả mới ghi vào `output/strength`, tách khỏi biên bản bàn giao.

## Phạm vi trình bày

Website ưu tiên ghép phòng và chơi trực tuyến, cho phép khách thử. Phần hẹn gặp theo địa điểm, duyệt tham gia và đánh giá từng người sau buổi hẹn là phần mở rộng. Bản chia sẻ dùng cổng 8443, cần giữ máy chủ có điện, có mạng và kết nối Tailscale. Mỗi vé mời chỉ dùng một lần trong 15 phút. Trong hồ sơ chia sẻ, quản trị bị chặn, đăng nhập mạng xã hội tắt và email ở chế độ xem trước.

[Đối chiếu 27 yêu cầu gốc](Doi-chieu.html) · [Báo cáo bốn trò lần 3](Ra-soat.html) · [Hồ sơ trước đó](Bao-cao.html)
