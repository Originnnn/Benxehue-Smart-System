double _asDouble(dynamic value, [double fallback = 0.0]) {
  if (value is num) return value.toDouble();
  if (value is String) return double.tryParse(value) ?? fallback;
  return fallback;
}

int _asInt(dynamic value, [int fallback = 0]) {
  if (value is int) return value;
  if (value is num) return value.toInt();
  if (value is String) return int.tryParse(value) ?? fallback;
  return fallback;
}

class VetcWallet {
  const VetcWallet({
    required this.id,
    required this.walletCode,
    required this.operatorName,
    required this.walletType,
    required this.billingType,
    required this.billingCycle,
    required this.isPostpaid,
    required this.status,
    required this.balance,
    required this.creditLimit,
    required this.usedCredit,
    required this.availableBalance,
    required this.minThreshold,
    required this.creditPercentage,
    required this.transferSyntax,
    required this.vehicleCount,
    this.contactPerson,
    this.contactPhone,
    this.ownerName,
    this.accessScope,
    this.isOwnedByCurrentUser = true,
    this.canTopup = true,
  });

  factory VetcWallet.fromJson(Map<String, dynamic> json) {
    return VetcWallet(
      id: _asInt(json['id']),
      walletCode: (json['wallet_code'] ?? '').toString(),
      operatorName: (json['operator_name'] ?? '').toString(),
      walletType: (json['wallet_type'] ?? 'enterprise').toString(),
      billingType: (json['billing_type'] ?? 'prepaid').toString(),
      billingCycle: (json['billing_cycle'] ?? 'monthly').toString(),
      isPostpaid: json['is_postpaid'] == true,
      status: (json['status'] ?? 'active').toString(),
      balance: _asDouble(json['balance']),
      creditLimit: _asDouble(json['credit_limit']),
      usedCredit: _asDouble(json['used_credit']),
      availableBalance: _asDouble(json['available_balance']),
      minThreshold: _asDouble(json['min_threshold']),
      creditPercentage: _asDouble(json['credit_percentage']),
      transferSyntax: (json['transfer_syntax'] ?? '').toString(),
      vehicleCount: _asInt(json['vehicle_count']),
      contactPerson: json['contact_person'] as String?,
      contactPhone: json['contact_phone'] as String?,
      ownerName: json['owner_name'] as String?,
      accessScope: json['access_scope'] as String?,
      isOwnedByCurrentUser: json['is_owned_by_current_user'] is bool
          ? json['is_owned_by_current_user'] as bool
          : true,
      canTopup: json['can_topup'] is bool ? json['can_topup'] as bool : true,
    );
  }

  final int id;
  final String walletCode;
  final String operatorName;
  final String walletType;
  final String billingType;
  final String billingCycle;
  final bool isPostpaid;
  final String status;
  final double balance;
  final double creditLimit;
  final double usedCredit;
  final double availableBalance;
  final double minThreshold;
  final double creditPercentage;
  final String transferSyntax;
  final int vehicleCount;
  final String? contactPerson;
  final String? contactPhone;
  final String? ownerName;
  final String? accessScope;
  final bool isOwnedByCurrentUser;
  final bool canTopup;

  VetcWallet applyLiveStatus(VetcWalletStatus status) {
    return VetcWallet(
      id: id,
      walletCode: status.walletCode,
      operatorName: status.operatorName,
      walletType: walletType,
      billingType: status.billingType,
      billingCycle: billingCycle,
      isPostpaid: status.isPostpaid,
      status: this.status,
      balance: status.balance,
      creditLimit: status.creditLimit,
      usedCredit: status.usedCredit,
      availableBalance: status.availableBalance,
      minThreshold: minThreshold,
      creditPercentage: status.creditPercentage,
      transferSyntax: transferSyntax,
      vehicleCount: vehicleCount,
      contactPerson: contactPerson,
      contactPhone: contactPhone,
      ownerName: ownerName,
      accessScope: accessScope,
      isOwnedByCurrentUser: isOwnedByCurrentUser,
      canTopup: canTopup,
    );
  }
}

class VetcRfidTag {
  const VetcRfidTag({
    required this.epcCode,
    required this.tagStatus,
    this.tidCode,
    this.issuedDate,
  });

  factory VetcRfidTag.fromJson(Map<String, dynamic> json) {
    return VetcRfidTag(
      epcCode: (json['epc_code'] ?? '').toString(),
      tagStatus: (json['tag_status'] ?? '').toString(),
      tidCode: json['tid_code'] as String?,
      issuedDate: json['issued_date'] as String?,
    );
  }

  final String epcCode;
  final String tagStatus;
  final String? tidCode;
  final String? issuedDate;
}

