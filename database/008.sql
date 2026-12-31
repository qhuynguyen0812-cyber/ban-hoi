-- Bổ sung trò mới, không thay đổi ván cũ hay ghi đè thiết lập quản trị.
INSERT INTO games(slug,name,image_url,summary,instructions,genre,difficulty,duration_min,min_players,max_players,default_rules) VALUES
('den-bien','Đèn Biển','assets/den-bien.svg','Cùng thắp đèn gọi tàu. Ai sẽ lén đi tìm kho báu?',
'Trên đảo có một ngọn hải đăng. Đủ dầu vào đêm cuối, tàu sẽ đến và người nhiều điểm nhất thắng. Nếu nhiều người cùng dẫn đầu, họ hòa. Thiếu dầu, cả nhóm thua dù có bao nhiêu điểm.
Chơi từ 2 đến 6 người trong 4, 6 hoặc 8 ngày. Nhóm bắt đầu với mỗi người một cá. Ván 4, 6 hoặc 8 ngày lần lượt cần 5, 8 hoặc 10 dầu cho mỗi người. Nhìn thời tiết, bàn với nhau trong trò chuyện rồi lần lượt úp một lá. Có thể giữ lời hoặc đánh lạc hướng. Khi mọi người đã chọn, tất cả cùng lật. Ngày sau cả bốn lá lại có sẵn.
Thả lưới mang về 3 cá và 2 điểm. Ép dầu mang về 3 dầu và 2 điểm. Có luồng cá, lưới được thêm 1 cá. Ngày nắng, ép được thêm 1 dầu.
Săn kho báu có 6 điểm để chia, trăng sáng có 8 điểm. Những người đi săn mà không bị canh chia đều, làm tròn xuống. Thợ săn bị bắt không có điểm.
Canh gác một người khác, góp 1 cá và 1 dầu. Sương mù tăng phần cá lên 2. Nếu người bạn canh đi săn, bạn nhận 5 điểm và họ bị bắt. Mỗi người bị bắt mang về 2 dầu cho cả nhóm, dù có bao nhiêu người canh. Đoán sai hoặc người đó rời ván, bạn chỉ được 1 điểm.
Mỗi đêm mỗi người ăn 1 cá. Cá dư để dành. Mỗi cá thiếu làm mất 2 dầu, thấp nhất là 0. Đêm cuối tính dầu sau bữa ăn. Mỗi người có một nhiệm vụ bí mật trị giá 3 điểm nếu làm đúng việc ghi trên lá ít nhất một nửa số ngày.
Hết giờ, máy chọn một việc chung. Người đầu hàng mất lá chưa lật và bị xử thua. Đích dầu giảm theo phần thời gian chưa lật của người rời, làm tròn lên. Người cuối cùng ở lại thắng. Khi mắc kẹt cả bàn không đổi Elo nếu không ai bỏ cuộc.','Sinh tồn',2,10,2,6,JSON_OBJECT('days',6))
ON DUPLICATE KEY UPDATE slug=games.slug;
