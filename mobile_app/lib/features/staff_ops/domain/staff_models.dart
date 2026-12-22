/// Domain models for Staff Field Operations (Stage 2).
library;

import 'utility_meter_math.dart';

class UtilityPreviewBundle {
  const UtilityPreviewBundle({
    required this.kioskId,
    required this.kioskCode,
    required this.kioskName,
    required this.floor,
    required this.contractId,
    required this.contractCode,
    required this.customerName,
    required this.customerPhone,
    required this.electricityOldIndex,
    required this.waterOldIndex,
    required this.previousBillingMonth,
    required this.electricityRate,
    required this.waterRate,
    required this.serviceFee,
    required this.hasCustomRate,
    this.electricityMaxIndex = 10000,
    this.waterMaxIndex = 10000,
  });

  final int kioskId;
  final String kioskCode;
  final String kioskName;
  final String floor;
  final int contractId;
  final String contractCode;
  final String customerName;
  final String customerPhone;
  final double electricityOldIndex;
  final double waterOldIndex;
  final String? previousBillingMonth;
  final double electricityRate;
  final double waterRate;
  final double serviceFee;
  final bool hasCustomRate;
  final double electricityMaxIndex;
  final double waterMaxIndex;

  factory UtilityPreviewBundle.fromJson(Map<String, dynamic> json) {
    final kiosk = json['kiosk'] as Map<String, dynamic>? ?? const {};
    final contract = json['contract'] as Map<String, dynamic>? ?? const {};
    final prev = json['previous_reading'] as Map<String, dynamic>? ?? const {};
    final rates = json['rates'] as Map<String, dynamic>? ?? const {};
    final elecOld = (prev['electricity_old_index'] as num?)?.toDouble() ?? 0.0;
    final waterOld = (prev['water_old_index'] as num?)?.toDouble() ?? 0.0;

    return UtilityPreviewBundle(
      kioskId: (kiosk['id'] as num?)?.toInt() ?? 0,
      kioskCode: kiosk['code'] as String? ?? '---',
      kioskName: kiosk['name'] as String? ?? '---',
      floor: kiosk['floor'] as String? ?? 'Tầng 1',
      contractId: (contract['id'] as num?)?.toInt() ?? 0,
      contractCode: contract['reference_code'] as String? ?? '---',
      customerName: contract['customer_name'] as String? ?? '---',
      customerPhone: contract['customer_phone'] as String? ?? '---',
      electricityOldIndex: elecOld,
      waterOldIndex: waterOld,
      previousBillingMonth: prev['billing_month'] as String?,
      electricityRate:
          (rates['electricity_rate'] as num?)?.toDouble() ?? 3500.0,
      waterRate: (rates['water_rate'] as num?)?.toDouble() ?? 12000.0,
      serviceFee: (rates['service_fee'] as num?)?.toDouble() ?? 100000.0,
      hasCustomRate: rates['has_custom_rate'] as bool? ?? false,
      electricityMaxIndex:
          (prev['electricity_max_index'] as num?)?.toDouble() ??
          UtilityMeterMath.cycleMaximum(elecOld),
      waterMaxIndex:
          (prev['water_max_index'] as num?)?.toDouble() ??
          UtilityMeterMath.cycleMaximum(waterOld),
    );
  }
}

class UtilityBillSubmissionResult {
  const UtilityBillSubmissionResult({
    required this.id,
    required this.referenceCode,
    required this.billingMonth,
    required this.totalAmount,
    required this.status,
    required this.kioskCode,
    required this.customerName,
    this.photoUrl,
  });

  final int id;
  final String referenceCode;
  final String billingMonth;
  final double totalAmount;
  final String status;
  final String? kioskCode;
  final String? customerName;
  final String? photoUrl;