class VetcVehicle {
  const VetcVehicle({
    required this.id,
    required this.plateNumber,
    required this.vehicleType,
    required this.operatorName,
    required this.isActive,
    this.plateColor,
    this.driverName,
    this.rfidTag,
  });

  factory VetcVehicle.fromJson(Map<String, dynamic> json) {
    final tagJson = json['rfid_tag'];
    return VetcVehicle(
      id: _asInt(json['id']),
      plateNumber: (json['plate_number'] ?? '').toString(),
      vehicleType: (json['vehicle_type'] ?? '').toString(),
      operatorName: (json['operator_name'] ?? '').toString(),
      isActive: json['is_active'] != false,
      plateColor: json['plate_color'] as String?,
      driverName: json['driver_name'] as String?,
      rfidTag: tagJson is Map<String, dynamic>
          ? VetcRfidTag.fromJson(tagJson)
          : null,
    );
  }

  final int id;
  final String plateNumber;
  final String vehicleType;
  final String operatorName;
  final bool isActive;
  final String? plateColor;
  final String? driverName;
  final VetcRfidTag? rfidTag;
}

class VetcTransaction {
  const VetcTransaction({
    required this.id,
    required this.transactionCode,
    required this.type,
    required this.isCredit,
    required this.amount,
    required this.balanceAfter,
    required this.description,
    required this.createdAtFormatted,
    this.plateNumber,
    this.referenceCode,
  });

  factory VetcTransaction.fromJson(Map<String, dynamic> json) {
    final typeStr = (json['type'] ?? '').toString();
    final isCreditVal = json['is_credit'] is bool
        ? json['is_credit'] as bool
        : const {
            'topup',
            'auto_topup',
            'credit_settlement',
            'refund',
          }.contains(typeStr);

    return VetcTransaction(
      id: _asInt(json['id']),
      transactionCode: (json['transaction_code'] ?? '').toString(),
      type: typeStr,
      isCredit: isCreditVal,
      amount: _asDouble(json['amount']),
      balanceAfter: _asDouble(json['balance_after']),
      description: (json['description'] ?? '').toString(),
      createdAtFormatted:
          (json['created_at_formatted'] ?? json['created_at'] ?? '').toString(),
      plateNumber: json['plate_number'] as String?,
      referenceCode: json['reference_code'] as String?,
    );
  }

  final int id;
  final String transactionCode;
  final String type;
  final bool isCredit;
  final double amount;
  final double balanceAfter;
  final String description;
  final String createdAtFormatted;
  final String? plateNumber;
  final String? referenceCode;

  String get typeLabel {
    switch (type) {
      case 'auto_topup':
        return 'Nạp VietQR tự động';
      case 'topup':
        return 'Nạp quỹ ví';
      case 'credit_usage':
        return 'Ghi nhận công nợ';
      case 'credit_settlement':
        return 'Quyết toán nợ';
      case 'deduct':
        return 'Trừ cước qua cổng';
      case 'refund':
        return 'Hoàn quỹ';
      default:
        return type;
    }
  }
}

class VetcPassage {
  const VetcPassage({
    required this.id,
    required this.plateNumber,
    required this.parkingFee,
    required this.fusionStatus,
    required this.paymentStatus,
    this.entryTimeFormatted,
    this.exitTimeFormatted,
    this.durationMinutes,
    this.paymentMethod,
  });

  factory VetcPassage.fromJson(Map<String, dynamic> json) {
    return VetcPassage(
      id: _asInt(json['id']),
      plateNumber: (json['plate_number'] ?? '').toString(),
      parkingFee: _asDouble(json['parking_fee']),
      fusionStatus: (json['fusion_status'] ?? '').toString(),
      paymentStatus: (json['payment_status'] ?? '').toString(),
      entryTimeFormatted: json['entry_time_formatted'] as String?,
      exitTimeFormatted: json['exit_time_formatted'] as String?,
      durationMinutes: json['duration_minutes'] != null
          ? _asInt(json['duration_minutes'])
          : null,
      paymentMethod: json['payment_method'] as String?,
    );
  }

  final int id;
  final String plateNumber;
  final double parkingFee;
  final String fusionStatus;
  final String paymentStatus;
  final String? entryTimeFormatted;
  final String? exitTimeFormatted;
  final int? durationMinutes;
  final String? paymentMethod;
}

class VietQrPayload {
  const VietQrPayload({
    required this.bankId,
    required this.bankName,
    required this.accountNo,
    required this.accountName,
    required this.amount,
    required this.transferSyntax,
    required this.qrImageUrl,
    required this.emvCoPayload,
    this.topupCode,
    this.expiresAt,
    this.status = 'pending',
  });

