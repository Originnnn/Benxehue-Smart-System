/// Domain models cho Phân hệ Tiểu thương Kiosk (Chặng 3)
class MerchantProfile {
  const MerchantProfile({
    required this.id,
    required this.code,
    required this.name,
    required this.phone,
    required this.email,
    this.idCardNumber,
    this.address,
  });

  factory MerchantProfile.fromJson(Map<String, dynamic> json) {
    return MerchantProfile(
      id: (json['id'] as num?)?.toInt() ?? 0,
      code: (json['code'] ?? '').toString(),
      name: (json['name'] ?? 'Tiểu thương').toString(),
      phone: (json['phone'] ?? '').toString(),
      email: (json['email'] ?? '').toString(),
      idCardNumber: json['id_card_number']?.toString(),
      address: json['address']?.toString(),
    );
  }

  final int id;
  final String code;
  final String name;
  final String phone;
  final String email;
  final String? idCardNumber;
  final String? address;
}

class MerchantSummary {
  const MerchantSummary({
    required this.activeKiosksCount,
    required this.unpaidBillsCount,
    required this.unpaidBillsTotal,
    required this.activeViolationsCount,
    this.unpaidRentCount = 0,
    this.unpaidRentTotal = 0.0,
  });

  factory MerchantSummary.fromJson(Map<String, dynamic> json) {
    return MerchantSummary(
      activeKiosksCount: (json['active_kiosks_count'] as num?)?.toInt() ?? 0,
      unpaidBillsCount: (json['unpaid_bills_count'] as num?)?.toInt() ?? 0,
      unpaidBillsTotal: (json['unpaid_bills_total'] as num?)?.toDouble() ?? 0.0,
      activeViolationsCount: (json['active_violations_count'] as num?)?.toInt() ?? 0,
      unpaidRentCount: (json['unpaid_rent_count'] as num?)?.toInt() ?? 0,
      unpaidRentTotal: (json['unpaid_rent_total'] as num?)?.toDouble() ?? 0.0,
    );
  }

  final int activeKiosksCount;
  final int unpaidBillsCount;
  final double unpaidBillsTotal;
  final int activeViolationsCount;
  final int unpaidRentCount;
  final double unpaidRentTotal;
}

class MerchantKiosk {
  const MerchantKiosk({
    required this.contractId,
    required this.contractCode,
    this.startDate,
    this.endDate,
    required this.contractStatus,
    required this.totalAmount,
    required this.depositAmount,
    this.kioskId,
    required this.kioskCode,
    required this.kioskName,
    required this.area,
    required this.price,
    this.kioskStatus,
    this.description,
  });

  factory MerchantKiosk.fromJson(Map<String, dynamic> json) {
    return MerchantKiosk(
      contractId: (json['contract_id'] as num?)?.toInt() ?? 0,
      contractCode: (json['contract_code'] ?? '').toString(),
      startDate: json['start_date']?.toString(),
      endDate: json['end_date']?.toString(),
      contractStatus: (json['contract_status'] ?? 'active').toString(),
      totalAmount: (json['total_amount'] as num?)?.toDouble() ?? 0.0,
      depositAmount: (json['deposit_amount'] as num?)?.toDouble() ?? 0.0,
      kioskId: (json['kiosk_id'] as num?)?.toInt(),
      kioskCode: (json['kiosk_code'] ?? 'K-00').toString(),
      kioskName: (json['kiosk_name'] ?? 'Kiosk').toString(),
      area: (json['area'] as num?)?.toDouble() ?? 0.0,
      price: (json['price'] as num?)?.toDouble() ?? 0.0,
      kioskStatus: json['kiosk_status']?.toString(),
      description: json['description']?.toString(),
    );
  }

  final int contractId;
  final String contractCode;
  final String? startDate;
  final String? endDate;
  final String contractStatus;
  final double totalAmount;
  final double depositAmount;
  final int? kioskId;
  final String kioskCode;
  final String kioskName;
  final double area;
  final double price;
  final String? kioskStatus;
  final String? description;
}

class MerchantOverview {
  const MerchantOverview({
    required this.merchant,
    required this.summary,
    required this.kiosks,
  });

  factory MerchantOverview.fromJson(Map<String, dynamic> json) {
    final mJson = json['merchant'] as Map<String, dynamic>? ?? {};
    final sJson = json['summary'] as Map<String, dynamic>? ?? {};
    final kList = (json['kiosks'] as List<dynamic>?) ?? [];

    return MerchantOverview(
      merchant: MerchantProfile.fromJson(mJson),
      summary: MerchantSummary.fromJson(sJson),
      kiosks: kList.map((e) => MerchantKiosk.fromJson(e as Map<String, dynamic>)).toList(),
    );
  }

