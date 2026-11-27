import 'dart:async';
import 'package:flutter/foundation.dart';
import '../models/message.dart';
import '../providers/notification_provider.dart';
import '../services/api_service.dart';
import '../services/storage_service.dart';
import '../services/websocket_service.dart';

class MessagesProvider extends ChangeNotifier {
  // ── State ─────────────────────────────────────────────────────────────────
  List<Conversation> _conversations = [];
  final Map<String, List<Message>> _history = {};
  final Map<String, bool> _hasMore = {};
  final Map<String, bool> _onlineUsers = {};

  bool _isLoading = false;
  String? _error;
  String? _activeConvId; // currently open chat (no notification shown for it)

  // ── Services ──────────────────────────────────────────────────────────────
  final WebSocketService _ws = WebSocketService();
  ApiService? _api;
  StorageService? _storage;
  NotificationProvider? _notifProvider;
  StreamSubscription? _wsSub;
  bool _initialized = false;

  static const _pageSize = 50;

  // ── Getters ───────────────────────────────────────────────────────────────
  List<Conversation> get conversations => _conversations;
  bool get isLoading => _isLoading;
  String? get error => _error;
  int get unreadCount => _conversations.fold(0, (s, c) => s + c.unreadCount);
  WebSocketService get wsService => _ws;
  Map<String, bool> get onlineUsers => _onlineUsers;

  List<Message> getHistory(String otherUserId) => _history[otherUserId] ?? [];
  bool hasMoreHistory(String otherId) => _hasMore[otherId] ?? false;

  // ── Init ──────────────────────────────────────────────────────────────────
  Future<void> initialize({NotificationProvider? notifProvider}) async {
    if (_initialized) return;
    _initialized = true;
    _api = await ApiService.getInstance();
    _storage = await StorageService.getInstance();
    _notifProvider = notifProvider;
    await fetchConversations();
    _connectWs();
  }

  /// Tears down the session (websocket, conversations, history) so the
  /// provider can be cleanly re-initialized for the next logged-in user.
  void reset() {
    _wsSub?.cancel();
    _wsSub = null;
    _ws.disconnect();
    _conversations = [];
    _history.clear();
    _hasMore.clear();
    _onlineUsers.clear();
    _activeConvId = null;
    _error = null;
    _initialized = false;
    notifyListeners();
  }

  void _connectWs() {
    final token = _storage?.getToken();
    if (token == null || token.isEmpty) return;
    _ws.connect(token);
    _wsSub?.cancel();
    _wsSub = _ws.events.listen(_onWsEvent);
  }

  // ── WebSocket events ──────────────────────────────────────────────────────
  void _onWsEvent(WsEvent event) {
    switch (event.type) {
      case 'message':
        _handleIncomingMessage(event.data);
      case 'read_ack':
        _handleReadAck(event.data);
      case 'online':
        _handleOnlineStatus(event.data);
      case '_disconnected':
        notifyListeners(); // rebuild WS indicator
      default:
        break;
    }
  }

  void _handleIncomingMessage(Map<String, dynamic> data) {
    final msg = Message.fromJson(data);
    final currentUserId = _storage?.getUser()?['id']?.toString() ?? '';

    // The sender_id tells us who wrote this message.
    // The backend echoes the message to BOTH sender and recipient.
    // otherId = the conversation partner (not current user).
    final otherId = msg.senderId == currentUserId ? msg.recipientId : msg.senderId;
    final isFromMe = msg.senderId == currentUserId;

    // ── Update history ──────────────────────────────────────────────────────
    final history = _history[otherId];
    if (history != null) {
      if (!history.any((m) => m.id == msg.id)) {
        _history[otherId]!.add(msg);
      }
    }

    // ── Update conversation list ────────────────────────────────────────────
    final isActive = _activeConvId == otherId;
    final idx = _conversations.indexWhere((c) => c.otherUserId == otherId);
    if (idx >= 0) {
      final c = _conversations[idx];
      final newUnread = (isActive || isFromMe) ? 0 : c.unreadCount + 1;
      _conversations[idx] = c.copyWith(
        lastMessageContent: msg.content,
        lastMessageSenderId: msg.senderId,
        lastMessageAt: msg.createdAt,
        unreadCount: newUnread,
      );
      // Sort by most recent
      _conversations.sort((a, b) => b.lastMessageAt.compareTo(a.lastMessageAt));
    } else {
      // New conversation
      _conversations.insert(0, Conversation(
        otherUserId: otherId,
        otherUserName: '',
        lastMessageContent: msg.content,
        lastMessageSenderId: msg.senderId,
        lastMessageAt: msg.createdAt,
        unreadCount: (isActive || isFromMe) ? 0 : 1,
      ));
      // Refresh to get the user's name
      fetchConversations();
    }

    // ── Mark read immediately if this conv is active ────────────────────────
    if (isActive && !isFromMe) {
      _ws.sendRead(otherId);
    }

    // ── Push notification if not active and not my own message ──────────────
    if (!isActive && !isFromMe && _notifProvider != null) {
      final conv = _conversations.firstWhere(
        (c) => c.otherUserId == otherId,
        orElse: () => Conversation(
          otherUserId: otherId, otherUserName: 'Nouveau message',
          lastMessageContent: '', lastMessageAt: DateTime.now(), unreadCount: 1,
        ),
      );
      _notifProvider!.addMessageNotification(
        fromUserId: otherId,
        fromName: conv.otherUserName.isEmpty ? 'Nouveau message' : conv.otherUserName,
        preview: msg.content,
      );
    }

    notifyListeners();
  }

