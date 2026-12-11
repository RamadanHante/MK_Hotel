import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

import 'api.dart';
import 'theme.dart';

final messengerKey = GlobalKey<ScaffoldMessengerState>();
final tick = ValueNotifier<DateTime>(DateTime.now());

void toast(String msg, {bool error = false}) {
  messengerKey.currentState
    ?..hideCurrentSnackBar()
    ..showSnackBar(SnackBar(
      content: Text(msg),
      backgroundColor: error ? const Color(0xFF8B2E2E) : const Color(0xFF2E5D3A),
      behavior: SnackBarBehavior.floating,
    ));
}

final _num = NumberFormat('#,##0.##');
String etb(num v) => '${_num.format(v)} ETB';
String fmtTime(DateTime d) => DateFormat('h:mm a, d MMM yyyy').format(d.toLocal());

String clock(Duration d) {
  if (d.isNegative) d = Duration.zero;
  String two(int n) => n.toString().padLeft(2, '0');
  return '${two(d.inHours)}:${two(d.inMinutes % 60)}:${two(d.inSeconds % 60)}';
}

/// Runs an action and shows a friendly message on failure.
Future<bool> run(Future<void> Function() fn, {String? ok}) async {
  try {
    await fn();
    if (ok != null) toast(ok);
    return true;
  } on ApiError catch (e) {
    toast(e.message, error: true);
    return false;
  }
}

Future<bool> confirmDialog(BuildContext context, String title, String body, {String yes = 'Yes'}) async {
  final r = await showDialog<bool>(
    context: context,
    builder: (c) => AlertDialog(
      backgroundColor: card,
      title: Text(title),
      content: Text(body),
      actions: [
        TextButton(onPressed: () => Navigator.pop(c, false), child: const Text('Cancel')),
        TextButton(onPressed: () => Navigator.pop(c, true), child: Text(yes)),
      ],
    ),
  );
  return r ?? false;
}
