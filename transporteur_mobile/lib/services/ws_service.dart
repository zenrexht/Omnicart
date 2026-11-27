import 'dart:async';
import 'dart:convert';
import 'package:web_socket_channel/web_socket_channel.dart';
import '../config.dart';

typedef WsMessageCallback = void Function(Map<String, dynamic> msg);

class WsService {
  final String token;
  final WsMessageCallback onMessage;

  WebSocketChannel? _channel;
  Timer? _pingTimer;
  Timer? _reconnectTimer;
  bool _disposed = false;

  WsService({required this.token, required this.onMessage});

  void connect() {
    _disposed = false;
    _tryConnect();
  }

  void _tryConnect() {
    if (_disposed) return;
    try {
      final uri = Uri.parse('$kWsUrl?token=$token');
      _channel = WebSocketChannel.connect(uri);

      _channel!.stream.listen(
        (raw) {
          if (raw is String) {
            final msg = jsonDecode(raw) as Map<String, dynamic>;
            onMessage(msg);
          }
        },
        onDone: _scheduleReconnect,
        onError: (_) => _scheduleReconnect(),
        cancelOnError: true,
      );

      // Keepalive toutes les 25s
      _pingTimer?.cancel();
      _pingTimer = Timer.periodic(const Duration(seconds: 25), (_) => _send({'type': 'ping'}));
    } catch (_) {
      _scheduleReconnect();
    }
  }

  void sendLocation(double lat, double lng) {
    _send({'type': 'location', 'lat': lat, 'lng': lng});
  }

  void _send(Map<String, dynamic> data) {
    try {
      _channel?.sink.add(jsonEncode(data));
    } catch (_) {}
  }

  void _scheduleReconnect() {
    if (_disposed) return;
    _pingTimer?.cancel();
    _reconnectTimer?.cancel();
    _reconnectTimer = Timer(const Duration(seconds: 3), _tryConnect);
  }

  void dispose() {
    _disposed = true;
    _pingTimer?.cancel();
    _reconnectTimer?.cancel();
    _channel?.sink.close();
  }
}
