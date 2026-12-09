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
  });

  factory AuthCapabilities.fromJson(Map<String, dynamic> json) {
    return AuthCapabilities(
      role: (json['role'] ?? 'customer').toString(),
      canAccessVetcFleet: json['can_access_vetc_fleet'] == true,
      canAccessStaffOps: json['can_access_staff_ops'] == true,
      canAccessMerchant: json['can_access_merchant'] == true,
      linkedWalletCount: (json['linked_wallet_count'] as num?)?.toInt() ?? 0,
      hasCustomerProfile: json['has_customer_profile'] == true,
    );
  }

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
