# Safari trên iPhone khi tải lại bàn

**Nhóm 5 · Bàn Hội · Lần 7 · 20/12/2026.** Hai ván khách cuối trên iPhone trở lại đúng bàn sau khi tải lại. Máy đi đúng một lượt trong từng ván. Không có lượt đọc muộn hoặc lỗi console trong hai ván này.

[Hồ sơ Safari](safari/iphone.json) · [Mã băm](safari/phien-ban.json) · [Bài thử bản nộp](safari/ban-cuoi.json) · [WebKit lần 6](WebKit.html)

## Điều xảy ra trên điện thoại

Thiết bị chạy iOS 27.2.1. Safari mở qua HTTPS trong phiên tự động riêng, ở kích thước 375 × 679 điểm ảnh CSS. Bộ thử bấm phần tử bằng JavaScript, giữ yêu cầu lấy trang trong một số lần tải rồi cho chạy tiếp. Tín hiệu lượt máy đến từ WebSocket thật. Bộ thử không giả lập kết quả ván.

| Bài thử ở hai ván cuối | Cờ vua | Đảo Ngọc |
|---|---:|---:|
| Tải lại thành công | 5 | 4 |
| Hủy tải và ở lại bàn | 1 | 1 |
| Lượt đọc phát ra khi trang đang rời đi | 0 | 0 |
| Máy trả lời sau khi bắt đầu tải | 1.041 ms | 941 ms |
| Trang cũ được ẩn sau khi bắt đầu tải | 2.700 ms | 2.717 ms |
| Thời gian từ hủy tải đến lần đọc lại phòng | 47 ms | 24 ms |

Sau lượt máy, cả hai bàn cùng ở phiên bản 2 và đến lượt người chơi. Đảo Ngọc hiển thị “Cất 2 điểm”. Các lần đo đều không tràn ngang. Mỗi ván có đúng hai lần gửi lệnh từ khách gồm chơi và đầu hàng. Cơ sở dữ liệu xác nhận cả 5 ván khách trong đợt thử đều kết thúc, phòng đã đóng, không tính Elo. Lịch sử khách vẫn còn.

## Ba trường hợp cần xử lý

1. **Tải lại từ trang.** Safari iPhone có thể phát `navigate` rồi đến `pagehide`, bỏ qua `beforeunload`. Trên bản lần 6, một ván Cờ vua có 8 lỗi console về quyền truy cập khi tài liệu cũ gọi API. Có 7 lần đọc `room` và 1 lần đọc `pulse`. Không có ngoại lệ toàn trang hay Promise bị từ chối ngoài ý muốn.
2. **Tải lại từ trình duyệt.** Lệnh tải lại của WebDriver có thể bỏ qua cả hai tín hiệu sớm. Bộ đếm và WebSocket vẫn chạy khi trang ngừng vẽ. Với ba lượt đọc có chủ đích trên trang chủ, bản trung gian gửi cả ba và đều thất bại. Sau sửa, Safari chặn cả ba khi rời trang. Khi hủy tải, cả ba nhận đủ sáu trò.
3. **Thiếu lý do hủy.** Trên WebKit 17.4 ở Windows, một thông báo lỗi xuất hiện khi đọc tên lỗi từ giá trị rỗng. Bài thử ép thiếu lý do đã tái hiện giá trị rỗng. Ứng dụng nay tạo `AbortError` dự phòng cho lượt đọc đang chờ và lượt đọc mới khi tín hiệu đã bị hủy.

Tệp phục vụ người chơi duy nhất thay đổi so với lần 6 là `public/assets/ui.js`. Ứng dụng tạm dừng các lượt đọc khi đổi tài liệu, giữ chuyển trang bằng dấu # và tải tệp. Với WebKit cảm ứng đang hiển thị, mỗi lượt đọc đợi hai khung hình rồi kiểm tra lại tín hiệu. Nếu hủy tải, trang tiếp tục đồng bộ. Các lệnh ghi không bị tự động gửi lại. Máy chủ giữ nguyên chính sách truy cập.

## Phạm vi và giới hạn