  final MerchantProfile merchant;
  final MerchantSummary summary;
  final List<MerchantKiosk> kiosks;
}

class MerchantUtilityBill {
  const MerchantUtilityBill({
    required this.id,
    required this.referenceCode,
    required this.billingMonth,
    this.recordedDate,
    this.dueDate,
    required this.status,
    required this.isOverdue,
    required this.electricityOldIndex,
    required this.electricityNewIndex,
    required this.electricityUsage,
    required this.electricityRate,
    required this.electricityAmount,
    required this.waterOldIndex,
    required this.waterNewIndex,
    required this.waterUsage,
    required this.waterRate,
    required this.waterAmount,
    required this.serviceFee,
    required this.otherFee,
    this.otherFeeDescription,
    required this.totalAmount,
    required this.totalAmountFormatted,
    this.paidAt,
    this.receiptUrl,
    required this.kioskCode,
    required this.kioskName,
    this.contractCode,
  });

  factory MerchantUtilityBill.fromJson(Map<String, dynamic> json) {
    final kiosk = json['kiosk'] as Map<String, dynamic>? ?? {};

    return MerchantUtilityBill(
      id: (json['id'] as num?)?.toInt() ?? 0,
      referenceCode: (json['reference_code'] ?? '').toString(),
      billingMonth: (json['billing_month'] ?? '').toString(),
      recordedDate: json['recorded_date']?.toString(),
      dueDate: json['due_date']?.toString(),
      status: (json['status'] ?? 'pending').toString(),
      isOverdue: json['is_overdue'] == true,
      electricityOldIndex: (json['electricity_old_index'] as num?)?.toDouble() ?? 0.0,
      electricityNewIndex: (json['electricity_new_index'] as num?)?.toDouble() ?? 0.0,
      electricityUsage: (json['electricity_usage'] as num?)?.toDouble() ?? 0.0,
      electricityRate: (json['electricity_rate'] as num?)?.toDouble() ?? 0.0,
      electricityAmount: (json['electricity_amount'] as num?)?.toDouble() ?? 0.0,
      waterOldIndex: (json['water_old_index'] as num?)?.toDouble() ?? 0.0,
      waterNewIndex: (json['water_new_index'] as num?)?.toDouble() ?? 0.0,
      waterUsage: (json['water_usage'] as num?)?.toDouble() ?? 0.0,
      waterRate: (json['water_rate'] as num?)?.toDouble() ?? 0.0,
      waterAmount: (json['water_amount'] as num?)?.toDouble() ?? 0.0,
      serviceFee: (json['service_fee'] as num?)?.toDouble() ?? 0.0,
      otherFee: (json['other_fee'] as num?)?.toDouble() ?? 0.0,
      otherFeeDescription: json['other_fee_description']?.toString(),
      totalAmount: (json['total_amount'] as num?)?.toDouble() ?? 0.0,
      totalAmountFormatted: (json['total_amount_formatted'] ?? '').toString(),
      paidAt: json['paid_at']?.toString(),
      receiptUrl: json['receipt_url']?.toString(),
      kioskCode: (kiosk['code'] ?? '').toString(),
      kioskName: (kiosk['name'] ?? 'Kiosk').toString(),
      contractCode: json['contract_code']?.toString(),
    );
  }

  final int id;
  final String referenceCode;
  final String billingMonth;
  final String? recordedDate;
  final String? dueDate;
  final String status;
  final bool isOverdue;
  final double electricityOldIndex;
  final double electricityNewIndex;
  final double electricityUsage;
  final double electricityRate;
  final double electricityAmount;
  final double waterOldIndex;
  final double waterNewIndex;
  final double waterUsage;
  final double waterRate;
  final double waterAmount;
  final double serviceFee;
  final double otherFee;
  final String? otherFeeDescription;
  final double totalAmount;
  final String totalAmountFormatted;
  final String? paidAt;
  final String? receiptUrl;
  final String kioskCode;
  final String kioskName;
  final String? contractCode;

  bool get isPaid => status == 'paid';
}

class MerchantVietQrData {
  const MerchantVietQrData({
    required this.bankId,
    required this.bankBin,
    required this.bankName,
    required this.accountNo,
    required this.accountName,
    required this.amount,
    required this.amountFormatted,
    required this.transferSyntax,
    required this.qrImageUrl,
    required this.emvcoPayload,
    required this.referenceCode,
  });

