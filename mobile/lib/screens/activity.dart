import 'package:flutter/material.dart';

import '../api.dart';
import '../state.dart';
import '../theme.dart';
import '../ui.dart';

class ActivityScreen extends StatefulWidget {
  const ActivityScreen({super.key});

  @override
  State<ActivityScreen> createState() => _ActivityScreenState();
}

class _ActivityScreenState extends State<ActivityScreen> {
  List items = [];
  String q = '';
  bool loading = false;
  String? error;

  static const labels = {
    'created': ('Created order', Icons.add_circle_outline),
    'edited': ('Edited order', Icons.edit_outlined),
    'approved': ('Approved order', Icons.check_circle_outline),
    'approval_reverted': ('Reverted approval', Icons.undo),
    'deleted': ('Deleted order', Icons.delete_outline),
    'restored': ('Restored order', Icons.restore),
    'food_added': ('Added food', Icons.restaurant_menu),
    'food_updated': ('Changed food', Icons.sell_outlined),
  };

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      loading = true;
      error = null;
    });
    try {
      items = await app.api.get('/activities?limit=300&q=${Uri.encodeQueryComponent(q)}');
    } on ApiError catch (e) {
      error = e.message;
    }
    if (mounted) setState(() => loading = false);
  }

  @override
  Widget build(BuildContext context) {
    return Column(children: [
      Padding(
        padding: const EdgeInsets.fromLTRB(16, 10, 16, 6),
        child: TextField(
          onSubmitted: (v) {
            q = v;
            _load();
          },
          textInputAction: TextInputAction.search,
          decoration: const InputDecoration(hintText: 'Search by user, order number or action', prefixIcon: Icon(Icons.search), isDense: true),
        ),
      ),
      if (loading) const LinearProgressIndicator(color: gold),
      if (error != null) Padding(padding: const EdgeInsets.all(12), child: Text(error!, style: const TextStyle(color: Colors.redAccent))),
      Expanded(
        child: RefreshIndicator(
          color: gold,
          onRefresh: _load,
          child: ListView.builder(
            padding: const EdgeInsets.fromLTRB(16, 4, 16, 24),
            itemCount: items.length,
            itemBuilder: (_, i) {
              final a = items[i];
              final l = labels[a['action']] ?? (a['action'].toString(), Icons.info_outline);
              final oid = a['order_id'];
              return Container(
                margin: const EdgeInsets.only(bottom: 8),
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(color: card.withAlpha(240), borderRadius: BorderRadius.circular(14), border: Border.all(color: gold.withAlpha(60))),
                child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Icon(l.$2, color: gold, size: 22),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                      Text('${a['user_name']} • ${l.$1}${oid != null ? ' #$oid' : ''}', style: const TextStyle(color: cream, fontWeight: FontWeight.w600)),
                      Text(fmtTime(DateTime.parse(a['at'])), style: const TextStyle(color: muted, fontSize: 11)),
                      if ((a['details'] ?? '').toString().isNotEmpty)
                        Padding(padding: const EdgeInsets.only(top: 4), child: Text(a['details'], style: const TextStyle(color: muted, fontSize: 12))),
                    ]),
                  ),
                ]),
              );
            },
          ),
        ),
      ),
    ]);
  }
}
