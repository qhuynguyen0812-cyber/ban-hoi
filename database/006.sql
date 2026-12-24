-- Hai bàn mới. Giữ nguyên phòng, ván, xếp hạng và huy hiệu cũ khi nâng cấp.
INSERT INTO games(slug,name,image_url,summary,instructions,genre,difficulty,duration_min,min_players,max_players,default_rules) VALUES
('cau-may','Cầu Mây','assets/cau-may.svg','Nối đảo trên mây, mượn gió vượt qua hàng cờ đối thủ.',
'Hai người bắt đầu ở hai góc đối diện. Cờ 1 ở A1, cờ 2 ở F6. Các cặp đảo đối xứng đổi vị trí mỗi ván. Cố giành nhiều điểm hơn khi hết đường.
Đến lượt, đặt cờ lên một đảo trống ngay cạnh bất kỳ cờ nào của bạn theo hàng ngang hoặc dọc. Các đảo sáng hiện số điểm bạn sẽ nhận. Đảo thường được 1 điểm, đảo đèn vàng được 4 điểm.
Dùng 1 gió để bay thẳng hai ô, kể cả qua cờ đối thủ. Đảo có biểu tượng gió cho 1 điểm và thêm 1 gió. Nếu có thể đi một ô, máy tự chọn đường miễn phí. Mỗi bên bắt đầu với số gió ghi trong luật phòng.
Nối cầu khi cắm cờ đúng vào giữa hai cờ của bạn sát hai bên. Mỗi hàng ngang hoặc dọc vừa nối thưởng thêm 2 điểm. Nối cả hai hướng cùng lúc được cộng 4.
Cờ 1 đi trước. Cứ đặt đủ 4 cờ mới trên cả bàn thì gió đổi chiều, người vừa đặt được đi thêm một lượt nếu còn đường. Hai cờ ở góc ban đầu không tính. Hết đường thì tự bỏ lượt. Khi cả hai đều hết đường, bên nhiều điểm hơn thắng. Bằng điểm thì hòa. Hết giờ, máy chọn một nước hợp lệ.','Chiến thuật',2,8,2,2,JSON_OBJECT('wind',2)),
('dao-ngoc','Đảo Ngọc','assets/dao-ngoc.svg','Lặn tìm đủ ba màu ngọc, về bến trước khi xoáy nổi.',
'Từ 2 đến 6 thuyền cùng đi biển. Mỗi vòng, mỗi người còn chơi có một lượt. Chọn một bãi để lặn hoặc về bến cất ngọc. Chỉ điểm trong kho quyết định kết quả.
Mỗi bãi hiện phần thưởng nếu lặn thành công và nguy cơ gặp xoáy. Bãi Cạn bắt đầu với 2 điểm và 0%, Rạn Hồng 4 điểm và 15%, Vực Sâu 7 điểm và 35%. Máy chủ gieo xúc xắc 20 mặt, mỗi mặt ứng với 5%. Ví dụ, nguy cơ 15% thì các mặt 1 đến 3 là xoáy.
Lặn thành công, thêm ngọc vào thuyền. Bãi đó tăng 1 bậc cho cả bàn, tối đa 4 bậc. Mỗi bậc thêm 1 điểm và 15 điểm phần trăm nguy cơ, tối đa 80%. Gặp xoáy, mất toàn bộ ngọc trên thuyền, bãi đó về bậc 0. Kho luôn an toàn.
Về bến tốn một lượt, cất toàn bộ ngọc và giảm mỗi bãi 1 bậc. Thu đủ ba màu trên thuyền thì được thưởng 5 điểm và tự cất ngay. Ở vòng cuối, mỗi lần lặn thành công đều tự cất. Những lần tự cất không làm biển dịu.
Hết giờ, thuyền có ngọc sẽ về bến, thuyền trống lặn ở bãi ít rủi ro nhất. Hết số vòng của phòng, kho nhiều điểm nhất thắng. Những người cùng dẫn đầu hòa nhau.','Phiêu lưu',1,10,2,6,JSON_OBJECT('voyages',9))
ON DUPLICATE KEY UPDATE slug=games.slug;

INSERT INTO badges(name,criteria) VALUES ('Khám phá sáu bàn',JSON_OBJECT('games',6))
ON DUPLICATE KEY UPDATE name=badges.name;