  factory MerchantVietQrData.fromJson(Map<String, dynamic> json) {
    return MerchantVietQrData(
      bankId: (json['bank_id'] ?? 'VCB').toString(),
      bankBin: (json['bank_bin'] ?? '970436').toString(),
      bankName: (json['bank_name'] ?? 'Vietcombank').toString(),
      accountNo: (json['account_no'] ?? '').toString(),
      accountName: (json['account_name'] ?? '').toString(),
      amount: (json['amount'] as num?)?.toInt() ?? 0,
      amountFormatted: (json['amount_formatted'] ?? '').toString(),
      transferSyntax: (json['transfer_syntax'] ?? '').toString(),
      qrImageUrl: (json['qr_image_url'] ?? '').toString(),
      emvcoPayload: (json['emvco_payload'] ?? '').toString(),
      referenceCode: (json['reference_code'] ?? '').toString(),
    );
  }

  final String bankId;
  final String bankBin;
  final String bankName;
  final String accountNo;
  final String accountName;
  final int amount;
  final String amountFormatted;
  final String transferSyntax;
  final String qrImageUrl;
  final String emvcoPayload;
  final String referenceCode;
}

class MerchantBillQrResult {
  const MerchantBillQrResult({
    required this.billId,
    required this.referenceCode,
    required this.billingMonth,
    required this.kioskCode,
    required this.kioskName,
    required this.status,
    required this.totalAmount,
    required this.vietqr,
  });

  factory MerchantBillQrResult.fromJson(Map<String, dynamic> json) {
    return MerchantBillQrResult(
      billId: (json['bill_id'] as num?)?.toInt() ?? 0,
      referenceCode: (json['reference_code'] ?? '').toString(),
      billingMonth: (json['billing_month'] ?? '').toString(),
      kioskCode: (json['kiosk_code'] ?? '').toString(),
      kioskName: (json['kiosk_name'] ?? '').toString(),
      status: (json['status'] ?? '').toString(),
      totalAmount: (json['total_amount'] as num?)?.toDouble() ?? 0.0,
      vietqr: MerchantVietQrData.fromJson(json['vietqr'] as Map<String, dynamic>? ?? {}),
    );
  }

  final int billId;
  final String referenceCode;
  final String billingMonth;
  final String kioskCode;
  final String kioskName;
  final String status;
  final double totalAmount;
  final MerchantVietQrData vietqr;
}

class MerchantViolation {
  const MerchantViolation({
    required this.id,
    required this.referenceCode,
    required this.title,
    required this.description,
    required this.fineAmount,
    required this.fineAmountFormatted,
    this.deadlineDate,
    required this.status,
    required this.kioskCode,
    required this.kioskName,
    required this.catalogName,
    required this.evidenceUrls,
    this.tenantFeedback,
    required this.feedbackImageUrls,
    this.feedbackSubmittedAt,
    this.createdAt,
  });

  factory MerchantViolation.fromJson(Map<String, dynamic> json) {
    final eUrls = (json['evidence_urls'] as List<dynamic>?) ?? [];
    final fUrls = (json['feedback_image_urls'] as List<dynamic>?) ?? [];

    return MerchantViolation(
      id: (json['id'] as num?)?.toInt() ?? 0,
      referenceCode: (json['reference_code'] ?? '').toString(),
      title: (json['title'] ?? '').toString(),
      description: (json['description'] ?? '').toString(),
      fineAmount: (json['fine_amount'] as num?)?.toDouble() ?? 0.0,
      fineAmountFormatted: (json['fine_amount_formatted'] ?? '').toString(),
      deadlineDate: json['deadline_date']?.toString(),
      status: (json['status'] ?? 'pending').toString(),
      kioskCode: (json['kiosk_code'] ?? '').toString(),
      kioskName: (json['kiosk_name'] ?? 'Kiosk').toString(),
      catalogName: (json['catalog_name'] ?? 'Nội quy').toString(),
      evidenceUrls: eUrls.map((e) => e.toString()).toList(),
      tenantFeedback: json['tenant_feedback']?.toString(),
      feedbackImageUrls: fUrls.map((e) => e.toString()).toList(),
      feedbackSubmittedAt: json['feedback_submitted_at']?.toString(),
      createdAt: json['created_at']?.toString(),
    );
  }

