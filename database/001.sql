-- Nhóm 5 | Giai đoạn 1 | Mô hình quan hệ thử nghiệm, MySQL 8.0.16+ (InnoDB)
-- Chọn một CSDL trống, chạy một lần. Không tạo tài khoản máy chủ, không xóa bảng.
-- Tất cả mốc thời gian ghi UTC. Khóa BIGINT truyền sang JavaScript dưới dạng chuỗi.
SET NAMES utf8mb4;
SET time_zone = '+00:00';

-- 1. Danh tính, xác thực và sở thích
CREATE TABLE users (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  username VARCHAR(32) CHARACTER SET ascii COLLATE ascii_general_ci NULL UNIQUE,
  email VARCHAR(254) NULL UNIQUE,
  email_verified_at DATETIME(3) NULL,
  password_hash VARCHAR(255) CHARACTER SET ascii NULL,
  role ENUM('guest','member','admin') NOT NULL DEFAULT 'member',
  status ENUM('active','locked','deleted') NOT NULL DEFAULT 'active',
  display_name VARCHAR(60) NOT NULL,
  avatar_url VARCHAR(512) NULL,
  bio VARCHAR(320) NULL,
  country CHAR(2) NULL,
  guest_until DATETIME(3) NULL,
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  CHECK (CHAR_LENGTH(TRIM(display_name)) > 0),
  CHECK (status = 'deleted' OR
    (role = 'guest' AND username IS NULL AND email IS NULL AND password_hash IS NULL AND guest_until IS NOT NULL)
    OR (role <> 'guest' AND username IS NOT NULL AND guest_until IS NULL)),
  CHECK (email IS NOT NULL OR email_verified_at IS NULL)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE preferences (
  user_id BIGINT UNSIGNED PRIMARY KEY,
  theme ENUM('light','dark','system') NOT NULL DEFAULT 'system',
  sound_on BOOLEAN NOT NULL DEFAULT TRUE,
  web_on BOOLEAN NOT NULL DEFAULT TRUE,
  email_invites BOOLEAN NOT NULL DEFAULT FALSE,
  newsletter BOOLEAN NOT NULL DEFAULT FALSE,
  FOREIGN KEY (user_id) REFERENCES users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE identities (
  provider ENUM('google','facebook') NOT NULL,
  subject VARCHAR(255) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  user_id BIGINT UNSIGNED NOT NULL,
  PRIMARY KEY (provider,subject),
  UNIQUE (user_id,provider),
  FOREIGN KEY (user_id) REFERENCES users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE sessions (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id BIGINT UNSIGNED NOT NULL,
  family_id BINARY(16) NOT NULL,
  refresh_hash BINARY(32) NOT NULL UNIQUE,
  expires_at DATETIME(3) NOT NULL,
  revoked_at DATETIME(3) NULL,
  INDEX (family_id),
  INDEX (user_id,revoked_at),
  FOREIGN KEY (user_id) REFERENCES users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE account_tokens (
  token_hash BINARY(32) PRIMARY KEY,
  user_id BIGINT UNSIGNED NOT NULL,
  purpose ENUM('verify_email','reset_password','change_email','unsubscribe') NOT NULL,
  target_email VARCHAR(254) NULL,
  expires_at DATETIME(3) NOT NULL,
  used_at DATETIME(3) NULL,
  FOREIGN KEY (user_id) REFERENCES users(id),
  INDEX (user_id,purpose,used_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE rate_limits (
  scope VARCHAR(40) CHARACTER SET ascii NOT NULL,
  key_hash BINARY(32) NOT NULL,
  window_start DATETIME(3) NOT NULL,
  attempts INT UNSIGNED NOT NULL DEFAULT 0,
  PRIMARY KEY (scope,key_hash,window_start)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 2. Danh mục và ghép nhóm
CREATE TABLE games (
  id SMALLINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  slug VARCHAR(40) CHARACTER SET ascii NOT NULL UNIQUE,
  name VARCHAR(80) NOT NULL,
  image_url VARCHAR(512) NULL,
  summary TEXT NOT NULL,
  instructions TEXT NOT NULL,
  genre VARCHAR(64) NOT NULL,
  difficulty TINYINT UNSIGNED NOT NULL,
  duration_min SMALLINT UNSIGNED NOT NULL,
  min_players TINYINT UNSIGNED NOT NULL,
  max_players TINYINT UNSIGNED NOT NULL,
  rules_version INT UNSIGNED NOT NULL DEFAULT 1,
  default_rules JSON NOT NULL,
  enabled BOOLEAN NOT NULL DEFAULT TRUE,
  CHECK (2 <= min_players AND min_players <= max_players AND max_players <= 6),
  CHECK (difficulty BETWEEN 1 AND 3 AND duration_min > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE queue_entries (
  user_id BIGINT UNSIGNED PRIMARY KEY,
  game_id SMALLINT UNSIGNED NOT NULL,
  mode ENUM('quick','ranked') NOT NULL,
  elo INT UNSIGNED NULL,
  capacity TINYINT UNSIGNED NOT NULL,
  turn_seconds SMALLINT UNSIGNED NOT NULL,
  enqueued_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  expires_at DATETIME(3) NOT NULL,
  FOREIGN KEY (user_id) REFERENCES users(id),
  FOREIGN KEY (game_id) REFERENCES games(id),
  INDEX find_pair (game_id,mode,capacity,turn_seconds,elo,enqueued_at),
  CHECK (capacity BETWEEN 2 AND 6 AND turn_seconds > 0),
  CHECK ((mode='ranked' AND elo IS NOT NULL) OR (mode='quick' AND elo IS NULL))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE rooms (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  game_id SMALLINT UNSIGNED NOT NULL,
  host_id BIGINT UNSIGNED NOT NULL,
  name VARCHAR(96) NOT NULL,
  code CHAR(6) CHARACTER SET ascii NOT NULL,
  access_mode ENUM('public','pin','invite') NOT NULL,
  secret_hash BINARY(32) NULL,
  mode ENUM('casual','ranked') NOT NULL,
  state ENUM('waiting','playing','closed') NOT NULL DEFAULT 'waiting',
  capacity TINYINT UNSIGNED NOT NULL,
  turn_seconds SMALLINT UNSIGNED NOT NULL,
  rules JSON NOT NULL,
  allow_spectators BOOLEAN NOT NULL DEFAULT FALSE,
  version INT UNSIGNED NOT NULL DEFAULT 0,
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  live_code CHAR(6) CHARACTER SET ascii GENERATED ALWAYS AS
    (CASE WHEN state <> 'closed' THEN code END) STORED UNIQUE,
  FOREIGN KEY (game_id) REFERENCES games(id),
  FOREIGN KEY (host_id) REFERENCES users(id),
  UNIQUE (id,game_id),
  INDEX browse (game_id,state,access_mode,mode,capacity),
  CHECK (code REGEXP '^[0-9]{6}$'),
  CHECK (capacity BETWEEN 2 AND 6 AND turn_seconds > 0),
  CHECK ((access_mode = 'public' AND secret_hash IS NULL)
    OR (access_mode <> 'public' AND secret_hash IS NOT NULL)),
  CHECK (mode <> 'ranked' OR access_mode = 'public')
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Ghế trống không có dòng. NULL chỉ dành cho bot được thêm từ phòng chờ.
CREATE TABLE room_seats (
  room_id BIGINT UNSIGNED NOT NULL,
  seat_no TINYINT UNSIGNED NOT NULL,
  user_id BIGINT UNSIGNED NULL UNIQUE,
  ready BOOLEAN NOT NULL DEFAULT FALSE,
  joined_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  PRIMARY KEY (room_id,seat_no),
  FOREIGN KEY (room_id) REFERENCES rooms(id),
  FOREIGN KEY (user_id) REFERENCES users(id),
  CHECK (seat_no BETWEEN 1 AND 6)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE spectators (
  room_id BIGINT UNSIGNED NOT NULL,
  user_id BIGINT UNSIGNED NOT NULL,
  joined_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  PRIMARY KEY (room_id,user_id),
  FOREIGN KEY (room_id) REFERENCES rooms(id),
  FOREIGN KEY (user_id) REFERENCES users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE invitations (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  room_id BIGINT UNSIGNED NOT NULL,
  sender_id BIGINT UNSIGNED NOT NULL,
  recipient_id BIGINT UNSIGNED NULL,
  token_hash BINARY(32) NOT NULL UNIQUE,
  expires_at DATETIME(3) NOT NULL,
  used_at DATETIME(3) NULL,
  FOREIGN KEY (room_id) REFERENCES rooms(id),
  FOREIGN KEY (sender_id) REFERENCES users(id),
  FOREIGN KEY (recipient_id) REFERENCES users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 3. Ván đấu. Mỗi ván giữ một bản luật cố định và ảnh chụp trạng thái riêng của máy chủ.
CREATE TABLE matches (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  room_id BIGINT UNSIGNED NOT NULL,
  game_id SMALLINT UNSIGNED NOT NULL,
  is_ranked BOOLEAN NOT NULL,
  state ENUM('live','finished','void') NOT NULL DEFAULT 'live',
  rules_version INT UNSIGNED NOT NULL,
  rules JSON NOT NULL,
  initial_state JSON NOT NULL,
  server_state JSON NOT NULL,
  version INT UNSIGNED NOT NULL DEFAULT 0,
  deadline_at DATETIME(3) NULL,
  started_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  ended_at DATETIME(3) NULL,
  live_room_id BIGINT UNSIGNED GENERATED ALWAYS AS
    (CASE WHEN state='live' THEN room_id END) STORED UNIQUE,
  FOREIGN KEY (room_id,game_id) REFERENCES rooms(id,game_id),
  FOREIGN KEY (game_id) REFERENCES games(id),
  INDEX history (game_id,ended_at),
  INDEX due (state,deadline_at),
  CHECK ((state='live' AND ended_at IS NULL AND deadline_at IS NOT NULL)
     OR (state<>'live' AND ended_at IS NOT NULL AND ended_at >= started_at AND deadline_at IS NULL))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE match_players (
  match_id BIGINT UNSIGNED NOT NULL,
  seat_no TINYINT UNSIGNED NOT NULL,
  user_id BIGINT UNSIGNED NULL,
  controller ENUM('human','bot') NOT NULL,
  disconnected_at DATETIME(3) NULL,
  outcome ENUM('win','draw','loss','void') NULL,
  score INT NULL,
  elo_before INT UNSIGNED NULL,
  elo_after INT UNSIGNED NULL,
  PRIMARY KEY (match_id,seat_no),
  UNIQUE (match_id,user_id),
  FOREIGN KEY (match_id) REFERENCES matches(id),
  FOREIGN KEY (user_id) REFERENCES users(id),
  INDEX player_history (user_id,match_id),
  CHECK (seat_no BETWEEN 1 AND 6),
  CHECK (user_id IS NOT NULL OR controller='bot'),
  CHECK ((elo_before IS NULL) = (elo_after IS NULL))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Ghi cả kết quả ngẫu nhiên để phát lại. Không phát nguyên dữ liệu nội bộ cho trình duyệt.
CREATE TABLE match_events (
  match_id BIGINT UNSIGNED NOT NULL,
  seq INT UNSIGNED NOT NULL,
  command_id BINARY(16) NOT NULL,
  seat_no TINYINT UNSIGNED NULL,
  source ENUM('player','bot','timer','system') NOT NULL,
  event_type VARCHAR(64) CHARACTER SET ascii NOT NULL,
  server_payload JSON NOT NULL,
  occurred_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  PRIMARY KEY (match_id,seq),
  UNIQUE (match_id,command_id),
  FOREIGN KEY (match_id) REFERENCES matches(id),
  FOREIGN KEY (match_id,seat_no) REFERENCES match_players(match_id,seat_no),
  CHECK (seq > 0),
  CHECK (seat_no IS NOT NULL OR source IN ('timer','system'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE game_ratings (
  user_id BIGINT UNSIGNED NOT NULL,
  game_id SMALLINT UNSIGNED NOT NULL,
  elo INT UNSIGNED NOT NULL DEFAULT 1200,
  played INT UNSIGNED NOT NULL DEFAULT 0,
  wins INT UNSIGNED NOT NULL DEFAULT 0,
  draws INT UNSIGNED NOT NULL DEFAULT 0,
  losses INT UNSIGNED NOT NULL DEFAULT 0,
  PRIMARY KEY (user_id,game_id),
  FOREIGN KEY (user_id) REFERENCES users(id),
  FOREIGN KEY (game_id) REFERENCES games(id),
  INDEX leaderboard (game_id,elo),
  CHECK (played = wins + draws + losses)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE badges (
  id SMALLINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(80) NOT NULL UNIQUE,
  criteria JSON NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE user_badges (
  user_id BIGINT UNSIGNED NOT NULL,
  badge_id SMALLINT UNSIGNED NOT NULL,
  awarded_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  PRIMARY KEY (user_id,badge_id),
  FOREIGN KEY (user_id) REFERENCES users(id),
  FOREIGN KEY (badge_id) REFERENCES badges(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 4. Cộng đồng và quản trị
-- Luôn xếp ID nhỏ trước, chiều lời mời do requested_by xác định.
CREATE TABLE friendships (
  low_id BIGINT UNSIGNED NOT NULL,
  high_id BIGINT UNSIGNED NOT NULL,
  requested_by BIGINT UNSIGNED NOT NULL,
  status ENUM('pending','accepted') NOT NULL,
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  PRIMARY KEY (low_id,high_id),
  FOREIGN KEY (low_id) REFERENCES users(id),
  FOREIGN KEY (high_id) REFERENCES users(id),
  FOREIGN KEY (requested_by) REFERENCES users(id),
  CHECK (low_id < high_id AND requested_by IN (low_id,high_id))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE blocks (
  blocker_id BIGINT UNSIGNED NOT NULL,
  blocked_id BIGINT UNSIGNED NOT NULL,
  PRIMARY KEY (blocker_id,blocked_id),
  FOREIGN KEY (blocker_id) REFERENCES users(id),
  FOREIGN KEY (blocked_id) REFERENCES users(id),
  CHECK (blocker_id <> blocked_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE messages (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  sender_id BIGINT UNSIGNED NOT NULL,
  room_id BIGINT UNSIGNED NULL,
  recipient_id BIGINT UNSIGNED NULL,
  body VARCHAR(1000) NOT NULL,
  sent_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  hidden_at DATETIME(3) NULL,
  FOREIGN KEY (sender_id) REFERENCES users(id),
  FOREIGN KEY (room_id) REFERENCES rooms(id),
  FOREIGN KEY (recipient_id) REFERENCES users(id),
  INDEX room_chat (room_id,id),
  INDEX direct_chat (sender_id,recipient_id,id),
  CHECK ((room_id IS NULL) <> (recipient_id IS NULL)),
  CHECK (recipient_id IS NULL OR recipient_id <> sender_id),
  CHECK (CHAR_LENGTH(TRIM(body)) > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Dòng gốc có số sao. Trả lời phải cùng game, không được cộng vào điểm trung bình.
CREATE TABLE comments (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  game_id SMALLINT UNSIGNED NOT NULL,
  author_id BIGINT UNSIGNED NOT NULL,
  parent_id BIGINT UNSIGNED NULL,
  stars TINYINT UNSIGNED NULL,
  body VARCHAR(2000) NOT NULL,
  visibility ENUM('visible','hidden','deleted') NOT NULL DEFAULT 'visible',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  updated_at DATETIME(3) NULL,
  review_by BIGINT UNSIGNED GENERATED ALWAYS AS
    (CASE WHEN parent_id IS NULL AND visibility<>'deleted' THEN author_id END) STORED,
  UNIQUE (game_id,review_by),
  UNIQUE (id,game_id),
  INDEX by_date (game_id,visibility,created_at),
  FOREIGN KEY (game_id) REFERENCES games(id),
  FOREIGN KEY (author_id) REFERENCES users(id),
  FOREIGN KEY (parent_id,game_id) REFERENCES comments(id,game_id),
  CHECK ((parent_id IS NULL AND stars IS NOT NULL AND stars BETWEEN 1 AND 5)
      OR (parent_id IS NOT NULL AND stars IS NULL)),
  CHECK (CHAR_LENGTH(TRIM(body)) > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE comment_likes (
  comment_id BIGINT UNSIGNED NOT NULL,
  user_id BIGINT UNSIGNED NOT NULL,
  PRIMARY KEY (comment_id,user_id),
  FOREIGN KEY (comment_id) REFERENCES comments(id),
  FOREIGN KEY (user_id) REFERENCES users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE reports (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  reporter_id BIGINT UNSIGNED NOT NULL,
  target_id BIGINT UNSIGNED NOT NULL,
  match_id BIGINT UNSIGNED NULL,
  comment_id BIGINT UNSIGNED NULL,
  message_id BIGINT UNSIGNED NULL,
  reason VARCHAR(500) NOT NULL,
  status ENUM('pending','resolved','dismissed') NOT NULL DEFAULT 'pending',
  handled_by BIGINT UNSIGNED NULL,
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  FOREIGN KEY (reporter_id) REFERENCES users(id),
  FOREIGN KEY (target_id) REFERENCES users(id),
  FOREIGN KEY (match_id) REFERENCES matches(id),
  FOREIGN KEY (comment_id) REFERENCES comments(id),
  FOREIGN KEY (message_id) REFERENCES messages(id),
  FOREIGN KEY (handled_by) REFERENCES users(id),
  INDEX pending_cases (status,created_at),
  CHECK (reporter_id <> target_id),
  CHECK ((comment_id IS NULL) OR (message_id IS NULL))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE notifications (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id BIGINT UNSIGNED NOT NULL,
  kind VARCHAR(64) CHARACTER SET ascii NOT NULL,
  content JSON NOT NULL,
  read_at DATETIME(3) NULL,
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  FOREIGN KEY (user_id) REFERENCES users(id),
  INDEX inbox (user_id,read_at,id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Tác vụ phát tin ghi cùng giao dịch nghiệp vụ. Không chứa bí mật dạng rõ.
CREATE TABLE outbox (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  channel ENUM('socket','email') NOT NULL,
  recipient_id BIGINT UNSIGNED NULL,
  dedup_key VARCHAR(160) CHARACTER SET ascii COLLATE ascii_bin NOT NULL UNIQUE,
  payload JSON NOT NULL,
  due_at DATETIME(3) NOT NULL,
  lease_until DATETIME(3) NULL,
  attempts INT UNSIGNED NOT NULL DEFAULT 0,
  sent_at DATETIME(3) NULL,
  FOREIGN KEY (recipient_id) REFERENCES users(id),
  INDEX next_jobs (channel,sent_at,due_at,lease_until),
  CHECK (channel <> 'email' OR recipient_id IS NOT NULL)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE audit_log (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  admin_id BIGINT UNSIGNED NOT NULL,
  action_name VARCHAR(64) CHARACTER SET ascii NOT NULL,
  target_type VARCHAR(40) CHARACTER SET ascii NOT NULL,
  target_id BIGINT UNSIGNED NULL,
  reason VARCHAR(500) NOT NULL,
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  FOREIGN KEY (admin_id) REFERENCES users(id),
  INDEX review_admin (admin_id,created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Không lưu "đã đầy" độc lập để tránh lệch số ghế khi người chơi rời phòng.
CREATE VIEW room_availability AS
SELECT r.id AS room_id, r.capacity, COUNT(s.seat_no) AS occupied,
       CAST(r.capacity AS SIGNED) - COUNT(s.seat_no) AS free_seats,
       CASE WHEN r.state='waiting' AND COUNT(s.seat_no)>=r.capacity
            THEN 'full' ELSE r.state END AS display_state
FROM rooms r LEFT JOIN room_seats s ON s.room_id=r.id
GROUP BY r.id,r.capacity,r.state;
