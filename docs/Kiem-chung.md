# Kiểm chứng sáu trò · Lần 5

**Nhóm 5 · Lập trình web · Bàn Hội.** Cả 12 ván thử bằng trình duyệt kết thúc đúng trình tự. Đối chiếu 1.532 lệnh, gồm 279 lệnh máy, không thiếu số thứ tự và không lệch kết quả giữa các ghế. Thử tải với **100 phiên trong 35 bàn** suốt 10 phút. MySQL khớp 10.487 lệnh riêng biệt. 95% lệnh nhận xác nhận trong tối đa 85,49 ms. Đây là phép đo trên một máy.

[Đối chiếu 27 mục trong PDF](Doi-chieu.html) · [Cách chơi và trình diễn](Bat-dau.html) · [Hướng dẫn kiểm tra lại](Van-hanh.html) · [Số liệu tổng hợp](kiem-chung/tong-hop.json)

## Các lỗi đã tái hiện và sửa

| Tình huống | Trước khi sửa | Kết quả kiểm tra lại |
| --- | --- | --- |
| Rời phòng | Vé của người bị mời ra vẫn cho vào bàn. Ghép nhanh có thể chọn chủ đang vắng. | Thu hồi vé của ghế rời, giữ vé của chủ. Ghép lại được khi chủ trở về. |
| Mất phản hồi | Lệnh đã lưu nhưng giao diện báo lỗi, dễ khiến người chơi thử đi lại. | Hỏi máy chủ bằng mã lệnh và đúng ghế. Nếu chưa ghi nhận, giữ lượt để người chơi thử lại. |
| Ván kéo dài | Một yêu cầu nhận 401 khi đổi phiên. Ván 722 lệnh vẫn được lưu đủ. | Hai ghế gia hạn trước phút 15 và đi đủ 34 lượt. Mở lại ba thẻ dùng chung ghế cũng chỉ gia hạn một lần. |
| Nối lại | Người đã về bàn nhưng đối thủ vẫn thấy “Mất mạng” sau hơn 9 giây. | Cập nhật hiện diện dù chưa có nước mới. Cả bốn trình duyệt đều thấy đối thủ quay lại và đi tiếp. |
| Xếp hạng | Hai người cùng 1.200 điểm, cùng hết hạn, bị tính lần lượt 1.184 và 1.200 vì thứ tự ghế. | Cả hai còn 1.192 điểm. Người thắng có 1.216. Đã thử trên Sắc màu, Cá ngựa, Phố hội và Đảo Ngọc. |
| Đổi giao diện | Khi bật giảm chuyển động, chữ có thể giữ màu cũ trong lúc nền đã đổi, rõ ở bảng hạng và chân trang. | Tắt hẳn hiệu ứng chuyển màu khi giảm chuyển động. Kiểm 384 khung hình đầu sau 128 lần đổi, không còn khung hình sai màu. |
| Phản hồi chậm | Một phản hồi bị giữ 2,5 giây khiến đồng hồ hiển thị lệch 1.206 ms trong phép thử. | Dùng mẫu khứ hồi nhanh nhất gần đây để hiệu chỉnh giờ. Độ lệch lớn nhất trong phép thử mới là 0 ms sau làm tròn. |

Đọc [dữ liệu trước sửa](kiem-chung/truoc-sua.json), [bốn phép thử vòng đời phòng](kiem-chung/phong.json) và [kết quả từng nhóm máy chủ](kiem-chung/api.json). Đợt chạy mới kiểm cú pháp 70 tệp PHP và JavaScript cùng 19 nhóm chức năng, trong đó có 19 trường hợp tính kết quả và xếp hạng. Các thế dựng sẵn chạy trong giao dịch được hoàn tác trên cơ sở dữ liệu thử.

Khi đối thủ mất mạng và đồng hồ cùng sắp hết, máy chủ xét mốc đến trước. Nếu trùng đến mili giây, hạn lượt được ưu tiên. Những người cùng hạn kết nối được xét cùng nhóm. Cá ngựa chạm giới hạn 1.800 lần đổ thì hòa. Ván bị quản trị viên hủy không tính Elo.

## Đối chiếu 12 ván thực hiện bằng trình duyệt

