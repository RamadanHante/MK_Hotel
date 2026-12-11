import 'package:flutter/material.dart';

import '../models.dart';
import '../state.dart';
import '../theme.dart';
import 'order_card.dart';

class OrdersScreen extends StatefulWidget {
  final VoidCallback onNew;
  const OrdersScreen({super.key, required this.onNew});

  @override
  State<OrdersScreen> createState() => _OrdersScreenState();
}

class _OrdersScreenState extends State<OrdersScreen> {
  String search = '';
  String filter = 'All';
  bool newestFirst = true;

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: app,
      builder: (context, _) {
        var list = app.orders.where((o) {
          if (filter == 'Deleted') return o.deleted;
          if (o.deleted) return false;
          if (filter == 'Pending' && o.approved) return false;
          if (filter == 'Approved' && !o.approved) return false;
          final s = search.trim().replaceAll('#', '');
          if (s.isNotEmpty && !(o.id?.toString().contains(s) ?? false)) return false;
          return true;
        }).toList();
        list.sort((a, b) => newestFirst ? b.createdAt.compareTo(a.createdAt) : a.createdAt.compareTo(b.createdAt));
        final filters = ['All', 'Pending', 'Approved', if (app.isAdmin) 'Deleted'];
        return Column(children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 10, 16, 6),
            child: TextField(
              onChanged: (v) => setState(() => search = v),
              keyboardType: TextInputType.number,
              decoration: const InputDecoration(hintText: 'Search by order number', prefixIcon: Icon(Icons.search), isDense: true),
            ),
          ),
          SizedBox(
            height: 42,
            child: ListView(
              scrollDirection: Axis.horizontal,
              padding: const EdgeInsets.symmetric(horizontal: 16),
              children: [
                for (final f in filters)
                  Padding(
                    padding: const EdgeInsets.only(right: 8),
                    child: ChoiceChip(label: Text(f), selected: filter == f, onSelected: (_) => setState(() => filter = f)),
                  ),
                ActionChip(
                  avatar: Icon(newestFirst ? Icons.arrow_downward : Icons.arrow_upward, size: 16, color: gold),
                  label: Text(newestFirst ? 'Newest' : 'Oldest'),
                  onPressed: () => setState(() => newestFirst = !newestFirst),
                ),
              ],
            ),
          ),
          Expanded(
            child: RefreshIndicator(
              color: gold,
              onRefresh: app.refresh,
              child: list.isEmpty
                  ? ListView(children: [
                      const SizedBox(height: 80),
                      const Icon(Icons.receipt_long_outlined, size: 56, color: muted),
                      const SizedBox(height: 12),
                      const Center(child: Text('No orders here yet', style: TextStyle(color: muted))),
                      const SizedBox(height: 16),
                      Center(child: OutlinedButton.icon(onPressed: widget.onNew, icon: const Icon(Icons.add), label: const Text('Create an order'))),
                    ])
                  : ListView.builder(
                      padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
                      itemCount: list.length,
                      itemBuilder: (_, i) => OrderCard(key: ValueKey(list[i].id ?? list[i].clientUuid), order: list[i]),
                    ),
            ),
          ),
        ]);
      },
    );
  }
}
