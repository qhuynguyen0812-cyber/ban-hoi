-- Không sửa hồ sơ, phòng, ván và điểm của các trò đã có.
INSERT INTO games(slug,name,image_url,summary,instructions,genre,difficulty,duration_min,min_players,max_players,default_rules) VALUES
('co-tuong','Cờ tướng','assets/co-tuong.svg','Gác Pháo, đưa Mã qua sông và tìm đường chiếu bí.',
'Đỏ đi trước. Chọn một quân rồi chọn điểm sáng để đi hoặc vòng đỏ để bắt quân. Đổi giữa chữ Hán và tên tiếng Việt bằng nút dưới bàn. Mỗi bên phải bảo vệ Tướng của mình.
Tướng đi một bước ngang hoặc dọc trong cung. Sĩ đi chéo một bước trong cung. Hai Tướng không được đối mặt trên cùng một cột nếu không có quân ở giữa.
Tượng đi chéo hai bước, không qua sông và không được nhảy qua quân ở giữa. Mã đi một bước thẳng rồi một bước chéo ra xa. Nếu bước thẳng bị chặn, Mã không thể đi hướng đó.
Xe đi thẳng ngang hoặc dọc qua các điểm trống. Pháo đi như Xe nhưng khi bắt phải có đúng một quân bất kỳ làm ngòi giữa Pháo và mục tiêu.
Tốt đi thẳng một bước về phía đối phương. Sau khi qua sông, Tốt còn được đi ngang một bước. Tốt không đi lùi, không phong cấp.
Khi bị chiếu, bạn phải đỡ chiếu. Chiếu bí hoặc làm đối thủ hết nước đi đều thắng. Hết giờ một lượt, máy đi thay. Hết giờ toàn ván hoặc đầu hàng thì thua.
Quy ước Bàn Hội. Hai bên có thể đồng ý hòa. Hòa khi cả hai chỉ còn Tướng, Sĩ, Tượng hoặc khi mỗi bên đi 60 lượt liên tiếp không bắt quân. Cùng thế và cùng bên đi xuất hiện lần thứ ba thì hòa, trừ khi chỉ một bên liên tục chiếu trong cả hai chu kỳ, bên đó thua. Không phân xử riêng trường hợp đuổi quân dai.','Chiến thuật',3,20,2,2,JSON_OBJECT('clock',600))
ON DUPLICATE KEY UPDATE slug=games.slug;
