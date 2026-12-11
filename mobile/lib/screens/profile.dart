import 'package:flutter/material.dart';

import '../state.dart';
import '../theme.dart';
import '../ui.dart';

class ProfileScreen extends StatelessWidget {
  const ProfileScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: app,
      builder: (context, _) {
        final u = app.user!;
        return ListView(padding: const EdgeInsets.all(20), children: [
          Container(
            padding: const EdgeInsets.all(20),
            decoration: BoxDecoration(color: card.withAlpha(240), borderRadius: BorderRadius.circular(18), border: Border.all(color: gold.withAlpha(90))),
            child: Column(children: [
              const CircleAvatar(radius: 34, backgroundColor: Color(0x33C9A96A), child: Icon(Icons.person, size: 38, color: gold)),
              const SizedBox(height: 12),
              Text(u['name'], style: const TextStyle(fontFamily: 'serif', color: cream, fontSize: 22)),
              Text(u['role'] == 'admin' ? 'Administrator' : 'Staff account', style: const TextStyle(color: gold)),
              const SizedBox(height: 14),
              Text('Username: ${u['username']}', style: const TextStyle(color: muted)),
              const SizedBox(height: 4),
              Text('Server: ${app.api.baseUrl}', style: const TextStyle(color: muted, fontSize: 12)),
              const SizedBox(height: 4),
              Text(app.online ? 'Connected • all data synced' : 'Offline • ${app.pendingCount} waiting to sync',
                  style: TextStyle(color: app.online ? okGreen : warnAmber, fontSize: 12)),
              if (app.lastError != null && !app.online)
                Padding(padding: const EdgeInsets.only(top: 6), child: Text(app.lastError!, textAlign: TextAlign.center, style: const TextStyle(color: muted, fontSize: 11))),
            ]),
          ),
          const SizedBox(height: 20),
          OutlinedButton.icon(onPressed: app.refresh, icon: const Icon(Icons.sync), label: const Text('Sync now'), style: OutlinedButton.styleFrom(minimumSize: const Size.fromHeight(48))),
          const SizedBox(height: 12),
          FilledButton(
            onPressed: () async {
              final msg = app.pendingCount > 0
                  ? 'You have ${app.pendingCount} order(s) not synced yet. They stay saved on this phone and will sync when you sign in again.'
                  : 'Sign out of this account?';
              if (await confirmDialog(context, 'Sign out', msg, yes: 'Sign out')) await app.logout();
            },
            child: const Text('SIGN OUT'),
          ),
        ]);
      },
    );
  }
}
