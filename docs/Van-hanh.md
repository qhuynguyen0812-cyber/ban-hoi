# Cài đặt và vận hành

## Trên máy Windows đã chuẩn bị

Nháy đúp `Mo-Ban-Hoi.cmd` để mở trang. `Dung-Ban-Hoi.cmd` dừng năm dịch vụ của bản chơi chính và giữ dữ liệu. Khi tắt, đợi tiến trình thư, xử lý ván và Apache đóng an toàn. Các lệnh mở và tắt cùng hồ sơ được xử lý lần lượt. Nếu khởi động lại máy, chỉ cần mở lại tệp đầu tiên. Hãy kết thúc ván trước khi tắt, vì đồng hồ của ván đã bắt đầu vẫn dùng thời gian thực.

| Hồ sơ | Công dụng | Trang PHP | Socket.IO | Cổng MySQL | Dữ liệu |
| --- | --- | --- | --- | --- | --- |
| `site` | Chơi và trình diễn | [8785](http://127.0.0.1:8785/) | 8786 | 33357 | `.local/site` |
| `qa` | Tài khoản, ván và thư giả lập | [8795](http://127.0.0.1:8795/) | 8796 | 33367 | `.local/qa` |
| `trial` | Cài mới từ tệp nén | [8805](http://127.0.0.1:8805/) | 8806 | 33377 | `.local/trial` |
| `friends` | Chơi qua HTTPS từ máy khác | 8815 nội bộ | 8816 | 33387 | `.local/friends` |

Bốn hồ sơ chỉ lắng nghe `127.0.0.1`. Mỗi hồ sơ có cơ sở dữ liệu, khóa, phiên, OPcache, cấu hình Apache và bộ thư riêng. Cấu hình cục bộ chạy bản sao Apache của XAMPP và PHP trong dự án. MySQL dùng chương trình máy chủ đã cài để tạo một tiến trình riêng. Không dùng cổng 3306, không cần dừng dịch vụ MySQL80 hoặc sửa XAMPP đang có.

## Chơi qua Internet từ máy chủ đã cấu hình

`Mo-cho-ban-be.cmd` dùng Tailscale Funnel trên cổng HTTPS 8443. Máy chủ cần có Tailscale đã đăng nhập và có quyền dùng Funnel. Địa chỉ hiện trong trình duyệt và `.local/friends-tools/link.txt`. Người có địa chỉ có thể mở trang bằng trình duyệt. Dùng phòng riêng và tạo một vé cho mỗi người. Không chia sẻ thư mục dữ liệu hay mật khẩu quản trị.

- Trang Internet dùng hồ sơ `friends`, chặn trang quản trị ở cổng chia sẻ, tắt OAuth và giữ PHPMailer ở chế độ xem trước. Người nhận ở xa không nhận được thư trong hộp thư thật. Giữ máy chủ hoạt động và có mạng.
- Kiểm tra bằng `powershell.exe -NoProfile -File bin/friends.ps1 -Action status` và `node tests/friends.mjs`. Phép thử sau cần trang đang mở, không tạo phòng hoặc tài khoản.
- Kết thúc các ván trước khi nháy đúp `Dung-cho-ban-be.cmd`. Nút này chỉ tắt phiên chia sẻ của Bàn Hội. Bản trình diễn trên cổng 8785 vẫn dùng dữ liệu riêng. Mở lại bằng nút dành cho bạn bè sau khi khởi động lại máy.
- Khi cập nhật mã PHP xử lý lượt hoặc thư, cần nạp lại cả tiến trình chạy nền. Nếu bảo trì bằng các nút bật và tắt, hãy đợi các phòng kết thúc và sao lưu dữ liệu trước. Trình duyệt đang mở nên tải lại trang sau khi cập nhật.

## Cài mới từ gói nguồn

1. Chuẩn bị Windows x64, Visual C++ Redistributable x64, Node.js từ 20 kèm `npm.cmd`, MySQL Server 8.0 có `mysqld.exe` trong PATH hoặc trong `Program Files\MySQL`. Git dùng khi quản lý phiên bản. Python và Playwright chỉ dùng cho kiểm thử.
2. Giải nén cả thư mục `BanHoi` vào nơi được phép ghi, ưu tiên đường dẫn ngắn như `D:\BanHoi`. Không đặt cả dự án trong thư mục công khai của máy chủ khác. Chỉ `public` là thư mục phục vụ web.
3. Mở `Mo-Ban-Hoi.cmd`. Trình cài trong `bin/install.ps1` kiểm tra SHA-256 của XAMPP Portable, PHP và Composer. Composer và npm đọc hai tệp khóa. `bin/assets.mjs` xuất tài nguyên ra `public/lib`. Khi cài mới, máy cần tải được các gói này. Chưa có MySQL Server 8 hoặc Node.js thì cần chuẩn bị trước.
4. Lần đầu mở, `bin/site.ps1` tạo cấu hình cục bộ và thư mục dữ liệu, khởi tạo tài khoản MySQL riêng, chạy lần lượt các bản SQL còn thiếu, tạo quản trị viên và đợi cả hai điểm kiểm tra HTTP trước khi mở trình duyệt. Kiểm tra [tình trạng PHP và MySQL](http://127.0.0.1:8785/health.php) và [Socket.IO](http://127.0.0.1:8786/health).
5. Đăng nhập bằng thông tin khởi tạo trong `.local/site/QUAN-TRI.txt` rồi đổi mật khẩu tại **Cài đặt**. Tệp chỉ chứa thông tin ban đầu. Không đưa tệp lên Git, ảnh chụp hoặc gói nộp.

Khi đã có ba gói tải đúng mã băm, có thể dùng `bin/install.ps1 -CacheDirectory D:\ThuMucGoi -CacheOnly` trong PowerShell. Thư mục chứa `xampp.zip`, `php.zip` và `composer.phar`. Tham số này áp dụng cho ba gói trên. Composer và npm vẫn có thể cần mạng nếu chưa có bộ nhớ đệm riêng. Không sao chép `config.json` hoặc dữ liệu MySQL từ bản cài khác để cài mới.

### Phiên bản đã dùng trong phép thử

### Cờ vua với Stockfish 19

Trình cài thử nạp thêm Stockfish 19 x64 từ bản phát hành chính thức trong kho `official-stockfish/Stockfish` trên GitHub, nhãn `sf_19`. Mã nguồn và giấy phép GPLv3 thuộc dự án Stockfish. Bản ZIP Bàn Hội không chứa tệp chạy Stockfish. Khi cài, `bin/stockfish.ps1` kiểm tra SHA-256 của cả gói lẫn tệp chạy, giữ giấy phép và hướng dẫn ở `.local/stockfish-19`. Nếu cài ngoại tuyến, đặt thêm `stockfish-19-x64.zip` vào thư mục bộ nhớ đệm. Nếu thiếu gói, ứng dụng dùng máy PHP.

Ở bản đã cài trước đây có thể chạy `powershell.exe -NoProfile -File bin/stockfish.ps1`, rồi mở lại Bàn Hội sau khi hết ván. Kiểm tra menu Cờ vua có bốn mức, đi một nước và xem chỉ báo Stockfish. Nếu thiếu hoặc động cơ tạm ngừng, kiểm tra `worker.err.log` trong đúng hồ sơ. Tiến trình dùng một luồng, bảng băm 16 MiB và nhận vị trí quân qua UCI. Trước mỗi lần mở, tiến trình PHP riêng `bin/uci.php` kiểm tra SHA-256 của tệp chạy. Việc nạp có thể bắt đầu trong khi người chơi đang nghĩ. Nếu sau khoảng 3,7 giây tính từ mốc muộn hơn giữa lúc bắt đầu nạp máy và đầu lượt mà máy chưa sẵn sàng, PHP chọn nước dự phòng. Khi quá 6 giây từ lịch đánh hoặc thời gian còn quá ngắn, hệ thống không mở thêm lượt tìm nước. Phiên nhàn rỗi khoảng 90 giây sẽ tự đóng. Không gửi vị trí tới máy chủ phân tích bên ngoài.

### Cờ tướng với Fairy-Stockfish

Khi cài mới trên Windows x64, `bin/install.ps1` thử tải Fairy-Stockfish 14 Largeboard về `.local/fairy-stockfish-14-lb.exe`. Bản phát hành và mã nguồn theo giấy phép GPL có trong kho `fairy-stockfish/Fairy-Stockfish` trên GitHub, nhãn `fairy_sf_14`. Tệp thực thi không nằm trong kho ứng dụng. Trình cài và máy chủ kiểm tra SHA-256. Chế độ Cao thủ dùng một luồng, tối đa 180.000 nút hoặc 300 ms suy nghĩ mỗi nước. Thời gian nạp lần đầu, chờ đến lượt và truyền mạng tính riêng. Không gán Elo ước đoán cho máy.

Nếu không có máy cờ này hoặc tiến trình không trả về nước hợp lệ, máy PHP sẽ tiếp tục ván. Chế độ Tập chơi chỉ dùng PHP. Cờ tướng và Cờ vua dùng hai tiến trình riêng. Mỗi kết quả phải đúng ván, phiên bản và danh sách nước do PHP tính.

Với bản đang chạy, đợi hết ván rồi sao lưu dữ liệu. Dừng và mở lại từng hồ sơ bằng tệp lệnh tương ứng. Trình cài cơ sở dữ liệu sẽ chạy thêm `007.sql` cho từng hồ sơ, giữ nguyên các tệp SQL cũ. Nếu vừa nâng cấp từ bản sáu trò và muốn bổ sung máy cờ, dùng trình cài trong mục cài mới trước khi mở lại. Kiểm tra thẻ **Cờ tướng** trên sảnh và thử nước đầu ở mức **Cao thủ**.

### Thêm Đèn Biển vào bản đang chạy

Đợi hết ván, phòng chờ và hàng ghép. Sao lưu từng cơ sở dữ liệu riêng trước khi dừng dịch vụ. Cập nhật mã nguồn và tài nguyên đồng bộ rồi mở bản cục bộ trước, sau đó mở bản chia sẻ. Mỗi hồ sơ áp dụng `008.sql` một lần để thêm `den-bien`, giữ các trò và lịch sử trước đó. Không sửa tệp SQL đã áp dụng.

Kiểm tra sảnh có tám trò nếu tất cả đều bật. Vào Đèn Biển, chọn **Chơi với máy**, úp một lá, tải lại trang và đợi dòng **Lật bài ngày 1**. Khi chia sẻ, gửi mã phòng cho bạn sau khi chọn **Ghép nhanh**. Hai hồ sơ dùng dữ liệu riêng nên cả nhóm cần mở cùng địa chỉ chia sẻ.

### Cập nhật bộ đếm trực tuyến

Khi các bàn và hàng ghép đều trống, sao lưu riêng từng hồ sơ. Dùng trình nâng cấp của dự án để áp dụng `009.sql` cho từng cơ sở dữ liệu trước khi phục vụ mã PHP mới. Bản này thêm `sessions.last_seen`, giữ nguyên các phiên đăng nhập và mốc thời gian của ván. Phiên cũ được tính từ lần kết nối tiếp theo. Khi cần quay lại mã cũ, giữ nguyên cột mới và lịch sử nâng cấp.

Kiểm tra trên bản thử bằng hai tab cùng tài khoản. Sảnh tính một người. Khi đăng xuất phiên hoạt động cuối cùng, số người giảm ở lần đọc kế tiếp. Khi chỉ đóng tab, có thể mất khoảng nửa phút.

### Phiên bản phần mềm

XAMPP Portable 8.2.12 cung cấp Apache 2.4.58. Mô-đun PHP riêng là 8.2.36 Thread Safe x64. MySQL 8.0.45 chạy với InnoDB và `utf8mb4`. Node 24.14.1 chạy Socket.IO 4.8.4. Composer 2.11.4 tải PHPMailer 7.5.0 và firebase/php-jwt 7.3.1. Giao diện dùng Bootstrap 5.3.9, Lucide 0.548.0, Be Vietnam Pro và Baloo 2. Hình bàn, lá bài, linh vật và quân cờ dùng các tệp đồ họa của dự án trong `public/assets`.

## Quản lý dịch vụ và dữ liệu

Chạy các lệnh sau từ thư mục chứa `Mo-Ban-Hoi.cmd` khi cần kiểm tra thủ công. Mỗi dòng là một thao tác độc lập. Thay `site` bằng `qa` hoặc `trial` nếu cần.

```powershell
powershell.exe -NoProfile -File bin/site.ps1 -ProfileName site -Action status
powershell.exe -NoProfile -File bin/site.ps1 -ProfileName site -Action check
powershell.exe -NoProfile -File bin/site.ps1 -ProfileName site -Action repair
powershell.exe -NoProfile -File bin/site.ps1 -ProfileName site -Action start -Open
powershell.exe -NoProfile -File bin/site.ps1 -ProfileName site -Action restart
powershell.exe -NoProfile -File bin/site.ps1 -ProfileName site -Action stop
```

| Thành phần | Vai trò và cách chẩn đoán |
| --- | --- |
| `db` | MySQL riêng. Xem `mysql.log` và `init.log` trong thư mục hồ sơ nếu khởi tạo lỗi. |
| `web` | Apache và PHP. Xem `apache.log`, `web.err.log` và `/health.php` khi trang không mở. |
| `socket` | Chuyển tín hiệu. Nếu báo đang nối lại, kiểm tra `socket.err.log` và `/health` trên cổng Socket.IO. |
| `worker` | Chuyển thông báo, ghép hạng, chạy máy, đồng hồ và xử lý mất kết nối. Xem `worker.err.log` khi máy không đi. |
| `mail` | Xây dựng thư từ hàng đợi. Xem `mail.err.log` và thẻ gửi tin trong quản trị. |

- `check` kiểm tra các tiến trình và phản hồi của dịch vụ. Mã 3 báo hồ sơ thiếu dịch vụ. Với hồ sơ đã có cấu hình và dữ liệu, dùng `repair` để khởi động phần thiếu. Kiểm tra lại bằng `check`. Khi chia sẻ, mở lại `Mo-cho-ban-be.cmd` để kiểm tra đường dẫn HTTPS và dịch vụ của hồ sơ `friends`.
- Nếu cổng bị chiếm, kiểm tra đúng hồ sơ đã mở. Không dừng tiến trình lạ. Hai thư mục cài khác nhau chạy cùng hồ sơ sẽ đụng cổng. Có thể dùng `trial` cho một bản cài thử độc lập.
- Nếu thiếu thư viện hoặc quá trình tải ngắt quãng, chạy lại `powershell.exe -NoProfile -File bin/install.ps1`. Nếu mã băm sai, trình cài sẽ dừng. Giữ tệp để đối chiếu với bản phát hành dự kiến.
- Dữ liệu, thư thử, khóa, thông tin quản trị và mật khẩu chủ MySQL nằm trong `.local` ngoài thư mục phục vụ web. Tắt dịch vụ đúng hồ sơ trước khi sao lưu lạnh toàn bộ thư mục hồ sơ. Giữ bản sao riêng, bảo mật và dùng cùng phiên bản MySQL khi phục hồi. Đừng chép đè dữ liệu đang dùng. Thử phục hồi trong môi trường biệt lập trước.
- `schema_versions` ghi tên và mã băm từng tệp SQL đã chạy. Khi nâng cấp hãy thêm tệp SQL mới theo số thứ tự và khởi động lại sau khi sao lưu. Không sửa các bản đã áp dụng. Sơ đồ giai đoạn 1 là thiết kế ban đầu, không nhập thêm SQL giai đoạn 1 vào cơ sở dữ liệu của ứng dụng.
- `.local`, `vendor`, `node_modules`, `public/lib` và `output` không nằm trong Git. Chỉ chia sẻ ZIP tạo từ cây mã đã kiểm tra. Không nén trực tiếp thư mục đang chạy.

## Quản trị, thư và mạng xã hội

**Quản trị** có số liệu 14 ngày theo giờ Việt Nam, tài khoản, phân quyền, cấu hình từng trò, phòng, bình luận, báo cáo và nhật ký. Thao tác cần lý do. Quản trị viên không thể tự hạ quyền hay tự khóa. Khi quản trị viên hủy ván, kết quả đánh dấu hủy và không tính Elo. Chỉ tin nhắn bị báo cáo mới xuất hiện trong luồng xử lý báo cáo.

**Thư thử** dùng `mail.mode = preview`. Mở `.local/site/thu-thu` sau khi đăng ký với email. Tệp HTML là bản xem trong trình duyệt, tệp EML là nội dung thư. Nút xác nhận mở trang cục bộ để người dùng chủ động xác nhận. Liên kết xác thực có hạn 24 giờ, khôi phục mật khẩu 30 phút, mời bạn 15 phút. Mỗi liên kết chỉ dùng một lần. Không công khai thư mục, kể cả khi chia sẻ ảnh màn hình.

Trong **Cài đặt**, xác thực email trước khi bật lời mời và bản tin. Bản tin có liên kết hủy nhận. Tiến trình thư kiểm tra thứ Hai sau 8 giờ theo giờ Việt Nam và tạo tối đa một bản tin trong ngày đó khi đang chạy. Nó cũng xử lý bản tin do quản trị soạn. Dữ liệu thư chờ được mã hóa và thay bằng trạng thái xử lý sau khi hoàn tất. Thư lỗi được thử lại tối đa năm lần. Bản xem trước trên đĩa vẫn có thể chứa thông tin cá nhân.

**Đăng nhập xã hội** tắt khi chưa cấu hình cả mã ứng dụng và khóa bí mật. Với một môi trường đã được phép tích hợp, đặt thông tin riêng trong `oauth.google` hoặc `oauth.facebook` của cấu hình máy chủ, khai báo đúng URL chuyển về `/oauth.php?provider=google` hoặc `/oauth.php?provider=facebook` trên tên miền tương ứng. Kiểm tra phiên bản Graph mà ứng dụng Facebook hỗ trợ. Thành viên liên kết trong Cài đặt bằng mật khẩu hiện tại. Người mới hoàn tất đăng ký và đặt mật khẩu dự phòng. Không tự gộp tài khoản theo email.

Mục `community` nhận URL HTTPS của nhóm, `contact` nhận địa chỉ liên hệ nếu nhóm cung cấp. Trường để trống vẫn có luồng hỗ trợ trong trang. Chỉ sau khi có địa chỉ công khai mới dùng liên kết chia sẻ Facebook, Zalo, Messenger và X trên thiết bị hỗ trợ. Cần thử từng dịch vụ thật trước khi sử dụng. Không có tin nhắn hoặc bài đăng tự động.

## Kiểm tra lại trên QA

Đứng tại thư mục gốc. Điểm vào kiểm thử dùng `.local/qa` và thư thử. Không dùng hồ sơ trình diễn. Các thử nghiệm tạo tài khoản, phòng và kết quả thật trong dữ liệu QA. Bộ thử quản trị dùng thông tin khởi tạo của QA.

```powershell
powershell.exe -NoProfile -File bin/site.ps1 -ProfileName qa -Action start
npm.cmd test
```

Để các phòng QA trống trước khi chạy. `standings.php` dựng các tình huống đồng hồ, hòa và mất kết nối trong giao dịch rồi hoàn tác. `withdrawals.php` mô phỏng rời ghế bằng PHP CLI. `gateway.mjs` dùng cổng tạm cục bộ.

Bộ trên kiểm tra cú pháp, luật, phiên, giành ghế, đồng bộ, chống gửi trùng, mất mạng, email, bạn bè, quản trị và OAuth mô phỏng. Trong `renewal.mjs`, phiên thứ hai tạm dừng đọc WebSocket để gói cũ tới muộn khi đổi vé. Phiên đầu phải nhận đúng tín hiệu trước khi đổi. Kiểm tra 6 nước và kết quả cuối ván. Kết quả ghi dưới `output/checks`. Đợi bộ này kết thúc trước các bước sau.

Để đo trình duyệt, dùng Python có Playwright, Chrome và Edge đã cài trên máy, cùng Firefox và WebKit do Playwright quản lý. Máy nghiệm thu dùng Python Playwright 1.40.0. Ở máy mới, có thể chuẩn bị môi trường riêng như sau khi được phép tải gói.

```powershell
python -m venv .local/kiem-thu
$env:PLAYWRIGHT_BROWSERS_PATH="$PWD\.local\browsers"
.local\kiem-thu\Scripts\python.exe -m pip install playwright==1.40.0 Markdown==3.10.2
.local\kiem-thu\Scripts\python.exe -m playwright install firefox webkit
```

Trong các lệnh sau, dùng `python` của môi trường có Playwright. Bộ thử dùng tên kênh `chrome` và `msedge` nên cần có cả hai trình duyệt.

```powershell
$env:PLAYWRIGHT_BROWSERS_PATH="$PWD\.local\browsers"
foreach ($engine in 'chrome','msedge','firefox','webkit') {
    python -X utf8 tests/layout.py $engine
    python -X utf8 tests/connection_loss.py $engine
    python -X utf8 tests/weak_network.py $engine
    python -X utf8 tests/presence_ui.py $engine
    python -X utf8 tests/session_tabs.py $engine
    python -X utf8 tests/theme.py $engine
}
python -X utf8 tests/installation.py qa
python -X utf8 tests/specification.py
python -X utf8 tests/multiplayer.py
python -X utf8 tests/resilience.py
python -X utf8 tests/invite_socket.py
python -X utf8 tests/touch.py qa chrome
python -X utf8 tests/touch.py qa webkit
python -X utf8 tests/bot_ui.py
python -X utf8 tests/island_rooms.py
python -X utf8 tests/full_games.py cau-may chrome 1366
python -X utf8 tests/full_games.py dao-ngoc webkit 390
python -X utf8 tests/full_games.py chess firefox 1280
python -X utf8 tests/full_games.py sac webkit 412
python -X utf8 tests/full_games.py ludo chrome 390
python -X utf8 tests/full_games.py pho msedge 1366
python -X utf8 tests/tables.py cau-may 2 --long
python -X utf8 tests/tables.py dao-ngoc 6
python -X utf8 tests/tables.py sac 6
python -X utf8 tests/tables.py ludo 4
python -X utf8 tests/tables.py pho 4
python -X utf8 tests/tables.py chess 2
python -X utf8 tests/verify_games.py --all
python -X utf8 tests/cache.py
```

Để kiểm tra việc gia hạn thật, `tables.py cau-may 2 --long` đi hết ván trong hơn 16 phút. Bỏ `--long` khi chỉ cần thử luật và đồng bộ. Các nhóm dùng chung giới hạn tài khoản và ghế. Chạy lần lượt và kiểm tra số lần tạo khách, đăng ký gần đây trước khi thử tải.

Khi chỉ còn HTTP, nhãn **Dự phòng** cho biết bàn đang đọc lại định kỳ. **Đang nối lại** báo chưa đọc được bàn. Nếu thấy **Ngoại tuyến**, kiểm tra mạng và trở về cùng trình duyệt. Trước khi đi lại một nước bị mất phản hồi, kiểm tra lượt và nhật ký. Thử riêng khi QA không có ván bằng `powershell.exe -NoProfile -File tests/recovery.ps1`. Phép thử tạm dừng riêng worker và dịch vụ thư của QA rồi kiểm tra khôi phục, không chạm vào bản chơi chung.

Bài thử `invite_socket.py` chạy trên hồ sơ QA đã mở. Một cổng tạm ở 127.0.0.1 giữ kết nối của riêng cửa sổ Edge kiểm thử chậm ít nhất 1,3 giây. Bài thử kiểm tra mở vé bằng tên khách hoặc tài khoản, bỏ qua lời mời, vào nhanh từ trang chủ và nhận tin nhắn gửi lúc kênh trực tiếp đang mở. Cổng tạm đóng khi bài thử kết thúc. [Đối chiếu trước và sau khi sửa](ra-soat/ket-noi-cham.json).

Bài thử `touch.py` mô phỏng cảm ứng bằng Playwright trên Chrome và WebKit. Mỗi trình duyệt tạo tám ván với máy, dùng thao tác chạm để gửi tin và đi lượt đầu, kiểm tra cả màn hình ngang lẫn dọc rồi tải lại. Bài thử kết thúc bằng đầu hàng để kiểm tra lưu ván và đóng phòng. Có thể dùng hồ sơ `trial` khi thử bản cài độc lập.

### Thử Đèn Biển

Chạy lần lượt trong thư mục dự án khi hồ sơ QA đã sẵn sàng. Đặt `BANHOI_DATA` trỏ tới thư mục `.local/qa` khi chạy PHP trực tiếp.

```powershell
$env:BANHOI_DATA = (Resolve-Path .local/qa).Path
.local/php/php.exe tests/beacon.php
node tests/beacon.mjs
python -X utf8 tests/beacon_ui.py qa chrome 4
python -X utf8 tests/beacon_ui.py qa webkit 6
```

Bài PHP đối chiếu kho cá, dầu và điểm với sổ tính độc lập. Bài API chạy ba người và một khán giả, thử hết giờ thật, phục hồi, xem lại, lịch sử và Elo. Bài giao diện chơi đủ sáu ngày và mở báo cáo cuối. WebKit trên máy tính mô phỏng cảm ứng.

### Thử Cờ tướng

Chạy từ thư mục dự án, với PHP trong PATH hoặc thay `php` bằng `.local/php/php.exe`. Chỉ bài đầu chạy độc lập. Những bài còn lại dùng hồ sơ QA đã bật, gửi thư ở chế độ xem trước.

```powershell
php tests/xiangqi.php
node tests/xiangqi.mjs
python -X utf8 tests/xiangqi_ui.py chrome
python -X utf8 tests/xiangqi_ui.py webkit
python -X utf8 tests/connection_loss.py chrome co-tuong
python -X utf8 tests/weak_network.py webkit co-tuong
node tests/clock_bots.mjs
```

Hai bài mạng hỗ trợ cả `chrome` và `webkit`. Bài `clock_bots.mjs` mở bốn bàn Cờ tướng và bốn bàn Cờ vua để kiểm tra nước máy luôn khớp đúng ván. Thêm `--native` để yêu cầu cả hai máy Stockfish hoạt động trong suốt phép thử.

Các chữ khắc đã được chuyển thành đường SVG từ LXGW WenKai TC. Xem [giấy phép SIL OFL 1.1](../art/LXGW-WenKai-LICENSE.txt). Có thể dựng lại bìa từ chính các đường này bằng `art/render.py`.

### Thử thêm luật và giao diện

`npm.cmd test` đã gồm các kiểm tra đồng hồ. Trong các ván dành riêng cho kiểm thử, `tests/first_roll.php` dùng PHP dòng lệnh để ấn định mặt sáu của lần tung đầu tiên, nhờ đó luôn kiểm tra cả bước chọn ngựa và mua, xây, bán đất. Trang web vẫn tự tung. Các ván trọn vẹn và phép thử hết giờ dùng xúc xắc của máy chủ.

Các bước sau chỉ cần khi muốn đối chiếu luật và đo thêm giao diện. Cài gói Python trong môi trường kiểm thử và giữ axe-core ở thư mục riêng. Không đưa các gói này vào thư mục web.

```powershell
python -m pip install chess==1.11.2 Pillow==12.2.0 numpy==2.4.4
npm.cmd install --prefix .local/axe --no-audit --no-fund --ignore-scripts axe-core@4.10.3
$env:AXE_JS=(Resolve-Path '.local/axe/node_modules/axe-core/axe.min.js').Path
python -X utf8 tests/chess_oracle.py
foreach ($engine in 'chrome','msedge','firefox','webkit') {
    python -X utf8 tests/chess_ui.py $engine
    python -X utf8 tests/navigation.py $engine
    python -X utf8 tests/table_edges.py $engine
    python -X utf8 tests/invite_race.py $engine
    python -X utf8 tests/town_layout.py $engine
}
foreach ($engine in 'chrome','msedge','firefox') {
    python -X utf8 tests/keyboard.py $engine
}
python -X utf8 tests/accessibility.py
python -X utf8 tests/backgrounds.py
```

Để đo màu ở bảng hạng, chạy bộ thử API trước cho hồ sơ QA có kết quả đấu hạng. `theme.py` đổi giao diện 32 lần mỗi trình duyệt, lấy ba khung hình đầu sau mỗi lần đổi, kiểm màu chữ và nền ở tên người chơi cùng các liên kết chân trang. `keyboard.py` dùng phím từ trang chủ tới khi đóng bàn cờ vua. Hai bài này chạy riêng, không chạy chung với thử tải.

Sau bước quét axe-core, `backgrounds.py` đối chiếu màu chữ do Chrome tính với nền thực tế tại nét chữ, dùng hai ảnh chữ trắng và đen để tìm vị trí lấy mẫu. Các ngưỡng kiểm tra là 4,5 trên 1 cho chữ thường và 3 trên 1 cho chữ lớn. Các lá bài mẫu đủ năm màu được dựng trong giao diện thử. Thanh điều hướng cố định được ẩn khi đo ảnh dài của trang tìm kiếm ở chế độ tối để tránh che nhãn trên ảnh. Đây là phép kiểm tra bổ sung cho một số nền và cỡ chữ. Kết quả chưa bao quát chế độ tương phản cao, trình đọc màn hình hay mọi tổ hợp màu có thể xuất hiện.

`chess_oracle.py` đối chiếu danh sách nước hợp lệ, chiếu và thiếu lực chiếu hết, kể cả từng bên khi hết giờ. `chess_ui.py` kiểm tra nhập thành, bắt tốt qua đường, phong mã và hòa lặp thế bằng hai phiên. `navigation.py` giữ chậm phản hồi xem lại rồi chuyển sang ván mới. `table_edges.py` thử ghế trống xen kẽ, tên dài và quyền khán giả. `town_layout.py` xếp thử 1–4 quân trên mỗi ô ngay tại trình duyệt, không gửi trạng thái dựng sẵn lên máy chủ. `accessibility.py` quét theo nhóm quy tắc WCAG trên Chrome. Các mục `review` cần người kiểm tra thêm.

Chỉ chạy `tests/specification.py` khi QA không còn phòng mở. Phép thử này kiểm tra danh mục, tên tiếng Việt, gợi ý, quyền của khách và chủ, sức chứa, số ghế trống và mã hết hạn. Nó cũng đối chiếu danh sách với thẻ trò trên trang chủ khi có bàn mới, bàn đầy, trả ghế và đóng bàn. Nó đặt thời điểm hết hạn về quá khứ cho đúng hai mã thử vừa tạo trong QA. Ảnh và biên bản ở `output/specification`.

Phép đối chiếu `verify_games.py` đọc các biên bản của sáu ván với máy và năm ván nhiều người, rồi so số lệnh từng loại ở từng ghế với nhật ký MySQL của đúng ván. Trong Sắc màu, chọn màu và báo lá cuối là thao tác đi kèm lệnh đánh bài. [Bản đối chiếu đợt trước](minh-chung/doi-soat-van.json) chỉ chứa số đếm và thông tin ván thử. Dữ liệu xúc xắc và xào bài thay đổi nên số lệnh từng ván cũng đổi. Xem ảnh và JSON trong `output/playwright`. Bên cạnh 12 độ rộng của các trang và bàn chơi, bộ thử kiểm tra điều hướng ở 19 độ rộng, trước và sau khi có phiên khách. WebKit là bộ máy trình duyệt thử nghiệm. Các kích thước điện thoại được mô phỏng trên máy tính.

Chạy riêng từng phép đo, tránh tác vụ nặng khác. Giữ QA không có phòng chờ công khai hoặc người dùng ngoài thử nghiệm. Sau nhiều lần chạy sát nhau, giới hạn đăng ký 30 và tạo khách 150 theo IP trong cửa sổ 10 phút có thể trả HTTP 429. Chờ hết cửa sổ, giữ nguyên giới hạn.

```powershell
python -X utf8 tests/performance.py
npm.cmd run load -- --mixed
python -X utf8 tests/verify_load.py
powershell.exe -NoProfile -File bin/site.ps1 -ProfileName qa -Action stop
```

- `performance.py` dùng 30 lần × 6 trang × 2 cỡ màn hình. Mỗi lần mở trang dùng ngữ cảnh mới, tắt bộ nhớ đệm và giữ hạn chờ 12 giây. Mở lại Chrome sau mỗi 60 lượt để giới hạn số ngữ cảnh trong một tiến trình. Lỗi làm dừng phép đo, không chạy bù. `--smoke` rút còn hai lần để chẩn đoán. Kết quả `output/performance` gồm JSON tổng hợp và từng mẫu JSONL.
- Các trường `apiEndMs`, `scriptEndMs`, `fontEndMs` ghi nhận mốc nhận xong tài nguyên tương ứng gần nhất từ khi bắt đầu tải. Số 0 là không có mẫu tương ứng. Khi quá hạn, biên bản lưu bước và đường dẫn tài nguyên đang chờ, bỏ chuỗi truy vấn. [Lịch sử đo trang](minh-chung/lich-su-tai-trang.json) và [thử nghiệm tải sớm](minh-chung/thu-tai-som.json) được giữ riêng với số đo chính.
- `load.mjs` dùng 100 phiên trong 35 phòng trong 600 giây, tải ván và đọc lại từng ghế qua API. `--mixed` dùng 10 thành viên và 90 khách. Bỏ cờ để dùng toàn khách. `--smoke` là lượt kiểm tra ngắn 25 giây với 6 phòng. Mỗi ghế đợi tín hiệu đúng ván với hạn 4,5 giây. Lúc thay vé, gắn bộ nhận trước khi kết nối và giữ kết nối cũ cho đến khi lượt đang đo đã nhận tín hiệu. Chỉ lần nhận đầu tiên được tính. Xem nhật ký thay kết nối `renewalLog`, JSON và CSV tại `output/load`.
- Khi phép đo thành công, chạy `verify_load.py` trước khi dừng QA. Chương trình chỉ đọc sự kiện MySQL trong khoảng đo, so ván, thứ tự và loại hành động với từng dòng CSV, đếm mã lệnh riêng biệt và tạo `mysql.json` cạnh tệp CSV. [Kết quả đối soát đợt trước](minh-chung/doi-soat-tai.json) không chứa mã lệnh hay dữ liệu phiên. Lệnh `evidence.py` có thể tính lại hai mã băm từ CSV khi không có cơ sở dữ liệu QA.
- Bộ đo giữ nguyên từng lần gửi, không thử lại khi gặp lỗi mạng. Trường `testLoop` cho biết độ trễ của vòng lặp trên máy phát tải, không trừ khỏi số đo. `availableMiB` là dung lượng bộ nhớ trống cùng lúc lấy từng mẫu. `signalErrors` phân biệt thiếu tín hiệu, nhận quá hạn và sai trạng thái kết thúc. [Biên bản 13 lỗi kiểm tra tín hiệu](minh-chung/lan-tin-hieu.json) cùng [1.066 lệnh đã lưu](minh-chung/doi-soat-tin-hieu.csv) được lập trước khi tách nguyên nhân. Thời gian từ khi gửi lệnh đến khi tất cả ghế đọc lại thành công nằm trong cột `allReadMs`. Nếu mất kết nối khi đọc, cần phân biệt lệnh đã được máy chủ ghi nhận với phần xác nhận đọc. [Biên bản đối soát](minh-chung/lan-doc.json) và [5.213 lệnh đã lưu](minh-chung/doi-soat-lenh.csv) ghi lại một lần như vậy.
- Giao diện thử lại tối đa một lần khi bị gián đoạn ở thao tác đọc phòng, kết quả hoặc phát lại. Hai lần đọc dùng chung hạn 16 giây. Giao diện không tự gửi lại nước đi khi mất mạng. Bộ thử `resilience.py` kiểm tra cả số lần gọi khi bị từ chối quyền.
- Bộ đo không chạy đồng thời 100 trình duyệt đồ họa. Nó dùng 100 phiên HTTP và Socket.IO tách biệt trên cùng máy. Tốc độ tải trang được đo riêng. Xem [kiểm chứng lần 5](Kiem-chung.html), [kiểm thử sáu trò lần 4](Sau-tro.html), [rà soát lần 3](Ra-soat.html) và [báo cáo đợt trước](Bao-cao.html) để biết các số thực đo và giới hạn.

### Thử lại gói bàn giao

Tại thư mục đã giải nén và cài phụ thuộc, dùng hồ sơ `trial` trên máy mà cả ba cổng thử đang trống. Cần Chrome, Edge và Python có Playwright. Không dùng tài khoản cá nhân. Bộ thử đọc thư trong thư mục thử để đăng ký, xác thực email, khôi phục mật khẩu, chơi bằng mã phòng giữa hai trình duyệt, xem lịch sử, mở quản trị và thử mức Cao thủ Cờ vua. Mật khẩu và liên kết xác nhận không nằm trong báo cáo kết quả.

```powershell
powershell.exe -NoProfile -File bin/site.ps1 -ProfileName trial -Action start
python -X utf8 tests/installation.py trial
powershell.exe -NoProfile -File bin/site.ps1 -ProfileName trial -Action restart
powershell.exe -NoProfile -File bin/site.ps1 -ProfileName trial -Action stop
```

Không chạy hồ sơ `trial` ở hai thư mục cùng lúc. Kết quả ghi tại `output/installation/trial.json`. Lệnh `tests/installation.py` từ chối hồ sơ `site` để tránh thêm tài khoản vào bản trình diễn.

### Đối chiếu và kết xuất báo cáo

[Kiểm chứng lần 5](Kiem-chung.html) lưu dữ liệu trong `docs/kiem-chung`. Từ thư mục ứng dụng, chạy `python -X utf8 tests/verify_round5.py` để đối chiếu ngoại tuyến mã triển khai, các ván, đồng bộ nhiều thẻ, CSV và số liệu hiệu năng. Chạy `python -X utf8 tests/evidence.py --manuals` nếu cần dựng lại hướng dẫn, API, vận hành và báo cáo lần 5 từ bản Markdown. Lệnh này cần gói Markdown và giữ nguyên các báo cáo cũ.

[Kiểm thử sáu trò](Sau-tro.html) dùng dữ liệu đã lưu trong `docs/sau-tro`. Từ thư mục ứng dụng, chạy `python -X utf8 tests/verify_six.py` để kiểm tra từng cặp ván, kết quả theo ghế, độ tương phản, phân vị và mã băm các lệnh. Có thể chạy khi đã tắt máy chủ. `python -X utf8 tests/documents.py` mở cả chín trang tài liệu ở bảy cỡ màn hình. `python -X utf8 tests/documents.py --spec` in riêng bảng đối chiếu 27 yêu cầu mới nhất vào `output/pdf/Nhom-5-Ban-Hoi-Doi-chieu.pdf`. `python -X utf8 tests/print_six.py` kết xuất báo cáo lần 4 bằng Chrome. Nếu có tệp `Truc-tuyen.json` trong thư mục gốc của gói bàn giao, bộ in đối chiếu thêm bằng chứng kiểm tra qua Internet.

Lệnh đối chứng đổi ghế và cách chọn hạt giống có ở cuối [báo cáo sáu trò](Sau-tro.html). Khi hồ sơ QA đang trống, chạy `node tests/bot_tables.mjs` để thử 12 bàn máy và một bàn hai người cùng lúc. Dùng `node tests/islands.mjs --timer` để kiểm tra riêng hai bàn mới lúc hết giờ.

[Bản rà soát ngày 18/12/2026](Ra-soat.html) dùng các tệp trong `docs/ra-soat`. Chạy `python -X utf8 tests/audit.py` để đối chiếu số liệu ngoại tuyến, thêm `--html` để dựng trang. Chạy `python -X utf8 tests/documents.py --audit` để kiểm tra tài liệu và in riêng báo cáo này.

Để kiểm tra bộ số liệu đợt trước mà không chạy lại máy chủ, dùng Python 3.11 và gói Markdown đã nêu trên. Lệnh thứ nhất đọc `docs/minh-chung`, đối chiếu CSV, JSON, JSONL rồi dựng lại sáu tệp HTML. Lệnh thứ hai kiểm tra liên kết, bố cục và kết xuất ba bản A4 (kiểm thử đợt trước, đối chiếu và rà soát) vào `output/pdf` bằng Chrome qua Playwright.

```powershell
python -X utf8 tests/evidence.py
python -X utf8 tests/documents.py --pdf
```

Cờ `--collect` của `tests/evidence.py` chỉ dành cho bộ minh chứng bốn trò cũ. Giữ nguyên thư mục lưu trữ khi đo lại sáu trò. Kết quả chạy lại ở `output`, có thể so với các tệp đã nộp trong `docs/sau-tro`. Giữ lại bản nộp ban đầu để so sánh. Các lệnh đối chiếu cần bật kiểm tra `assert` mặc định của Python.

## Triển khai có tên miền sau này

Đây là hướng dẫn cho máy chủ riêng khi nhóm cho phép triển khai. Mặc định các cổng của ứng dụng chỉ nhận yêu cầu cục bộ. Cổng chia sẻ có bộ lọc riêng. Không công khai trực tiếp Apache hoặc MySQL của máy trình diễn.

1. Chuẩn bị máy chủ web với PHP tương thích mã nguồn, các phần mở rộng trong `bin/runtime.php`, MySQL 8, Node.js, Composer và npm. Chọn bản vá đang được hỗ trợ và chạy lại bộ kiểm thử trên môi trường thử nghiệm biệt lập. Tạo thư mục cấu hình riêng ngoài `public`, đặt `BANHOI_DATA` trỏ tới đó cho PHP web và cả ba tiến trình nền.
2. Dùng `composer install --no-dev --prefer-dist --no-plugins --no-scripts --optimize-autoloader`, `npm ci --ignore-scripts` và `npm run assets`. Chỉ cấu hình máy chủ web phục vụ `public`. Chặn việc công khai cấu hình, nhật ký, thư, tệp SQL và mã máy chủ. Bật HTTPS và các tiêu đề bảo vệ tương đương `bin/local.php`.
3. Tạo schema MySQL mới với `utf8mb4`. Tài khoản ứng dụng chỉ cần đọc, thêm, sửa và xóa trong schema. Chuẩn bị thông tin tài khoản nâng cấp riêng cho `DB_OWNER_USER` và `DB_OWNER_PASSWORD` bằng nơi giữ bí mật của hệ thống. Không cấp các biến quản trị cho dịch vụ đang chạy.
4. Lấy `config.example.json` làm mẫu cho `BANHOI_DATA/config.json`. Đặt `db` cho schema riêng, `secret` bằng chuỗi ngẫu nhiên mạnh có ít nhất 48 ký tự, `url` và `originSocket` bằng URL HTTPS công khai không có dấu gạch chéo cuối. Đặt `relayOrigin` bằng `http://127.0.0.1:8786` để PHP gửi sự kiện tới Node tại chỗ. Khi đã có cấu hình, chạy `php bin/migrate.php` một lần từ môi trường cài đặt có tài khoản nâng cấp. Không dùng `site.ps1` để ghi đè cấu hình của máy chủ này.
5. Đặt reverse proxy cho đường dẫn `/socket.io/` tới địa chỉ nội bộ ở trên. Chuyển tiếp WebSocket Upgrade và giữ Origin. Không chuyển tiếp công khai `/events`. Chỉ cho phép kết nối nội bộ tới MySQL và cổng trực tiếp của Node. Khởi chạy và giám sát một bản `node bin/realtime.mjs`, một `php bin/worker.php` và một `php bin/mail.php`. Bản hiện tại dùng một tiến trình Socket.IO, chưa thiết kế chia phòng qua nhiều máy chủ.
6. Giữ `mail.mode` ở `preview` cho tới khi được duyệt gửi thư thật. Sau đó mới cấu hình SMTP với `host, port, username, password, from, encryption`, xác minh miền và thử với hộp thư được phép. Chọn `tls` hoặc `ssl` theo dịch vụ. Không giao khóa, thư mẫu có mã còn hiệu lực hay thông tin đăng nhập cho trình duyệt.
7. Kiểm tra sao lưu và phục hồi, xác nhận thiết lập thư và OAuth, kiểm thử phân quyền, tải, trình duyệt thật, đồng hồ và kết nối lại qua tên miền. Phép đo cục bộ không bảo đảm thời gian phản hồi ở mạng Internet. Khi có lỗi nâng cấp, dùng bản sao dữ liệu tương ứng với bản mã trước đó để phục hồi trong môi trường riêng.
