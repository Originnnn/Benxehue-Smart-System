import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

/// Shared Vietnamese currency formatting helpers with Tabular Figures support.
/// Prevents layout jitter when financial numbers and counters are animated or refreshed.
class CurrencyFormatter {
  CurrencyFormatter._();

  static final NumberFormat _vndFormat = NumberFormat('#,##0', 'vi_VN');

  static String formatVnd(num value) {
    return '${_vndFormat.format(value.round())} VNĐ';
  }

  static String formatRaw(num value) {
    return _vndFormat.format(value.round());
  }

  /// Returns a TextStyle with tabular numerals enabled (Anti-slop Law #4).
  static TextStyle tabularStyle([TextStyle? base]) {
    return (base ?? const TextStyle()).copyWith(
      fontFeatures: const [FontFeature.tabularFigures()],
    );
  }
}
