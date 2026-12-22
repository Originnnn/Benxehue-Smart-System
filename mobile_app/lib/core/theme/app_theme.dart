import 'package:flutter/material.dart';

/// Hue Bus Station (benxehue.vn) & VETC brand design system.
/// Standardized according to Appllama Design Tokens & Anti-Slop Discipline:
/// - One locked brand accent (#006C53 / #12A480)
/// - One coherent neutral Slate scale (#0B1C30 to #F8FAFC)
/// - Strict 4-tier Corner Radius scale (8, 12, 16, 20, 999)
/// - Standardized elevation shadows (subtle, non-harsh)
/// - Native Tabular Figures helper for currencies & counters
class AppTheme {
  AppTheme._();

  /// Bundled offline typeface (declared in pubspec.yaml -> flutter.fonts).
  static const String fontFamily = 'BeVietnamPro';

  // Primary Brand Colors (Locked Hue Bus Station Brand)
  static const Color brandPrimary = Color(
    0xFF006C53,
  ); // Deep Pine Green (Primary Brand)
  static const Color brandEmerald = Color(
    0xFF12A480,
  ); // Vibrant Emerald (Accents & Highlights)
  static const Color brandAmber = Color(0xFFF59E0B); // Warning & Action Accent
  static const Color brandDanger = Color(0xFFEF4444); // Alert & Violations
  static const Color surfaceBg = Color(0xFFF9FAFB); // Web --color-bgGray
  static const Color surfaceContainer = Color(
    0xFFE6F4F1,
  ); // Web --color-primary-light
  static const Color cardBorder = Color(0xFFE5E7EB); // Web --color-cardBorder
  static const Color darkSlate = Color(0xFF0B1C30); // Primary text / Navy
  static const Color textMuted = Color(0xFF64748B); // Secondary text

  // Semantic tokens synchronized with kiosk_rental/resources/css/app.css
  // (WCAG AA verified against their documented surfaces).
  static const Color brandPrimaryLight = Color(0xFFE6F4F1); // Pale pine tint
  static const Color brandPrimaryDark = Color(
    0xFF004D3B,
  ); // Deep pine (hero/dark)
  static const Color warningText = Color(
    0xFFB45309,
  ); // 4.52:1 on white, amber-50
  static const Color warningBg = Color(0xFFFFFBEB); // Amber-50 surface
  static const Color dangerText = Color(0xFFDC2626); // 4.83:1 on white
  static const Color dangerBg = Color(0xFFFEF2F2); // Rose-50 surface
  static const Color textMutedOnDark = Color(0xFF90A1B9); // 5.56:1 on darkSlate

  // Backwards compatibility aliases (do not use in new code).
  @Deprecated('Use AppTheme.brandEmerald instead')
  static const Color vetcGreen = brandEmerald;
  @Deprecated('Use AppTheme.brandPrimary instead')
  static const Color hueBlue = brandPrimary;
  @Deprecated('Use AppTheme.brandDanger / AppTheme.dangerText instead')
  static const Color dangerRed = brandDanger;

  // Single Slate Scale (Anti-slop law: one grey family)
  static const Color slate900 = Color(0xFF0B1C30);
  static const Color slate700 = Color(0xFF334155);
  static const Color slate600 = Color(0xFF475569);
  static const Color slate500 = Color(0xFF64748B);
  static const Color slate300 = Color(0xFFCBD5E1);
  static const Color slate200 = Color(0xFFE2E8F0);
  static const Color slate100 = Color(0xFFF1F5F9);
  static const Color slate50 = Color(0xFFF8FAFC);

  // Strict Corner Radius Scale (Anti-slop law: shape lock)
  static const double radiusSmall = 8.0; // Badges, tags, small inputs
  static const double radiusMedium = 12.0; // Text fields, buttons
  static const double radiusCard = 16.0; // Standard cards, content containers
  static const double radiusSheet = 20.0; // Modals, bottom sheets
  static const double radiusPill = 999.0; // Floating buttons, status pills

  static final BorderRadius roundedSmall = BorderRadius.circular(radiusSmall);
  static final BorderRadius roundedMedium = BorderRadius.circular(radiusMedium);
  static final BorderRadius roundedCard = BorderRadius.circular(radiusCard);
  static final BorderRadius roundedSheet = BorderRadius.circular(radiusSheet);
  static final BorderRadius roundedPill = BorderRadius.circular(radiusPill);

