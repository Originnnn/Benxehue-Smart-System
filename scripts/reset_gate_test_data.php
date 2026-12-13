#!/usr/bin/env php
<?php

/**
 * RESET DỮ LIỆU TEST CỔNG BARIE — chạy lại luồng demo nhiều lần
 * =============================================================
 *
 * VÌ SAO CẦN SCRIPT NÀY
 * ---------------------
 * `CameraEventProcessor::handleSessionTracking()` (cổng IN) và luồng cổng OUT đều
 * kiểm tra Anti-Passback bằng `VehicleEntryExit::whereNull('exit_time')`. Mỗi lượt
 * demo tạo ra một phiên VÀO mới; nếu không đóng phiên đó, lần chạy kế tiếp
 * `GateBarrierService::openEntryBarrierIfAllowed()` sẽ bị chặn bởi Anti-Passback và
 * barie KHÔNG mở — dù AI nhận diện đúng.
 *
 * Script này đưa các biển test về trạng thái sạch:
 *   1. Giải phóng ô đỗ đang gán (ParkingSlotService::releaseSlotForSession) — nếu bỏ
 *      bước này, đóng phiên mà không nhả slot sẽ làm bản đồ 52 ô đỗ sai vĩnh viễn.
 *   2. Đóng phiên (mặc định) hoặc xoá phiên test (`--delete`).
 *   3. Xoá cache khoá mở barie / dedup camera để lần chạy sau không bị dính khoá cũ.
 *   4. (Tuỳ chọn) Xoá `vehicle_events` của các biển test và dọn hàng đợi offline SQLite.
 *
 * AN TOÀN
 * -------
 * - Chỉ tác động ĐÚNG các biển trong `--plates`. Không đụng dữ liệu khác.
 * - Mặc định là DRY-RUN: chỉ in ra sẽ làm gì, không ghi gì. Phải thêm `--apply`.
 * - Từ chối chạy ở môi trường `production` trừ khi có `--force`.
 * - KHÔNG xoá phiên đã thanh toán (`payment_status = paid`) — giữ bất biến kế toán;
 *   phiên đó chỉ được đóng, kèm cảnh báo.
 *
 * CÁCH DÙNG
 * ---------
 *   # Xem trước (không ghi gì)
 *   php scripts/reset_gate_test_data.php
 *
 *   # Đóng các phiên test đang mở (đủ để chạy lại demo)
 *   php scripts/reset_gate_test_data.php --apply
 *
 *   # Dọn sạch hoàn toàn dữ liệu test (khuyến nghị trước khi demo/quay video)
 *   php scripts/reset_gate_test_data.php --apply --delete --purge-events --purge-offline
 *
 *   # Đổi danh sách biển test
 *   php scripts/reset_gate_test_data.php --plates=75A38201,75C06314 --apply
 *
 * THAM SỐ
 * -------
 *   --plates=a,b,c      Danh sách biển cần reset (mặc định: 75A38201,75A26747,75C06314)
 *   --gate=in|out|both  Lọc theo loại cổng của sự kiện (mặc định: both)
 *   --apply             Thực thi thật (không có cờ này = dry-run)
 *   --delete            Xoá hẳn phiên test thay vì chỉ đóng
 *   --purge-events      Xoá luôn vehicle_events của các biển test
 *   --purge-offline     Dọn hàng đợi offline `edge_offline_alpr_*.db` (cả thư mục mới
 *                       ai_service/data/offline_queue lẫn legacy kiosk_rental/public/snapshots)
 *   --force             Cho phép chạy ở môi trường production
 *
 * MÃ THOÁT
 * --------
 *   0 = thành công (kể cả dry-run)   1 = tham số sai / bị chặn   2 = có lỗi khi ghi
 */

declare(strict_types=1);

use App\Models\Vehicle;
use App\Models\VehicleEntryExit;
use App\Models\VehicleEvent;
use App\Services\ParkingSlotService;
use Illuminate\Support\Facades\Cache;
use Illuminate\Support\Facades\DB;

// ---------------------------------------------------------------------------
// Bootstrap Laravel
// ---------------------------------------------------------------------------
$repoRoot = dirname(__DIR__);
$kioskRoot = $repoRoot . DIRECTORY_SEPARATOR . 'kiosk_rental';

if (!is_file($kioskRoot . '/vendor/autoload.php')) {
    fwrite(STDERR, "[LOI] Khong tim thay kiosk_rental/vendor/autoload.php. Chay `composer install` truoc.\n");
    exit(1);
}

require $kioskRoot . '/vendor/autoload.php';
$app = require $kioskRoot . '/bootstrap/app.php';
$app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();

// ---------------------------------------------------------------------------
// Phân tích tham số
// ---------------------------------------------------------------------------
$options = [];
foreach (array_slice($argv, 1) as $arg) {
    if (preg_match('/^--([a-z0-9-]+)(?:=(.*))?$/i', $arg, $m) === 1) {
        $options[strtolower($m[1])] = $m[2] ?? true;
        continue;
    }
    fwrite(STDERR, "[LOI] Tham so khong hop le: {$arg}\n");
    exit(1);
}

