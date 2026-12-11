import 'package:flutter/material.dart';

const bg = Color(0xFF251F19);
const card = Color(0xFF362D25);
const gold = Color(0xFFD4AF37);
const cream = Color(0xFFFAF6EE);
const muted = Color(0xFFD3C5B4);
const okGreen = Color(0xFF4EBA6F);
const warnAmber = Color(0xFFFFB300);
const badRed = Color(0xFFE53935);

const kCategories = ['Pasta', 'Firfir', 'Traditional Food', 'Other Food', 'Drinks', 'Additional Items'];

ThemeData buildTheme() {
  final border = OutlineInputBorder(
    borderRadius: BorderRadius.circular(14),
    borderSide: BorderSide(color: gold.withAlpha(120)),
  );
  return ThemeData(
    brightness: Brightness.dark,
    scaffoldBackgroundColor: bg,
    colorScheme: const ColorScheme.dark(
      primary: gold,
      onPrimary: Colors.black,
      surface: card,
      onSurface: cream,
    ),
    appBarTheme: const AppBarTheme(backgroundColor: bg, foregroundColor: gold, centerTitle: true),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: card,
      border: border,
      enabledBorder: border,
      focusedBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(14), borderSide: const BorderSide(color: gold, width: 1.8)),
      labelStyle: const TextStyle(color: muted),
      hintStyle: const TextStyle(color: muted),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(
        backgroundColor: gold,
        foregroundColor: Colors.black,
        minimumSize: const Size.fromHeight(50),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(26)),
        textStyle: const TextStyle(fontWeight: FontWeight.bold, fontSize: 15, letterSpacing: 1),
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        foregroundColor: gold,
        side: const BorderSide(color: gold, width: 1.2),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(22)),
        textStyle: const TextStyle(fontWeight: FontWeight.w600),
      ),
    ),
    textButtonTheme: TextButtonThemeData(
      style: TextButton.styleFrom(
        foregroundColor: gold,
        textStyle: const TextStyle(fontWeight: FontWeight.w600),
      ),
    ),
    chipTheme: ChipThemeData(
      backgroundColor: card,
      selectedColor: gold.withAlpha(90),
      side: BorderSide(color: gold.withAlpha(150)),
      labelStyle: const TextStyle(color: cream, fontWeight: FontWeight.w500),
      checkmarkColor: gold,
    ),
    switchTheme: SwitchThemeData(
      thumbColor: WidgetStateProperty.resolveWith((s) => s.contains(WidgetState.selected) ? gold : muted),
      trackColor: WidgetStateProperty.resolveWith((s) => s.contains(WidgetState.selected) ? gold.withAlpha(110) : card),
    ),
  );
}
