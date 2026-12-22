/// Quy tắc tính mức tiêu thụ điện/nước khớp backend StaffMobileController.
/// Khi đồng hồ quay vòng (hoặc thay mới) và chỉ số mới nhỏ hơn cũ:
///   usage = (sức chứa chu kỳ - chỉ số cũ) + chỉ số mới.
class UtilityMeterMath {
  UtilityMeterMath._();

  /// Backend dùng 10.000 cho công tơ chỉ số ≤ 10.000, 100.000 cho công tơ lớn hơn.
  static double cycleMaximum(double oldIndex) {
    return oldIndex > 10000 ? 100000.0 : 10000.0;
  }

  static double usage({
    required double oldIndex,
    required double newIndex,
    required bool isMeterReset,
    double? cycleMax,
  }) {
    if (isMeterReset && newIndex < oldIndex) {
      final maximum = cycleMax != null && cycleMax > oldIndex
          ? cycleMax
          : cycleMaximum(oldIndex);
      return (maximum - oldIndex + newIndex).clamp(0.0, 999999.0);
    }
    final diff = newIndex - oldIndex;
    return diff > 0 ? diff.clamp(0.0, 999999.0) : 0.0;
  }
}
