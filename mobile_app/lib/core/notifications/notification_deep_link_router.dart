import 'package:flutter/material.dart';

import '../../features/merchant/presentation/invoice_vat_detail_screen.dart';
import '../../features/merchant/presentation/merchant_violations_screen.dart';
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

    if (type == 'utility_paid' || type == 'utility_bill' || type == 'utility') {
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

    if (type == 'fleet_gate_issue' || type == 'gate_passage' || type == 'vetc') {
      final sessionId = _parseInt(data['session_id']);
      final plate = (data['plate_number'] ?? '').toString();
      if (sessionId != null && sessionId > 0) {
        return ParkingSessionDetailScreen(sessionId: sessionId, plateNumber: plate);
      }
    }

    return const NotificationsCenterScreen();
  }

  /// Mở màn hình đích thông qua `appNavigatorKey` (an toàn cả khi app vừa cold-start).
  static void openFromPayload(Map<String, dynamic> data) {
    final target = resolveTargetScreen(data);
    void pushNow() {
      final nav = appNavigatorKey.currentState;
      if (nav == null) return;
      nav.push(MaterialPageRoute<void>(builder: (_) => target));
    }

    if (appNavigatorKey.currentState != null) {
      pushNow();
    } else {
      WidgetsBinding.instance.addPostFrameCallback((_) => pushNow());
    }
  }
}