| Trò chơi | Đấu máy | Số ghế người | Lệnh bàn người | Đối chiếu theo ghế |
| --- | --- | --- | --- | --- |
| Cờ vua | 32 | 2 | 33 | 66 |
| Cầu Mây | 34 | 2 | 34 | 68 |
| Đảo Ngọc | 18 | 6 | 54 | 324 |
| Sắc màu | 11 | 6 | 32 | 192 |
| Cờ cá ngựa | 397 | 4 | 603 | 2.412 |
| Phố hội | 85 | 4 | 199 | 796 |

Cột đấu máy đếm lệnh của cả hai bên. Bàn nhiều người dùng các phiên trình duyệt độc lập do Playwright điều khiển. Số lần đối chiếu theo ghế bằng số lệnh nhân với số ghế. Tổng cộng 3.858 lần, trong đó 192 lần kiểm tra bài riêng. Ván Cờ vua hai người có nhập thành dài và kết thúc bằng chiếu hết sau 33 nửa nước. Các phép thử đầu hàng, bỏ bàn và hủy ván được tính riêng.

Đối chiếu [thao tác trên trình duyệt](kiem-chung/van-choi.json) với [nhật ký MySQL](kiem-chung/nhat-ky.json) theo mã ván, phiên bản, nguồn lệnh, ghế, loại hành động, lý do kết thúc và kết quả từng người.

- [Cờ vua](kiem-chung/oracle.json) khớp python-chess 1.11.2 trên 21.281 thế về nước hợp lệ, trạng thái chiếu và khả năng chiếu hết theo lực quân.
- [Cầu Mây và Đảo Ngọc](kiem-chung/hai-tro.json) đã chạy 1.200 ván nối cầu với 40.800 nước và 3.000 ván tìm ngọc với 108.000 lượt. Kiểm thêm 300 trường hợp xúc xắc của Đảo Ngọc.
- [Các tình huống rời ghế](kiem-chung/roi-ghe.json) gồm 960 ván mô phỏng, 1.856 lần rời tại bốn trò. Kiểm cả trường hợp rời khi đến lượt người khác.

## Mất mạng, gia hạn và đồng bộ

Bàn Cầu Mây kéo dài 970,89 giây theo đồng hồ thật. Chrome và WebKit nhận đúng một lần gia hạn thành công mỗi bên ở giây 813,03 và 817,92. Không phát sinh phản hồi 401. Bài khác cho ba thẻ cùng ghế tải lại khi thiếu cookie truy cập của phiên thử, ngắt mạng lúc đối thủ đi rồi chuyển sang thẻ thứ ba chơi tiếp. Cả bốn trình duyệt đều lấy lại cùng ván, cùng ghế và đủ bốn lệnh.

| Trình duyệt | Nước đi | Chat | Kết quả | Trở lại bàn |
| --- | --- | --- | --- | --- |
| Chrome | 1.430 | 1.286 | 1.036 | 1.844 |
| Edge | 1.435 | 1.288 | 1.048 | 1.359 |
| Firefox | 1.341 | 979 | 1.622 | 109 |
| WebKit | 996 | 482 | 1.529 | 171 |

Đơn vị là ms. Ba cột đầu đo từ lúc gửi yêu cầu đến lúc phía kia thấy thay đổi khi WebSocket bị ngắt. Cột cuối đo lúc đối thủ thấy người chơi hạng trở lại mà chưa đi nước mới. Mỗi ô là một lần đo tình huống, không đại diện tốc độ trung bình trên Internet. Dữ liệu có hậu tố `WallMs` bao gồm cả thao tác, khác với thời gian truyền từ lúc gửi lệnh.

Mỗi trình duyệt còn qua bảy tình huống mất kết nối, gồm chặn lệnh trước khi gửi và cắt phản hồi sau khi ghi. Xem [kết quả theo trình duyệt](kiem-chung/giao-dien.json). Hệ thống phát hiện và [khôi phục tác vụ ván và thư](kiem-chung/phuc-hoi.json) trong hồ sơ thử, giữ nguyên cấu hình, web, MySQL và Socket.IO.

## Mức Cao thủ so với Tập chơi

