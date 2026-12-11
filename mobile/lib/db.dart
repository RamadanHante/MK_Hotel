import 'dart:convert';

import 'package:path/path.dart';
import 'package:sqflite/sqflite.dart';

/// Phone storage: cached menu/orders, login, and orders waiting to be synced.
class LocalDb {
  static Database? _db;

  static Future<Database> get _d async => _db ??= await openDatabase(
        join(await getDatabasesPath(), 'hotel_local.db'),
        version: 1,
        onCreate: (d, v) async {
          await d.execute('CREATE TABLE kv(k TEXT PRIMARY KEY, v TEXT)');
          await d.execute('CREATE TABLE outbox(uuid TEXT PRIMARY KEY, payload TEXT NOT NULL, created INTEGER NOT NULL)');
        },
      );

  static Future<String?> get(String k) async {
    final r = await (await _d).query('kv', where: 'k=?', whereArgs: [k]);
    return r.isEmpty ? null : r.first['v'] as String;
  }

  static Future<void> set(String k, String v) async {
    await (await _d).insert('kv', {'k': k, 'v': v}, conflictAlgorithm: ConflictAlgorithm.replace);
  }

  static Future<void> remove(String k) async {
    await (await _d).delete('kv', where: 'k=?', whereArgs: [k]);
  }

  static Future<List<Map<String, dynamic>>> outbox() async {
    final rows = await (await _d).query('outbox', orderBy: 'created');
    return rows.map((r) => jsonDecode(r['payload'] as String) as Map<String, dynamic>).toList();
  }

  static Future<void> addOutbox(String uuid, Map<String, dynamic> payload) async {
    await (await _d).insert(
      'outbox',
      {'uuid': uuid, 'payload': jsonEncode(payload), 'created': DateTime.now().microsecondsSinceEpoch},
      conflictAlgorithm: ConflictAlgorithm.replace,
    );
  }

  static Future<void> removeOutbox(String uuid) async {
    await (await _d).delete('outbox', where: 'uuid=?', whereArgs: [uuid]);
  }
}