  factory UtilityBillSubmissionResult.fromJson(Map<String, dynamic> json) {
    return UtilityBillSubmissionResult(
      id: (json['id'] as num?)?.toInt() ?? 0,
      referenceCode: json['reference_code'] as String? ?? '---',
      billingMonth: json['billing_month'] as String? ?? '',
      totalAmount: (json['total_amount'] as num?)?.toDouble() ?? 0.0,
      status: json['status'] as String? ?? 'pending',
      kioskCode: json['kiosk_code'] as String?,
      customerName: json['customer_name'] as String?,
      photoUrl: json['photo_url'] as String?,
    );
  }
}

class KioskMetaItem {
  const KioskMetaItem({
    required this.id,
    required this.code,
    required this.name,
    required this.floor,
    required this.status,
    this.customerId,
    this.customerName,
    this.customerPhone,
    this.contractId,
    this.contractCode,
  });

  final int id;
  final String code;
  final String name;
  final String floor;
  final String status;
  final int? customerId;
  final String? customerName;
  final String? customerPhone;
  final int? contractId;
  final String? contractCode;

  factory KioskMetaItem.fromJson(Map<String, dynamic> json) {
    return KioskMetaItem(
      id: (json['id'] as num?)?.toInt() ?? 0,
      code: json['code'] as String? ?? '---',
      name: json['name'] as String? ?? '',
      floor: json['floor'] as String? ?? 'Tầng 1',
      status: json['status'] as String? ?? '',
      customerId: (json['customer_id'] as num?)?.toInt(),
      customerName: json['customer_name'] as String?,
      customerPhone: json['customer_phone'] as String?,
      contractId: (json['contract_id'] as num?)?.toInt(),
      contractCode: json['contract_code'] as String?,
    );
  }
}

class ViolationCatalogItem {
  const ViolationCatalogItem({
    required this.id,
    required this.code,
    required this.name,
    required this.severity,
    required this.fineAmount,
    this.description,
  });

  final int id;
  final String code;
  final String name;
  final String severity;
  final double fineAmount;
  final String? description;

  factory ViolationCatalogItem.fromJson(Map<String, dynamic> json) {
    return ViolationCatalogItem(
      id: (json['id'] as num?)?.toInt() ?? 0,
      code: json['code'] as String? ?? '',
      name: json['name'] as String? ?? '',
      severity: json['severity'] as String? ?? 'low',
      fineAmount: (json['fine_amount'] as num?)?.toDouble() ?? 0.0,
      description: json['description'] as String?,
    );
  }
}

class ViolationsMetaBundle {
  const ViolationsMetaBundle({required this.kiosks, required this.catalogs});

  final List<KioskMetaItem> kiosks;
  final List<ViolationCatalogItem> catalogs;

  factory ViolationsMetaBundle.fromJson(Map<String, dynamic> json) {
    final kList = json['kiosks'] as List? ?? const [];
    final cList = json['catalogs'] as List? ?? const [];

    return ViolationsMetaBundle(
      kiosks: kList
          .whereType<Map<String, dynamic>>()
          .map(KioskMetaItem.fromJson)
          .toList(),
      catalogs: cList
          .whereType<Map<String, dynamic>>()
          .map(ViolationCatalogItem.fromJson)
          .toList(),
    );
  }
}

class ViolationSubmissionResult {
  const ViolationSubmissionResult({
    required this.id,
    required this.referenceCode,
    required this.title,
    required this.fineAmount,
    this.kioskCode,
    this.customerName,
    required this.evidenceCount,
  });

  final int id;
  final String referenceCode;
  final String title;
  final double fineAmount;
  final String? kioskCode;
  final String? customerName;
  final int evidenceCount;

  factory ViolationSubmissionResult.fromJson(Map<String, dynamic> json) {
    return ViolationSubmissionResult(
      id: (json['id'] as num?)?.toInt() ?? 0,
      referenceCode: json['reference_code'] as String? ?? '---',
      title: json['title'] as String? ?? '',
      fineAmount: (json['fine_amount'] as num?)?.toDouble() ?? 0.0,
      kioskCode: json['kiosk_code'] as String?,
      customerName: json['customer_name'] as String?,
      evidenceCount: (json['evidence_count'] as num?)?.toInt() ?? 0,
    );
  }
}

