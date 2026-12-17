-- Thử thách OAuth và phiếu đăng ký chỉ dùng một lần, hết hạn trong 10 phút.
CREATE TABLE oauth_pending (
  state_hash BINARY(32) PRIMARY KEY,
  browser_hash BINARY(32) NOT NULL,
  provider ENUM('google','facebook') NOT NULL,
  purpose ENUM('login','link','signup') NOT NULL,
  user_id BIGINT UNSIGNED NULL,
  subject VARCHAR(255) CHARACTER SET ascii COLLATE ascii_bin NULL,
  expires_at DATETIME(3) NOT NULL,
  FOREIGN KEY (user_id) REFERENCES users(id),
  INDEX(expires_at),
  CHECK ((purpose = 'signup') = (subject IS NOT NULL)),
  CHECK (purpose <> 'link' OR user_id IS NOT NULL)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