  final int id;
  final String referenceCode;
  final String title;
  final String description;
  final double fineAmount;
  final String fineAmountFormatted;
  final String? deadlineDate;
  final String status;
  final String kioskCode;
  final String kioskName;
  final String catalogName;
  final List<String> evidenceUrls;
  final String? tenantFeedback;
  final List<String> feedbackImageUrls;
  final String? feedbackSubmittedAt;
  final String? createdAt;

  bool get canSubmitFeedback => status == 'pending' || status == 'escalated';
}

class MerchantRentSchedule {
  const MerchantRentSchedule({
    required this.id,
    required this.contractId,
    required this.contractCode,
    required this.kioskCode,
    required this.kioskName,
    required this.dueDate,
    required this.dueDateFormatted,
    required this.amount,
    required this.paidAmount,
    required this.remainingDebt,
    required this.status,
    this.notes,
  });

  factory MerchantRentSchedule.fromJson(Map<String, dynamic> json) {
    return MerchantRentSchedule(
      id: (json['id'] as num?)?.toInt() ?? 0,
      contractId: (json['contract_id'] as num?)?.toInt() ?? 0,
      contractCode: (json['contract_code'] ?? '').toString(),
      kioskCode: (json['kiosk_code'] ?? '').toString(),
      kioskName: (json['kiosk_name'] ?? 'Kiosk').toString(),
      dueDate: (json['due_date'] ?? '').toString(),
      dueDateFormatted: (json['due_date_formatted'] ?? '').toString(),
      amount: (json['amount'] as num?)?.toDouble() ?? 0.0,
      paidAmount: (json['paid_amount'] as num?)?.toDouble() ?? 0.0,
      remainingDebt: (json['remaining_debt'] as num?)?.toDouble() ?? 0.0,
      status: (json['status'] ?? 'pending').toString(),
      notes: json['notes']?.toString(),
    );
  }

  final int id;
  final int contractId;
  final String contractCode;
  final String kioskCode;
  final String kioskName;
  final String dueDate;
  final String dueDateFormatted;
  final double amount;
  final double paidAmount;
  final double remainingDebt;
  final String status;
  final String? notes;

  bool get isPaid => status == 'paid' || remainingDebt <= 0;
}

class MerchantInvoiceLineItem {
  const MerchantInvoiceLineItem({
    required this.title,
    required this.detail,
    required this.amount,
  });

  factory MerchantInvoiceLineItem.fromJson(Map<String, dynamic> json) {
    return MerchantInvoiceLineItem(
      title: (json['title'] ?? '').toString(),
      detail: (json['detail'] ?? '').toString(),
      amount: (json['amount'] as num?)?.toDouble() ?? 0.0,
    );
  }

  final String title;
  final String detail;
  final double amount;
}

class MerchantInvoiceDetail {
  const MerchantInvoiceDetail({
    required this.invoiceCode,
    required this.issueDate,
    required this.dueDate,
    required this.status,
    required this.kioskCode,
    required this.kioskName,
    required this.customerName,
    this.customerCccd,
    this.contractCode,
    required this.billingPeriod,
    required this.items,
    required this.totalAmount,
    this.receiptUrl,
  });

  factory MerchantInvoiceDetail.fromJson(Map<String, dynamic> json) {
    final rawItems = json['items'] as List? ?? const [];
    return MerchantInvoiceDetail(
      invoiceCode: (json['invoice_code'] ?? '').toString(),
      issueDate: (json['issue_date'] ?? '').toString(),
      dueDate: (json['due_date'] ?? '').toString(),
      status: (json['status'] ?? 'pending').toString(),
      kioskCode: (json['kiosk_code'] ?? '').toString(),
      kioskName: (json['kiosk_name'] ?? '').toString(),
      customerName: (json['customer_name'] ?? '').toString(),
      customerCccd: json['customer_cccd']?.toString(),
      contractCode: json['contract_code']?.toString(),
      billingPeriod: (json['billing_period'] ?? '').toString(),
      items: rawItems
          .whereType<Map<String, dynamic>>()
          .map(MerchantInvoiceLineItem.fromJson)
          .toList(),
      totalAmount: (json['total_amount'] as num?)?.toDouble() ?? 0.0,
      receiptUrl: json['receipt_url']?.toString(),
    );
  }

  final String invoiceCode;
  final String issueDate;
  final String dueDate;
  final String status;
  final String kioskCode;
  final String kioskName;
  final String customerName;
  final String? customerCccd;
  final String? contractCode;
  final String billingPeriod;
  final List<MerchantInvoiceLineItem> items;
  final double totalAmount;
  final String? receiptUrl;
}
