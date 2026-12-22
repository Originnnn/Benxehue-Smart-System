import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../features/auth/application/auth_controller.dart';
import '../../features/auth/domain/auth_models.dart';
import '../../features/auth/presentation/force_password_change_screen.dart';
import '../../features/auth/presentation/welcome_screen.dart';
import '../../features/merchant/presentation/invoice_vat_detail_screen.dart';
import '../../features/merchant/presentation/merchant_violations_screen.dart';
import '../../features/staff_ops/presentation/gate_emergency_screen.dart';
import '../../features/vetc_portal/presentation/notifications_center_screen.dart';
import '../../features/vetc_portal/presentation/parking_session_detail_screen.dart';

/// NavigatorKey toàn cục để điều hướng trực tiếp khi người dùng bấm vào Push Notification FCM.
final GlobalKey<NavigatorState> appNavigatorKey = GlobalKey<NavigatorState>();

class NotificationDeepLinkRouter {
  NotificationDeepLinkRouter._();

  static int? _parseInt(dynamic raw) {
    if (raw == null) return null;
    if (raw is int) return raw;
    return int.tryParse(raw.toString());
  }

  /// Phân giải Widget đích từ payload `data` của thông báo FCM.
  static Widget resolveTargetScreen(Map<String, dynamic> data) {
    final type = (data['type'] ?? '').toString().toLowerCase().trim();

    if (type == 'utility_paid' ||
        type == 'utility_bill_issued' ||
        type == 'utility_bill' ||
        type == 'utility') {
      final billId = _parseInt(data['bill_id'] ?? data['id']);
      return InvoiceVatDetailScreen(invoiceType: 'utility', invoiceId: billId);
    }

    if (type == 'rent_paid' || type == 'rent_schedule' || type == 'rent') {
      final scheduleId = _parseInt(data['schedule_id'] ?? data['id']);
      return InvoiceVatDetailScreen(invoiceType: 'rent', invoiceId: scheduleId);
    }

    if (type == 'violation' || type == 'kiosk_violation') {
      return const MerchantViolationsScreen();
    }

    if (type == 'fleet_gate_issue' ||
        type == 'gate_passage' ||
        type == 'vetc' ||
        type == 'vetc_deduction') {
      final sessionId = _parseInt(data['session_id']);
      final plate = (data['plate_number'] ?? '').toString();
      if (sessionId != null && sessionId > 0) {
        return ParkingSessionDetailScreen(
          sessionId: sessionId,
          plateNumber: plate,
        );
      }
    }

    if (type == 'rfid_mismatch') {
      return const GateEmergencyScreen();
    }

    return const NotificationsCenterScreen();
  }

  /// Mở màn hình đích thông qua `appNavigatorKey` (an toàn cả khi app vừa cold-start).
  static void openFromPayload(Map<String, dynamic> data) {
    final safeData = Map<String, dynamic>.from(data);
    void pushNow() {
      final nav = appNavigatorKey.currentState;
      if (nav == null) return;
      nav.push(
        MaterialPageRoute<void>(
          builder: (_) => NotificationDeepLinkGate(data: safeData),
        ),
      );
    }

    if (appNavigatorKey.currentState != null) {
      pushNow();
    } else {
      WidgetsBinding.instance.addPostFrameCallback((_) => pushNow());
    }
  }

  /// Chỉ payload thuộc capability của người đang đăng nhập mới được mở.
  static bool isPayloadAllowed(Map<String, dynamic> data, AuthSession session) {
    if (session.user.mustChangePassword) return false;
    final type = (data['type'] ?? '').toString().toLowerCase().trim();
    const merchantTypes = {
      'utility_paid',
      'utility_bill_issued',
      'utility_bill',
      'utility',
      'rent_paid',
      'rent_schedule',
      'rent',
      'violation',
      'kiosk_violation',
    };
    const fleetTypes = {
      'fleet_gate_issue',
      'gate_passage',
      'vetc',
      'vetc_deduction',
    };
    if (merchantTypes.contains(type)) {
      return session.capabilities.canAccessMerchant;
    }
    if (fleetTypes.contains(type)) {
      return session.capabilities.canAccessVetcFleet;
    }
    if (type == 'rfid_mismatch') {
      return session.capabilities.canAccessStaffOps;
    }
    return true;
  }
}

/// Cổng bảo vệ mọi deep link FCM trước khi mở màn hình đích.
class NotificationDeepLinkGate extends ConsumerWidget {
  const NotificationDeepLinkGate({super.key, required this.data});

  final Map<String, dynamic> data;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final session = ref.watch(
      authControllerProvider.select((state) => state.session),
    );
    if (session == null) {
      return const WelcomeScreen();
    }
    if (session.user.mustChangePassword) {
      return const ForcePasswordChangeScreen();
    }
    if (!NotificationDeepLinkRouter.isPayloadAllowed(data, session)) {
      return const _DeepLinkDeniedScreen();
    }
    return NotificationDeepLinkRouter.resolveTargetScreen(data);
  }
}

class _DeepLinkDeniedScreen extends StatelessWidget {
  const _DeepLinkDeniedScreen();

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Thông báo')),
      body: const SafeArea(
        child: Center(
          child: Padding(
            padding: EdgeInsets.all(24),
            child: Text(
              'Bạn không có quyền mở thông báo này.',
              textAlign: TextAlign.center,
            ),
          ),
        ),
      ),
    );
  }
}
