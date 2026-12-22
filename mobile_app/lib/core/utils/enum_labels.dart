/// Vietnamese user-facing labels for backend enum codes.
///
/// Unknown values fall back to the original code so API additions never render
/// as blank UI.
class EnumLabels {
  EnumLabels._();

  static String contractStatus(String? raw) {
    final value = (raw ?? '').trim();
    if (value.isEmpty) return '';
    switch (value.toLowerCase()) {
      case 'active':
        return 'Đang hiệu lực';
      case 'expired':
        return 'Hết hạn';
      case 'terminated':
        return 'Đã chấm dứt';
      case 'pending':
        return 'Chờ duyệt';
      case 'cancelled':
      case 'canceled':
        return 'Đã hủy';
      case 'suspended':
        return 'Tạm ngưng';
      case 'renewed':
        return 'Đã gia hạn';
      default:
        return value;
    }
  }

  static String kioskStatus(String? raw) {
    final value = (raw ?? '').trim();
    if (value.isEmpty) return '';
    switch (value.toLowerCase()) {
      case 'rented':
      case 'occupied':
        return 'Đang thuê';
      case 'available':
        return 'Còn trống';
      case 'maintenance':
      case 'inactive':
        return 'Bảo trì';
      default:
        return value;
    }
  }

  static String vehicleType(String? raw) {
    final value = (raw ?? '').trim();
    if (value.isEmpty) return '';
    switch (value.toLowerCase()) {
      case 'bus_45':
        return 'Xe khách 45 chỗ';
      case 'bus_29':
      case 'coach_29':
      case 'bus_30':
        return 'Xe khách 29 chỗ';
      case 'bus_16':
      case 'minibus_16':
      case 'coach_16':
        return 'Xe 16 chỗ';
      case 'sleeper':
      case 'sleeper_bus':
        return 'Xe giường nằm';
      case 'truck':
        return 'Xe tải';
      case 'car':
        return 'Xe con';
      case 'minibus':
        return 'Xe khách nhỏ';
      case 'coach':
      case 'bus':
        return 'Xe khách';
      default:
        return value;
    }
  }

  static String fusionStatus(String? raw) {
    final value = (raw ?? '').trim();
    if (value.isEmpty) return '';
    switch (value.toLowerCase()) {
      case 'verified':
      case 'matched':
        return 'Đã đối soát RFID + AI';
      case 'alpr_only':
      case 'camera_only':
        return 'Chỉ nhận diện biển số (AI)';
      case 'rfid_only':
        return 'Chỉ quét thẻ RFID';
      case 'mismatch':
        return 'Cảnh báo lệch RFID/AI';
      case 'manual':
        return 'Xử lý thủ công';
      case 'pending':
        return 'Đang đối soát';
      default:
        return value;
    }
  }

  static String billStatus(String? raw) {
    final value = (raw ?? '').trim();
    if (value.isEmpty) return '';
    switch (value.toLowerCase()) {
      case 'pending':
      case 'unpaid':
        return 'Chờ thanh toán';
      case 'paid':
        return 'Đã thanh toán';
      case 'overdue':
        return 'Quá hạn';
      case 'cancelled':
      case 'canceled':
        return 'Đã hủy';
      default:
        return value;
    }
  }

  static String violationStatus(String? raw) {
    final value = (raw ?? '').trim();
    if (value.isEmpty) return '';
    switch (value.toLowerCase()) {
      case 'pending':
        return 'Chờ xử lý';
      case 'resolved':
        return 'Đã xử lý';
      case 'escalated':
        return 'Đã chuyển cấp';
      case 'cancelled':
      case 'canceled':
        return 'Đã hủy';
      default:
        return value;
    }
  }

  static String walletStatus(String? raw) {
    final value = (raw ?? '').trim();
    if (value.isEmpty) return '';
    switch (value.toLowerCase()) {
      case 'active':
        return 'Đang hoạt động';
      case 'suspended':
        return 'Tạm ngưng';
      case 'locked':
        return 'Đã khóa';
      case 'inactive':
        return 'Ngừng hoạt động';
      default:
        return value;
    }
  }
}