  factory VietQrPayload.fromJson(Map<String, dynamic> json) {
    return VietQrPayload(
      bankId: (json['bank_id'] ?? 'VCB').toString(),
      bankName: (json['bank_name'] ?? 'Vietcombank').toString(),
      accountNo: (json['account_no'] ?? '').toString(),
      accountName: (json['account_name'] ?? '').toString(),
      amount: _asInt(json['amount']),
      transferSyntax: (json['transfer_syntax'] ?? '').toString(),
      qrImageUrl: (json['qr_image_url'] ?? '').toString(),
      emvCoPayload: (json['emvco_payload'] ?? '').toString(),
      topupCode: json['topup_code']?.toString(),
      expiresAt: json['expires_at'] is String
          ? DateTime.tryParse(json['expires_at'] as String)?.toUtc()
          : null,
      status: (json['status'] ?? 'pending').toString(),
    );
  }

  final String bankId;
  final String bankName;
  final String accountNo;
  final String accountName;
  final int amount;
  final String transferSyntax;
  final String qrImageUrl;
  final String emvCoPayload;
  final String? topupCode;
  final DateTime? expiresAt;
  final String status;
}

class VetcWalletStatus {
  const VetcWalletStatus({
    required this.walletCode,
    required this.operatorName,
    required this.billingType,
    required this.isPostpaid,
    required this.balance,
    required this.creditLimit,
    required this.usedCredit,
    required this.availableBalance,
    required this.creditPercentage,
    this.latestTransactionId,
    this.latestTransactionCode,
    this.latestTransactionAmount,
  });

  factory VetcWalletStatus.fromJson(Map<String, dynamic> json) {
    final walletJson = json['wallet'] as Map<String, dynamic>? ?? const {};
    final latestTx = json['latest_transaction'] as Map<String, dynamic>?;

    return VetcWalletStatus(
      walletCode: (walletJson['wallet_code'] ?? '').toString(),
      operatorName: (walletJson['operator_name'] ?? '').toString(),
      billingType: (walletJson['billing_type'] ?? 'prepaid').toString(),
      isPostpaid: walletJson['is_postpaid'] == true,
      balance: _asDouble(walletJson['balance']),
      creditLimit: _asDouble(walletJson['credit_limit']),
      usedCredit: _asDouble(walletJson['used_credit']),
      availableBalance: _asDouble(walletJson['available_balance']),
      creditPercentage: _asDouble(walletJson['credit_percentage']),
      latestTransactionId: latestTx?['id'] != null
          ? _asInt(latestTx!['id'])
          : null,
      latestTransactionCode: latestTx?['transaction_code']?.toString(),
      latestTransactionAmount: latestTx?['amount'] != null
          ? _asDouble(latestTx!['amount'])
          : null,
    );
  }

  final String walletCode;
  final String operatorName;
  final String billingType;
  final bool isPostpaid;
  final double balance;
  final double creditLimit;
  final double usedCredit;
  final double availableBalance;
  final double creditPercentage;
  final int? latestTransactionId;
  final String? latestTransactionCode;
  final double? latestTransactionAmount;
}

/// Trạng thái đơn nạp VietQR do server quyết định.
class VetcTopupOrder {
  const VetcTopupOrder({
    required this.topupCode,
    required this.status,
    required this.amount,
    this.walletCode = '',
    this.walletBalance,
    this.walletAvailableBalance,
    this.expiresAt,
    this.paidAt,
  });

  factory VetcTopupOrder.fromJson(Map<String, dynamic> data) {
    final order = data['order'] as Map<String, dynamic>? ?? const {};
    final wallet = data['wallet'] as Map<String, dynamic>? ?? const {};
    final expiresAt = order['expires_at'];
    final paidAt = order['paid_at'];

    return VetcTopupOrder(
      topupCode: (order['topup_code'] ?? '').toString(),
      status: (order['status'] ?? 'pending').toString(),
      amount: _asDouble(order['amount']),
      walletCode: (order['wallet_code'] ?? wallet['wallet_code'] ?? '')
          .toString(),
      walletBalance: wallet['balance'] is num
          ? _asDouble(wallet['balance'])
          : null,
      walletAvailableBalance: wallet['available_balance'] is num
          ? _asDouble(wallet['available_balance'])
          : null,
      expiresAt: expiresAt is String
          ? DateTime.tryParse(expiresAt)?.toUtc()
          : null,
      paidAt: paidAt is String ? DateTime.tryParse(paidAt)?.toUtc() : null,
    );
  }

  final String topupCode;
  final String status;
  final double amount;
  final String walletCode;
  final double? walletBalance;
  final double? walletAvailableBalance;
  final DateTime? expiresAt;
  final DateTime? paidAt;

  bool get isPaid => status == 'paid';

  bool get isExpired => status == 'expired' || status == 'cancelled';

  bool get needsReview => status == 'review';

