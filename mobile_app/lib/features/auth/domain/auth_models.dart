import '../../vetc_portal/domain/vetc_models.dart';

class AuthUser {
  const AuthUser({
    required this.id,
    required this.name,
    required this.email,
    required this.role,
    this.phone,
    this.employeeCode,
    this.department,
    this.avatarUrl,
    this.mustChangePassword = false,
  });

  factory AuthUser.fromJson(Map<String, dynamic> json) {
    return AuthUser(
      id: (json['id'] as num?)?.toInt() ?? 0,
      name: (json['name'] ?? '').toString(),
      email: (json['email'] ?? '').toString(),
      role: (json['role'] ?? 'customer').toString(),
      phone: json['phone'] as String?,
      employeeCode: json['employee_code'] as String?,
      department: json['department'] as String?,
      avatarUrl: json['avatar_url'] as String?,
      mustChangePassword: json['must_change_password'] == true,
    );
  }

  final int id;
  final String name;
  final String email;
  final String role;
  final String? phone;
  final String? employeeCode;
  final String? department;
  final String? avatarUrl;
  final bool mustChangePassword;

  AuthUser copyWith({bool? mustChangePassword}) {
    return AuthUser(
      id: id,
      name: name,
      email: email,
      role: role,
      phone: phone,
      employeeCode: employeeCode,
      department: department,
      avatarUrl: avatarUrl,
      mustChangePassword: mustChangePassword ?? this.mustChangePassword,
    );
  }

  String get roleLabel {
    switch (role) {
      case 'fleet':
        return 'Nhà xe VETC';
      case 'staff':
        return 'Nhân viên Bến xe';
      case 'admin':
        return 'Quản trị viên';
      case 'customer':
        return 'Tiểu thương Kiosk';
      default:
        return role;
    }
  }
}

class AuthCapabilities {
  const AuthCapabilities({
    required this.role,
    required this.canAccessVetcFleet,
    required this.canAccessStaffOps,
    required this.canAccessMerchant,
    required this.linkedWalletCount,
    required this.hasCustomerProfile,
    this._canManageFleetWallets,
    this._canTopupFleetWallets,
  });

  factory AuthCapabilities.fromJson(Map<String, dynamic> json) {
    final role = (json['role'] ?? 'customer').toString();
    final canAccessVetcFleet = json['can_access_vetc_fleet'] == true;
    final rawManage = json['can_manage_fleet_wallets'];
    final rawTopup = json['can_topup_fleet_wallets'];
    return AuthCapabilities(
      role: role,
      canAccessVetcFleet: canAccessVetcFleet,
      canAccessStaffOps: json['can_access_staff_ops'] == true,
      canAccessMerchant: json['can_access_merchant'] == true,
      linkedWalletCount: (json['linked_wallet_count'] as num?)?.toInt() ?? 0,
      hasCustomerProfile: json['has_customer_profile'] == true,
      canManageFleetWallets: rawManage is bool ? rawManage : null,
      canTopupFleetWallets: rawTopup is bool ? rawTopup : null,
    );
  }

  final bool? _canManageFleetWallets;
  final bool? _canTopupFleetWallets;

  /// Quyền quản lý toàn bộ ví/phương tiện của phân hệ Fleet (khác quyền
  /// canAccessVetcFleet: staff được tra cứu công khai nhưng không xem toàn bộ ví).
  bool get canManageFleetWallets =>
      _canManageFleetWallets ?? (canAccessVetcFleet && role != 'staff');

  /// Chỉ tài khoản nhà xe sở hữu ví được tạo QR nạp tiền; admin/staff read-only.
  bool get canTopupFleetWallets =>
      _canTopupFleetWallets ?? (canAccessVetcFleet && role == 'fleet');

  final String role;
  final bool canAccessVetcFleet;
  final bool canAccessStaffOps;
  final bool canAccessMerchant;
  final int linkedWalletCount;
  final bool hasCustomerProfile;
}

class AuthSession {
  const AuthSession({
    required this.user,
    required this.capabilities,
    required this.linkedWallets,
  });

  final AuthUser user;
  final AuthCapabilities capabilities;
  final List<VetcWallet> linkedWallets;
}
