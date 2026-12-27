# Sảnh Bàn Hội

## Mở và dùng thử

Chạy [Mo-Ban-Hoi.cmd](../Mo-Ban-Hoi.cmd) như bình thường, rồi mở [trang chủ](http://127.0.0.1:8785/). Trong giờ trình bày, có thể thử bốn thao tác sau.

1. Di chuột qua bàn cờ, chạm vào gấu để gấu vẫy tay, rồi cuộn chậm. Trên màn hình rộng từ 696 điểm ảnh CSS, nếu nút ở trong tầm của cảnh, viên xúc xắc lăn tới nút **Ngẫu nhiên**. Trên điện thoại hẹp, góc máy xoay trong khung hình đầu trang.
2. Bấm nút xúc xắc hai lần, đóng hộp chọn sau lần đầu. Khi còn ít nhất hai trò, lần sau sẽ đề xuất một trò khác. Nút chỉ mở lựa chọn. Ván mới bắt đầu khi người chơi xác nhận.
3. Chọn một trò trong **Phòng đang chờ**. Nếu chưa có bàn, nút **Chơi với máy** giữ đúng trò vừa lọc. Khách có thể **Ghép nhanh**, thành viên có thể **Tạo phòng** theo ý mình.
4. Mở bằng hai trình duyệt để thử nhập mã phòng và trò chuyện. Địa chỉ 127.0.0.1 chỉ dùng trên máy chủ. Việc chia sẻ từ xa vẫn theo [hướng dẫn vận hành](Van-hanh.html).

## Thành phần

| Tệp | Vai trò |
| --- | --- |
| [public/index.php](../public/index.php) | Tính phiên bản theo nội dung tệp. Chỉ đưa sảnh mới vào trang khi có đủ tài nguyên và cổng chia sẻ hỗ trợ. |
| [public/assets/landing.js](../public/assets/landing.js) và [landing.css](../public/assets/landing.css) | Lời mời, kệ trò, nút ngẫu nhiên, cuộn, bố cục và quản lý vòng đời cảnh. |
| [web/tableau.js](../web/tableau.js), [panda.js](../web/panda.js), [pieces.js](../web/pieces.js) | Góc máy, chuyển động, gấu, quân cờ, bài và xúc xắc 3D. |
| [web/stage.js](../web/stage.js), [studio.js](../web/studio.js), [craft.js](../web/craft.js) | WebGL, ánh sáng, vật liệu, khôi phục ngữ cảnh và thu hồi tài nguyên. |
| [art](../art/) | Mã dựng 10 ảnh WebP tĩnh gồm ảnh thay thế đầu trang, 7 bìa và 2 hình cho danh sách trống. |

Trên trình duyệt hỗ trợ Worker và OffscreenCanvas, cảnh được dựng trên luồng riêng. Với trình duyệt thiếu các khả năng đó, cảnh chạy trên luồng giao diện. Khi hình nằm ngoài màn hình, thẻ trình duyệt bị ẩn hoặc hộp thoại mở, sảnh ngừng yêu cầu thêm khung hình. Trang vẫn nhận thao tác trong lúc tải cảnh và khi thiếu WebGL 2.

Khi người dùng bật giảm chuyển động, trình duyệt báo tiết kiệm dữ liệu hoặc mạng 2G, trang dùng ảnh tĩnh. Việc chọn trò, nhập phòng, lọc và đấu máy hoạt động độc lập với cảnh. Thẻ trò, số người, đánh giá và phòng lấy từ ứng dụng. PHP và MySQL tiếp tục xử lý luật và dữ liệu ván, Socket.IO báo thay đổi cho các máy.

## Dựng lại khi sửa mã

Trình cài Windows đã làm các bước cần thiết. Khi phát triển trên một thư mục mới có Node.js 20 trở lên, chạy từ thư mục chứa `package.json`.

```powershell
npm.cmd ci --ignore-scripts --no-audit --no-fund
node bin/assets.mjs
```

Lệnh thứ hai đóng gói Three.js, kèm nội dung giấy phép, vào `public/lib/tableau.js`. Chạy `node bin/studio.mjs` nếu chỉ sửa cảnh. Khi thêm biểu tượng vào mã giao diện, chạy lại `node bin/assets.mjs`. Không cần CDN.

Đã có sẵn 9 ảnh dưới `public/assets`. Chỉ khi cần dựng lại, cài Python có Playwright và Chrome, sau đó xuất thử vào thư mục riêng.

```powershell
python -X utf8 art/render.py output/anh-sanh
```

Có thể so sánh ảnh trước khi thay bản đang dùng. Kết quả có thể khác vài điểm ảnh theo trình điều khiển đồ họa.

## Kiểm tra riêng

Các bài dưới đây cần hồ sơ thử của dự án và trình duyệt tương ứng đã cài. Bài hai người cần hồ sơ trial trống phòng cờ vua đang chờ và sẽ tự đóng bàn thử. Bài cổng chia sẻ dùng QA trên máy nội bộ.

```powershell
python -X utf8 tests/landing.py trial chrome
python -X utf8 tests/landing.py trial webkit
python -X utf8 tests/landing_room.py trial
node tests/gateway.mjs
python -X utf8 tests/cache.py
```

Các hồ sơ đối chiếu lần 5, 6 và 7 khóa mã nguồn theo phiên bản đã kiểm tra. Dùng bản lưu tương ứng khi kiểm tra lại hồ sơ lịch sử. Kết quả Safari trên thiết bị thật của phiên bản cũ chỉ áp dụng cho phiên bản đó.
