import 'dart:async';
import 'dart:convert';
import 'package:web_socket_channel/web_socket_channel.dart';
import '../config/constants.dart';

// Raw event dispatched from the WebSocket
class WsEvent {
  final String type; // message | read_ack | online | pong | error | _disconnected
  final Map<String, dynamic> data;
  const WsEvent(this.type, this.data);
}

class WebSocketService extends _WsStatusNotifier {
  WebSocketChannel? _channel;
  StreamSubscription? _sub;
  Timer? _pingTimer;
  Timer? _reconnectTimer;

  final _eventController = StreamController<WsEvent>.broadcast();
  String _status = 'closed';
  String? _token;

  Stream<WsEvent> get events => _eventController.stream;
  String get status => _status;
  bool get isConnected => _status == 'open';

  void connect(String token) {
    _token = token;
    _doConnect();
  }

  void _doConnect() {
    if (_eventController.isClosed) return;
    if (_token == null || _token!.isEmpty) return;
    if (_status == 'open') return;

    _status = 'connecting';
    _notifyStatus();
    try {
      final uri = Uri.parse('${AppConstants.wsUrl}/api/messages/ws?token=$_token');
      _channel = WebSocketChannel.connect(uri);
      _status = 'open';
      _notifyStatus();

      _pingTimer?.cancel();
      _pingTimer = Timer.periodic(const Duration(seconds: 25), (_) {
        if (_status == 'open') _sendRaw({'type': 'ping'});
      });

      _sub?.cancel();
      _sub = _channel!.stream.listen(
        _onData,
        onError: (_) => _onDisconnect(),
        onDone: _onDisconnect,
        cancelOnError: true,
      );
    } catch (_) {
      _onDisconnect();
    }
  }

  void _onData(dynamic raw) {
    if (_eventController.isClosed) return;
    try {
      final json = jsonDecode(raw as String) as Map<String, dynamic>;
      final type = json['type'] as String? ?? 'unknown';
      _eventController.add(WsEvent(type, json));
    } catch (_) {}
  }

  void _onDisconnect() {
    if (_status == 'closed') return;
    _status = 'closed';
    _pingTimer?.cancel();
    _sub?.cancel();
    if (!_eventController.isClosed) {
      _eventController.add(const WsEvent('_disconnected', {}));
    }
    _notifyStatus();
    // Auto-reconnect after 3s (same as web)
    _reconnectTimer?.cancel();
    _reconnectTimer = Timer(const Duration(seconds: 3), _doConnect);
  }

  void _sendRaw(Map<String, dynamic> payload) {
    if (_status != 'open' || _channel == null) return;
    try {
      _channel!.sink.add(jsonEncode(payload));
    } catch (_) {}
  }

  /// Send a chat message via WebSocket (type: "send")
  void sendChatMessage({
    required String to,
    required String content,
    String? relatedEntityId,
  }) {
    _sendRaw({
      'type': 'send',
      'to': to,
      'content': content,
      if (relatedEntityId != null && relatedEntityId.isNotEmpty)
        'related_entity_id': relatedEntityId,
    });
  }

  /// Mark conversation as read (type: "read")
  void sendRead(String fromUserId) {
    _sendRaw({'type': 'read', 'from': fromUserId});
  }

  void disconnect() {
    _reconnectTimer?.cancel();
    _pingTimer?.cancel();
    _sub?.cancel();
    _channel?.sink.close();
    _status = 'closed';
    _token = null;
    _notifyStatus();
  }

  @override
  void dispose() {
    disconnect();
    if (!_eventController.isClosed) _eventController.close();
    super.dispose();
  }
}

// ChangeNotifier mix-in so UI can watch ws status
abstract class _WsStatusNotifier {
  final List<void Function()> _listeners = [];

  void addStatusListener(void Function() fn) => _listeners.add(fn);
  void removeStatusListener(void Function() fn) => _listeners.remove(fn);
  void _notifyStatus() {
    for (final fn in List.of(_listeners)) { fn(); }
  }

  void dispose() {
    _listeners.clear();
  }
}
