# Bàn Hội · Nhóm 5

Website ghép nhóm chơi boardgame trực tuyến bằng PHP 8.2, MySQL 8, Bootstrap 5 và XAMPP. Socket.IO đồng bộ thay đổi qua WebSocket. PHP quyết định tính hợp lệ của nước đi, thời gian và kết quả.

Mở [Đọc trước](Doc-truoc.html) trong trình duyệt để vào bộ tài liệu ngoại tuyến.

## Chơi ngay trên máy đã cài

1. Nháy đúp **[Mo-Ban-Hoi.cmd](Mo-Ban-Hoi.cmd)**. Khi máy chủ đã chạy, mở [Bàn Hội](http://127.0.0.1:8785/) trực tiếp.
2. Chọn **Chơi ngay** → chọn trò → **Chơi với máy** → **Tiếp tục**. Có thể để trống tên khách. Mỗi ghế còn lại sẽ có một máy chơi cùng.
3. Để thử hai người, chọn **Ghép nhanh**. Sao chép mã phòng. Mở cửa sổ riêng tư hoặc trình duyệt khác, vào [Tìm phòng](http://127.0.0.1:8785/#rooms) → **Nhập mã phòng**. Người thứ hai bấm **Sẵn sàng**, chủ phòng bấm **Bắt đầu**.
4. Khi chơi xong, về phòng để chơi tiếp, rời hoặc đóng bàn. Mở **Lịch sử đấu** trong trình đơn tài khoản để xem lại. Dùng **[Dung-Ban-Hoi.cmd](Dung-Ban-Hoi.cmd)** khi muốn tắt dịch vụ. Đóng thẻ trình duyệt vẫn để máy chủ chạy.

Hai thẻ thường của cùng trình duyệt dùng chung phiên. Địa chỉ `127.0.0.1` chỉ dùng được trên máy đang chạy ứng dụng.

## Chơi cùng bạn ở máy khác

Trên máy chủ đã cấu hình Tailscale Funnel, nháy đúp **[Mo-cho-ban-be.cmd](Mo-cho-ban-be.cmd)**. Nút này mở trang HTTPS có đuôi `:8443/`. Khi dịch vụ đã chạy, nháy lại sẽ mở cùng trang. Có thể sao chép địa chỉ ở thanh trình duyệt hoặc trong tệp `.local/friends-tools/link.txt`. Mọi người có địa chỉ đều có thể vào trang bằng trình duyệt.

1. Chủ phòng và bạn cùng dùng trang HTTPS. Bản cục bộ có tài khoản, phòng và dữ liệu riêng.
2. Để chơi thử với tư cách khách, chọn **Chơi ngay** → chọn trò → **Ghép nhanh** → **Tiếp tục**. Ghép nhanh có thể đưa bạn vào một bàn đang chờ. Nếu muốn dành riêng chỗ cho bạn bè, đăng ký tài khoản trên trang HTTPS, chọn **Tạo phòng** và đặt quyền vào **Riêng tư · Mã mời**.
3. Trong phòng chờ, chọn **Mời bạn** → **Tạo liên kết mời** → **Sao chép liên kết**. Tạo một liên kết cho từng người, dùng một lần trong 15 phút. Bạn có thể mở liên kết, nhập tên khách, chọn **Vào phòng** rồi **Sẵn sàng**. Chủ phòng chọn **Bắt đầu**. Khi đủ ghế hoặc đang chơi, **Mời xem** tạo vé chỉ dành cho khán giả nếu phòng cho phép. Để chừa ghế cho bạn, chọn **Thêm máy** đúng ở ghế khác.
4. Giữ máy chủ bật, có mạng và kết nối Tailscale. Đóng trình duyệt vẫn giữ trang hoạt động. Sau khi kết thúc ván, nháy đúp **[Dung-cho-ban-be.cmd](Dung-cho-ban-be.cmd)** để ngắt chia sẻ. Khi máy vừa khởi động lại, dùng nút mở ở trên.

Hồ sơ `friends` dùng dữ liệu riêng trong `.local/friends`. Chỉ tiến trình chia sẻ đi qua Tailscale Funnel ở cổng 8443. PHP, Socket.IO và MySQL của hồ sơ này lắng nghe trên máy chủ ở các cổng 8815, 8816 và 33387. Trang chia sẻ chặn API quản trị, dùng thư xem trước và tắt đăng nhập mạng xã hội. Không gửi thư mục `.local` cho bạn bè. Nút mở yêu cầu máy đã có Tailscale, đã đăng nhập và được phép dùng Funnel trên cổng 8443.

Nếu đường dẫn không mở được, kiểm tra máy chủ có đang ngủ hay mất mạng. Sau khi mọi người kết thúc ván, có thể bấm nút tắt rồi mở lại và gửi địa chỉ hiện tại kèm cổng 8443. Kỹ thuật viên có thể chạy `node tests/friends.mjs` khi đang chia sẻ để kiểm tra trang, cookie, kết nối WebSocket và các đường dẫn giới hạn. Kiểm tra này không tạo tài khoản hoặc tham gia phòng của người chơi.

Phố hội dùng một đồng hồ cho cả lượt tung, mua, xây và bán. Cờ cá ngựa dùng chung thời gian tung và chọn ngựa, lượt thưởng sau số 6 có đồng hồ mới.

## Tài liệu bàn giao

- [Rà soát bản trực tuyến ngày 18/12/2026](docs/Ra-soat.html) ghi kết quả kiểm tra sau khi sửa luật, giao diện, vé mời và kết nối chậm. Báo cáo giữ cả lần tải gián đoạn và các lần có cảnh báo. Kiểm tra các số liệu kèm theo bằng `python -X utf8 tests/audit.py`.
- [Đối chiếu 27 yêu cầu của nhóm](docs/Doi-chieu.html) nêu rõ phần đã thử, phần dành cho buổi hẹn và các tích hợp chưa xác nhận.
- [Báo cáo đợt trước có ảnh và số liệu kiểm thử](docs/Bao-cao.html) mở được ngay cả khi tắt máy chủ.
- [Hướng dẫn chơi và kịch bản trình diễn](docs/Bat-dau.html) có luật từng trò, cách dùng phòng riêng, xem lại và xếp hạng.
- [Cài mới, vận hành, kiểm thử và triển khai](docs/Van-hanh.html) ghi điều kiện máy, các cổng, cách xử lý lỗi và giới hạn bên ngoài.
- [API và sự kiện Socket.IO](docs/API.html) liệt kê lệnh, dữ liệu, quyền, đồng bộ và mã lỗi.

Trên máy Windows x64 mới, cần Node.js 20 trở lên kèm npm, MySQL Server 8.0 có `mysqld.exe` và thư viện chạy Visual C++ x64. Giải nén trọn thư mục vào đường dẫn cho phép ghi rồi nháy đúp `Mo-Ban-Hoi.cmd`. Lần đầu có thể cần Internet để tải XAMPP, PHP, Composer và các gói đã khóa phiên bản. Cài đặt tạo dữ liệu MySQL riêng trong `.local/site`. Không cần nhập mật khẩu MySQL của máy.

**Quản trị và thư thử** nằm ngoài thư mục web. Tài khoản riêng `quantri` có mật khẩu khởi tạo ngẫu nhiên trong `.local/site/QUAN-TRI.txt`. Đổi mật khẩu sau khi đăng nhập. Thư xác nhận, đặt lại mật khẩu, mời bạn và bản tin được dựng bằng PHPMailer tại `.local/site/thu-thu`. Không chia sẻ thư mục `.local`. OAuth Google và Facebook tắt mặc định, đã kiểm tra luồng giả lập. Chưa gửi thư hoặc đăng nhập mạng xã hội thật.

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
