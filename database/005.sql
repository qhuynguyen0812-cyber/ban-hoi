-- Người chơi có thể giới thiệu kinh nghiệm và một hoặc nhiều trò yêu thích.
ALTER TABLE users ADD experience ENUM('new','sometimes','regular','experienced') NULL;
CREATE TABLE user_favorites (
  user_id BIGINT UNSIGNED NOT NULL,
  game_id SMALLINT UNSIGNED NOT NULL,
  PRIMARY KEY (user_id,game_id),
  FOREIGN KEY (user_id) REFERENCES users(id),
  FOREIGN KEY (game_id) REFERENCES games(id),
  INDEX by_game (game_id,user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
