<?php
declare(strict_types=1);
namespace BanHoi;

use PDO;

final class Database {
    private static ?PDO $connection=null;
    public static function get(): PDO {
        return self::$connection ??= connectDb();
    }
    // Sau khi MySQL đóng một kết nối chờ, worker lấy kết nối mới ở vòng sau.
    // Không tự chạy lại câu lệnh đang ghi vì giao dịch có thể đã hoàn thành.
    public static function forget(): void { self::$connection=null; }
}
