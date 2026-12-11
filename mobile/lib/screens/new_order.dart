import 'package:flutter/material.dart';

import '../models.dart';
import '../state.dart';
import '../theme.dart';
import '../ui.dart';

IconData _icon(String cat) {
  switch (cat) {
    case 'Pasta':
      return Icons.ramen_dining;
    case 'Firfir':
      return Icons.soup_kitchen;
    case 'Traditional Food':
      return Icons.rice_bowl;
    case 'Drinks':
      return Icons.local_cafe;
    case 'Additional Items':
      return Icons.bakery_dining;
    default:
      return Icons.restaurant;
  }
}

class NewOrderScreen extends StatefulWidget {
  final Order? editing;
  final VoidCallback onDone;
  const NewOrderScreen({super.key, this.editing, required this.onDone});

  @override
  State<NewOrderScreen> createState() => _NewOrderScreenState();
}

class _NewOrderScreenState extends State<NewOrderScreen> {
  List<Map<int, int>> combos = [{}];
  final Map<int, double> _oldPrice = {};
  int cur = 0;
  String q = '';
  String cat = 'All';
  bool busy = false;

  @override
  void initState() {
    super.initState();
    final e = widget.editing;
    if (e != null) {
      combos = [];
      for (final c in e.combos) {
        final m = <int, int>{};
        for (final i in c) {
          m[i.foodId] = (m[i.foodId] ?? 0) + i.qty;
          _oldPrice[i.foodId] = i.price;
        }
        combos.add(m);
      }
      if (combos.isEmpty) combos = [{}];
    }
  }

  double price(int id) => _oldPrice[id] ?? app.foodMap[id]?.price ?? 0;
  double sub(Map<int, int> c) => c.entries.fold<double>(0, (s, e) => s + price(e.key) * e.value);
  double get total => combos.fold<double>(0, (s, c) => s + sub(c));

  void add(int id) {
    final c = combos[cur];
    if ((c[id] ?? 0) >= 99) return;
    setState(() => c[id] = (c[id] ?? 0) + 1);
  }

  void minus(int id) {
    final c = combos[cur];
    setState(() {
      final n = (c[id] ?? 0) - 1;
      n <= 0 ? c.remove(id) : c[id] = n;
    });
  }

  void addCombo() {
    if (combos[cur].isEmpty) return toast('Select foods in this combination first', error: true);
    setState(() {
      combos.add({});
      cur = combos.length - 1;
    });
  }

  void removeCombo(int i) {
    setState(() {
      combos.removeAt(i);
      if (combos.isEmpty) combos.add({});
      cur = cur.clamp(0, combos.length - 1);
    });
  }

