import 'dart:math';

/// Sinh idempotency key ngắn (≤100 ký tự) cho các request ghi nghiệp vụ offline.
String generateClientIdempotencyKey({String prefix = 'mob'}) {
  final random = Random.secure();
  final buffer = StringBuffer(prefix)
    ..write('-')
    ..write(DateTime.now().toUtc().microsecondsSinceEpoch.toRadixString(16))
    ..write('-');
  for (var i = 0; i < 4; i++) {
    buffer.write(random.nextInt(1 << 32).toRadixString(16).padLeft(8, '0'));
  }
  return buffer.toString();
}