$apply        = isset($options['apply']);
$deleteMode   = isset($options['delete']);
$purgeEvents  = isset($options['purge-events']);
$purgeOffline = isset($options['purge-offline']);
$force        = isset($options['force']);
$gateFilter   = strtolower((string) ($options['gate'] ?? 'both'));
$rawPlates    = (string) ($options['plates'] ?? '75A38201,75A26747,75C06314');

if (!in_array($gateFilter, ['in', 'out', 'both'], true)) {
    fwrite(STDERR, "[LOI] --gate phai la in | out | both\n");
    exit(1);
}

$plates = array_values(array_unique(array_filter(array_map(
    static fn (string $p): string => strtoupper(preg_replace('/[^A-Za-z0-9]/', '', trim($p)) ?? ''),
    explode(',', $rawPlates)
))));

if ($plates === []) {
    fwrite(STDERR, "[LOI] Danh sach bien rong.\n");
    exit(1);
}

// Chặn chạy nhầm ở production
$environment = function_exists('app') ? app()->environment() : 'unknown';
if ($environment === 'production' && !$force) {
    fwrite(STDERR, "[CHAN] Moi truong = production. Neu that su muon chay, them --force.\n");
    exit(1);
}

$line = str_repeat('=', 78);
echo "{$line}\n";
echo " RESET DU LIEU TEST CONG BARIE\n";
echo "{$line}\n";
printf(" Moi truong : %s\n", $environment);
printf(" Che do     : %s\n", $apply ? ($deleteMode ? 'THUC THI - XOA PHIEN' : 'THUC THI - DONG PHIEN') : 'DRY-RUN (chua ghi gi)');
printf(" Cong       : %s\n", $gateFilter);
printf(" Bien so    : %s\n", implode(', ', $plates));
printf(" Tuy chon   : purge-events=%s  purge-offline=%s\n", $purgeEvents ? 'co' : 'khong', $purgeOffline ? 'co' : 'khong');
echo "\n";

// ---------------------------------------------------------------------------
// Thu thập dữ liệu cần xử lý
// ---------------------------------------------------------------------------
$normalized = [];
foreach ($plates as $plate) {
    $normalized[$plate] = Vehicle::normalizePlate($plate);
}

$sessionQuery = VehicleEntryExit::query()
    ->whereIn('plate_normalized', array_values($normalized))
    ->whereNull('exit_time');

$openSessions = $sessionQuery->orderBy('id')->get();

printf("[1/5] Phien dang mo cua cac bien test: %d\n", $openSessions->count());
foreach ($openSessions as $session) {
    printf("      #%-4d %-10s entry=%s fusion=%-11s payment=%s\n",
        $session->id,
        $session->plate_number,
        optional($session->entry_time)->format('d/m/Y H:i:s') ?? '?',
        $session->fusion_status,
        $session->payment_status
    );
}

$eventQuery = VehicleEvent::query()->whereIn('detected_plate', $plates);
if ($gateFilter !== 'both') {
    $eventQuery->where('gate_type', $gateFilter);
}
$eventCount = (clone $eventQuery)->count();

printf("[2/5] Su kien camera (vehicle_events) cua cac bien test: %d%s\n",
    $eventCount,
    $purgeEvents ? ' -> se XOA' : ' (giu nguyen)'
);

if (!$apply) {
    echo "\n----- KET THUC DRY-RUN: khong co thay doi nao duoc ghi -----\n";
    echo "Them --apply de thuc thi.\n";
    exit(0);
}

// ---------------------------------------------------------------------------
// Thực thi (một transaction cho toàn bộ phần ghi DB)
// ---------------------------------------------------------------------------
$closed = 0;
$deleted = 0;
$skippedPaid = 0;
$slotsReleased = 0;
$eventsDeleted = 0;
$cacheCleared = 0;
$errors = [];