  Future<void> submit() async {
    final clean = combos.where((c) => c.isNotEmpty).toList();
    if (clean.isEmpty) return toast('Select at least one food', error: true);
    setState(() => busy = true);
    try {
      final e = widget.editing;
      if (e != null) {
        if (await run(() => app.editOrder(e.id!, clean), ok: 'Order updated')) widget.onDone();
      } else {
        final synced = await app.createOrder(clean);
        toast(synced ? 'Order created' : 'Saved on this phone. It will sync when the server is reachable.');
        widget.onDone();
      }
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: app,
      builder: (context, _) {
        final all = app.allFoods.where((f) => f.active || _oldPrice.containsKey(f.id)).toList();
        final cats = [
          ...kCategories.where((c) => all.any((f) => f.category == c)),
          ...all.map((f) => f.category).where((c) => !kCategories.contains(c)).toSet(),
        ];
        final shown = all
            .where((f) => (cat == 'All' || f.category == cat) && f.name.toLowerCase().contains(q.trim().toLowerCase()))
            .toList();
        return Column(children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 10, 16, 6),
            child: TextField(
              onChanged: (v) => setState(() => q = v),
              decoration: const InputDecoration(hintText: 'Search food', prefixIcon: Icon(Icons.search), isDense: true),
            ),
          ),
          SizedBox(
            height: 42,
            child: ListView(
              scrollDirection: Axis.horizontal,
              padding: const EdgeInsets.symmetric(horizontal: 16),
              children: [
                for (final c in ['All', ...cats])
                  Padding(
                    padding: const EdgeInsets.only(right: 8),
                    child: ChoiceChip(label: Text(c), selected: cat == c, onSelected: (_) => setState(() => cat = c)),
                  ),
              ],
            ),
          ),
          Expanded(
            child: all.isEmpty
                ? const Center(child: Padding(padding: EdgeInsets.all(24), child: Text('Menu not loaded yet. Connect to the server once to download it.', textAlign: TextAlign.center, style: TextStyle(color: muted))))
                : GridView.builder(
                    padding: const EdgeInsets.fromLTRB(16, 8, 16, 8),
                    gridDelegate: const SliverGridDelegateWithMaxCrossAxisExtent(
                        maxCrossAxisExtent: 200, childAspectRatio: 1.3, mainAxisSpacing: 10, crossAxisSpacing: 10),
                    itemCount: shown.length,
                    itemBuilder: (_, i) => _FoodCard(
                      food: shown[i],
                      price: price(shown[i].id),
                      qty: combos[cur][shown[i].id] ?? 0,
                      onAdd: () => add(shown[i].id),
                      onMinus: () => minus(shown[i].id),
                    ),
                  ),
          ),
          _bottom(),
        ]);
      },
    );
  }

  Widget _bottom() {
    return Container(
      padding: const EdgeInsets.fromLTRB(16, 10, 16, 12),
      decoration: BoxDecoration(color: bg.withAlpha(245), border: Border(top: BorderSide(color: gold.withAlpha(90)))),
      child: Column(mainAxisSize: MainAxisSize.min, children: [
        SizedBox(
          height: 40,
          child: ListView(scrollDirection: Axis.horizontal, children: [
            for (var i = 0; i < combos.length; i++)
              Padding(
                padding: const EdgeInsets.only(right: 8),
                child: InputChip(
                  label: Text('Combo ${i + 1}${combos[i].isEmpty ? '' : ' • ${etb(sub(combos[i]))}'}'),
                  selected: cur == i,
                  onSelected: (_) => setState(() => cur = i),
                  onDeleted: combos.length > 1 ? () => removeCombo(i) : null,
                  deleteIconColor: muted,
                ),
              ),
          ]),
        ),
        const SizedBox(height: 8),
        Row(children: [
          Expanded(
            child: OutlinedButton.icon(onPressed: addCombo, icon: const Icon(Icons.add, size: 18), label: const Text('Add Another Combination', overflow: TextOverflow.ellipsis)),
          ),
          const SizedBox(width: 12),
          Text(etb(total), style: const TextStyle(color: gold, fontSize: 18, fontWeight: FontWeight.bold)),
        ]),
        const SizedBox(height: 10),
        FilledButton(
          onPressed: busy || total <= 0 ? null : submit,
          child: Text(widget.editing != null ? 'SAVE CHANGES' : 'CREATE ORDER'),
        ),
      ]),
    );
  }
}

class _FoodCard extends StatelessWidget {
  final Food food;
  final double price;
  final int qty;
  final VoidCallback onAdd;
  final VoidCallback onMinus;
  const _FoodCard({required this.food, required this.price, required this.qty, required this.onAdd, required this.onMinus});

  @override
  Widget build(BuildContext context) {
    final selected = qty > 0;
    return Material(
      color: selected ? gold.withAlpha(40) : card,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(16),
        side: BorderSide(color: selected ? gold : gold.withAlpha(70), width: selected ? 1.8 : 1),
      ),
      child: InkWell(
        borderRadius: BorderRadius.circular(16),
        onTap: onAdd,
        child: Padding(
          padding: const EdgeInsets.all(10),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Row(children: [
              Icon(_icon(food.category), color: gold, size: 22),
              const Spacer(),
              if (selected)
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 2),
                  decoration: BoxDecoration(color: gold, borderRadius: BorderRadius.circular(12)),
                  child: Text('$qty', style: const TextStyle(color: Colors.black, fontWeight: FontWeight.bold)),
                ),
            ]),
            const Spacer(),
            Text(food.name, maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(color: cream, fontWeight: FontWeight.w600)),
            const SizedBox(height: 2),
            Row(children: [
              Expanded(child: Text(etb(price), style: const TextStyle(color: gold, fontSize: 13))),
              if (selected)
                InkWell(
                  onTap: onMinus,
                  child: const Padding(padding: EdgeInsets.all(2), child: Icon(Icons.remove_circle_outline, color: gold, size: 24)),
                ),
            ]),
          ]),
        ),
      ),
    );
  }
}