  bool get isPending => status == 'pending';
}

class VetcPreset {
  const VetcPreset({
    required this.walletCode,
    required this.operatorName,
    required this.billingType,
    this.samplePlate,
  });

  factory VetcPreset.fromJson(Map<String, dynamic> json) {
    return VetcPreset(
      walletCode: (json['wallet_code'] ?? '').toString(),
      operatorName: (json['operator_name'] ?? '').toString(),
      billingType: (json['billing_type'] ?? 'prepaid').toString(),
      samplePlate: json['sample_plate'] as String?,
    );
  }

  final String walletCode;
  final String operatorName;
  final String billingType;
  final String? samplePlate;
}

class VetcCardBundle {
  const VetcCardBundle({
    required this.wallet,
    required this.vehicles,
    required this.recentTransactions,
    required this.recentPassages,
    this.matchedVehicle,
    this.topupQr,
  });

  factory VetcCardBundle.fromJson(Map<String, dynamic> json) {
    final walletMap = json['wallet'] as Map<String, dynamic>? ?? const {};
    final matchedMap = json['matched_vehicle'];
    final qrMap = json['topup_qr'];
    final vehiclesList = json['vehicles'] as List? ?? const [];
    final txList = json['recent_transactions'] as List? ?? const [];
    final passageList = json['recent_passages'] as List? ?? const [];

    return VetcCardBundle(
      wallet: VetcWallet.fromJson(walletMap),
      matchedVehicle: matchedMap is Map<String, dynamic>
          ? VetcVehicle.fromJson(matchedMap)
          : null,
      vehicles: vehiclesList
          .whereType<Map<String, dynamic>>()
          .map(VetcVehicle.fromJson)
          .toList(),
      recentTransactions: txList
          .whereType<Map<String, dynamic>>()
          .map(VetcTransaction.fromJson)
          .toList(),
      recentPassages: passageList
          .whereType<Map<String, dynamic>>()
          .map(VetcPassage.fromJson)
          .toList(),
      topupQr: qrMap is Map<String, dynamic>
          ? VietQrPayload.fromJson(qrMap)
          : null,
    );
  }

  final VetcWallet wallet;
  final VetcVehicle? matchedVehicle;
  final List<VetcVehicle> vehicles;
  final List<VetcTransaction> recentTransactions;
  final List<VetcPassage> recentPassages;
  final VietQrPayload? topupQr;
}

class FleetSession {
  const FleetSession({
    required this.id,
    required this.sessionUuid,
    required this.plateNumber,
    required this.vehicleType,
    required this.operatorName,
    required this.isActive,
    required this.parkingFee,
    required this.paymentStatus,
    required this.fusionStatus,
    this.entryTimeFormatted,
    this.exitTimeFormatted,
    this.durationMinutes,
    this.snapshotUrl,
    this.exitSnapshotUrl,
    this.parkingSlotCode,
    this.parkingZoneName,
    this.lane = 'Cổng Smart Gate',
  });

  factory FleetSession.fromJson(Map<String, dynamic> json) {
    return FleetSession(
      id: _asInt(json['id']),
      sessionUuid: (json['session_uuid'] ?? '').toString(),
      plateNumber: (json['plate_number'] ?? '').toString(),
      vehicleType: (json['vehicle_type'] ?? 'Phương tiện').toString(),
      operatorName: (json['operator_name'] ?? '').toString(),
      isActive: json['is_active'] == true,
      parkingFee: _asDouble(json['parking_fee']),
      paymentStatus: (json['payment_status'] ?? 'unpaid').toString(),
      fusionStatus: (json['fusion_status'] ?? 'pending').toString(),
      entryTimeFormatted: json['entry_time_formatted'] as String?,
      exitTimeFormatted: json['exit_time_formatted'] as String?,
      durationMinutes: json['duration_minutes'] != null
          ? _asInt(json['duration_minutes'])
          : null,
      snapshotUrl: json['snapshot_url'] as String?,
      exitSnapshotUrl: json['exit_snapshot_url'] as String?,
      parkingSlotCode: json['parking_slot_code'] as String?,
      parkingZoneName: json['parking_zone_name'] as String?,
      lane: (json['lane'] ?? 'Cổng Smart Gate').toString(),
    );
  }

  final int id;
  final String sessionUuid;
  final String plateNumber;
  final String vehicleType;
  final String operatorName;
  final bool isActive;
  final double parkingFee;
  final String paymentStatus;
  final String fusionStatus;
  final String? entryTimeFormatted;
  final String? exitTimeFormatted;
  final int? durationMinutes;
  final String? snapshotUrl;
  final String? exitSnapshotUrl;
  final String? parkingSlotCode;
  final String? parkingZoneName;
  final String lane;
}
