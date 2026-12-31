# Hướng dẫn chơi Bàn Hội

Mở **Mo-Ban-Hoi.cmd** trong thư mục gốc. Trình duyệt sẽ mở [trang chủ](http://127.0.0.1:8785/). Các liên kết bên dưới dùng địa chỉ cục bộ trên máy đã bật máy chủ.

## Thử ngay một ván

- **Chơi một mình.** Trong thẻ trò chơi, chọn **Chơi ngay** → **Chơi với máy**, đặt tổng số người và **Độ khó máy** rồi chọn **Tiếp tục**. Mặc định là **Cao thủ**. Khi muốn làm quen, chọn **Tập chơi**. Máy thường cần khoảng một đến vài giây mỗi nước. Tên khách có hiệu lực tối đa 24 giờ. Có thể đăng ký từ trình đơn ảnh đại diện của khách để giữ cùng định danh và ghế.
- **Tìm người cùng chơi.** Chọn **Ghép nhanh** để tìm bàn công khai cùng trò, số ghế, giới hạn lượt và luật mặc định. Khi chưa có bàn phù hợp, người đầu tiên là chủ phòng. Chủ chọn **Thêm máy** ngay tại ghế muốn dành cho máy. Khi có ít nhất hai người và tất cả ghế đã có người đều sẵn sàng, chủ bấm **Bắt đầu**.
- **Tìm đủ ghế.** Trong **Tìm phòng**, gõ tên bàn, tên trò có dấu hoặc mã sáu số. **Sức chứa** tính cả chủ phòng. **Chỗ trống** chỉ tìm bàn đang chờ có đúng số ghế còn lại. Bàn có một người trong ba ghế hiện khi chọn hai chỗ trống.
- **Chơi riêng.** Đăng ký thành viên rồi chọn [Tìm phòng](http://127.0.0.1:8785/#rooms) → **Tạo phòng**. Tên và mã phòng giúp tìm bàn. Mã bảo vệ là dãy sáu chữ số riêng, giữ được số 0 ở đầu. Chọn quyền khán giả, thời gian và luật. Chủ sửa cài đặt thì người khác phải sẵn sàng lại.
- **Mời bạn.** Nhấn **Mời bạn** để gửi đến bạn bè hoặc tạo liên kết riêng. Mỗi vé sử dụng một lần trong 15 phút. Vé đích danh cần đúng người nhận. Vào bằng mã phòng riêng vẫn cần mã bảo vệ. Chia sẻ mạng xã hội bị vô hiệu hóa khi chạy cục bộ.
- **Mời xem.** Khi bàn đủ ghế hoặc đang chơi và cho phép khán giả, nút **Mời xem** tạo vé chỉ dành cho người xem. Vé vẫn chỉ dùng để xem khi có người vừa rời ghế. Nếu bạn mở hộp mời người chơi rồi ghế cuối bị lấp, trang sẽ báo hết chỗ. Hãy đóng hộp mời và chọn **Mời xem** nếu muốn mời khán giả. Muốn mời người đó vào chơi, đợi đến phòng chờ còn ghế rồi gửi vé mới.
- **Xem và trò chuyện.** Khách và thành viên vào phòng với tùy chọn khán giả khi chủ cho phép. Khán giả được đọc chat, theo dõi và báo cáo, không thể đi quân hoặc nhắn gợi ý. Trên điện thoại dùng **Chat** và **Về bàn** để chuyển nhanh.

### Đấu với máy

- Ở Cờ vua, nếu máy chủ có Stockfish 19, mức **Câu lạc bộ** và **Thi đấu** đặt mục tiêu lần lượt 1.600 và 2.200 Elo. **Cao thủ** dùng sức tối đa trong thời gian mỗi nước. Các con số chỉ là cài đặt của máy. Máy chủ có thể dùng PHP dự phòng khi Stockfish chưa sẵn sàng.
- Trong năm trò còn lại, chọn **Cao thủ** để gặp máy biết tính nước đáp trả, dự báo rủi ro hoặc giữ bài. Máy không nhìn thấy tay bài của bạn và không biết trước kết quả gieo.
- Trình độ hiện trên đầu bàn. Chủ phòng là thành viên có thể đổi độ khó trong **Cài đặt phòng** trước khi bắt đầu ván tiếp theo. Trận có máy không cộng trừ Elo. [Xem kết quả máy đấu đổi bên](Sau-tro.html).

### Hai máy khác nhau

Nếu máy chủ đã cấu hình Tailscale Funnel, dùng `Mo-cho-ban-be.cmd`. Cả hai cùng mở địa chỉ HTTPS có đuôi `:8443/` hiện trên máy chủ. Để chủ động giữ ghế, đăng ký trên trang HTTPS, tạo phòng riêng và gửi mỗi bạn một liên kết. Mời dưới dạng khách bằng **Ghép nhanh** có thể đưa bạn đến một bàn công khai sẵn có. Tài khoản và phòng trên địa chỉ cục bộ thuộc bộ dữ liệu riêng.

Giữ máy chủ có mạng và tránh để máy ngủ. Sau khi chơi xong, kết thúc ván trước khi bấm `Dung-cho-ban-be.cmd`. Xem thêm [hướng dẫn vận hành](Van-hanh.html).

## Kịch bản trình bày trên lớp

| Bước | Thao tác | Dấu hiệu cần nhìn |
| --- | --- | --- |
| 1 | Mở Chrome thường và cửa sổ InPrivate của Edge. Ở Chrome đăng ký một tài khoản. | Hai cửa sổ giữ hai phiên độc lập. Trang chủ có tám trò và số phòng hiện tại. |
| 2 | Tạo bàn Cờ vua, chọn hai người, 60 giây mỗi lượt, cho phép khán giả và đặt mã bảo vệ. Dùng cửa sổ thứ hai nhập mã phòng và mã bảo vệ. | Cả hai thấy cùng số ghế. Trò chuyện hoặc gửi biểu cảm rồi bấm sẵn sàng. |
| 3 | Chủ phòng bấm **Bắt đầu**. Trắng đi f2 → f3, Đen đi e7 → e5, Trắng đi g2 → g4, Đen đi d8 → h4. | Ván kết thúc bằng chiếu hết sau bốn nửa nước. Có thể tải lại giữa ván để chứng minh nước đi nằm ở máy chủ. |
| 4 | Mở **Xem lại**, bấm về đầu rồi tự phát. Đóng bàn sau khi xem. Vào trang chi tiết Cờ vua để đánh giá. | Người từng chơi có thể đánh giá. Kết quả trận thường không thay đổi Elo. |
| 5 | Tạo hai thành viên độc lập. Ở cả hai chọn **Đấu xếp hạng**, cùng trò và số ghế. | Khi đủ người, ván mở tự động. Sau ván xem biến động Elo trong [bảng xếp hạng](http://127.0.0.1:8785/#ranking). |
| 6 | Thử Sắc màu với máy, Cờ cá ngựa và Phố hội. Mở báo cáo ngoại tuyến trong `docs` nếu không đủ giờ chơi hết. | Có ảnh các bàn, kết quả đủ ván, số lượt, thử sức tải và cách đo. |
| 7 | Mở phiên quản trị riêng, xem báo cáo, thống kê và thư chờ. | Dữ liệu phát sinh trong phiên trình diễn mới tách khỏi dữ liệu kiểm thử. Không trình chiếu tệp mật khẩu hoặc thư có mã dùng một lần. |

Mẹo khi không thấy người thứ hai vào phòng — hai thẻ thường dùng chung cookie. Hãy dùng phiên riêng tư hoặc trình duyệt khác. Khi đang có ghế, chọn **Về bàn** rồi rời phòng đó trước khi tìm bàn mới.

## Luật tám trò

Một lượt dùng chung một đồng hồ cho tất cả các bước. Ví dụ, với lượt 30 giây, nếu mất 8 giây để tung xúc xắc ở Phố hội, bạn còn khoảng 22 giây để mua đất, xây, bán và kết thúc lượt. Máy chủ quyết định thời điểm hết giờ. Khi xem lại, thanh trượt đi theo từng thao tác đã ghi.

### Cầu Mây · 2 người

[Bắt đầu tại Cầu Mây](http://127.0.0.1:8785/#game/cau-may) hoặc [in bàn A4](../public/assets/ban-choi.pdf) và dùng bút chì. Chọn cờ số 1 ở A1 hoặc số 2 ở F6 khi chơi trên giấy. Trên mạng, số cờ theo thứ tự ghế và các đảo đặc biệt được đặt ngẫu nhiên thành cặp đối xứng qua tâm.

1. Cờ 1 đi trước. Chọn một đảo trống có điểm, đi ngang hoặc dọc từ bất kỳ cờ nào của mình. Đảo thường cho 1 điểm, đèn vàng cho 4. Đảo gió cho 1 điểm và thêm 1 gió.
2. Bay qua một ô tốn 1 gió, kể cả khi ô giữa có cờ đối thủ. Đích bay có viền đứt và dấu gió. Nếu có cờ của bạn sát đích, máy tự đi miễn phí. Mỗi bên có 1, 2 hoặc 3 gió ban đầu theo cài đặt phòng. Bản in dùng 2.
3. Nếu hai bên sát ô vừa đặt có cờ của mình, bạn nhận thêm 2 điểm mỗi trục vừa nối. Ví dụ, nếu bạn đã chiếm A1 và C1, đặt cờ ở B1 trên đảo thường được 3 điểm. Số trên ô đã cộng thưởng.
4. Sau mỗi 4 cờ mới của cả bàn, ai vừa đặt được đi tiếp nếu còn đường. Hai cờ đầu ở góc không tính. Thử đi B1, E6, C1, D6 để thấy bên thứ hai được thêm lượt. Trên web thanh đổi gió sẽ nhắc trước.
5. Hết đường thì bỏ lượt. Hết giờ máy chọn một nước hợp lệ. Khi cả hai đều hết đường, bên nhiều điểm hơn thắng, bằng điểm thì hòa. Mỗi ván có tối đa 34 nước đặt cờ.

### Đảo Ngọc · 2–6 người

[Mở Đảo Ngọc](http://127.0.0.1:8785/#game/dao-ngoc) hoặc [in trang 2 và cắt thẻ](../public/assets/ban-choi.pdf). Đặt các bãi ở bậc 0. Chọn 6, 9 hoặc 12 vòng. Mỗi người có một lượt mỗi vòng. Chỉ điểm trong kho được tính khi hết ván.

| Bãi lặn | Điểm từ bậc 0 | Nguy cơ ban đầu | Mặt xúc xắc gặp xoáy ban đầu |
| --- | --- | --- | --- |
| Bãi Cạn | 2 | 0% | Không có |
| Rạn Hồng | 4 | 15% | 1–3 |
| Vực Sâu | 7 | 35% | 1–7 |

- **Lặn** ở một bãi. Thành công thì nhận điểm và màu ngọc trên thuyền. Bãi đó tăng 1 bậc cho tất cả người chơi, tối đa 4 bậc. Mỗi bậc cộng 1 điểm và thêm 15 điểm phần trăm nguy cơ, tối đa 80%. Máy chủ gieo xúc xắc 20 mặt. Khi chơi giấy, rút một thẻ rồi trả lại và trộn đều.
- **Gặp xoáy** sẽ mất toàn bộ ngọc trên thuyền và đưa riêng bãi đó về bậc 0. Kho vẫn còn nguyên.
- **Về bến** tốn một lượt, cất điểm trên thuyền vào kho và hạ cả ba bãi một bậc, thấp nhất là 0. Nếu bạn có 8 điểm trên thuyền, về bến sẽ giữ chắc 8 điểm. Lặn tiếp có thể mất cả 8.
- **Đủ ba màu** cộng 5 điểm và tự cất ngay. Lặn thành công ở vòng cuối cũng tự cất. Tự cất giữ nguyên sóng sau lần lặn. Gặp xoáy ở vòng cuối vẫn mất ngọc chưa cất.
- **Hết giờ** thì tự cất nếu thuyền có ngọc, nếu trống thì lặn ở bãi ít nguy hiểm nhất. Những người còn chơi có điểm kho cao nhất cùng hòa nếu bằng điểm nhau.

<a id="den-bien"></a>

### Đèn Biển · 2–6 người

[Mở Đèn Biển](http://127.0.0.1:8785/#game/den-bien). Chọn **Chơi ngay** để thử một ván 6 ngày cùng ba máy. Để chơi chung bằng tài khoản khách, chọn **Ghép nhanh**. Khi có phòng, gửi mã 6 số cho bạn vào bằng **Nhập mã phòng**. Thành viên có thể tạo phòng riêng, chọn 4, 6 hoặc 8 ngày.

**Gọi tàu trước, so điểm sau.** Mỗi người mang lên đảo 1 cá. Mục tiêu mỗi người là 5 dầu cho 4 ngày, 8 dầu cho 6 ngày hoặc 10 dầu cho 8 ngày. Ví dụ, bốn người chơi 6 ngày cần 32 dầu. Đủ dầu sau bữa ăn cuối, người nhiều điểm nhất thắng. Những người cùng dẫn đầu hòa. Thiếu dầu, tất cả đều thua.

**Mỗi ngày**, xem thời tiết và hẹn nhau trong trò chuyện. Đến lượt, úp một lá. Chỉ bạn thấy lựa chọn của mình cho đến khi mọi người đã úp. Ngày sau, cả bốn lá đều dùng lại được.

- **Thả lưới** mang về 3 cá và 2 điểm. Gặp luồng cá, được 4 cá.
- **Ép dầu** mang về 3 dầu và 2 điểm. Ngày nắng, được 4 dầu.
- **Săn kho báu** chia 6 điểm cho những người đi săn lọt qua canh gác, làm tròn xuống. Đêm trăng sáng chia 8 điểm. Ai bị bắt mất phần.
- **Canh gác** một người, góp 1 dầu và 1 cá, hoặc 2 cá khi có sương mù. Đoán trúng người đi săn được 5 điểm. Đoán sai hoặc người đó rời ván chỉ được 1 điểm. Mỗi thợ săn bị bắt mang về 2 dầu, dù có nhiều người cùng canh.

Ví dụ, ngày nắng có ba người. An ép được 4 dầu, Bình canh Chi và Chi đi săn. Đảo thu 1 cá và 7 dầu. An được 2 điểm, Bình được 5, Chi được 0. Nếu kho còn 1 cá từ đầu ngày, bữa tối thiếu 1 cá nên phải đốt 2 dầu, còn tăng ròng 5 dầu.

**Buổi tối**, mỗi người ăn 1 cá. Cá dư giữ lại, thiếu mỗi cá mất 2 dầu và kho không âm. Đêm cuối, làm đúng nhiệm vụ riêng ít nhất một nửa số ngày được thêm 3 điểm. Mở **Xem bài và nhiệm vụ đêm cuối** ở kết quả để đối chiếu từng lá.

Khi hết giờ, máy chọn việc chung. Đầu hàng mất lá chưa lật và bị xử thua. Mục tiêu giảm theo phần dầu của người rời ứng với số ngày chưa lật, làm tròn lên. Người cuối cùng ở lại thắng. Nếu cả nhóm mắc kẹt và không ai bỏ cuộc, ván hạng ghi thua nhưng giữ nguyên Elo.

<a id="co-tuong"></a>

### Cờ tướng · 2 người

[Mở bàn Cờ tướng](http://127.0.0.1:8785/#game/co-tuong). Chọn **Chơi ngay** để đấu máy hoặc ghép nhanh với bạn bằng mã phòng. Đấu hạng yêu cầu hai thành viên. Khách và máy không làm thay đổi điểm Elo.

- Đỏ đi trước trên bàn 9 cột và 10 hàng. Chạm một quân để thấy tên và các điểm đi được. Dấu chấm xanh là điểm trống, vòng đỏ là quân có thể bắt. Dùng **Tên Việt** hoặc **Chữ Hán** để đổi cách ghi quân. Nút **Xoay bàn** giữ nguyên tọa độ từng điểm.
- Tướng đi ngang hoặc dọc một bước, Sĩ đi chéo một bước. Cả hai phải ở trong cung. Hai Tướng không được nhìn thẳng nhau trên một cột trống.
- Tượng đi chéo hai bước, không qua sông và không nhảy qua quân ở giữa. Mã bước thẳng một điểm rồi chéo ra xa. Có quân chắn ngay bước thẳng thì Mã không đi hướng đó.
- Xe đi theo hàng hoặc cột thông thoáng. Pháo đi như Xe, khi bắt phải nhảy qua đúng một quân làm ngòi. Tốt đi thẳng một bước, qua sông được đi ngang và không đi lùi.
- Bị chiếu phải đỡ. Chiếu bí hoặc vây đối thủ hết nước đi đều thắng. Hết giờ lượt, máy đi thay. Hết giờ của cả ván thì thua. Xin hòa không dừng đồng hồ.
- Theo quy ước Bàn Hội, hòa khi hai bên đồng ý, khi cả hai chỉ còn quân phòng thủ hoặc sau 60 lượt mỗi bên không ai bắt quân. Cùng thế và cùng bên đi xuất hiện lần thứ ba thì hòa. Nếu chỉ một bên chiếu ở mọi lượt của mình trong cả hai chu kỳ, bên chiếu dai thua. Bàn Hội chưa phân xử riêng các kiểu đuổi quân dai trong thi đấu.

**Thử đòn hai Pháo** bằng hai ghế chơi với nhau. Đi lần lượt từ thế ban đầu. Ký hiệu `b0c2` nghĩa là chọn quân ở B0 rồi chọn C2.

| Lượt | Đỏ | Đen |
| --- | --- | --- |
| 1 | b0c2 | g6g5 |
| 2 | h2e2 | e6e5 |
| 3 | e2e5 | b7b8 |
| 4 | b2b4 | h7h8 |
| 5 | b4e4 | Chiếu bí |

Pháo E4 chiếu qua Pháo E5. Nếu Đen đưa thêm một quân vào giữa E5 và Tướng, quân đó lại làm ngòi cho Pháo E5. Chọn **Xem lại** để quan sát thế cờ trước và sau nước cuối.

### Cờ vua · 2 người

Trắng đi trước. Chọn quân rồi chọn ô được đánh dấu. Có thể dùng Tab để vào bàn, phím mũi tên để di chuyển, Home hoặc End tới đầu hoặc cuối hàng và Enter để chọn. **Xoay bàn** chỉ thay đổi hướng nhìn.

- Nhập thành bằng cách cho vua đi hai ô về phía xe khi đủ quyền và các ô vua đi qua an toàn. Bắt tốt qua đường chỉ ở nước ngay sau khi đối thủ tiến tốt hai ô. Phong tốt thành hậu, xe, tượng hoặc mã.
- Bên bị chiếu mà hết nước hợp lệ sẽ thua. Ván hòa nếu hết nước khi không bị chiếu, hai bên đồng ý, thiếu lực chiếu hết, lặp thế lần thứ ba hoặc đủ 50 nước mỗi bên không đi tốt và không ăn quân. Bản chơi tự kết thúc khi chạm hai mốc hòa này.
- Mỗi bên có 3, 5, 10, 15 hoặc 30 phút. Đồng hồ vẫn chạy khi xin hòa. Nếu hết thời gian một lượt nhưng còn giờ toàn ván, máy đi một nước hợp lệ. Hết giờ toàn ván tính thua, trừ khi bên kia không đủ lực chiếu hết.

### Sắc màu · 2–6 người

Bộ 105 lá mang bốn chất **Lá, Nắng, Sóng, Đào**, phân biệt bằng màu và ký hiệu. Bắt đầu với 4–9 lá, mặc định 6. Chọn lá cùng màu, số hoặc ký hiệu, hoặc rút một lá để qua lượt. Chỉ người giữ bài nhìn được mặt bài của mình.

- **Dừng** bỏ qua một người. **Xoay** đổi chiều, khi chỉ còn hai người sẽ được thêm lượt. **Mưa +2** buộc người kế rút hai lá và mất lượt.
- **Cầu vồng** đổi màu. **Bão +4** chỉ được đánh nếu không còn lá cùng màu hiện tại, buộc người kế rút bốn lá và mất lượt. Các hiệu ứng rút không cộng dồn.
- Đánh lá số giống hệt lá trên cùng được thêm lượt. Khi còn hai lá, bật **Còn một!** trước khi đánh lá áp chót để tránh bị phạt rút hai.
- Ai hết bài trước thắng. Cộng giá trị bài đối thủ giữ lại. Lá số tính theo mặt, Dừng, Xoay và Mưa tính 15, Cầu vồng 25, Bão 35. Hết chồng rút thì xào lại, giữ lá trên cùng. Ván hòa khi bế tắc hoặc đạt 1.200 thao tác.

### Cờ cá ngựa · 2–4 người

Tung 6 để xuất ngựa hoặc đi ngựa đã có trên đường. Tung và chọn ngựa dùng chung thời gian. Tung 6 được thêm lượt với đồng hồ mới, kể cả khi không đi được ngựa nào. Chọn ngựa sáng trên bàn hoặc nút mang số ngựa. Mỗi người có bốn ngựa, đi qua đường chung 52 ô rồi vào đường về sáu bậc riêng.

Đáp đúng vị trí đối thủ sẽ đá ngựa đó về sân. Nếu bật **Vạch an toàn**, không thể đáp vào ô xuất phát đang có đối thủ. Không được đứng cùng ô với ngựa của mình, trừ đích. Cần vừa đủ số bước để vào đích. Đưa cả bốn ngựa về trước để thắng. Nếu đạt 1.800 lần đổ mà chưa có người thắng, ván hòa.

### Phố hội · 2–4 người

Bàn gồm 40 ô với địa danh và thẻ sự kiện riêng. Mỗi người khởi đầu có 1.500 xu. Tung hai xúc xắc, đi qua Bến Gió nhận 180 xu. Điện thoại dùng số ô để tiết kiệm chỗ.

- Đến lô trống, chọn mua hoặc bỏ qua. Đến đất người khác, máy chủ chuyển tiền thuê. Mở **Sổ đất** để so tài sản, xây tối đa ba tầng mỗi lô và bán lại. Mỗi lượt được xây tối đa sáu lần. Giá thanh lý mỗi tầng hoặc lô bằng 70% giá ban đầu làm tròn xuống.
- Chạm vào một ô để xem tên, giá, tiền thuê, chủ đất và các quân đang đứng ở đó. Trên màn hình nhỏ, ô có nhiều quân ưu tiên hiển thị các quân.
- Khi hết giờ, máy chủ xử lý những bước còn bắt buộc như tung, bán tài sản để trả nợ và kết thúc lượt. Máy chủ bỏ qua cơ hội mua đất và không tự trả phí ra trạm cho người hết giờ.
- Nếu thiếu tiền, bán tầng rồi bán đất để trả nợ. Nếu tổng giá thanh lý vẫn thiếu thì phá sản. Thẻ **Tin chợ** và **Quà phố** có thể tăng hoặc giảm tiền. Khi bị tạm giữ, nộp 60 xu trước khi tung hoặc thử tung đôi. Sau hai lần không thành công, lượt tiếp theo tự do.
- Người cuối cùng chưa phá sản thắng. Hết 8, 12, 18, 25 hoặc 40 vòng thì so tiền mặt cộng giá thanh lý trừ nợ. Các bên cùng đứng đầu hòa. Xu trong ván không đổi ra tiền.

## Điểm, lịch sử và cộng đồng

Thành viên xuất phát với 1.200 Elo mỗi trò. Đấu hạng chỉ ghép người, không thêm máy. Chênh lệch tối đa lúc đầu là 100 điểm, tăng 50 sau mỗi 15 giây chờ, giới hạn 300. Hết 90 giây mà chưa đủ người thì kết thúc tìm trận. Hai người đã chặn nhau không được ghép.

Mỗi cặp trong ván hạng được so theo kết quả, thứ tự bị loại và điểm trò chơi. Thay đổi Elo bằng 32 lần trung bình chênh lệch giữa kết quả thực và xác suất dự kiến, làm tròn đến số nguyên. Trận hạng hai người cùng 1.200 điểm có một người thắng sẽ thành 1.216 và 1.184. Bảng tuần và tháng cộng thay đổi theo giờ Việt Nam. Bảng tổng hợp mọi thời đại lấy trung bình Elo những trò đã đấu hạng.

- **Khi mất mạng**, mở lại đúng trình duyệt và chọn **Về bàn**. Lượt có hạn riêng, vẫn có thể tự đi khi hết hạn. Sau khoảng 30 giây kể từ tín hiệu cuối, bàn thường cho máy chơi thay đến khi người chơi trở lại, bàn hạng xử thua. Không đánh giá bằng đồng hồ trên thiết bị người chơi.
- **Khi thoát**, đầu hàng tính thua. Nếu ván nhiều người còn tiếp tục, người đã bị loại có thể rời và sang bàn khác. Quản trị hủy ván thì không tính thành tích.
- **Khi xem lại**, dùng thanh kéo, hai phím mũi tên hoặc tự phát. Chỉ người trong ván có quyền đi qua từng nước. Kết quả tóm tắt có thể chia sẻ. Bài riêng vẫn được che.
- **Khi kết bạn**, tìm tên đăng nhập, mở hồ sơ và gửi lời mời. Sau khi chấp nhận có thể nhắn riêng. Chặn một người sẽ gỡ kết bạn. Biểu tượng cờ cạnh tin nhắn hoặc bình luận dùng để báo cáo.
- **Khi đánh giá**, tài khoản phải từng hoàn thành ván của trò đó. Mỗi thành viên có một đánh giá gốc mỗi trò, có thể sửa, xóa, thích hoặc trả lời. Ván bị quản trị hủy không đủ điều kiện.
- **Khi cần trợ giúp**, mở [Liên hệ](http://127.0.0.1:8785/#contact) sau khi đăng nhập để gửi phản hồi tới quản trị viên. Mở chuông thông báo để xem phản hồi nếu đã bật thông báo web.

## Phần mở rộng cho buổi gặp trực tiếp

Biến thể tổ chức buổi gặp trong đặc tả của nhóm được tách riêng. Nếu triển khai sau này, dùng bảng buổi hẹn có thời gian, địa điểm, khu vực và số chỗ, bảng đơn tham gia có trạng thái duyệt và danh sách điểm danh. Chỉ người đăng nhập đã được duyệt mới xác nhận tham gia hoặc đánh giá sau buổi gặp. Bộ lọc địa điểm, nhắc lịch và đánh giá người gặp thuộc phần này. Không dùng ghế của bàn trực tuyến hoặc sao đánh giá trò chơi thay cho đơn tham dự.