class GateLaneInfo {
  const GateLaneInfo({
    required this.gateType,
    required this.barrierState,
    required this.detectedPlate,
    required this.operatorName,
    required this.vehicleType,
    required this.fee,
    required this.paymentStatus,
    required this.isRecent,
    this.eventTime,
  });

  final String gateType;
  final String barrierState;
  final String detectedPlate;
  final String operatorName;
  final String vehicleType;
  final double fee;
  final String paymentStatus;
  final bool isRecent;
  final String? eventTime;

  bool get isBarrierOpen => barrierState.toLowerCase().contains('open');

  factory GateLaneInfo.fromJson(Map<String, dynamic> json) {
    return GateLaneInfo(
      gateType: json['gate_type'] as String? ?? 'in',
      barrierState: json['barrier_state'] as String? ?? 'closed',
      detectedPlate: json['detected_plate'] as String? ?? 'CHỜ XE...',
      operatorName: json['operator_name'] as String? ?? 'Khách vãng lai',
      vehicleType: json['vehicle_type'] as String? ?? 'bus_45',
      fee: (json['fee'] as num?)?.toDouble() ?? 0.0,
      paymentStatus: json['payment_status'] as String? ?? 'pending',
      isRecent: json['is_recent'] as bool? ?? false,
      eventTime: json['event_time'] as String?,
    );
  }
}

class GateMonitorSummary {
  const GateMonitorSummary({
    required this.serverTime,
    required this.laneIn,
    required this.laneOut,
    required this.recentCount,
    this.vehiclesInYard = 0,
    this.todayEntries = 0,
    this.todayExits = 0,
    this.rfidInOnline = true,
    this.rfidOutOnline = true,
    this.camInOnline = true,
    this.camOutOnline = true,
  });

  final String serverTime;
  final GateLaneInfo laneIn;
  final GateLaneInfo laneOut;
  final int recentCount;
  final int vehiclesInYard;
  final int todayEntries;
  final int todayExits;
  final bool rfidInOnline;
  final bool rfidOutOnline;
  final bool camInOnline;
  final bool camOutOnline;

  factory GateMonitorSummary.fromJson(Map<String, dynamic> json) {
    final inJson = json['lane_in'] as Map<String, dynamic>? ?? const {};
    final outJson = json['lane_out'] as Map<String, dynamic>? ?? const {};
    final history = json['recent_history'] as List? ?? const [];
    final stats = json['stats'] as Map<String, dynamic>? ?? const {};
    final hardware = json['hardware'] as Map<String, dynamic>? ?? const {};

    return GateMonitorSummary(
      serverTime: json['server_time'] as String? ?? '',
      laneIn: GateLaneInfo.fromJson(inJson),
      laneOut: GateLaneInfo.fromJson(outJson),
      recentCount: history.length,
      vehiclesInYard: (stats['vehicles_in_yard'] as num?)?.toInt() ?? 0,
      todayEntries: (stats['today_entries'] as num?)?.toInt() ?? 0,
      todayExits: (stats['today_exits'] as num?)?.toInt() ?? 0,
      rfidInOnline: hardware['rfid_in_online'] != false,
      rfidOutOnline: hardware['rfid_out_online'] != false,
      camInOnline: hardware['cam_in_online'] != false,
      camOutOnline: hardware['cam_out_online'] != false,
    );
  }
}

class StaffKioskItem {
  const StaffKioskItem({
    required this.id,
    required this.code,
    required this.name,
    required this.floor,
    required this.area,
    required this.status,
    required this.rentalType,
    required this.isOccupied,
    this.customerId,
    this.customerName,
    this.customerPhone,
    this.contractId,
    this.contractCode,
    this.contractEndDate,
    this.isBilledThisMonth = false,
    this.thisMonthBillStatus,
    this.thisMonthBillAmount = 0.0,
    this.pendingViolationsCount = 0,
    this.billingPeriod,
  });

