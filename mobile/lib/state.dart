import 'dart:async';
import 'dart:convert';
import 'dart:math';

import 'package:flutter/foundation.dart';
import 'package:web_socket_channel/web_socket_channel.dart';

import 'api.dart';
import 'db.dart';
import 'models.dart';

final app = AppState();

class AppState extends ChangeNotifier {
  final api = Api();
  Map<String, dynamic>? user;
  List<Food> allFoods = [];
  List<Order> serverOrders = [];
  List<Map<String, dynamic>> _outbox = [];
  bool online = false;
  bool syncing = false;
  bool _again = false;
  String? lastError;
  WebSocketChannel? _ws;
  Timer? _poll;
  Timer? _debounce;

  bool get loggedIn => user != null;
  bool get isAdmin => user?['role'] == 'admin';
  String get userName => user?['name'] ?? '';
  List<Food> get foods => allFoods.where((f) => f.active).toList();
  Map<int, Food> get foodMap => {for (final f in allFoods) f.id: f};

  List<Map<String, dynamic>> get _mine => _outbox.where((p) => p['by_id'] == user?['id']).toList();
  int get pendingCount => _mine.length;
  bool isWaiting(String uuid) => _outbox.any((p) => p['client_uuid'] == uuid);

  List<Order> get pendingOrders {
    final fm = foodMap;
    return _mine.map((p) {
      final combos = (p['combos'] as List).map((c) {
        return (c['items'] as List).map((i) {
          final f = fm[i['food_id']];
          return Item(foodId: i['food_id'], name: f?.name ?? 'Food', price: f?.price ?? 0, qty: i['qty']);
        }).toList();
      }).toList();
      final total = combos.fold<double>(0, (s, c) => s + c.fold<double>(0, (a, i) => a + i.total));
      return Order(
        status: 'pending',
        createdByName: p['by_name'],
        createdAt: DateTime.parse(p['created_at']),
        total: total,
        combos: combos,
        pendingSync: true,
        clientUuid: p['client_uuid'],
      );
    }).toList().reversed.toList();
  }

  List<Order> get orders => [...pendingOrders, ...serverOrders];

  Future<void> init() async {
    api.baseUrl = await LocalDb.get('server_url') ?? 'http://127.0.0.1:8080';
    api.token = await LocalDb.get('token');
    final u = await LocalDb.get('user');
    _outbox = await LocalDb.outbox();
    if (api.token != null && u != null) {
      user = jsonDecode(u);
      allFoods = _foods(jsonDecode(await LocalDb.get('foods') ?? '[]'));
      serverOrders = _orders(jsonDecode(await LocalDb.get('orders') ?? '[]'));
      _start();
    }
  }

  List<Food> _foods(List l) => l.map((e) => Food.fromJson(e)).toList();
  List<Order> _orders(List l) => l.map((e) => Order.fromJson(e)).toList();

  Future<String?> login(String url, String username, String password) async {
    api.baseUrl = url.trim().replaceAll(RegExp(r'/+$'), '');
    try {
      final r = await api.post('/auth/login', {'username': username.trim(), 'password': password}, auth: false);
      api.token = r['token'];
      user = r['user'];
      await LocalDb.set('server_url', api.baseUrl);
      await LocalDb.set('token', api.token!);
      await LocalDb.set('user', jsonEncode(user));
      _outbox = await LocalDb.outbox();
      allFoods = [];
      serverOrders = [];
      notifyListeners();
      _start();
      return null;
    } on ApiError catch (e) {
      return e.message;
    }
  }

  Future<void> logout() async {
    _stop();
    for (final k in ['token', 'user', 'foods', 'orders']) {
      await LocalDb.remove(k);
    }
    api.token = null;
    user = null;
    allFoods = [];
    serverOrders = [];
    online = false;
    notifyListeners();
  }

  void _start() {
    refresh();
    _connectWs();
    _poll?.cancel();
    _poll = Timer.periodic(const Duration(seconds: 30), (_) => refresh());
  }