try {
    DB::transaction(function () use (
        $openSessions,
        $deleteMode,
        $purgeEvents,
        $gateFilter,
        $plates,
        &$closed,
        &$deleted,
        &$skippedPaid,
        &$slotsReleased,
        &$eventsDeleted,
        &$cacheCleared
    ) {
        /** @var ParkingSlotService $slotService */
        $slotService = app(ParkingSlotService::class);

        foreach ($openSessions as $session) {
            // Bất biến kế toán: không xoá phiên đã thanh toán
            $isPaid = $session->payment_status === 'paid' || $session->paid_at !== null;

            // 1. Luôn giải phóng ô đỗ trước khi đóng/xoá phiên
            if ($session->parking_slot_id !== null) {
                $released = $slotService->releaseSlotForSession($session);
                if ($released !== null) {
                    $slotsReleased++;
                }
            }

            if ($deleteMode && !$isPaid) {
                $session->delete();
                $deleted++;
            } else {
                if ($isPaid) {
                    $skippedPaid++;
                    printf("      [CANH BAO] #%d %s da thanh toan -> chi dong, khong xoa\n",
                        $session->id, $session->plate_number);
                }
                $session->exit_time = now();
                $session->duration_minutes = $session->entry_time
                    ? max(0, (int) $session->entry_time->diffInMinutes(now()))
                    : 0;
                $session->parking_fee = 0;
                $session->mismatch_reason = 'Phien TEST duoc dong boi scripts/reset_gate_test_data.php';
                $session->save();
                $closed++;
            }

            // 2. Xoá khoá mở barie theo phiên (TTL 60s, nhưng xoá cho chắc)
            if (Cache::pull("barrier_opened:{$session->session_uuid}") !== null) {
                $cacheCleared++;
            }
        }

        // 3. Xoá cache trạng thái barie + dedup camera
        $gates = $gateFilter === 'both' ? ['in', 'out'] : [$gateFilter];
        $cameras = ['CAM_IN_01', 'CAM_OUT_01'];
        foreach ($gates as $gate) {
            foreach ([
                "barrier_ack:{$gate}",
                "manual_barrier:{$gate}",
                "barrier_source:{$gate}",
            ] as $key) {
                if (Cache::pull($key) !== null) {
                    $cacheCleared++;
                }
            }
            foreach ($cameras as $camera) {
                foreach ($plates as $plate) {
                    if (Cache::pull("cam_dedup:{$gate}:{$camera}:{$plate}") !== null) {
                        $cacheCleared++;
                    }
                }
            }
        }
        Cache::forget('gate_monitor_last_update');

        // 4. Xoá sự kiện camera của các biển test (sau khi đã xử lý phiên để FK nullOnDelete)
        if ($purgeEvents) {
            $q = VehicleEvent::query()->whereIn('detected_plate', $plates);
            if ($gateFilter !== 'both') {
                $q->where('gate_type', $gateFilter);
            }
            $eventsDeleted = $q->delete();
        }
    });
} catch (Throwable $e) {
    fwrite(STDERR, "[LOI] Ghi CSDL that bai, da rollback: " . $e->getMessage() . "\n");
    exit(2);
}

// ---------------------------------------------------------------------------
// Dọn hàng đợi offline SQLite (ngoài transaction)
// ---------------------------------------------------------------------------
// Đường dẫn mới (ALPR_OFFLINE_DB_DIR / ai_service/data/offline_queue) + legacy web root.
$offlineDirs = array_values(array_filter([
    $repoRoot . '/ai_service/data/offline_queue',
    $kioskRoot . '/public/snapshots',
], static fn (string $dir): bool => is_dir($dir)));

$offlineCleared = 0;
if ($purgeOffline) {
    $dbFiles = [];
    foreach ($offlineDirs as $offlineDir) {
        foreach (glob($offlineDir . '/edge_offline_alpr_*.db') ?: [] as $dbFile) {
            $dbFiles[$dbFile] = $dbFile;
        }
    }
    foreach ($dbFiles as $dbFile) {
        try {
            $pdo = new PDO('sqlite:' . $dbFile);
            $pdo->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);
            $rows = (int) $pdo->query('SELECT COUNT(*) FROM offline_camera_events')->fetchColumn();
            if ($rows > 0) {
                $pdo->exec('DELETE FROM offline_camera_events');
                $offlineCleared += $rows;
            }
        } catch (Throwable $e) {
            fwrite(STDERR, "[CANH BAO] Khong don duoc {$dbFile}: " . $e->getMessage() . "\n");
        }
    }
}

// ---------------------------------------------------------------------------
// Tổng kết
// ---------------------------------------------------------------------------
echo "\n----- KET QUA -----\n";
printf(" Phien dong          : %d\n", $closed);
printf(" Phien xoa           : %d\n", $deleted);
printf(" Phien da thanh toan : %d (chi dong, khong xoa)\n", $skippedPaid);
printf(" O do giai phong     : %d\n", $slotsReleased);
printf(" Su kien xoa         : %d\n", $eventsDeleted);
printf(" Khoa cache xoa      : %d\n", $cacheCleared);
printf(" Hang doi offline xoa: %d\n", $offlineCleared);

$stillOpen = VehicleEntryExit::query()
    ->whereIn('plate_normalized', array_values($normalized))
    ->whereNull('exit_time')
    ->count();

printf("\n Phien con mo (phai = 0): %d\n", $stillOpen);

if ($stillOpen === 0) {
    echo " -> SAN SANG: chay lai duoc luong demo (video -> ai_service -> Laravel -> relay).\n";
} else {
    echo " -> CHUA SACH: van con phien mo, lan chay sau se bi Anti-Passback chan.\n";
}

echo "{$line}\n";
exit($stillOpen === 0 ? 0 : 1);
