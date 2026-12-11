class Food {
  final int id;
  final String name;
  final double price;
  final String category;
  final bool active;
  Food({required this.id, required this.name, required this.price, required this.category, required this.active});

  factory Food.fromJson(Map<String, dynamic> j) => Food(
        id: j['id'],
        name: j['name'],
        price: (j['price'] as num).toDouble(),
        category: j['category'],
        active: j['active'] == true,
      );
}

class Item {
  final int foodId;
  final String name;
  final double price;
  final int qty;
  Item({required this.foodId, required this.name, required this.price, required this.qty});
  double get total => price * qty;

  factory Item.fromJson(Map<String, dynamic> j) => Item(
        foodId: j['food_id'],
        name: j['name'],
        price: (j['price'] as num).toDouble(),
        qty: j['qty'],
      );
}

class Order {
  final int? id;
  final String status;
  final String createdByName;
  final DateTime createdAt;
  final String? approvedByName;
  final DateTime? approvedAt;
  final int editCount;
  final String? editedByName;
  final DateTime? editedAt;
  final bool deleted;
  final String? deletedByName;
  final DateTime? deletedAt;
  final double total;
  final List<List<Item>> combos;
  final bool pendingSync;
  final String? clientUuid;

  Order({
    this.id,
    required this.status,
    required this.createdByName,
    required this.createdAt,
    this.approvedByName,
    this.approvedAt,
    this.editCount = 0,
    this.editedByName,
    this.editedAt,
    this.deleted = false,
    this.deletedByName,
    this.deletedAt,
    required this.total,
    required this.combos,
    this.pendingSync = false,
    this.clientUuid,
  });

  bool get approved => status == 'approved';

  static DateTime? _d(dynamic s) => s == null ? null : DateTime.parse(s);

  factory Order.fromJson(Map<String, dynamic> j) => Order(
        id: j['id'],
        status: j['status'],
        createdByName: j['created_by_name'],
        createdAt: DateTime.parse(j['created_at']),
        approvedByName: j['approved_by_name'],
        approvedAt: _d(j['approved_at']),
        editCount: j['edit_count'] ?? 0,
        editedByName: j['edited_by_name'],
        editedAt: _d(j['edited_at']),
        deleted: j['deleted'] == true,
        deletedByName: j['deleted_by_name'],
        deletedAt: _d(j['deleted_at']),
        total: (j['total'] as num).toDouble(),
        combos: (j['combos'] as List)
            .map((c) => (c as List).map((i) => Item.fromJson(i)).toList())
            .toList(),
      );
}