  void _stop() {
    _poll?.cancel();
    _debounce?.cancel();
    final ws = _ws;
    _ws = null;
    ws?.sink.close();
  }

  void _connectWs() {
    if (!loggedIn) return;
    try {
      final ch = WebSocketChannel.connect(Uri.parse(api.wsUrl));
      _ws = ch;
      ch.stream.listen(
        (_) {
          _debounce?.cancel();
          _debounce = Timer(const Duration(milliseconds: 300), refresh);
        },
        onDone: () => _reconnect(ch),
        onError: (_) => _reconnect(ch),
      );
    } catch (_) {
      _reconnect(null);
    }
  }

  void _reconnect(WebSocketChannel? ch) {
    if (ch != null && !identical(ch, _ws)) return;
    if (!loggedIn) return;
    Future.delayed(const Duration(seconds: 4), () {
      if (loggedIn) _connectWs();
    });
  }

  Future<void> refresh() async {
    if (!loggedIn) return;
    if (syncing) {
      _again = true;
      return;
    }
    syncing = true;
    notifyListeners();
    try {
      await _flush();
      final f = await api.get('/foods${isAdmin ? '?include_inactive=true' : ''}');
      final o = await api.get('/orders${isAdmin ? '?include_deleted=true' : ''}');
      allFoods = _foods(f);
      serverOrders = _orders(o);
      online = true;
      lastError = null;
      await LocalDb.set('foods', jsonEncode(f));
      await LocalDb.set('orders', jsonEncode(o));
    } on ApiError catch (e) {
      if (e.unauthorized) {
        syncing = false;
        await logout();
        return;
      }
      online = false;
      lastError = e.message;
    } finally {
      syncing = false;
      notifyListeners();
      if (_again) {
        _again = false;
        Future.microtask(refresh);
      }
    }
  }

  Future<void> _flush() async {
    for (final p in List.of(_mine)) {
      try {
        await api.post('/orders', {
          'client_uuid': p['client_uuid'],
          'created_at': p['created_at'],
          'combos': p['combos'],
        });
        await LocalDb.removeOutbox(p['client_uuid']);
      } on ApiError catch (e) {
        if (e.retryLater || e.unauthorized) rethrow;
        await LocalDb.removeOutbox(p['client_uuid']);
        lastError = 'A saved order was rejected: ${e.message}';
      }
    }
    _outbox = await LocalDb.outbox();
  }

  List<Map<String, dynamic>> _payload(List<Map<int, int>> combos) => combos
      .map((c) => {
            'items': c.entries.map((e) => {'food_id': e.key, 'qty': e.value}).toList()
          })
      .toList();

  /// Saves on the phone first, then syncs. Returns true when the server confirmed it.
  Future<bool> createOrder(List<Map<int, int>> combos) async {
    final uuid = '${user!['id']}-${DateTime.now().microsecondsSinceEpoch}-${Random().nextInt(1 << 30)}';
    await LocalDb.addOutbox(uuid, {
      'client_uuid': uuid,
      'by_id': user!['id'],
      'by_name': user!['name'],
      'created_at': DateTime.now().toUtc().toIso8601String(),
      'combos': _payload(combos),
    });
    _outbox = await LocalDb.outbox();
    notifyListeners();
    await refresh();
    return !isWaiting(uuid);
  }

  Future<void> _act(Future<dynamic> Function() f) async {
    await f();
    await refresh();
  }

  Future<void> editOrder(int id, List<Map<int, int>> combos) =>
      _act(() => api.put('/orders/$id', {'combos': _payload(combos)}));
  Future<void> approve(int id) => _act(() => api.post('/orders/$id/approve', {}));
  Future<void> unapprove(int id) => _act(() => api.post('/orders/$id/unapprove', {}));
  Future<void> restore(int id) => _act(() => api.post('/orders/$id/restore', {}));
  Future<void> deleteOrder(int id) => _act(() => api.delete('/orders/$id'));
  Future<void> saveFood(int? id, Map<String, dynamic> body) =>
      _act(() => id == null ? api.post('/foods', body) : api.put('/foods/$id', body));
}
