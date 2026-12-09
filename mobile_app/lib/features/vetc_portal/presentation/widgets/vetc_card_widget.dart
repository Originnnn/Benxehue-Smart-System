import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../../../../core/theme/app_theme.dart';
import '../../../../core/utils/currency_formatter.dart';
import '../../domain/vetc_models.dart';

/// 3D-styled VETC Transport Card widget matching Hue Bus Station's green card UI.
class VetcCardWidget extends StatelessWidget {
  const VetcCardWidget({
    super.key,
    required this.wallet,
    this.matchedPlate,
    this.onTopupTap,
  });

  final VetcWallet wallet;
  final String? matchedPlate;
  final VoidCallback? onTopupTap;

  @override
  Widget build(BuildContext context) {
    final pct = wallet.creditPercentage.clamp(0.0, 100.0);
    final isDanger = pct >= 90;
    final isWarning = pct >= 70 && pct < 90;
    final progressColor = isDanger
        ? const Color(0xFFFCA5A5)
        : (isWarning ? const Color(0xFFFDE047) : Colors.white);

    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        gradient: const LinearGradient(
          colors: [AppTheme.brandPrimary, AppTheme.brandEmerald, Color(0xFF004D3B)],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
        borderRadius: AppTheme.roundedSheet,
        boxShadow: const [
          BoxShadow(
            color: Color(0x33006C53),
            blurRadius: 18,
            offset: Offset(0, 10),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(
            width: double.infinity,
            child: Wrap(
              alignment: WrapAlignment.spaceBetween,
              crossAxisAlignment: WrapCrossAlignment.center,
              spacing: 8,
              runSpacing: 6,
              children: [
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                  decoration: BoxDecoration(
                    color: Colors.white.withValues(alpha: 0.18),
                    borderRadius: BorderRadius.circular(999),
                    border: Border.all(color: Colors.white24),
                  ),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      const Icon(Icons.credit_card, color: Colors.white, size: 14),
                      const SizedBox(width: 6),
                      Flexible(
                        child: Text(
                          wallet.isPostpaid ? 'CÔNG NỢ B2B TRẢ SAU' : 'VÍ TRẢ TRƯỚC VETC',
                          style: const TextStyle(
                            color: Colors.white,
                            fontSize: 11,
                            fontWeight: FontWeight.w700,
                            letterSpacing: 0.4,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                  decoration: BoxDecoration(
                    color: wallet.status == 'active'
                        ? const Color(0x33FFFFFF)
                        : const Color(0x66EF4444),
                    borderRadius: BorderRadius.circular(8),
                  ),
                  child: Text(
                    wallet.status == 'active' ? 'HOẠT ĐỘNG 24/7' : wallet.status.toUpperCase(),
                    style: const TextStyle(
                      color: Colors.white,
                      fontSize: 10,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 14),
          // EMV Chip & Contactless wave icon
          Row(
            children: [
              Container(
                width: 38,
                height: 28,
                decoration: BoxDecoration(
                  gradient: const LinearGradient(
                    colors: [Color(0xFFFFD700), Color(0xFFF59E0B), Color(0xFFD97706)],
                    begin: Alignment.topLeft,
                    end: Alignment.bottomRight,
                  ),
                  borderRadius: BorderRadius.circular(6),
                  border: Border.all(color: const Color(0xFFB45309), width: 1),
                ),
                child: Center(
                  child: Container(
                    width: 28,
                    height: 18,
                    decoration: BoxDecoration(
                      border: Border.all(color: const Color(0xFF78350F), width: 0.8),
                      borderRadius: BorderRadius.circular(3),
                    ),
                  ),
                ),
              ),
              const SizedBox(width: 10),
              const Icon(Icons.contactless_outlined, color: Colors.white70, size: 22),
            ],
          ),
          const SizedBox(height: 12),
          Text(
            wallet.operatorName,
            style: const TextStyle(
              color: Colors.white,
              fontSize: 18,
              fontWeight: FontWeight.w700,
              height: 1.25,
            ),
          ),
          const SizedBox(height: 4),
          Wrap(
            spacing: 10,
            runSpacing: 4,
            children: [
              Text(
                'Mã ví: ${wallet.walletCode}',
                style: const TextStyle(color: Colors.white70, fontSize: 12),
              ),
              if (matchedPlate != null && matchedPlate!.isNotEmpty)
                Text(
                  '• Biển số: $matchedPlate',
                  style: const TextStyle(
                    color: Colors.white,
                    fontSize: 12,
                    fontWeight: FontWeight.w600,
                  ),
                ),
            ],
          ),
          const SizedBox(height: 18),
          Row(
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      wallet.isPostpaid && wallet.balance < 0
                          ? 'Dư nợ công nợ hiện tại'
                          : 'Số dư ví hiện tại',
                      style: const TextStyle(color: Colors.white70, fontSize: 12),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      wallet.isPostpaid && wallet.balance < 0
                          ? CurrencyFormatter.formatVnd(wallet.usedCredit)
                          : CurrencyFormatter.formatVnd(wallet.balance),
                      style: CurrencyFormatter.tabularStyle(
                        const TextStyle(
                          color: Colors.white,
                          fontSize: 24,
                          fontWeight: FontWeight.w800,
                          letterSpacing: 0.2,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
              if (onTopupTap != null)
                FilledButton.icon(
                  onPressed: () {
                    HapticFeedback.lightImpact();
                    onTopupTap!();
                  },
                  style: FilledButton.styleFrom(
                    backgroundColor: Colors.white,
                    foregroundColor: const Color(0xFF047857),
                    shape: RoundedRectangleBorder(borderRadius: AppTheme.roundedMedium),
                    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                  ),
                  icon: const Icon(Icons.qr_code_2, size: 18),
                  label: const Text(
                    'Nạp VietQR',
                    style: TextStyle(fontWeight: FontWeight.w700),
                  ),
                ),
            ],
          ),
          if (wallet.isPostpaid) ...[
            const SizedBox(height: 16),
            SizedBox(
              width: double.infinity,
              child: Wrap(
                alignment: WrapAlignment.spaceBetween,
                crossAxisAlignment: WrapCrossAlignment.center,
                spacing: 8,
                runSpacing: 4,
                children: [
                  Text(
                    'Hạn mức cấp: ${CurrencyFormatter.formatVnd(wallet.creditLimit)}',
                    style: CurrencyFormatter.tabularStyle(
                      const TextStyle(color: Colors.white70, fontSize: 12),
                    ),
                  ),
                  Text(
                    'Đã dùng ${pct.toStringAsFixed(1)}%',
                    style: CurrencyFormatter.tabularStyle(
                      TextStyle(
                        color: progressColor,
                        fontSize: 12,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 6),
            ClipRRect(
              borderRadius: BorderRadius.circular(999),
              child: LinearProgressIndicator(
                value: pct / 100.0,
                minHeight: 8,
                backgroundColor: Colors.white24,
                valueColor: AlwaysStoppedAnimation<Color>(progressColor),
              ),
            ),
            const SizedBox(height: 6),
            Text(
              'Hạn mức khả dụng: ${CurrencyFormatter.formatVnd(wallet.availableBalance)}',
              style: CurrencyFormatter.tabularStyle(
                const TextStyle(
                  color: Colors.white,
                  fontSize: 12,
                  fontWeight: FontWeight.w600,
                ),
              ),
            ),
          ],
          const SizedBox(height: 14),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
            decoration: BoxDecoration(
              color: Colors.black.withValues(alpha: 0.16),
              borderRadius: BorderRadius.circular(12),
            ),
            child: Row(
              children: [
                const Icon(Icons.bolt, color: Color(0xFFFDE047), size: 16),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    'Cú pháp nạp nhanh: ${wallet.transferSyntax}',
                    style: const TextStyle(
                      color: Colors.white,
                      fontSize: 12,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ),
                InkWell(
                  onTap: () {
                    Clipboard.setData(ClipboardData(text: wallet.transferSyntax));
                    ScaffoldMessenger.of(context).showSnackBar(
                      SnackBar(
                        content: Text('Đã sao chép "${wallet.transferSyntax}"'),
                        duration: const Duration(seconds: 2),
                      ),
                    );
                  },
                  child: const Padding(
                    padding: EdgeInsets.all(4),
                    child: Icon(Icons.copy, color: Colors.white70, size: 16),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
