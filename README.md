# Bàn Hội · Nhóm 5

Website ghép nhóm chơi boardgame trực tuyến bằng PHP 8.2, MySQL 8, Bootstrap 5 và XAMPP. Socket.IO đồng bộ thay đổi qua WebSocket. PHP quyết định tính hợp lệ của nước đi, thời gian và kết quả.

Mở [Đọc trước](Doc-truoc.html) trong trình duyệt để vào bộ tài liệu ngoại tuyến.

## Chơi ngay trên máy đã cài

1. Nháy đúp **[Mo-Ban-Hoi.cmd](Mo-Ban-Hoi.cmd)**. Khi máy chủ đã chạy, mở [Bàn Hội](http://127.0.0.1:8785/) trực tiếp.
2. Chọn **Chơi ngay** → chọn trò → **Chơi với máy** → **Tiếp tục**. Có thể để trống tên khách. Mỗi ghế còn lại sẽ có một máy chơi cùng.
3. Để thử hai người, chọn **Ghép nhanh**. Sao chép mã phòng. Mở cửa sổ riêng tư hoặc trình duyệt khác, vào [Tìm phòng](http://127.0.0.1:8785/#rooms) → **Nhập mã phòng**. Người thứ hai bấm **Sẵn sàng**, chủ phòng bấm **Bắt đầu**.
4. Khi chơi xong, về phòng để chơi tiếp, rời hoặc đóng bàn. Mở **Lịch sử đấu** trong trình đơn tài khoản để xem lại. Dùng **[Dung-Ban-Hoi.cmd](Dung-Ban-Hoi.cmd)** khi muốn tắt dịch vụ. Đóng thẻ trình duyệt vẫn để máy chủ chạy.

Hai thẻ thường của cùng trình duyệt dùng chung phiên. Địa chỉ `127.0.0.1` chỉ dùng được trên máy đang chạy ứng dụng. Gói này chưa mở Internet hay mạng nội bộ.

## Tài liệu bàn giao

- [Đối chiếu 27 yêu cầu của nhóm](docs/Doi-chieu.html) nêu rõ phần đã thử, phần dành cho buổi hẹn và các tích hợp chưa xác nhận.
- [Báo cáo có ảnh và số liệu kiểm thử](docs/Bao-cao.html) mở được ngay cả khi tắt máy chủ.
- [Hướng dẫn chơi và kịch bản trình diễn](docs/Bat-dau.html) có luật từng trò, cách dùng phòng riêng, xem lại và xếp hạng.
- [Cài mới, vận hành, kiểm thử và triển khai](docs/Van-hanh.html) ghi điều kiện máy, các cổng, cách xử lý lỗi và giới hạn bên ngoài.
- [API và sự kiện Socket.IO](docs/API.html) liệt kê lệnh, dữ liệu, quyền, đồng bộ và mã lỗi.

Trên máy Windows x64 mới, cần Node.js 20 trở lên kèm npm, MySQL Server 8.0 có `mysqld.exe` và thư viện chạy Visual C++ x64. Giải nén trọn thư mục vào đường dẫn cho phép ghi rồi nháy đúp `Mo-Ban-Hoi.cmd`. Lần đầu có thể cần Internet để tải XAMPP, PHP, Composer và các gói đã khóa phiên bản. Cài đặt tạo dữ liệu MySQL riêng trong `.local/site`. Không cần nhập mật khẩu MySQL của máy.

**Quản trị và thư thử** nằm ngoài thư mục web. Tài khoản riêng `quantri` có mật khẩu khởi tạo ngẫu nhiên trong `.local/site/QUAN-TRI.txt`. Đổi mật khẩu sau khi đăng nhập. Thư xác nhận, đặt lại mật khẩu, mời bạn và bản tin được dựng bằng PHPMailer tại `.local/site/thu-thu`. Không chia sẻ thư mục `.local`. OAuth Google và Facebook tắt mặc định, đã kiểm tra luồng giả lập. Chưa gửi thư, đăng nhập mạng xã hội thật hoặc công bố trang.

## Tìm mã theo giai đoạn

| Giai đoạn | Mã và tài liệu chính |
| --- | --- |
| 2 · Cấu trúc và giao tiếp | `database/001.sql` đến `005.sql`, `src/bootstrap.php`, `public/api.php`, `bin/realtime.mjs`, [API](docs/API.html) |
| 3 · Tài khoản và phòng | `src/Auth.php`, `src/Rooms.php`, `src/Catalog.php`, `src/Relay.php` |
| 4 · Giao diện tiếng Việt | `public/index.php`, `public/assets/app.js`, `ui.js`, `browse.js`, `account.js` và các tệp CSS cùng thư mục |
| 5 · Bốn trò | `src/Games/`, `src/Play.php`, `bin/worker.php`, `public/assets/boards.js`, `motion.js`, `room.js` |
| 6 · Cộng đồng, thành tích | `src/Community.php`, `src/Catalog.php`, `src/Play.php` |
| 7 · Thư, xã hội, quản trị | `src/Mail.php`, `bin/mail.php`, `src/Social.php`, `public/oauth.php`, `src/Admin.php`, `public/assets/admin.js` |
| 8 · Đóng gói và kiểm thử | `bin/install.ps1`, `bin/site.ps1`, `tests/` và `docs/` |

## Tiêu chí nghiệm thu giai đoạn 2–8

Từ một bản cài trên Windows, mở được website bằng một lần nháy đúp, chơi trọn ván trực tuyến và xem lại kết quả cả bốn trò bằng giao diện tiếng Việt. Không cần dịch vụ đám mây để trình diễn.

| Hạng mục | Tiêu chí đạt |
| --- | --- |
| Phòng chơi | Hai trình duyệt vào cùng một phòng, đồng bộ sẵn sàng và nước đi, người xem không có quyền chơi. Hai người giành ghế cuối chỉ một người vào được. |
| Bốn trò | Cờ vua, Sắc màu, Cờ cá ngựa và Phố hội đều có luật kiểm chứng phía máy chủ, đồng hồ, bot, xử lý mất mạng, kết quả và lịch sử. |
| Tài khoản và cộng đồng | Khách chơi thử, thành viên có hồ sơ, bạn bè, chat, báo cáo, đánh giá, xếp hạng và thông báo. Quản trị viên có tài khoản và quyền riêng. |
| An toàn dữ liệu | Kiểm tra phân quyền, giới hạn đăng nhập, từ chối lệnh sai lượt hoặc gửi trùng, che bài kín. Thư thử chỉ lưu trên máy. |
| Hiệu năng | 100 người mô phỏng ở 35 bàn trong 10 phút, 95% lệnh được xác nhận dưới 500 ms. Ít nhất 95% lượt tải trang chính có nội dung trong 3 giây theo điều kiện ghi trong báo cáo. |
| Bàn giao | Chạy thử bản cài mới, kiểm tra điện thoại và máy tính, kèm mã nguồn, tài liệu API, luật, hướng dẫn chạy, triển khai và bằng chứng kiểm thử. |

Phần hẹn gặp trực tiếp, duyệt đơn theo địa điểm và đánh giá sau buổi gặp thuộc phạm vi mở rộng riêng. Sản phẩm không thu phí và không có giỏ hàng.
