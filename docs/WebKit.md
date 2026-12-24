# WebKit khi tải lại bàn

**Lần 6 · 20/12/2026.** Bản sửa chặn lượt đọc muộn từ trang cũ. Ba kịch bản cố tình tạo va chạm trên WebKit 17.4 đã giảm từ 32 lỗi trang xuống 0. Cả 144 ván kiểm tra cảm ứng đều giữ đúng bàn và tin nhắn sau khi tải lại.

[Tổng hợp lần 6](webkit/tong-hop.json) · [Mã băm trước và sau](webkit/phien-ban.json) · [Hồ sơ lần 5](Kiem-chung.html) · [Hướng dẫn chạy](Van-hanh.html)

## Hai lỗi được ghi ở lần 5

Nhật ký cũ chỉ còn `AssertionError: ['Error', 'Error']`. Bộ thử khi đó chỉ lưu tên lớp ngoại lệ. Cả sáu trò đã hoàn tất thao tác trước khi bộ thử báo lỗi. Không thể suy ra chính xác trò, hàm hoặc hai thời điểm ban đầu từ hai tên này.

Trên bản sao giải nén từ lần 5, một lỗi tự xuất hiện khi tải lại Đảo Ngọc trong đợt 54 ván. Tín hiệu `match` tới sau thao tác tải lại 52,61 ms. WebKit báo lỗi ở `syncTable` khi đọc `room` sau 54,39 ms. Khi canh nhịp đọc bàn ở Cờ vua, nhóm tái hiện tiếp ba cặp `pulse` và `room`. [Xem dấu thời gian đã lược bỏ dữ liệu riêng](webkit/truy-vet.json).

| Tính từ lúc bắt đầu tải lại | Sự kiện trong một lần tái hiện |
| --- | --- |
| 0,00 ms | Trình duyệt phát `beforeunload`. |
| 9,14 ms | Bộ hẹn giờ của trang cũ tới nhịp đồng bộ. |
| 9,62 ms | Đọc trạng thái người chơi qua `pulse` gây lỗi. |
| 10,21 ms | Đọc bàn qua `room` gây lỗi tiếp theo. |
| 11,75 ms | Trình duyệt mới phát `pagehide`. |

Thông báo của WebKit có cụm `due to access control checks`. Các yêu cầu dùng cùng địa chỉ gốc và trả HTTP 200 khi ở lại bàn. Điểm chung của 32 lỗi trong ba kịch bản dưới đây là lệnh `fetch` tại dòng 108 của `ui.js` lần 5, trong khi trang đang rời đi. Bộ hẹn giờ, kết nối Socket.IO và lần đọc lại sau 100 ms đều có thể dẫn tới dòng này.

## So cùng kịch bản trước và sau

Các số trong bảng đếm sự kiện `pageerror`. Bài thử cố ý giữ yêu cầu lấy trang kế tiếp hoặc ngắt phản hồi để tạo đúng thời điểm. Không dùng tổng 32 để ước tính tần suất lỗi khi chơi bình thường.

| Kịch bản | WebKit 17.4 cũ | WebKit 17.4 mới | WebKit 27.2 mới | Chrome 159 cũ và mới |
| --- | --- | --- | --- | --- |
| Cờ vua, 3 lần trùng nhịp đọc và 1 lần trùng lượt máy | 10 | 0 | 0 | 0 / 0 |
| Đảo Ngọc, 3 ván có tín hiệu máy giữa lúc rời và ẩn trang | 12 | 0 | 0 | 0 / 0 |
| 4 trường hợp mất phản hồi hoặc mất biên nhận nước đi | 10 | 0 | 0 | 0 / 0 |

Ở bài biên nhận, bản cũ còn cảnh báo sai hai lần trên WebKit 17.4 và một lần trên Chrome dù PHP đã lưu nước đi. Bản sửa luôn đọc được một phản hồi biên nhận cho từng trường hợp. Nếu lệnh chưa tới máy chủ, bàn giữ nguyên lượt và báo cho người chơi kiểm tra trước khi tự đi lại. Nếu đã lưu, bàn cập nhật đúng lượt. Mỗi ván thử biên nhận có đúng ba sự kiện trong lịch sử.

[Nhật ký trên mã gốc](webkit/nguyen-ban.json) · [Các lỗi phát hiện trong lúc sửa](webkit/trung-gian.json) · [36 lượt thử sau sửa](webkit/dieu-huong.json)

## Hai tệp đã thay đổi trong phần triển khai

- **ui.js** gắn lượt đọc vào vòng đời trang, dừng cả thao tác đang chờ và kiểm tra trước khi thử lại. Khi người chơi hủy tải, trang đọc lại phần bị ngắt. Ứng dụng hỏi biên nhận bằng đúng mã nước đi trước đó. Không tự phát lại lệnh chơi vì mất phản hồi.
- **app.js** khôi phục màn hình khi người chơi vẫn ở đúng bàn. Nếu phiên vừa được gia hạn, trang đọc trạng thái mới. Nếu bàn đã trở về phòng chờ trong khi tổng kết còn đang tải, thông báo kết quả được mở đúng một lần.

Không đổi luật chơi, PHP, dữ liệu hoặc chính sách truy cập. Trình duyệt nhận đường dẫn tệp JavaScript mới theo mã băm. Bài thử ghi lỗi vào tệp trước khi dừng, chỉ giữ bước thử, trò, thời gian, loại lỗi, tên API và vị trí mã đã cho phép. Không lưu tham số, địa chỉ đầy đủ hay nội dung trò chuyện trong báo cáo lỗi.

## Kiểm tra sau sửa

