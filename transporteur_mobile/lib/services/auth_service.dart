import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';
import '../config.dart';
import '../models/user.dart';

class AuthService {
  static const _tokenKey = 'jwt_token';
  static const _userKey  = 'user_data';

  // ── Token storage ──────────────────────────────────────────────────────────

  Future<void> saveToken(String token) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_tokenKey, token);
  }

  Future<String?> getToken() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString(_tokenKey);
  }

  Future<void> saveUser(User user) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_userKey, jsonEncode({
      'id':               user.id,
      'email':            user.email,
      'first_name':       user.firstName,
      'last_name':        user.lastName,
      'phone':            user.phone,
      'company_name':     user.companyName,
      'coverage_zone':    user.coverageZone,
      'roles':            user.roles,
      'status':           user.status,
      'is_online':        user.isOnline,
      'is_active':        user.isActive,
      'rating_avg':       user.ratingAvg,
      'total_deliveries': user.totalDeliveries,
      'total_earnings':   user.totalEarnings,
    }));
  }

  Future<User?> getSavedUser() async {
    final prefs = await SharedPreferences.getInstance();
    final raw = prefs.getString(_userKey);
    if (raw == null) return null;
    return User.fromJson(jsonDecode(raw) as Map<String, dynamic>);
  }

  Future<void> clear() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(_tokenKey);
    await prefs.remove(_userKey);
  }

  // ── API calls ──────────────────────────────────────────────────────────────

  Future<({String token, User user})> login(String email, String password) async {
    final res = await http.post(
      Uri.parse('$kBaseUrl/api/auth/login/mobile'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'email': email, 'password': password}),
    );

    final body = jsonDecode(res.body) as Map<String, dynamic>;

    if (res.statusCode != 200) {
      throw Exception(body['detail'] ?? 'Erreur de connexion');
    }

    final token = body['access_token'] as String;
    final user  = User.fromJson(body['user'] as Map<String, dynamic>);

    await saveToken(token);
    await saveUser(user);

    return (token: token, user: user);
  }

  Future<void> logout() async {
    await clear();
  }
}