  final int id;
  final String code;
  final String name;
  final String floor;
  final double area;
  final String status;
  final String rentalType;
  final bool isOccupied;
  final int? customerId;
  final String? customerName;
  final String? customerPhone;
  final int? contractId;
  final String? contractCode;
  final String? contractEndDate;
  final bool isBilledThisMonth;
  final String? thisMonthBillStatus;
  final double thisMonthBillAmount;
  final int pendingViolationsCount;
  final String? billingPeriod;

  bool get isAvailable => status.toLowerCase() == 'available' && !isOccupied;
  bool get isMaintenance => status.toLowerCase() == 'maintenance';

  factory StaffKioskItem.fromJson(Map<String, dynamic> json) {
    return StaffKioskItem(
      id: (json['id'] as num?)?.toInt() ?? 0,
      code: json['code'] as String? ?? '---',
      name: json['name'] as String? ?? '',
      floor: json['floor'] as String? ?? 'Tầng 1',
      area: (json['area'] as num?)?.toDouble() ?? 0.0,
      status: json['status'] as String? ?? 'available',
      rentalType: json['rental_type'] as String? ?? 'Mặt bằng',
      isOccupied: json['is_occupied'] as bool? ?? false,
      customerId: (json['customer_id'] as num?)?.toInt(),
      customerName: json['customer_name'] as String?,
      customerPhone: json['customer_phone'] as String?,
      contractId: (json['contract_id'] as num?)?.toInt(),
      contractCode: json['contract_code'] as String?,
      contractEndDate: json['contract_end_date'] as String?,
      isBilledThisMonth: json['is_billed_this_month'] as bool? ?? false,
      thisMonthBillStatus: json['this_month_bill_status'] as String?,
      thisMonthBillAmount:
          (json['this_month_bill_amount'] as num?)?.toDouble() ?? 0.0,
      pendingViolationsCount:
          (json['pending_violations_count'] as num?)?.toInt() ?? 0,
      billingPeriod: json['billing_period']?.toString(),
    );
  }
}

class StaffKioskDirectorySummary {
  const StaffKioskDirectorySummary({
    required this.totalKiosks,
    required this.occupiedKiosks,
    required this.availableKiosks,
    required this.maintenanceKiosks,
    required this.availableFloors,
    this.billingPeriod,
  });

  final int totalKiosks;
  final int occupiedKiosks;
  final int availableKiosks;
  final int maintenanceKiosks;
  final List<String> availableFloors;
  final String? billingPeriod;

  factory StaffKioskDirectorySummary.fromJson(Map<String, dynamic> json) {
    final floors = (json['available_floors'] as List? ?? const [])
        .map((e) => e.toString())
        .toList();
    return StaffKioskDirectorySummary(
      totalKiosks: (json['total_kiosks'] as num?)?.toInt() ?? 0,
      occupiedKiosks: (json['occupied_kiosks'] as num?)?.toInt() ?? 0,
      availableKiosks: (json['available_kiosks'] as num?)?.toInt() ?? 0,
      maintenanceKiosks: (json['maintenance_kiosks'] as num?)?.toInt() ?? 0,
      availableFloors: floors,
      billingPeriod: json['billing_period']?.toString(),
    );
  }
}

class StaffKioskDirectoryBundle {
  const StaffKioskDirectoryBundle({
    required this.summary,
    required this.kiosks,
  });

  final StaffKioskDirectorySummary summary;
  final List<StaffKioskItem> kiosks;

  factory StaffKioskDirectoryBundle.fromJson(Map<String, dynamic> json) {
    final summaryJson = json['summary'] as Map<String, dynamic>? ?? const {};
    final list = json['data'] as List? ?? const [];
    return StaffKioskDirectoryBundle(
      summary: StaffKioskDirectorySummary.fromJson(summaryJson),
      kiosks: list
          .map((item) => StaffKioskItem.fromJson(item as Map<String, dynamic>))
          .toList(),
    );
  }
}
