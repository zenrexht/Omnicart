import 'package:flutter/material.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import '../models/mission.dart';
import '../services/api_service.dart';
import '../services/ws_service.dart';
import '../services/location_service.dart';

class MissionProvider extends ChangeNotifier {
  final ApiService      _api;
  final String          _token;
  final LocationService _location = LocationService();

  late final WsService _ws;

  // Notifications locales
  final FlutterLocalNotificationsPlugin _notif = FlutterLocalNotificationsPlugin();

  List<Mission> _available = [];
  List<Mission> _mine      = [];
  bool          _wsConnected = false;
  String?       _error;

  List<Mission> get available    => _available;
  List<Mission> get mine         => _mine;
  bool          get wsConnected  => _wsConnected;
  String?       get error        => _error;
  String        get currentToken => _token;

  MissionProvider(this._api, String token)
      : _token = token {
    _ws = WsService(token: token, onMessage: _handleWsMessage);
    _initNotifications();
  }

  // ── Init ──────────────────────────────────────────────────────────────────

  Future<void> init() async {
    await _initLocation();
    _ws.connect();
    await loadMissions();
  }

  Future<void> _initLocation() async {
    final granted = await _location.requestPermission();
    if (!granted) return;

    // Envoyer la position initiale
    final pos = await _location.getCurrentPosition();
    if (pos != null) _ws.sendLocation(pos.latitude, pos.longitude);

    // Suivre les déplacements et mettre à jour le WS
    _location.startTracking((lat, lng) => _ws.sendLocation(lat, lng));
  }

  Future<void> _initNotifications() async {
    const android = AndroidInitializationSettings('@mipmap/ic_launcher');
    const ios     = DarwinInitializationSettings();
    await _notif.initialize(
      const InitializationSettings(android: android, iOS: ios),
    );
  }

  // ── WebSocket messages ────────────────────────────────────────────────────

  void _handleWsMessage(Map<String, dynamic> msg) {
    final type = msg['type'] as String?;

    switch (type) {
      case 'connected':
        _wsConnected = true;
        notifyListeners();

      case 'new_mission':
        final mission = Mission.fromJson(msg['mission'] as Map<String, dynamic>);
        // Ajouter seulement si pas déjà dans la liste
        if (!_available.any((m) => m.id == mission.id)) {
          _available = [mission, ..._available];
          notifyListeners();
          _showNotification(mission);
        }

      case 'mission_taken':
        final takenId = msg['mission_id'] as String;
        _available = _available.where((m) => m.id != takenId).toList();
        notifyListeners();

      case 'pong':
        break;
    }
  }

  Future<void> _showNotification(Mission mission) async {
    const details = NotificationDetails(
      android: AndroidNotificationDetails(
        'missions',
        'Nouvelles missions',
        importance: Importance.high,
        priority:   Priority.high,
        playSound:  true,
      ),
      iOS: DarwinNotificationDetails(presentSound: true),
    );
    await _notif.show(
      mission.hashCode,
      mission.isExpress ? '🚀 Mission Express!' : '📦 Nouvelle mission',
      '${mission.fromAddress} → ${mission.toAddress}',
      details,
    );
  }

  // ── REST calls ────────────────────────────────────────────────────────────

  Future<void> loadMissions() async {
    try {
      _error = null;
      final results = await Future.wait([
        _api.getAvailableMissions(),
        _api.getMyMissions(),
      ]);
      _available = results[0];
      _mine      = results[1];
      notifyListeners();
    } catch (e) {
      _error = e.toString().replaceFirst('Exception: ', '');
      notifyListeners();
    }
  }

  Future<bool> acceptMission(String missionId) async {
    try {
      final m = await _api.acceptMission(missionId);
      _available = _available.where((x) => x.id != missionId).toList();
      _mine = [m, ..._mine];
      notifyListeners();
      return true;
    } catch (e) {
      _error = e.toString().replaceFirst('Exception: ', '');
      notifyListeners();
      return false;
    }
  }

  Future<bool> pickupMission(String missionId) async {
    try {
      final m = await _api.pickupMission(missionId);
      _updateMyMission(m);
      return true;
    } catch (e) {
      _error = e.toString().replaceFirst('Exception: ', '');
      notifyListeners();
      return false;
    }
  }

  Future<bool> deliverMission(String missionId) async {
    try {
      final m = await _api.deliverMission(missionId);
      _updateMyMission(m);
      return true;
    } catch (e) {
      _error = e.toString().replaceFirst('Exception: ', '');
      notifyListeners();
      return false;
    }
  }

  void _updateMyMission(Mission updated) {
    _mine = _mine.map((m) => m.id == updated.id ? updated : m).toList();
    notifyListeners();
  }

  @override
  void dispose() {
    _ws.dispose();
    _location.stopTracking();
    super.dispose();
  }
}