  void _handleReadAck(Map<String, dynamic> data) {
    final byUserId = data['by'] as String? ?? '';
    if (byUserId.isEmpty) return;
    final history = _history[byUserId];
    if (history == null) return;
    bool changed = false;
    _history[byUserId] = history.map((m) {
      if (!m.isRead) { changed = true; return m.copyWith(isRead: true); }
      return m;
    }).toList();
    if (changed) notifyListeners();
  }

  void _handleOnlineStatus(Map<String, dynamic> data) {
    final userId = data['user_id'] as String? ?? '';
    final online = data['online'] as bool? ?? false;
    if (userId.isEmpty) return;
    _onlineUsers[userId] = online;
    final idx = _conversations.indexWhere((c) => c.otherUserId == userId);
    if (idx >= 0) {
      _conversations[idx] = _conversations[idx].copyWith(online: online);
    }
    notifyListeners();
  }

  // ── REST: conversations ────────────────────────────────────────────────────
  Future<void> fetchConversations() async {
    if (_api == null) return;
    _isLoading = true;
    _error = null;
    notifyListeners();
    try {
      final data = await _api!.getConversations();
      _conversations = data
          .whereType<Map<String, dynamic>>()
          .map(Conversation.fromJson)
          .toList();
      // Merge online status
      for (final c in _conversations) {
        _onlineUsers[c.otherUserId] = c.online;
      }
    } catch (_) {
      _error = 'Impossible de charger les conversations';
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  // ── REST: history (first page) ────────────────────────────────────────────
  Future<void> fetchHistory(String otherUserId) async {
    if (_api == null) return;
    try {
      final data = await _api!.getMessageHistory(otherUserId);
      final msgs = data.whereType<Map<String, dynamic>>().map(Message.fromJson).toList();
      _history[otherUserId] = msgs;
      _hasMore[otherUserId] = msgs.length == _pageSize;
      notifyListeners();
    } catch (_) {}
  }

  // ── REST: load older messages ─────────────────────────────────────────────
  Future<void> loadMoreHistory(String otherUserId) async {
    if (_api == null) return;
    if (!(_hasMore[otherUserId] ?? false)) return;
    final oldest = _history[otherUserId]?.firstOrNull;
    if (oldest == null) return;
    try {
      final data = await _api!.getMessageHistoryBefore(
        otherUserId: otherUserId,
        before: oldest.createdAt.toIso8601String(),
      );
      final msgs = data.whereType<Map<String, dynamic>>().map(Message.fromJson).toList();
      _history[otherUserId] = [...msgs, ...(_history[otherUserId] ?? [])];
      _hasMore[otherUserId] = msgs.length == _pageSize;
      notifyListeners();
    } catch (_) {}
  }

  // ── Send message ──────────────────────────────────────────────────────────
  Future<void> sendMessage({
    required String recipientId,
    required String content,
    String? relatedEntityId,
  }) async {
    final currentUserId = _storage?.getUser()?['id']?.toString() ?? '';

    // Optimistic message
    final optimistic = Message(
      id: 'opt_${DateTime.now().millisecondsSinceEpoch}',
      senderId: currentUserId,
      recipientId: recipientId,
      content: content,
      relatedEntityId: relatedEntityId,
      createdAt: DateTime.now(),
      isRead: false,
    );
    _history[recipientId] ??= [];
    _history[recipientId]!.add(optimistic);
    notifyListeners();

    if (_ws.isConnected) {
      _ws.sendChatMessage(to: recipientId, content: content, relatedEntityId: relatedEntityId);
    } else {
      // Fallback REST
      try {
        await _api?.sendMessage(recipientId: recipientId, content: content);
      } catch (_) {}
    }
  }

  // ── Conversation management ───────────────────────────────────────────────
  void setActiveConversation(String? userId) {
    _activeConvId = userId;
    if (userId != null) {
      _ws.sendRead(userId);
      markConversationRead(userId);
    }
  }

  void markConversationRead(String otherUserId) {
    final idx = _conversations.indexWhere((c) => c.otherUserId == otherUserId);
    if (idx >= 0 && _conversations[idx].unreadCount > 0) {
      _conversations[idx] = _conversations[idx].copyWith(unreadCount: 0);
      notifyListeners();
    }
  }

  bool isOnline(String userId) => _onlineUsers[userId] ?? false;

  @override
  void dispose() {
    _wsSub?.cancel();
    _ws.dispose();
    super.dispose();
  }
}