| Máy Cao thủ | Ván | Thắng | Hòa | Thua | Tỉ lệ điểm |
| --- | --- | --- | --- | --- | --- |
| [Cờ vua · Stockfish](kiem-chung/chess.json) | 24 | 24 | 0 | 0 | 100,00% |
| [Cờ vua · PHP](kiem-chung/chess-php.json) | 20 | 19 | 1 | 0 | 97,50% |
| [Cầu Mây](kiem-chung/cau-may.json) | 140 | 120 | 13 | 7 | 90,36% |
| [Đảo Ngọc](kiem-chung/dao-ngoc.json) | 2.500 | 1.357 | 38 | 1.105 | 55,04% |
| [Sắc màu](kiem-chung/sac.json) | 2.500 | 1.387 | 0 | 1.113 | 55,48% |
| [Cờ cá ngựa](kiem-chung/ludo.json) | 2.500 | 1.497 | 0 | 1.003 | 59,88% |
| [Phố hội](kiem-chung/pho.json) | 2.500 | 1.883 | 1 | 616 | 75,34% |

Trong 10.184 ván, mỗi cặp dùng cùng điều kiện mở đầu rồi đổi ghế, hạt giống 51219. Điểm bằng số thắng cộng nửa số hòa, chia cho số ván. Cờ vua thử riêng Stockfish 19 và máy dự phòng PHP. Mốc Elo cấu hình cho Stockfish chưa được hiệu chuẩn bằng kết quả thi đấu với người thật. Sắc màu và Đảo Ngọc còn phụ thuộc đáng kể vào may rủi.

Khi cố tình trì hoãn nạp Stockfish, PHP đi sau 3.966 ms. Lượt máy thứ hai dùng Stockfish sau 1.584 ms. Bàn người chơi đồng thời nhận đủ 10 tín hiệu, chậm nhất 56 ms. Khi nạp bình thường, hai lượt máy mất 3.796 và 1.600 ms. Trong bài [khởi động đồng thời 12 bàn](kiem-chung/khoi-dong.json), hai ván được dừng giữa chừng, 10 bàn còn lại đều nhận nước từ Stockfish.

## Tải đồng thời và tốc độ trang

**100 phiên** HTTP và Socket.IO trên một máy thử, gồm 90 khách và 10 thành viên. 35 bàn chia cho sáu trò, thời gian đo 600,1 giây. Số kết nối thấp nhất qua 598 lần lấy mẫu là 100. Có 10 lần đổi kết nối trong khi đo.

| Mốc kể từ khi gửi lệnh | p50 | p95 | p99 | Chậm nhất | Dưới 500 ms |
| --- | --- | --- | --- | --- | --- |
| Máy chủ xác nhận | 23,51 | 85,49 | 223,14 | 1.703,46 | 99,78% |
| Ghế cuối nhận tín hiệu | 62,71 | 117,08 | 183,65 | 1.609,16 | 99,81% |
| Mọi ghế đọc xong | 82,61 | 182,50 | 389,52 | 1.732,97 | 99,40% |

Đơn vị là ms. p50 là mốc 50% mẫu tính theo thứ tự tăng dần. p95 là mốc 95% mẫu đạt được hoặc nhanh hơn, p99 tương ứng với 99%. Tiêu chí dưới 500 ms áp dụng cho p95 xác nhận lệnh. Hai mốc còn lại đo riêng thời gian nhận tín hiệu và đọc lại trạng thái. 10.487 lệnh của 175 ván khớp giữa [CSV](kiem-chung/lenh.csv) và [MySQL](kiem-chung/mysql.json). Xem [nhật ký 100 phiên](kiem-chung/tai.json) để biết từng bàn và thời điểm lấy mẫu.

| Trang | Máy tính p95 | Điện thoại p95 | Chậm nhất | Dưới 3 giây |
| --- | --- | --- | --- | --- |
| Trang chủ | 833 | 687 | 930 | 60/60 |
| Kho trò chơi | 657 | 642 | 670 | 60/60 |
| Tìm phòng | 667 | 642 | 683 | 60/60 |
| Xếp hạng | 645 | 658 | 732 | 60/60 |
| Chi tiết Cờ vua | 658 | 657 | 704 | 60/60 |
| Phòng chờ | 690 | 672 | 742 | 60/60 |

Chrome mở 30 lần mỗi trang trên từng cỡ 1.366 × 768 và 390 × 844, mỗi lần có ngữ cảnh mới, tắt bộ nhớ đệm. Mạng mô phỏng trễ 50 ms, tải xuống 10 Mb/s, tải lên 2 Mb/s, không giới hạn CPU. Đo tới khi có nội dung, ảnh, phông và hai khung hình, riêng phòng chờ cần có kết nối trực tiếp. 360/360 lượt dưới 3 giây. Xem [tổng hợp trang](kiem-chung/trang.json) và [từng lần đo](kiem-chung/luot-tai.jsonl). Phép đo này tách khỏi thử tải 100 phiên. Cả hai chạy trong máy thử, không suy ra tốc độ qua Internet.

