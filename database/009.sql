-- Chỉ cập nhật mốc gần nhất của từng phiên. Phiên cũ cần kết nối lại
-- để được tính. Giữ nguyên mốc last_seen của users dùng cho đồng hồ ván.
ALTER TABLE sessions ADD COLUMN last_seen DATETIME(3) NULL, ALGORITHM=INSTANT;
