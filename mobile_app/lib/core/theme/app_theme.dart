import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

/// Hue Bus Station (benxehue.vn) & VETC brand design system.
/// Standardized according to Appllama Design Tokens & Anti-Slop Discipline:
/// - One locked brand accent (#006C53 / #12A480)
/// - One coherent neutral Slate scale (#0B1C30 to #F8FAFC)
/// - Strict 4-tier Corner Radius scale (8, 12, 16, 20, 999)
/// - Standardized elevation shadows (subtle, non-harsh)
/// - Native Tabular Figures helper for currencies & counters
class AppTheme {
  AppTheme._();

  // Primary Brand Colors (Locked Hue Bus Station Brand)
  static const Color brandPrimary = Color(0xFF006C53); // Deep Pine Green (Primary Brand)
  static const Color brandEmerald = Color(0xFF12A480); // Vibrant Emerald (Accents & Highlights)
  static const Color brandAmber = Color(0xFFF59E0B);   // Warning & Action Accent
  static const Color brandDanger = Color(0xFFEF4444);  // Alert & Violations
  static const Color surfaceBg = Color(0xFFF8F9FF);    // Clean tint background
  static const Color surfaceContainer = Color(0xFFE6EEFF); // Container background
  static const Color cardBorder = Color(0xFFE2E8F0);   // Subtle slate border
  static const Color darkSlate = Color(0xFF0B1C30);    // Primary text / Navy
  static const Color textMuted = Color(0xFF64748B);    // Secondary text

  // Backwards compatibility aliases
  static const Color vetcGreen = brandEmerald;
  static const Color hueBlue = brandPrimary;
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
  static const double radiusSmall = 8.0;   // Badges, tags, small inputs
  static const double radiusMedium = 12.0; // Text fields, buttons
  static const double radiusCard = 16.0;   // Standard cards, content containers
  static const double radiusSheet = 20.0;  // Modals, bottom sheets
  static const double radiusPill = 999.0;  // Floating buttons, status pills

  static final BorderRadius roundedSmall = BorderRadius.circular(radiusSmall);
  static final BorderRadius roundedMedium = BorderRadius.circular(radiusMedium);
  static final BorderRadius roundedCard = BorderRadius.circular(radiusCard);
  static final BorderRadius roundedSheet = BorderRadius.circular(radiusSheet);
  static final BorderRadius roundedPill = BorderRadius.circular(radiusPill);

  // Elevation & Shadows (One subtle elevation system)
  static const List<BoxShadow> cardShadow = [
    BoxShadow(
      color: Color(0x080B1C30),
      blurRadius: 10,
      offset: Offset(0, 2),
    ),
    BoxShadow(
      color: Color(0x040B1C30),
      blurRadius: 2,
      offset: Offset(0, 1),
    ),
  ];

  static const List<BoxShadow> elevatedShadow = [
    BoxShadow(
      color: Color(0x120B1C30),
      blurRadius: 20,
      offset: Offset(0, 6),
    ),
  ];

  // Tabular Numerals helper for financials & counters (Anti-slop law #4)
  static TextStyle tabularNums([TextStyle? base]) {
    return (base ?? const TextStyle()).copyWith(
      fontFeatures: const [FontFeature.tabularFigures()],
    );
  }

  // Gradients
  static const LinearGradient vetcCardGradient = LinearGradient(
    colors: [Color(0xFF004D3C), Color(0xFF006C53), Color(0xFF12A480)],
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
  );

  static const LinearGradient headerBannerGradient = LinearGradient(
    colors: [Color(0xFF006C53), Color(0xFF12A480)],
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
      error: brandDanger,
      surface: Colors.white,
    );

    final baseTextTheme = ThemeData.light().textTheme;

    return ThemeData(
      useMaterial3: true,
      colorScheme: colorScheme,
      scaffoldBackgroundColor: surfaceBg,
      textTheme: GoogleFonts.beVietnamProTextTheme(baseTextTheme).apply(
        bodyColor: darkSlate,
        displayColor: darkSlate,
      ),
      appBarTheme: AppBarTheme(
        backgroundColor: Colors.white,
        foregroundColor: darkSlate,
        elevation: 0,
        scrolledUnderElevation: 1,
        centerTitle: false,
        titleTextStyle: GoogleFonts.beVietnamPro(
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
        contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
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
          borderSide: const BorderSide(color: brandEmerald, width: 1.5),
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
        labelStyle: GoogleFonts.beVietnamPro(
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
        ),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          backgroundColor: brandEmerald,
          foregroundColor: Colors.white,
          shape: RoundedRectangleBorder(borderRadius: roundedMedium),
          padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 14),
          textStyle: GoogleFonts.beVietnamPro(fontWeight: FontWeight.w700, fontSize: 14),
        ),
      ),
    );
  }
}
