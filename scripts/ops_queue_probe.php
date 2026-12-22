<?php

/**
 * Ops queue probe — đọc số liệu hàng đợi Laravel cho scripts/ops_health_check.py.
 *
 * Chỉ đọc (SELECT count/min/max), không in payload job (có thể chứa dữ liệu cá nhân).
 * Dùng: php scripts/ops_queue_probe.php
 * Output: JSON một dòng {queue_connection, jobs, jobs_reserved, jobs_oldest_created_at,
 *   failed_jobs, failed_latest_at}; exit 0 nếu đọc được, exit 1 nếu lỗi.
 */

declare(strict_types=1);

$base = dirname(__DIR__).DIRECTORY_SEPARATOR.'kiosk_rental';
$autoload = $base.DIRECTORY_SEPARATOR.'vendor'.DIRECTORY_SEPARATOR.'autoload.php';
if (! is_file($autoload)) {
    fwrite(STDERR, "Không tìm thấy vendor/autoload.php tại kiosk_rental/.\n");
    exit(1);
}

require $autoload;
$app = require $base.DIRECTORY_SEPARATOR.'bootstrap'.DIRECTORY_SEPARATOR.'app.php';
$app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();

try {
    $db = Illuminate\Support\Facades\DB::connection();
    $jobs = $db->table('jobs');
    $failed = $db->table('failed_jobs');

    $payload = [
        'queue_connection' => (string) config('queue.default'),
        'jobs' => (int) (clone $jobs)->count(),
        'jobs_reserved' => (int) (clone $jobs)->whereNotNull('reserved_at')->count(),
        'jobs_oldest_created_at' => (clone $jobs)->min('created_at'),
        'failed_jobs' => (int) $failed->count(),
        'failed_latest_at' => (clone $failed)->max('failed_at'),
    ];

    echo json_encode($payload, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES), PHP_EOL;
    exit(0);
} catch (Throwable $e) {
    echo json_encode(['error' => $e->getMessage()], JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES), PHP_EOL;
    exit(1);
}
