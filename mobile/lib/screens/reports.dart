import 'package:flutter/material.dart';

import '../api.dart';
import '../state.dart';
import '../theme.dart';
import '../ui.dart';

class ReportsScreen extends StatefulWidget {
  const ReportsScreen({super.key});

  @override
  State<ReportsScreen> createState() => _ReportsScreenState();
}

class _ReportsScreenState extends State<ReportsScreen> {
  static const ranges = ['Today', 'Yesterday', 'This week', 'This month', 'Custom'];
  String range = 'Today';
  DateTimeRange? custom;
  Map<String, dynamic>? overview;
  List foods = [];
  List users = [];
  bool loading = false;
  String? error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  (DateTime, DateTime) _bounds() {
    final n = DateTime.now();
    final today = DateTime(n.year, n.month, n.day);
    final tomorrow = DateTime(n.year, n.month, n.day + 1);
    switch (range) {
      case 'Yesterday':
        return (DateTime(n.year, n.month, n.day - 1), today);
      case 'This week':
        return (DateTime(n.year, n.month, n.day - (n.weekday - 1)), tomorrow);
      case 'This month':
        return (DateTime(n.year, n.month, 1), tomorrow);
      case 'Custom':
        final c = custom!;
        return (c.start, DateTime(c.end.year, c.end.month, c.end.day + 1));
      default:
        return (today, tomorrow);
    }
  }

  Future<void> _pick(String r) async {
    if (r == 'Custom') {
      final n = DateTime.now();
      final d = await showDateRangePicker(context: context, firstDate: DateTime(2024), lastDate: DateTime(n.year + 1));
      if (d == null) return;
      custom = d;
    }
    setState(() => range = r);
    _load();
  }

  Future<void> _load() async {
    setState(() {
      loading = true;
      error = null;
    });
    try {
      final (a, b) = _bounds();
      final qs = '?from=${Uri.encodeQueryComponent(a.toUtc().toIso8601String())}&to=${Uri.encodeQueryComponent(b.toUtc().toIso8601String())}';
      final r = await Future.wait([
        app.api.get('/reports/overview$qs'),
        app.api.get('/reports/foods$qs'),
        app.api.get('/reports/orders$qs'),
      ]);
      overview = r[0];
      foods = r[1];
      users = r[2];
    } on ApiError catch (e) {
      error = e.message;
    }
    if (mounted) setState(() => loading = false);
  }

  Widget _stat(String label, String value) => Expanded(
        child: Container(
          margin: const EdgeInsets.all(4),
          padding: const EdgeInsets.symmetric(vertical: 14, horizontal: 10),
          decoration: BoxDecoration(color: card.withAlpha(240), borderRadius: BorderRadius.circular(14), border: Border.all(color: gold.withAlpha(80))),
          child: Column(children: [
            Text(value, style: const TextStyle(color: gold, fontSize: 18, fontWeight: FontWeight.bold)),
            const SizedBox(height: 4),
            Text(label, style: const TextStyle(color: muted, fontSize: 12)),
          ]),
        ),
      );

  @override
  Widget build(BuildContext context) {
    final o = overview;
    return RefreshIndicator(
      color: gold,
      onRefresh: _load,
      child: ListView(padding: const EdgeInsets.fromLTRB(12, 10, 12, 24), children: [
        SizedBox(
          height: 42,
          child: ListView(scrollDirection: Axis.horizontal, children: [
            for (final r in ranges)
              Padding(
                padding: const EdgeInsets.only(right: 8, left: 4),
                child: ChoiceChip(label: Text(r), selected: range == r, onSelected: (_) => _pick(r)),
              ),
          ]),
        ),
        if (loading) const Padding(padding: EdgeInsets.all(16), child: LinearProgressIndicator(color: gold)),
        if (error != null) Padding(padding: const EdgeInsets.all(16), child: Text(error!, style: const TextStyle(color: Colors.redAccent))),
        if (o != null) ...[
          const SizedBox(height: 8),
          Row(children: [_stat('Orders', '${o['orders']}'), _stat('Approved', '${o['approved']}')]),
          Row(children: [_stat('Pending', '${o['pending']}'), _stat('Items ordered', '${o['total_quantity']}')]),
          Row(children: [_stat('Total sales', etb(o['sales'] as num))]),
        ],
        const SizedBox(height: 16),
        const Padding(padding: EdgeInsets.symmetric(horizontal: 4), child: Text('FOODS', style: TextStyle(color: gold, letterSpacing: 2, fontSize: 12))),
        const SizedBox(height: 6),
        _table(['Food', 'Qty', 'Revenue'], [for (final f in foods) [f['name'], '${f['qty']}', etb(f['revenue'] as num)]]),
        const SizedBox(height: 16),
        const Padding(padding: EdgeInsets.symmetric(horizontal: 4), child: Text('BY USER', style: TextStyle(color: gold, letterSpacing: 2, fontSize: 12))),
        const SizedBox(height: 6),
        _table(['User', 'Orders', 'Total'], [for (final u in users) [u['name'], '${u['orders']}', etb(u['total'] as num)]]),
      ]),
    );
  }

  Widget _table(List<String> head, List<List<String>> rows) {
    TextStyle s(bool h) => TextStyle(color: h ? gold : cream, fontSize: 13, fontWeight: h ? FontWeight.bold : FontWeight.normal);
    Widget row(List<String> c, bool h) => Padding(
          padding: const EdgeInsets.symmetric(vertical: 7, horizontal: 10),
          child: Row(children: [
            Expanded(flex: 5, child: Text(c[0], style: s(h))),
            Expanded(flex: 2, child: Text(c[1], style: s(h), textAlign: TextAlign.right)),
            Expanded(flex: 4, child: Text(c[2], style: s(h), textAlign: TextAlign.right)),
          ]),
        );
    return Container(
      decoration: BoxDecoration(color: card.withAlpha(240), borderRadius: BorderRadius.circular(14), border: Border.all(color: gold.withAlpha(70))),
      child: Column(children: [
        row(head, true),
        const Divider(height: 1, color: Color(0x33C9A96A)),
        if (rows.isEmpty) const Padding(padding: EdgeInsets.all(14), child: Text('No data for this period', style: TextStyle(color: muted))),
        for (final r in rows) row(r, false),
      ]),
    );
  }
}
