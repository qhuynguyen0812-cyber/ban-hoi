-- Các cột vận hành bổ sung vào mô hình giai đoạn 1.
ALTER TABLE users ADD last_seen DATETIME(3) NULL, ADD INDEX online_users (status,last_seen);
ALTER TABLE room_seats ADD INDEX occupied_by (user_id,room_id);
ALTER TABLE rooms ADD touched_at DATETIME(3) DEFAULT CURRENT_TIMESTAMP(3) NOT NULL,
    ADD INDEX idle (state,touched_at);
ALTER TABLE game_ratings ADD ranked_played INT UNSIGNED NOT NULL DEFAULT 0;
ALTER TABLE matches ADD wake_at DATETIME(3) NULL, ADD INDEX wake_up (state,wake_at);
ALTER TABLE invitations ADD INDEX expiry (room_id,used_at,expires_at);
ALTER TABLE outbox ADD last_error VARCHAR(160) NULL;
CREATE TABLE weekly_digest (
  week_of DATE PRIMARY KEY,
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

INSERT INTO games(slug,name,image_url,summary,instructions,genre,difficulty,duration_min,min_players,max_players,default_rules) VALUES
('chess','Cờ vua','assets/chess.svg','Tính trước vài nước, dồn vua vào thế bí.',
'Trắng đi trước. Chọn một quân để xem các ô hợp lệ rồi chọn ô đích. Mục tiêu là chiếu hết vua đối phương.
Vua đi một ô, xe đi thẳng, tượng đi chéo, hậu kết hợp xe và tượng. Mã đi hình chữ L. Tốt tiến thẳng, bắt chéo và có thể đi hai ô từ vị trí đầu. Đến hàng cuối, bạn chọn quân mới.
Để nhập thành, đưa vua hai ô về phía xe khi cả hai chưa di chuyển, đường trống và vua không đi vào, đi qua hay thoát khỏi ô bị chiếu bằng nhập thành. Bắt tốt qua đường chỉ được thực hiện ngay sau nước tiến hai ô.
Hòa khi hết nước mà không bị chiếu, thiếu lực chiếu hết, lặp thế ba lần, 50 nước mỗi bên không ăn quân hoặc đi tốt, hoặc cả hai đồng ý. Hết giờ toàn ván xử thua nếu đối phương còn khả năng chiếu hết.
Mỗi bên có đồng hồ riêng. Hết hạn lượt, máy chọn một nước hợp lệ. Mời hòa không dừng đồng hồ.','Chiến thuật',3,15,2,2,JSON_OBJECT('clock',600)),
('sac','Sắc màu','assets/sac.svg','Ghép màu, đổi chiều và về đích với lá cuối cùng.',
'Mỗi người nhận số lá ghi trong luật phòng. Lượt của bạn, đánh một lá cùng màu, cùng số hoặc cùng ký hiệu với lá trên bàn. Không muốn đánh thì rút một lá và chuyển lượt.
Bốn chất Lá, Nắng, Sóng và Đào có số 1–9. Lá Dừng bỏ qua người tiếp theo. Xoay đảo hướng vòng chơi, với hai người sẽ cho bạn thêm lượt. Mưa +2 khiến người kế rút hai lá và mất lượt.
Cầu vồng đổi màu tự do. Bão +4 chỉ dùng khi không còn lá cùng màu đang hiệu lực, người tiếp theo rút bốn lá và mất lượt. Không cộng dồn các lá rút.
Bật “Còn một!” trước khi đánh lá áp chót, quên báo sẽ rút thêm hai lá. Đánh hai lá số giống nhau liên tiếp trên bàn, cùng màu và cùng số, được thêm một lượt. Hết bài trước là thắng.
Điểm người thắng bằng tổng bài đối thủ còn giữ. Lá số theo mặt, hiệu ứng 15, Cầu vồng 25, Bão 35. Khi chồng rút hết, trộn lại những lá đã đánh trừ lá trên cùng.','Thẻ bài',1,10,2,6,JSON_OBJECT('hand',6)),
('ludo','Cờ cá ngựa','assets/ludo.svg','Đổ sáu, đưa cả đội ngựa về chuồng.',
'Mỗi người điều khiển bốn ngựa. Đổ được 6 để đưa một ngựa từ chuồng ra vạch xuất phát hoặc tiến một ngựa trên đường. Mỗi lần đổ, chỉ chọn một ngựa.
Đi theo đường quanh bàn, đủ 52 ô rồi rẽ vào sáu bậc cùng màu. Đến đúng bậc cuối để về đích. Không được vượt quá đích hoặc đứng trùng ngựa mình, trừ đích. Có thể đi qua các quân.
Đáp vào ô có ngựa đối thủ sẽ đá quân đó về chuồng. Nếu bật vạch an toàn, không được đáp lên đối thủ ở bất kỳ ô xuất phát nào. Đổ 6 được thêm một lượt. Đưa đủ bốn ngựa về trước để thắng.','Gia đình',1,20,2,4,JSON_OBJECT('safe',false)),
('pho','Phố hội','assets/pho.svg','Ghé chợ, mở phố và xây một gia tài.',
'Mỗi người bắt đầu với 1.500 xu. Tung hai xúc xắc để đi quanh 40 ô, nhận 180 xu mỗi lần qua Bến Gió. Nếu gặp lô trống, bạn có thể mua hoặc bỏ qua. Đến đất người khác thì trả tiền thuê theo bảng trên ô.
Mở sổ đất để xây tối đa ba tầng, bán từng tầng hoặc bán lô trống lại cho quỹ phố. Giá bán lại bằng 70% giá mua hoặc xây. Tiền thuê tăng theo số tầng. Nếu thiếu tiền, bán bớt tài sản trước khi kết thúc lượt. Không đủ trả sau khi thanh lý sẽ phá sản.
Ô Tin chợ và Quà phố có các sự kiện riêng. Bị tạm giữ thì vào trạm. Nộp 60 xu trước khi tung hoặc thử tung đôi để ra. Sau hai lần thử không thành công, lượt tiếp theo tự do.
Khi chỉ còn một người chưa phá sản, người đó thắng. Nếu hết số vòng quy định, so tiền mặt cộng giá thanh lý. Nếu bằng nhau ở vị trí đầu, ván hòa.','Kinh tế',2,30,2,4,JSON_OBJECT('rounds',18));

INSERT INTO badges (name,criteria) VALUES
('Lần đầu vào hội',JSON_OBJECT('played',1)),('Ván thắng đầu tiên',JSON_OBJECT('wins',1)),
('Đi đủ bốn bàn',JSON_OBJECT('games',4)),('Tay chơi bền bỉ',JSON_OBJECT('played',25)),
('Cao thủ xếp hạng',JSON_OBJECT('elo',1400));
