# Bàn Hội · Nhóm 5

Website ghép nhóm chơi boardgame trực tuyến bằng PHP 8.2, MySQL 8, Bootstrap 5 và XAMPP. Socket.IO đồng bộ thay đổi qua WebSocket. PHP quyết định tính hợp lệ của nước đi, thời gian và kết quả.

Mở [Đọc trước](Doc-truoc.html) trong trình duyệt để vào bộ tài liệu ngoại tuyến.

## Sảnh Bàn Hội

Bộ đếm **Trực tuyến** tính mỗi tài khoản thành viên hoặc khách một lần khi có ít nhất một phiên hợp lệ kết nối trong 25 giây gần nhất. Bấm vào số người để xem cách tính. Phòng đấu máy được tính là một phòng đang chơi, máy không cộng vào số người. Khi nâng cấp, áp dụng `database/009.sql` trước khi chạy mã PHP mới. Chạy `python tests/lobby_presence.py chrome` hoặc `python tests/lobby_presence.py webkit` trên hồ sơ QA trống để kiểm tra.

Tại [trang chủ](http://127.0.0.1:8785/), chọn **Chơi ngay** để đấu máy hoặc ghép nhanh. Nếu bạn đã mở bàn, chọn **Nhập mã phòng** và điền 6 số. Nút xúc xắc bên cạnh **Chọn trò chơi** chọn ngẫu nhiên một trong các trò đang mở.

Gấu trúc đỏ và bàn cờ là một cảnh Three.js. Thử di chuột, chạm vào gấu hoặc cuộn xuống kệ trò chơi. Sảnh có ảnh tĩnh cho trình duyệt thiếu WebGL, người dùng giảm chuyển động và kết nối tiết kiệm dữ liệu. [Xem cách dựng cảnh, xuất ảnh và kiểm thử](docs/Sanh-3D.md).

## [Đèn Biển · 2–6 người](http://127.0.0.1:8785/#game/den-bien)

Cùng nuôi cả đảo và thắp đèn gọi tàu. Mỗi ngày, bàn với nhau rồi úp một lá. Bạn sẽ ép dầu như đã hứa, đi săn kho báu hay canh người vừa hứa giúp mình? Khi mọi người đã chọn, cả bàn lật bài cùng lúc.

Chọn **Chơi ngay** để thử với ba máy. Để chơi cùng bạn, chọn **Ghép nhanh** rồi gửi mã phòng cho nhóm. Đủ dầu sau bữa tối cuối cùng, người nhiều điểm nhất thắng. Thiếu dầu, cả đảo thua. [Luật và một ngày ví dụ](docs/Bat-dau.html#den-bien).

## [Cờ tướng · 2 người](http://127.0.0.1:8785/#game/co-tuong)

Chọn **Chơi ngay** ở thẻ Cờ tướng để đấu máy, ghép nhanh hoặc đấu hạng. Đỏ đi trước. Bấm một quân rồi chọn chấm xanh để đi, vòng đỏ để bắt. Nút **Tên Việt** đổi chữ Hán thành tên quân tiếng Việt. Có thể xoay bàn và dùng phím mũi tên với Enter.

Cờ tướng có đồng hồ mỗi bên, đề nghị hòa, đầu hàng, xem lại và Elo riêng cho trận xếp hạng. [Luật và ví dụ chiếu bí sau 9 lượt](docs/Bat-dau.html#co-tuong). Khi nâng cấp, tắt rồi mở lại Bàn Hội sau khi các ván kết thúc để áp dụng `database/007.sql` và tải đúng mã cho tiến trình xử lý lượt.

## Hai bàn do Bàn Hội thiết kế

| Trò | Cách chơi | Để thử nhanh |
| --- | --- | --- |
| [Cầu Mây](http://127.0.0.1:8785/#game/cau-may) · 2 người | Tranh đảo và nối cầu trên bàn 6 × 6. Dùng gió để vượt cờ đối thủ. | Quan sát bộ đếm đổi gió. Người đặt cờ mới thứ tư của mỗi nhóm được thêm lượt nếu còn đường. |
| [Đảo Ngọc](http://127.0.0.1:8785/#game/dao-ngoc) · 2–6 người | Cân nhắc rủi ro giữa ba bãi lặn chung. Có thể về bến giữ điểm hoặc lặn tiếp để lấy đủ ba màu. | Bãi Cạn lúc bắt đầu có 0% xoáy. Lặn rồi về bến để quan sát kho điểm và bậc sóng. |

Cả hai trò có luật riêng do Bàn Hội thiết kế. [In hai tờ A4](public/assets/ban-choi.pdf) để chơi trực tiếp bằng bút chì. In một mặt để cắt 20 thẻ trên trang Đảo Ngọc. Xem [kiểm thử sáu trò](docs/Sau-tro.html) và [luật chi tiết](docs/Bat-dau.html).

## Thử sức với máy

Chọn **Chơi với máy** và xem ô **Độ khó máy**. Cả tám trò mặc định ở mức **Cao thủ**. Chọn **Tập chơi** để làm quen. Cờ tướng dùng Fairy-Stockfish 14 Largeboard khi có sẵn và máy PHP dự phòng. Khi có Stockfish 19, Cờ vua còn có **Câu lạc bộ** và **Thi đấu** với mục tiêu lần lượt là 1.600 và 2.200 Elo. Đây là tham số của máy, chưa phải xếp hạng đo được. Xem [kết quả đối chứng và giới hạn](docs/Sau-tro.html).

Chủ phòng có thể đặt mức chung khi tạo bàn hoặc đổi trong phòng chờ. Các trận với máy không ảnh hưởng Elo. PHP kiểm tra nước đi, tính thời gian và kết quả. Nếu thiếu Stockfish, Cờ vua vẫn có máy Cao thủ bằng PHP. [Cách cài và thử lại](docs/Van-hanh.html).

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
4. Khi thấy **Dự phòng**, bàn tự đọc lại nước đi và chat qua HTTP. Nếu mất mạng, mở lại cùng trình duyệt và chọn **Về bàn**. Chờ đồng bộ trước khi đi lại một nước chưa rõ kết quả. Vé mời hết hiệu lực khi người phát vé rời bàn hoặc bị mời ra.
5. Giữ máy chủ bật, có mạng và kết nối Tailscale. Đóng trình duyệt vẫn giữ trang hoạt động. Sau khi kết thúc ván, nháy đúp **[Dung-cho-ban-be.cmd](Dung-cho-ban-be.cmd)** để ngắt chia sẻ. Khi máy vừa khởi động lại, dùng nút mở ở trên.

Hồ sơ `friends` dùng dữ liệu riêng trong `.local/friends`. Chỉ tiến trình chia sẻ đi qua Tailscale Funnel ở cổng 8443. PHP, Socket.IO và MySQL của hồ sơ này lắng nghe trên máy chủ ở các cổng 8815, 8816 và 33387. Trang chia sẻ chặn API quản trị, dùng thư xem trước và tắt đăng nhập mạng xã hội. Không gửi thư mục `.local` cho bạn bè. Nút mở yêu cầu máy đã có Tailscale, đã đăng nhập và được phép dùng Funnel trên cổng 8443.

Nếu đường dẫn không mở được, kiểm tra máy chủ có đang ngủ hay mất mạng. Sau khi mọi người kết thúc ván, có thể bấm nút tắt rồi mở lại và gửi địa chỉ hiện tại kèm cổng 8443. Kỹ thuật viên có thể chạy `node tests/friends.mjs` khi đang chia sẻ để kiểm tra trang, cookie, kết nối WebSocket và các đường dẫn giới hạn. Kiểm tra này không tạo tài khoản hoặc tham gia phòng của người chơi.

Phố hội dùng một đồng hồ cho cả lượt tung, mua, xây và bán. Cờ cá ngựa dùng chung thời gian tung và chọn ngựa, lượt thưởng sau số 6 có đồng hồ mới.

## Tài liệu bàn giao

- [Safari trên iPhone · Lần 7](docs/Safari.html) trình bày cách thử tải lại, hủy tải và nhận lượt máy qua Internet. Chạy `python -X utf8 tests/verify_safari.py` để kiểm tra dữ liệu đã lược bỏ thông tin riêng và mã băm của 73 tệp triển khai. [Các bước thử lại](docs/Safari.html#thu-lai).

- [WebKit khi tải lại bàn · Lần 6](docs/WebKit.html) trình bày nguyên nhân có thể tái hiện trên bản gốc, ba kịch bản đối chứng và 144 ván thử cảm ứng. Kiểm tra ngoại tuyến bằng `python -X utf8 tests/verify_webkit.py`. Nhật ký cũ chỉ có hai tên lỗi nên không đủ để khẳng định từng lỗi đã xảy ra ở trò nào.

- [Kiểm chứng lần 5](docs/Kiem-chung.html) ghi các lỗi đã tái hiện, cách thử lại, kết quả và những phần chưa xác nhận. Chạy `python -X utf8 tests/verify_round5.py` để đối chiếu số liệu kèm theo.

- [Báo cáo sáu trò ngày 19/12/2026](docs/Sau-tro.html) có biên bản đấu đổi bên, kiểm thử chiến thuật, ván nhiều người, phép thử tải 100 phiên và nâng cấp dữ liệu. Dùng `python -X utf8 tests/verify_six.py` để đối chiếu ngoại tuyến.
- [Rà soát bản bốn trò ngày 18/12/2026](docs/Ra-soat.html) ghi kết quả kiểm tra sau khi sửa luật, giao diện, vé mời và kết nối chậm. Báo cáo giữ cả lần tải gián đoạn và các lần có cảnh báo. Kiểm tra các số liệu kèm theo bằng `python -X utf8 tests/audit.py`.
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
| 2 · Cấu trúc và giao tiếp | `database/001.sql` đến `009.sql`, `src/bootstrap.php`, `public/api.php`, `bin/realtime.mjs`, [API](docs/API.html) |
| 3 · Tài khoản và phòng | `src/Auth.php`, `src/Rooms.php`, `src/Catalog.php`, `src/Relay.php` |
| 4 · Giao diện tiếng Việt | `public/index.php`, `public/assets/app.js`, `ui.js`, `browse.js`, `account.js` và các tệp CSS cùng thư mục |
| 5 · Tám trò | `src/Games/`, `src/Play.php`, `bin/worker.php`, `public/assets/boards.js`, `islands.js`, `beacon.js`, `motion.js`, `room.js` |
| 6 · Cộng đồng, thành tích | `src/Community.php`, `src/Catalog.php`, `src/Play.php` |
| 7 · Thư, xã hội, quản trị | `src/Mail.php`, `bin/mail.php`, `src/Social.php`, `public/oauth.php`, `src/Admin.php`, `public/assets/admin.js` |
| 8 · Đóng gói và kiểm thử | `bin/install.ps1`, `bin/site.ps1`, `tests/` và `docs/` |

## Tiêu chí nghiệm thu giai đoạn 2–8

Từ một bản cài trên Windows, mở được website bằng một lần nháy đúp, chơi trọn ván trực tuyến và xem lại kết quả cả tám trò bằng giao diện tiếng Việt. Không cần dịch vụ đám mây để trình diễn.

| Hạng mục | Tiêu chí đạt |
| --- | --- |
| Phòng chơi | Hai trình duyệt vào cùng một phòng, đồng bộ sẵn sàng và nước đi, người xem không có quyền chơi. Hai người giành ghế cuối chỉ một người vào được. |
| Tám trò | Đèn Biển, Cờ tướng, Cầu Mây, Đảo Ngọc, Cờ vua, Sắc màu, Cờ cá ngựa và Phố hội đều có luật kiểm chứng phía máy chủ, đồng hồ, bot, xử lý mất mạng, kết quả và lịch sử. |
| Tài khoản và cộng đồng | Khách chơi thử, thành viên có hồ sơ, bạn bè, chat, báo cáo, đánh giá, xếp hạng và thông báo. Quản trị viên có tài khoản và quyền riêng. |
| An toàn dữ liệu | Kiểm tra phân quyền, giới hạn đăng nhập, từ chối lệnh sai lượt hoặc gửi trùng, che bài kín. Thư thử chỉ lưu trên máy. |
| Hiệu năng | 100 người mô phỏng ở 35 bàn trong 10 phút, 95% lệnh được xác nhận dưới 500 ms. Ít nhất 95% lượt tải trang chính có nội dung trong 3 giây theo điều kiện ghi trong báo cáo. |
| Bàn giao | Chạy thử bản cài mới, kiểm tra điện thoại và máy tính, kèm mã nguồn, tài liệu API, luật, hướng dẫn chạy, triển khai và bằng chứng kiểm thử. |

Phần hẹn gặp trực tiếp, duyệt đơn theo địa điểm và đánh giá sau buổi gặp thuộc phạm vi mở rộng riêng. Sản phẩm không thu phí và không có giỏ hàng.
