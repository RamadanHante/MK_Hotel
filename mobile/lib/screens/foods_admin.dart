import 'package:flutter/material.dart';

import '../models.dart';
import '../state.dart';
import '../theme.dart';
import '../ui.dart';

String _p(double v) => v % 1 == 0 ? v.toStringAsFixed(0) : v.toStringAsFixed(2);

class FoodsAdminScreen extends StatefulWidget {
  const FoodsAdminScreen({super.key});

  @override
  State<FoodsAdminScreen> createState() => _FoodsAdminScreenState();
}

class _FoodsAdminScreenState extends State<FoodsAdminScreen> {
  String q = '';

  Future<void> _edit(Food? f) async {
    final name = TextEditingController(text: f?.name ?? '');
    final price = TextEditingController(text: f == null ? '' : _p(f.price));
    String cat = f?.category ?? kCategories.first;
    final ok = await showDialog<bool>(
      context: context,
      builder: (_) => StatefulBuilder(
        builder: (c, setS) => AlertDialog(
          backgroundColor: card,
          title: Text(f == null ? 'Add food' : 'Edit food'),
          content: Column(mainAxisSize: MainAxisSize.min, children: [
            TextField(controller: name, decoration: const InputDecoration(labelText: 'Name')),
            const SizedBox(height: 12),
            TextField(controller: price, keyboardType: const TextInputType.numberWithOptions(decimal: true), decoration: const InputDecoration(labelText: 'Price (ETB)')),
            const SizedBox(height: 12),
            DropdownButtonFormField<String>(
              value: cat,
              items: {...kCategories, cat}.map((c) => DropdownMenuItem(value: c, child: Text(c))).toList(),
              onChanged: (v) => setS(() => cat = v!),
              decoration: const InputDecoration(labelText: 'Category'),
            ),
          ]),
          actions: [
            TextButton(onPressed: () => Navigator.pop(c, false), child: const Text('Cancel')),
            TextButton(onPressed: () => Navigator.pop(c, true), child: const Text('Save')),
          ],
        ),
      ),
    );
    if (ok != true) return;
    final p = double.tryParse(price.text.trim());
    if (name.text.trim().isEmpty || p == null || p < 0) return toast('Enter a name and a valid price', error: true);
    await run(
      () => app.saveFood(f?.id, {'name': name.text.trim(), 'price': p, 'category': cat, 'active': f?.active ?? true}),
      ok: 'Saved. New price applies to future orders only.',
    );
  }

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: app,
      builder: (context, _) {
        final list = app.allFoods.where((f) => f.name.toLowerCase().contains(q.trim().toLowerCase())).toList();
        return Column(children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 10, 16, 6),
            child: Row(children: [
              Expanded(
                child: TextField(
                  onChanged: (v) => setState(() => q = v),
                  decoration: const InputDecoration(hintText: 'Search food', prefixIcon: Icon(Icons.search), isDense: true),
                ),
              ),
              const SizedBox(width: 10),
              FilledButton.icon(
                onPressed: () => _edit(null),
                icon: const Icon(Icons.add),
                label: const Text('Add'),
                style: FilledButton.styleFrom(minimumSize: const Size(90, 46)),
              ),
            ]),
          ),
          Expanded(
            child: ListView.builder(
              padding: const EdgeInsets.fromLTRB(16, 4, 16, 24),
              itemCount: list.length,
              itemBuilder: (_, i) {
                final f = list[i];
                return Card(
                  color: card.withAlpha(240),
                  margin: const EdgeInsets.only(bottom: 8),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14), side: BorderSide(color: gold.withAlpha(70))),
                  child: ListTile(
                    onTap: () => _edit(f),
                    title: Text(f.name, style: TextStyle(color: f.active ? cream : muted, decoration: f.active ? null : TextDecoration.lineThrough)),
                    subtitle: Text('${etb(f.price)} • ${f.category}', style: const TextStyle(color: muted, fontSize: 12)),
                    trailing: Switch(
                      value: f.active,
                      onChanged: (v) => run(() => app.saveFood(f.id, {'name': f.name, 'price': f.price, 'category': f.category, 'active': v}),
                          ok: v ? 'Food restored' : 'Food removed from menu'),
                    ),
                  ),
                );
              },
            ),
          ),
        ]);
      },
    );
  }
}