Bản thử trên iPhone dùng ui.js 4fffdb97be6f7180. Bản nộp 8be8fdc62ab3e078 bổ sung cách xử lý lý do hủy rỗng trên WebKit 17.4. Phần bổ sung đã được kiểm trên Windows và chưa được chạy lại trên iPhone.

- Nhật ký lần 5 chỉ lưu hai chữ “Error”. Các lỗi tái hiện phù hợp với thời điểm rời trang, nhưng dữ liệu cũ không đủ để truy từng lỗi ban đầu.
- Trong phép thử tải lại từ trình duyệt ở Cờ vua, công cụ gắn sau khi đồng hồ đầu tiên đã khởi động. Hai lượt đọc thử bị chặn đúng, nhưng thiếu dấu nhịp nên bộ thử đánh trượt bước này. Lần đo lại trên trang chủ và Đảo Ngọc có đủ dấu nhịp. Một lần đo bổ sung trên trang chủ trượt điều kiện tổng hợp trước khi lưu chi tiết. Lần chạy lại ghi được đầy đủ và đạt.
- Một lần hủy ở bản trung gian không có tín hiệu bù vì chưa ghi nhận lượt đọc bị chặn. Hai ván cuối đã chủ động tạo lượt đọc trong khoảng đó và kiểm tra khôi phục thành công.
- Thao tác trên iPhone được tự động hóa. Chưa thử chạm tay, nút tải lại bằng tay, mạng di động riêng, các phiên bản iOS khác hay tất cả trò trên thiết bị thật.

## Đối chiếu bản nộp trên Windows

Bản nộp hoàn tất 54 lượt chạy trên WebKit 17.4, WebKit 27.2 và Chrome 159. Có 84 ván trong cơ sở dữ liệu thử riêng. Bộ thử kiểm tra 24 tình huống mất phản hồi hoặc biên nhận, 15 lượt thử hủy tải và quay lại, cùng 18 ván cảm ứng mô phỏng trên sáu trò. Các nhóm này có thể dùng chung một ván.

Trong đợt trước bản vá cuối, hai bài thử dừng do Playwright báo yêu cầu trước khi hàm giữ yêu cầu chạy. Bộ thử đã đợi đúng yêu cầu khởi động. Một lượt khác hiện thông báo khi hủy tải trong lúc đối thủ đi. Nhóm đã tái hiện để sửa trường hợp thiếu lý do hủy. Xem [đối chứng](safari/kiem-tra.json) và [các bước kiểm tra bổ sung](safari/bo-sung.json).

## Thử lại

Sau khi giải nén, mở thư mục BanHoi. Ba lệnh sau chỉ kiểm tra các hồ sơ đã lưu và mã băm. Chúng không kết nối điện thoại hoặc tạo ván.

```
python -X utf8 tests/verify_safari.py
python -X utf8 tests/verify_webkit.py
python -X utf8 tests/verify_round5.py
```

Để chạy trình duyệt trên máy thử, làm theo [hướng dẫn vận hành](Van-hanh.html), chọn hồ sơ QA trên cổng 8795 và cài Playwright. Các lệnh này có thể tạo ván trong dữ liệu QA. Đổi webkit thành chrome để đối chứng.

```
python -X utf8 tests/navigation_mobile.py qa webkit
python -X utf8 tests/navigation_render.py qa webkit
python -X utf8 tests/navigation_abort.py qa webkit
python -X utf8 tests/navigation_poll.py qa webkit
python -X utf8 tests/navigation_island.py qa webkit
python -X utf8 tests/navigation_return.py webkit
python -X utf8 tests/navigation_receipt.py qa webkit
```

Để thử thủ công trên Safari, mở một phiên riêng tư, chọn Cờ vua và Chơi với máy. Đi tốt từ e2 đến e4 rồi tải lại ngay. Kiểm tra mã bàn, lượt quân và lịch sử. Với Đảo Ngọc, chọn Bãi Cạn, tải lại và kiểm tra nút Cất 2 điểm khi máy đã đi. Thử hủy tải giữa chừng rồi kiểm tra bàn tiếp tục cập nhật. Kết thúc và đóng phòng thử.
