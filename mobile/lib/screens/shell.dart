import 'dart:async';

import 'package:flutter/material.dart';

import '../state.dart';
import '../theme.dart';
import '../ui.dart';
import 'activity.dart';
import 'brand.dart';
import 'foods_admin.dart';
import 'new_order.dart';
import 'orders.dart';
import 'profile.dart';
import 'reports.dart';

class Shell extends StatefulWidget {
  const Shell({super.key});

  @override
  State<Shell> createState() => _ShellState();
}

class _ShellState extends State<Shell> {
  int tab = 0;
  int newKey = 0;
  final visited = <int>{0};
  Timer? _t;

  @override
  void initState() {
    super.initState();
    _t = Timer.periodic(const Duration(seconds: 1), (_) => tick.value = DateTime.now());
  }

  @override
  void dispose() {
    _t?.cancel();
    super.dispose();
  }

  List<String> get labels => ['Orders', 'New Order', if (app.isAdmin) ...['Foods', 'Reports', 'Activity'], 'Profile'];

  void go(String label) {
    final i = labels.indexOf(label);
    setState(() {
      tab = i < 0 ? 0 : i;
      visited.add(tab);
    });
  }

  Widget page(String label) {
    switch (label) {
      case 'Orders':
        return OrdersScreen(onNew: () => go('New Order'));
      case 'New Order':
        return NewOrderScreen(
          key: ValueKey(newKey),
          onDone: () {
            setState(() => newKey++);
            go('Orders');
          },
        );
      case 'Foods':
        return const FoodsAdminScreen();
      case 'Reports':
        return const ReportsScreen();
      case 'Activity':
        return const ActivityScreen();
      default:
        return const ProfileScreen();
    }
  }

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: app,
      builder: (context, _) {
        final l = labels;
        if (tab >= l.length) tab = 0;
        return Scaffold(
          body: Backdrop(
            child: SafeArea(
              child: Column(children: [
                const SizedBox(height: 10),
                const Brand(),
                const SizedBox(height: 14),
                SizedBox(
                  height: 46,
                  child: ListView.separated(
                    scrollDirection: Axis.horizontal,
                    padding: const EdgeInsets.symmetric(horizontal: 16),
                    itemCount: l.length,
                    separatorBuilder: (_, __) => const SizedBox(width: 10),
                    itemBuilder: (_, i) => _Pill(label: l[i], selected: i == tab, onTap: () => go(l[i])),
                  ),
                ),
                _StatusBar(),
                Expanded(
                  child: IndexedStack(
                    index: tab,
                    children: [for (var i = 0; i < l.length; i++) visited.contains(i) ? page(l[i]) : const SizedBox.shrink()],
                  ),
                ),
              ]),
            ),
          ),
        );
      },
    );
  }
}

class _Pill extends StatelessWidget {
  final String label;
  final bool selected;
  final VoidCallback onTap;
  const _Pill({required this.label, required this.selected, required this.onTap});

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: onTap,
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 150),
        padding: const EdgeInsets.symmetric(horizontal: 22),
        alignment: Alignment.center,
        decoration: BoxDecoration(
          color: selected ? gold.withAlpha(60) : card.withAlpha(220),
          borderRadius: BorderRadius.circular(24),
          border: Border.all(color: selected ? gold : gold.withAlpha(110), width: selected ? 1.8 : 1),
          boxShadow: selected ? [BoxShadow(color: gold.withAlpha(80), blurRadius: 10)] : null,
        ),
        child: Text(
          label,
          style: TextStyle(
            color: cream,
            fontSize: 15,
            fontWeight: selected ? FontWeight.bold : FontWeight.w500,
          ),
        ),
      ),
    );
  }
}

class _StatusBar extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    final pending = app.pendingCount;
    return Padding(
      padding: const EdgeInsets.fromLTRB(16, 8, 8, 0),
      child: Row(children: [
        Icon(app.online ? Icons.cloud_done_outlined : Icons.cloud_off_outlined, size: 18, color: app.online ? okGreen : warnAmber),
        const SizedBox(width: 6),
        Expanded(
          child: Text(
            '${app.online ? 'Synced' : 'Offline'}${pending > 0 ? ' • $pending waiting to sync' : ''}  •  ${app.userName}',
            style: const TextStyle(color: muted, fontSize: 12),
            overflow: TextOverflow.ellipsis,
          ),
        ),
        app.syncing
            ? const Padding(padding: EdgeInsets.all(12), child: SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2, color: gold)))
            : IconButton(
                visualDensity: VisualDensity.compact,
                tooltip: 'Sync now',
                icon: const Icon(Icons.sync, size: 20, color: gold),
                onPressed: app.refresh,
              ),
      ]),
    );
  }
}
