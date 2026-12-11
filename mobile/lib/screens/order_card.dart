import 'package:flutter/material.dart';

import '../models.dart';
import '../state.dart';
import '../theme.dart';
import '../ui.dart';
import 'new_order.dart';

class OrderCard extends StatefulWidget {
  final Order order;
  const OrderCard({super.key, required this.order});

  @override
  State<OrderCard> createState() => _OrderCardState();
}

class _OrderCardState extends State<OrderCard> {
  bool open = false;
  Order get o => widget.order;

  bool get expired => o.createdAt.add(const Duration(minutes: 30)).isBefore(DateTime.now());

  Future<void> _edit() async {
    if (o.pendingSync) return toast('Wait until this order is synced', error: true);
    if (o.approved && !app.isAdmin) return toast('Approved orders can only be edited by the admin', error: true);
    await Navigator.push(context, MaterialPageRoute(builder: (_) => _EditPage(order: o)));
  }

  Future<void> _delete() async {
    if (o.pendingSync) return toast('Wait until this order is synced', error: true);
    if (!app.isAdmin && expired) {
      return toast('Deletion time expired. Only the admin can delete this order.', error: true);
    }
    if (await confirmDialog(context, 'Delete Ajaja ${o.id}?', 'The order will be removed from the list. A record is kept for the admin.', yes: 'Delete')) {
      await run(() => app.deleteOrder(o.id!), ok: 'Order deleted');
    }
  }

  @override
  Widget build(BuildContext context) {
    final color = o.deleted ? badRed : o.pendingSync ? muted : o.approved ? okGreen : warnAmber;
    final label = o.deleted ? 'DELETED' : o.pendingSync ? 'WAITING TO SYNC' : o.approved ? 'APPROVED' : 'PENDING';
    return Container(
      margin: const EdgeInsets.only(bottom: 14),
      decoration: BoxDecoration(
        color: card.withAlpha(240),
        borderRadius: BorderRadius.circular(18),
        border: Border.all(color: gold.withAlpha(90)),
      ),
      padding: const EdgeInsets.all(14),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          Text('Ajaja ${o.id ?? '—'}', style: const TextStyle(fontFamily: 'serif', fontSize: 20, color: gold, fontWeight: FontWeight.bold)),
          const Spacer(),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
            decoration: BoxDecoration(color: color.withAlpha(40), borderRadius: BorderRadius.circular(12), border: Border.all(color: color)),
            child: Text(label, style: TextStyle(color: color, fontSize: 11, fontWeight: FontWeight.bold)),
          ),
        ]),
        const SizedBox(height: 4),
        Row(children: [
          Expanded(child: Text(fmtTime(o.createdAt), style: const TextStyle(color: muted, fontSize: 12))),
          if (o.editCount > 0)
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
              decoration: BoxDecoration(color: gold.withAlpha(30), borderRadius: BorderRadius.circular(10)),
              child: const Text('Edited', style: TextStyle(color: gold, fontSize: 11)),
            ),
        ]),
        const Divider(height: 20, color: Color(0x33C9A96A)),
        InkWell(
          onTap: () => setState(() => open = !open),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            for (var i = 0; i < o.combos.length; i++) _combo(i),
            const SizedBox(height: 4),
            Row(children: [
              Icon(open ? Icons.expand_less : Icons.expand_more, color: gold, size: 20),
              Text(open ? 'Hide prices' : 'Show prices', style: const TextStyle(color: gold, fontSize: 12)),
            ]),
          ]),
        ),
        const Divider(height: 20, color: Color(0x33C9A96A)),
        Row(children: [
          Expanded(child: Text('Total: ${etb(o.total)}', style: const TextStyle(color: cream, fontSize: 18, fontWeight: FontWeight.bold))),
          const Icon(Icons.timer_outlined, size: 18, color: gold),
          const SizedBox(width: 4),
          ValueListenableBuilder<DateTime>(
            valueListenable: tick,
            builder: (_, now, __) => Text(clock(now.difference(o.createdAt)),
                style: const TextStyle(color: gold, fontFeatures: [FontFeature.tabularFigures()], fontWeight: FontWeight.w600)),
          ),
        ]),
        const SizedBox(height: 4),
        Text('Created by ${o.createdByName}', style: const TextStyle(color: muted, fontSize: 12)),
        if (o.editCount > 0 && o.editedAt != null)
          Text('Edited by ${o.editedByName} • ${fmtTime(o.editedAt!)}', style: const TextStyle(color: muted, fontSize: 12)),
        if (o.approved && o.approvedAt != null)
          Text('Approved by ${o.approvedByName} • ${fmtTime(o.approvedAt!)}', style: const TextStyle(color: okGreen, fontSize: 12)),
        if (o.deleted && o.deletedAt != null)
          Text('Deleted by ${o.deletedByName} • ${fmtTime(o.deletedAt!)}', style: const TextStyle(color: badRed, fontSize: 12)),
        const SizedBox(height: 8),
        if (!o.pendingSync) _actions(),
      ]),
    );
  }

  Widget _combo(int i) {
    final items = o.combos[i];
    final line = items.map((e) => '${e.qty} ${e.name}').join(' + ');
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              '● ',
              style: TextStyle(color: gold, fontSize: 16, fontWeight: FontWeight.bold),
            ),
            Expanded(
              child: Text(
                line,
                style: const TextStyle(
                  color: cream,
                  fontSize: 16,
                  fontWeight: FontWeight.w600,
                  height: 1.3,
                ),
              ),
            ),
          ],
        ),
        if (open)
          for (final it in items)
            Padding(
              padding: const EdgeInsets.only(left: 20, top: 4),
              child: Row(children: [
                Expanded(child: Text('${it.qty} × ${it.name}', style: const TextStyle(color: muted, fontSize: 13))),
                Text(etb(it.total), style: const TextStyle(color: muted, fontSize: 13)),
              ]),
            ),
      ]),
    );
  }

  Widget _btn(IconData icon, String text, VoidCallback? onTap, {Color color = gold}) => TextButton.icon(
        onPressed: onTap,
        icon: Icon(icon, size: 18, color: color),
        label: Text(text, style: TextStyle(color: color, fontSize: 13)),
        style: TextButton.styleFrom(visualDensity: VisualDensity.compact, padding: const EdgeInsets.symmetric(horizontal: 10)),
      );

  Widget _actions() {
    if (o.deleted) {
      return app.isAdmin ? _btn(Icons.restore, 'Restore', () => run(() => app.restore(o.id!), ok: 'Order restored')) : const SizedBox();
    }
    final canDelete = app.isAdmin || !expired;
    return Wrap(spacing: 4, children: [
      if (!o.approved) _btn(Icons.check_circle_outline, 'Approve', () => run(() => app.approve(o.id!), ok: 'Ajaja #${o.id} approved'), color: okGreen),
      if (o.approved && app.isAdmin)
        _btn(Icons.undo, 'Revert approval', () async {
          if (await confirmDialog(context, 'Revert approval?', 'Ajaja #${o.id} will go back to Pending.')) {
            await run(() => app.unapprove(o.id!), ok: 'Approval reverted');
          }
        }, color: warnAmber),
      _btn(Icons.edit_outlined, 'Edit', _edit),
      _btn(Icons.delete_outline, 'Delete', _delete, color: canDelete ? badRed : muted),
    ]);
  }
}

class _EditPage extends StatelessWidget {
  final Order order;
  const _EditPage({required this.order});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text('Edit Ajaja ${order.id}')),
      body: NewOrderScreen(editing: order, onDone: () => Navigator.pop(context)),
    );
  }
}
