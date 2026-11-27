import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';

class AppNotification {
  final String id;
  final String title;
  final String body;
  final DateTime createdAt;
  bool isRead;
  final String? type; // 'message' | 'order' | 'system'
  final String? referenceId;
  final String? iconType; // 'message' | 'order_confirmed' | 'order_shipped' | 'system'

  AppNotification({
    required this.id,
    required this.title,
    required this.body,
    required this.createdAt,
    this.isRead = false,
    this.type,
    this.referenceId,
    this.iconType,
  });

  factory AppNotification.fromJson(Map<String, dynamic> j) => AppNotification(
    id: j['id'] as String? ?? '',
    title: j['title'] as String? ?? '',
    body: j['body'] as String? ?? '',
    createdAt: DateTime.tryParse(j['createdAt'] as String? ?? '') ?? DateTime.now(),
    isRead: j['isRead'] as bool? ?? false,
    type: j['type'] as String?,
    referenceId: j['referenceId'] as String?,
    iconType: j['iconType'] as String?,
  );

  Map<String, dynamic> toJson() => {
    'id': id,
    'title': title,
    'body': body,
    'createdAt': createdAt.toIso8601String(),
    'isRead': isRead,
    if (type != null) 'type': type,
    if (referenceId != null) 'referenceId': referenceId,
    if (iconType != null) 'iconType': iconType,
  };
}

class NotificationProvider extends ChangeNotifier {
  static const _prefsKey = 'omnicart_notifications_v1';
  static const _maxNotifications = 50;

  final List<AppNotification> _items = [];
  List<AppNotification> get notifications => List.unmodifiable(_items);
  int get unreadCount => _items.where((n) => !n.isRead).length;

  bool _loaded = false;

  Future<void> initialize() async {
    if (_loaded) return;
    _loaded = true;
    await _load();
  }

  // Called by MessagesProvider when a new incoming message arrives
  void addMessageNotification({
    required String fromUserId,
    required String fromName,
    required String preview,
  }) {
    _add(AppNotification(
      id: 'msg_${DateTime.now().millisecondsSinceEpoch}',
      title: fromName,
      body: preview.length > 80 ? '${preview.substring(0, 80)}…' : preview,
      createdAt: DateTime.now(),
      type: 'message',
      referenceId: fromUserId,
      iconType: 'message',
    ));
  }

  // Can be called from order flows when order status changes
  void addOrderNotification({
    required String title,
    required String body,
    required String orderId,
    String iconType = 'order',
  }) {
    _add(AppNotification(
      id: 'order_${orderId}_${DateTime.now().millisecondsSinceEpoch}',
      title: title,
      body: body,
      createdAt: DateTime.now(),
      type: 'order',
      referenceId: orderId,
      iconType: iconType,
    ));
  }

  void markRead(String id) {
    final idx = _items.indexWhere((n) => n.id == id);
    if (idx >= 0 && !_items[idx].isRead) {
      _items[idx].isRead = true;
      notifyListeners();
      _persist();
    }
  }

  void markAllRead() {
    bool changed = false;
    for (final n in _items) {
      if (!n.isRead) { n.isRead = true; changed = true; }
    }
    if (changed) { notifyListeners(); _persist(); }
  }

  void deleteNotification(String id) {
    _items.removeWhere((n) => n.id == id);
    notifyListeners();
    _persist();
  }

  void clearAll() {
    _items.clear();
    notifyListeners();
    _persist();
  }

  void _add(AppNotification n) {
    _items.insert(0, n);
    while (_items.length > _maxNotifications) { _items.removeLast(); }
    notifyListeners();
    _persist();
  }

  Future<void> _load() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final raw = prefs.getString(_prefsKey);
      if (raw == null) return;
      final list = jsonDecode(raw) as List;
      _items.addAll(list.whereType<Map<String, dynamic>>().map(AppNotification.fromJson));
      notifyListeners();
    } catch (_) {}
  }

  Future<void> _persist() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString(_prefsKey, jsonEncode(_items.map((n) => n.toJson()).toList()));
    } catch (_) {}
  }
}