  // Elevation & Shadows (One subtle elevation system)
  static const List<BoxShadow> cardShadow = [
    BoxShadow(color: Color(0x080B1C30), blurRadius: 10, offset: Offset(0, 2)),
    BoxShadow(color: Color(0x040B1C30), blurRadius: 2, offset: Offset(0, 1)),
  ];

  static const List<BoxShadow> elevatedShadow = [
    BoxShadow(color: Color(0x120B1C30), blurRadius: 20, offset: Offset(0, 6)),
  ];

  // Tabular Numerals helper for financials & counters (Anti-slop law #4)
  static TextStyle tabularNums([TextStyle? base]) {
    return (base ?? const TextStyle()).copyWith(
      fontFeatures: const [FontFeature.tabularFigures()],
    );
  }

  // Gradients
  static const LinearGradient vetcCardGradient = LinearGradient(
    colors: [Color(0xFF004D3C), Color(0xFF006C53), Color(0xFF005A45)],
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
  );

  static const LinearGradient headerBannerGradient = LinearGradient(
    colors: [Color(0xFF006C53), Color(0xFF005A45)],
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
  );

  static const LinearGradient amberAccentGradient = LinearGradient(
    colors: [Color(0xFFF59E0B), Color(0xFFD97706)],
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
  );

  static ThemeData get light {
    final colorScheme = ColorScheme.fromSeed(
      seedColor: brandPrimary,
      primary: brandPrimary,
      secondary: brandEmerald,
      tertiary: brandAmber,
      error: dangerText,
      surface: Colors.white,
    );

    final baseTextTheme = ThemeData.light().textTheme;

    return ThemeData(
      useMaterial3: true,
      colorScheme: colorScheme,
      fontFamily: fontFamily,
      scaffoldBackgroundColor: surfaceBg,
      textTheme: baseTextTheme.apply(
        fontFamily: fontFamily,
        bodyColor: darkSlate,
        displayColor: darkSlate,
      ),
      appBarTheme: AppBarTheme(
        backgroundColor: Colors.white,
        foregroundColor: darkSlate,
        elevation: 0,
        scrolledUnderElevation: 1,
        centerTitle: false,
        titleTextStyle: const TextStyle(
          fontFamily: fontFamily,
          color: darkSlate,
          fontSize: 18,
          fontWeight: FontWeight.w700,
        ),
      ),
      cardTheme: CardThemeData(
        color: Colors.white,
        elevation: 0,
        margin: EdgeInsets.zero,
        shape: RoundedRectangleBorder(
          borderRadius: roundedCard,
          side: const BorderSide(color: cardBorder, width: 1),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: slate50,
        contentPadding: const EdgeInsets.symmetric(
          horizontal: 16,
          vertical: 14,
        ),
        border: OutlineInputBorder(
          borderRadius: roundedMedium,
          borderSide: const BorderSide(color: cardBorder),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: roundedMedium,
          borderSide: const BorderSide(color: cardBorder),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: roundedMedium,
          borderSide: const BorderSide(color: brandPrimary, width: 1.8),
        ),
        errorBorder: OutlineInputBorder(
          borderRadius: roundedMedium,
          borderSide: const BorderSide(color: brandDanger),
        ),
      ),
      chipTheme: ChipThemeData(
        backgroundColor: slate100,
        shape: RoundedRectangleBorder(borderRadius: roundedSheet),
        side: BorderSide.none,
        labelStyle: const TextStyle(
          fontFamily: fontFamily,
          fontSize: 12,
          fontWeight: FontWeight.w600,
          color: darkSlate,
        ),
      ),
      elevatedButtonTheme: ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(
          elevation: 0,
          shape: RoundedRectangleBorder(borderRadius: roundedMedium),
          padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
          minimumSize: const Size(48, 48),
        ),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          backgroundColor: brandPrimary,
          foregroundColor: Colors.white,
          shape: RoundedRectangleBorder(borderRadius: roundedMedium),
          padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 14),
          minimumSize: const Size(48, 48),
          textStyle: const TextStyle(
            fontFamily: fontFamily,
            fontWeight: FontWeight.w700,
            fontSize: 14,
          ),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          foregroundColor: brandPrimary,
          side: const BorderSide(color: cardBorder),
          shape: RoundedRectangleBorder(borderRadius: roundedMedium),
          minimumSize: const Size(48, 48),
        ),
      ),
      iconButtonTheme: IconButtonThemeData(
        style: IconButton.styleFrom(minimumSize: const Size(48, 48)),
      ),
    );
  }
}