**Điều hướng.** Tổng cộng 36 lượt, 147 bước được ghi nhận. Các trường hợp gồm đổi ý khi tải trang, giữ bản nháp, nhận nước đối thủ, chờ đọc lại 100 ms, mất biên nhận, gia hạn phiên, nhận kết quả và tiếp tục chơi. Cả 9 lần bấm Quay lại thực tế đều tải tài liệu mới. Việc khôi phục trang còn trong bộ nhớ được mô phỏng riêng bằng `pagehide` và `pageshow` với `persisted=true`.

**Cảm ứng.** Mỗi vòng gồm Cờ vua, Sắc màu, Cờ cá ngựa, Phố hội, Cầu Mây và Đảo Ngọc. Kiểm tra thao tác chạm, gửi tin, đổi chiều màn hình, đi nước, tải lại, đầu hàng, xem kết quả và đóng phòng. Đây là các ván kiểm tra luồng, kết thúc chủ động. Đã đo 720 lần ở năm kích thước từ 320 × 568 đến 800 × 360. Thử trên Windows bằng Playwright mô phỏng thiết bị cảm ứng. Chưa thử trên iPhone thật hoặc Safari trên macOS.

| Trình duyệt | Vòng | Ván | Lần chạm | Lỗi trang |
| --- | --- | --- | --- | --- |
| WebKit 17.4 | 12 | 72 | 924 | 0 |
| WebKit 27.2 | 6 | 36 | 462 | 0 |
| Chrome 159 | 6 | 36 | 462 | 0 |
| Tổng | 24 | 144 | 1.848 | 0 |

**Tải liên tục.** WebKit 17.4 qua 100 lần tải nhanh và 20 lần canh sát nhịp đọc. Bảy lần bộ đếm thực sự chạy giữa `beforeunload` và `pagehide`. Không có lượt đọc mới trong khoảng này. WebKit hủy 38 yêu cầu đọc đang chạy khi tài liệu cũ rời đi. Hai lượt riêng giữ trang kế tiếp 2,45 giây để kiểm tra việc tiếp tục tải hoặc hủy tải. Khi hủy, lượt đọc trở lại sau khi trang được vẽ tiếp.

**Mạng và bố cục.** 15 lượt kiểm tra trên WebKit 17.4 và Chrome. Kiểm 384 tổ hợp từ 10 trang, 6 bàn và 12 chiều rộng, cùng tình huống mất mạng, mở ba thẻ, trở lại bàn, xem lại ván cũ và dùng bộ nhớ đệm. Khi tắt riêng kênh Socket.IO trên máy thử, bàn vẫn nhận nước, tin nhắn và kết quả qua HTTP. Thời gian dài nhất trong sáu phép đo này là 1.540 ms.

**Đối chiếu MySQL.** Bắt đầu với hồ sơ trống. Sau toàn bộ đợt kiểm tra, máy chủ lưu 225 ván và 690 sự kiện. Không có mã lệnh trùng trong một ván, khoảng trống thứ tự, kết quả bị thiếu, phòng chưa đóng hay ghế còn treo. Các ván cảm ứng nằm trong tổng này.

[Thao tác từng ván](webkit/cam-ung.json) · [Tải liên tục](webkit/tai-lai.json) · [Mạng và bố cục](webkit/ket-noi.json) · [Đối chiếu dữ liệu](webkit/du-lieu.json)

## Cách kiểm lại

Trong thư mục BanHoi, dùng Python 3.11 trở lên để đối chiếu ngoại tuyến. Hai lệnh chỉ kiểm hồ sơ đã lưu và mã nguồn, không mở máy chủ. Tổng cộng 73 tệp triển khai được đối chiếu theo mốc lần 5 cùng bản thay đổi được ghi riêng cho đúng hai tệp. Kết quả thử tải 100 phiên và các ván đấu máy ở lần 5 vẫn thuộc lần 5.

```text
python -X utf8 tests/verify_webkit.py
python -X utf8 tests/verify_round5.py
```

Để chạy lại bằng trình duyệt, chuẩn bị [hồ sơ thử QA](Van-hanh.html) trống, có Python Playwright, WebKit và Chrome. Đợt này dùng Playwright 1.40.0 với WebKit 17.4 và Chrome, và môi trường riêng Playwright 1.65.0 với WebKit 27.2. Chạy lần lượt để hai bài ghép nhanh không vào nhầm cùng phòng thử.

```text
powershell.exe -NoProfile -File bin/site.ps1 -ProfileName qa -Action start
python -X utf8 tests/navigation_poll.py qa webkit 3
python -X utf8 tests/navigation_island.py qa webkit 3
python -X utf8 tests/navigation_receipt.py qa webkit
python -X utf8 tests/navigation_retry.py qa webkit
python -X utf8 tests/navigation_session.py qa webkit
python -X utf8 tests/navigation_finish.py webkit
python -X utf8 tests/navigation_return.py webkit
python -X utf8 tests/touch.py qa webkit
```

Thay `webkit` bằng `chrome` để đối chứng. Mỗi lệnh ghi kết quả mới vào `output/playwright`. Khi cần xem lại lỗi cũ, dùng một bản giải nén riêng của lần 5 trên hồ sơ `trial`. Chép chín tệp kiểm tra được liệt kê trong [phien-ban.json](webkit/phien-ban.json) sang thư mục tests của bản thử đó, giữ nguyên mã web. Chạy ba bài đầu với `trial` thay cho `qa`. Trên mã cũ, lỗi làm bài kiểm tra dừng sau khi đã ghi nhật ký. Số lỗi có thể khác khi thay đổi thời điểm hoặc phiên bản trình duyệt.