## Giao diện và khả năng tiếp cận

Kiểm 10 trang và 6 bàn ở 12 độ rộng từ 320 đến 1.440 px trên Chrome, Edge, Firefox và WebKit, tổng cộng 768 tổ hợp. Mỗi trình duyệt còn kiểm điều hướng ở 19 độ rộng, trước và sau khi có phiên khách. Thao tác cảm ứng được mô phỏng cho sáu trò trên Chrome và WebKit, gồm chat, tải lại và đóng phòng.

Bài đổi giao diện kiểm cả chế độ mặc định và giảm chuyển động ở 360 và 1.366 px. Mỗi lần kiểm ba khung hình đầu, so màu chữ với bảng màu đang dùng và đòi hỏi độ tương phản ít nhất 4,5 trên 1 ở các tên và liên kết đã chọn. Trên Chrome, Edge và Firefox, bộ thử chỉ dùng bàn phím để bỏ qua thanh điều hướng, chọn Cờ vua, đi e2–e4, nhận nước máy, đầu hàng và đóng bàn.

[Bộ kiểm tra khả năng tiếp cận](kiem-chung/tiep-can.json) ghi nhận 34 màn hình với axe, 48 đối chiếu tương phản trên nền đặc và 178 mục cần đo thêm trên nền có hiệu ứng. Phép kiểm tự động không thay thế thử bằng trình đọc màn hình, thiết bị vật lý hoặc quan sát người mới.

Khi mở trang chủ lần thứ hai qua cổng thử, Chrome dùng lại 34 tài nguyên, giảm số byte của tài nguyên phụ từ 297.420 còn 4.182. [Biên bản bộ nhớ đệm](kiem-chung/bo-nho-dem.json) không tính văn bản HTML chính. Mỗi lần mở chỉ cần một yêu cầu API ban đầu. Cả hai lượt đo đều chờ đến khi Socket.IO xác nhận kết nối WebSocket đang mở. Trang HTML, API và phản hồi lỗi vẫn yêu cầu dữ liệu mới.

## Phạm vi môn học và giới hạn

Phiên bản này ưu tiên ghép bàn và chơi trực tuyến, cho khách thử. PHP 8.2 xử lý luật và kết quả, MySQL 8 lưu dữ liệu, Bootstrap 5 hỗ trợ giao diện, Socket.IO báo thay đổi. [16 phép thử chức năng](kiem-chung/doi-chieu.json) có kiểm tra phân quyền, tìm kiếm, ghế trống và vé mời. Theo [đối chiếu PDF của nhóm](Doi-chieu.html), 6 mục đầy đủ, 16 một phần, 2 khác phạm vi, 1 thiếu và 2 chưa đủ bằng chứng. Đặt lịch theo địa điểm, duyệt người tham gia và chấm từng thành viên sau buổi gặp thuộc phần mở rộng.

- Bản chia sẻ chạy từ máy chủ của nhóm. Cần máy bật, Internet và dịch vụ chia sẻ hoạt động. Tắt máy sẽ làm mất đường truy cập.
- Thư ở chế độ xem trước. Google và Facebook dùng môi trường mô phỏng khi thử, tắt trên bản chia sẻ. Chưa kiểm nghiệm gửi thư thật, người mới tự thao tác hoặc hai thiết bị vật lý khác mạng.
- Kết quả phản ánh bộ thử đã chạy. Mức tải qua Internet công cộng, trải nghiệm trên mạng di động thật và các trường hợp chưa thử vẫn cần đánh giá riêng.

## Tự kiểm tra số liệu

Từ thư mục BanHoi, chạy `python -X utf8 tests/verify_round5.py` với Python 3.11. Lệnh đọc [dấu băm mã triển khai](kiem-chung/ma-nguon.json), [danh sách lượt chạy](kiem-chung/nhom-thu.json), các biên bản và số liệu từng lệnh ngay trong gói. Không cần bật máy chủ. Xem [hướng dẫn vận hành](Van-hanh.html) để chạy lại trên hồ sơ thử tách biệt và [hồ sơ lần 4](Sau-tro.html) để tra bản trước.
