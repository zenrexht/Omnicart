import 'dart:convert';
import 'dart:io';
import 'package:http/http.dart' as http;
import '../config.dart';
import '../models/mission.dart';

class ApiService {
  final String token;
  ApiService(this.token);

  Map<String, String> get _headers => {
        'Content-Type':  'application/json',
        'Authorization': 'Bearer $token',
      };

  // ── Missions ───────────────────────────────────────────────────────────────

  Future<List<Mission>> getAvailableMissions() async {
    final res = await http.get(
      Uri.parse('$kBaseUrl/api/missions'),
      headers: _headers,
    );
    _checkStatus(res);
    final list = jsonDecode(res.body) as List;
    return list.map((e) => Mission.fromJson(e as Map<String, dynamic>)).toList();
  }

  Future<List<Mission>> getMyMissions({String? status}) async {
    final uri = Uri.parse('$kBaseUrl/api/missions/mes')
        .replace(queryParameters: status != null ? {'status': status} : null);
    final res = await http.get(uri, headers: _headers);
    _checkStatus(res);
    final list = jsonDecode(res.body) as List;
    return list.map((e) => Mission.fromJson(e as Map<String, dynamic>)).toList();
  }

  Future<Mission> acceptMission(String missionId) async {
    final res = await http.post(
      Uri.parse('$kBaseUrl/api/missions/$missionId/accept'),
      headers: _headers,
    );
    _checkStatus(res);
    return Mission.fromJson(jsonDecode(res.body) as Map<String, dynamic>);
  }

  Future<Mission> pickupMission(String missionId) async {
    final res = await http.post(
      Uri.parse('$kBaseUrl/api/missions/$missionId/pickup'),
      headers: _headers,
    );
    _checkStatus(res);
    return Mission.fromJson(jsonDecode(res.body) as Map<String, dynamic>);
  }

  Future<Mission> deliverMission(String missionId) async {
    final res = await http.post(
      Uri.parse('$kBaseUrl/api/missions/$missionId/deliver'),
      headers: _headers,
    );
    _checkStatus(res);
    return Mission.fromJson(jsonDecode(res.body) as Map<String, dynamic>);
  }

  Future<Mission> getMissionById(String missionId) async {
    final res = await http.get(
      Uri.parse('$kBaseUrl/api/missions/$missionId'),
      headers: _headers,
    );
    _checkStatus(res);
    return Mission.fromJson(jsonDecode(res.body) as Map<String, dynamic>);
  }

  /// Cherche une mission par code de suivi (IC-XXXX-XXXX).
  /// Appelle d'abord /api/missions/track/{code} (public) pour obtenir le mission_id,
  /// puis charge la mission complète avec getMissionById.
  Future<Mission> getMissionByTrackingCode(String code) async {
    // Endpoint public — pas de token requis
    final trackRes = await http.get(
      Uri.parse('$kBaseUrl/api/missions/track/${Uri.encodeComponent(code)}'),
    );
    if (trackRes.statusCode == 404) {
      throw Exception('Code de suivi introuvable : $code');
    }
    if (trackRes.statusCode != 200) {
      throw Exception('Erreur serveur (${trackRes.statusCode})');
    }
    final trackData = jsonDecode(trackRes.body) as Map<String, dynamic>;
    final missionId = trackData['mission_id'] as String?;
    if (missionId == null || missionId.isEmpty) {
      throw Exception('Mission introuvable pour ce code');
    }
    return getMissionById(missionId);
  }

  /// Upload la photo de pièce d'identité du destinataire comme preuve de livraison.
  Future<String> uploadDeliveryProof(String missionId, File photo) async {
    final uri = Uri.parse('$kBaseUrl/api/missions/$missionId/delivery-proof');
    final req  = http.MultipartRequest('POST', uri)
      ..headers.addAll({'Authorization': 'Bearer $token'})
      ..files.add(await http.MultipartFile.fromPath('file', photo.path));
    final streamed = await req.send();
    final res      = await http.Response.fromStream(streamed);
    _checkStatus(res);
    final data = jsonDecode(res.body) as Map<String, dynamic>;
    return data['proof_url'] as String;
  }

  Future<void> updateMissionLocation(String missionId, double lat, double lng) async {
    await http.post(
      Uri.parse('$kBaseUrl/api/missions/$missionId/location'),
      headers: _headers,
      body: jsonEncode({'lat': lat, 'lng': lng}),
    );
  }

  // ── Earnings ───────────────────────────────────────────────────────────────

  Future<List<Map<String, dynamic>>> getEarnings({
    String? from,
    String? to,
  }) async {
    final params = <String, String>{};
    if (from != null) params['from'] = from;
    if (to   != null) params['to']   = to;
    final uri = Uri.parse('$kBaseUrl/api/earnings')
        .replace(queryParameters: params.isEmpty ? null : params);
    final res = await http.get(uri, headers: _headers);
    _checkStatus(res);
    return List<Map<String, dynamic>>.from(jsonDecode(res.body) as List);
  }

  void _checkStatus(http.Response res) {
    if (res.statusCode < 200 || res.statusCode >= 300) {
      final body = jsonDecode(res.body) as Map<String, dynamic>;
      throw Exception(body['detail'] ?? 'Erreur ${res.statusCode}');
    }
  }
}
