import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:benxehue_mobile/features/staff_ops/data/staff_repository.dart';
import 'package:benxehue_mobile/features/staff_ops/domain/staff_models.dart';
import 'package:benxehue_mobile/features/staff_ops/presentation/staff_kiosk_directory_screen.dart';

class FakeStaffKioskRepository implements StaffRepository {
  @override
  dynamic noSuchMethod(Invocation invocation) => null;

  @override
  Future<StaffKioskDirectoryBundle> fetchKiosksDirectory({
    String? floor,
    String? status,
    String? search,
  }) async {
    return const StaffKioskDirectoryBundle(
      summary: StaffKioskDirectorySummary(
        totalKiosks: 48,
        occupiedKiosks: 42,
        availableKiosks: 4,
        maintenanceKiosks: 2,
        availableFloors: ['Tầng 1', 'Tầng 2', 'Ngoài trời'],
      ),
      kiosks: [
        StaffKioskItem(
          id: 101,
          code: 'KS-101',
          name: 'Cafe Bến Nam',
          floor: 'Tầng 1',
          area: 25.5,
          status: 'occupied',
          rentalType: 'Kiosk Tiêu Chuẩn',
          isOccupied: true,
          customerId: 1,
          customerName: 'Trần Văn Chủ',
          customerPhone: '0988776655',
          contractId: 10,
          contractCode: 'HD-2026-001',
          isBilledThisMonth: false,
          pendingViolationsCount: 1,
        ),
        StaffKioskItem(
          id: 202,
          code: 'KS-202',
          name: 'Quầy Bánh Mì',
          floor: 'Tầng 2',
          area: 18.0,
          status: 'available',
          rentalType: 'Mặt bằng mở',
          isOccupied: false,
          isBilledThisMonth: false,
        ),
      ],
    );
  }
}

void main() {
  testWidgets('StaffKioskDirectoryScreen renders summary stats, kiosk list, and action buttons', (tester) async {
    tester.view.physicalSize = const Size(1080, 2400);
    tester.view.devicePixelRatio = 2.5;
    addTearDown(tester.view.reset);

    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          staffRepositoryProvider.overrideWithValue(FakeStaffKioskRepository()),
        ],
        child: const MaterialApp(
          home: StaffKioskDirectoryScreen(),
        ),
      ),
    );
    await tester.pumpAndSettle();

    // 1. Kiểm tra AppBar tiêu đề
    expect(find.text('Giám Sát Mặt Bằng Kiosk'), findsOneWidget);

    // 2. Kiểm tra Header tổng quan
    expect(find.text('Hiện Trạng Mặt Bằng Kiosk'), findsOneWidget);
    expect(find.text('48 Kiosk'), findsOneWidget);
    expect(find.text('42'), findsOneWidget); // Đang thuê
    expect(find.text('4'), findsOneWidget); // Còn trống
    expect(find.text('2'), findsOneWidget); // Bảo trì / Sửa

    // 3. Kiểm tra danh sách Kiosk
    expect(find.text('KS-101'), findsOneWidget);
    expect(find.text('Cafe Bến Nam'), findsOneWidget);
    expect(find.textContaining('Chủ hộ: Trần Văn Chủ'), findsOneWidget);
    expect(find.text('0988776655'), findsOneWidget);
    expect(find.text('Chưa chốt số T${DateTime.now().month}'), findsOneWidget);
    expect(find.textContaining('vi phạm trật tự'), findsOneWidget);

    // 4. Kiểm tra Kiosk còn trống
    expect(find.text('KS-202'), findsOneWidget);
    expect(find.text('Quầy Bánh Mì'), findsOneWidget);
    expect(find.text('Còn trống'), findsNWidgets(3));

    // 5. Kiểm tra các nút tác nghiệp nhanh
    expect(find.text('Ghi Điện Nước'), findsNWidgets(2));
    expect(find.text('Lập Biên Bản'), findsNWidgets(2));
  });
}
