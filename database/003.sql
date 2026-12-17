-- Phản hồi kỹ thuật không nhắm đến tài khoản nào và không có bằng chứng vi phạm.
ALTER TABLE reports
  MODIFY target_id BIGINT UNSIGNED NULL,
  ADD COLUMN reply_text VARCHAR(480) NULL,
  ADD CONSTRAINT feedback_context CHECK (target_id IS NOT NULL OR
    (match_id IS NULL AND comment_id IS NULL AND message_id IS NULL));
