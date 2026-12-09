import 'package:flutter/material.dart';
import '../theme/app_theme.dart';

/// Lightweight, 60fps GPU-accelerated Shimmer loading effect.
/// Enforces Appllama Anti-Slop Law #8: "Ship full state cycles, skeletons must match layout shape".
class AppShimmer extends StatefulWidget {
  const AppShimmer({
    super.key,
    required this.child,
    this.baseColor = AppTheme.slate100,
    this.highlightColor = Colors.white,
    this.duration = const Duration(milliseconds: 1400),
  });

  final Widget child;
  final Color baseColor;
  final Color highlightColor;
  final Duration duration;

  @override
  State<AppShimmer> createState() => _AppShimmerState();
}

class _AppShimmerState extends State<AppShimmer> with SingleTickerProviderStateMixin {
  late final AnimationController _controller;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(vsync: this, duration: widget.duration)..repeat();
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: _controller,
      builder: (context, child) {
        return ShaderMask(
          blendMode: BlendMode.srcATop,
          shaderCallback: (bounds) {
            final shimmerPosition = _controller.value * 2.0 - 1.0;
            return LinearGradient(
              begin: Alignment(shimmerPosition - 0.5, 0),
              end: Alignment(shimmerPosition + 0.5, 0),
              colors: [
                widget.baseColor,
                widget.highlightColor,
                widget.baseColor,
              ],
              stops: const [0.0, 0.5, 1.0],
            ).createShader(bounds);
          },
          child: child,
        );
      },
      child: widget.child,
    );
  }
}

/// Standard Skeleton Card matching Kiosk and Transaction card dimensions.
class AppSkeletonCard extends StatelessWidget {
  const AppSkeletonCard({
    super.key,
    this.height = 140,
    this.margin = const EdgeInsets.only(bottom: 14),
  });

  final double height;
  final EdgeInsetsGeometry margin;

  @override
  Widget build(BuildContext context) {
    return Container(
      height: height,
      margin: margin,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: AppTheme.roundedCard,
        border: Border.all(color: AppTheme.cardBorder),
        boxShadow: AppTheme.cardShadow,
      ),
      child: AppShimmer(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Container(
                  width: 44,
                  height: 44,
                  decoration: BoxDecoration(
                    color: AppTheme.slate100,
                    borderRadius: AppTheme.roundedSmall,
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Container(
                        height: 16,
                        width: 140,
                        decoration: BoxDecoration(
                          color: AppTheme.slate100,
                          borderRadius: AppTheme.roundedSmall,
                        ),
                      ),
                      const SizedBox(height: 8),
                      Container(
                        height: 12,
                        width: 90,
                        decoration: BoxDecoration(
                          color: AppTheme.slate100,
                          borderRadius: AppTheme.roundedSmall,
                        ),
                      ),
                    ],
                  ),
                ),
                Container(
                  height: 24,
                  width: 68,
                  decoration: BoxDecoration(
                    color: AppTheme.slate100,
                    borderRadius: AppTheme.roundedPill,
                  ),
                ),
              ],
            ),
            const Spacer(),
            Container(
              height: 12,
              width: double.infinity,
              decoration: BoxDecoration(
                color: AppTheme.slate100,
                borderRadius: AppTheme.roundedSmall,
              ),
            ),
            const SizedBox(height: 8),
            Container(
              height: 12,
              width: 180,
              decoration: BoxDecoration(
                color: AppTheme.slate100,
                borderRadius: AppTheme.roundedSmall,
              ),
            ),
          ],
        ),
      ),
    );
  }
}
