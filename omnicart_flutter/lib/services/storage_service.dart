import 'dart:convert';
import 'package:shared_preferences/shared_preferences.dart';
import '../config/constants.dart';

class StorageService {
  static StorageService? _instance;
  static SharedPreferences? _prefs;

  StorageService._();

  static Future<StorageService> getInstance() async {
    _instance ??= StorageService._();
    _prefs ??= await SharedPreferences.getInstance();
    return _instance!;
  }

  // Token management
  Future<void> saveToken(String token) async {
    await _prefs!.setString(AppConstants.tokenKey, token);
  }

  String? getToken() {
    return _prefs!.getString(AppConstants.tokenKey);
  }

  Future<void> removeToken() async {
    await _prefs!.remove(AppConstants.tokenKey);
  }

  // User data
  Future<void> saveUser(Map<String, dynamic> userData) async {
    await _prefs!.setString(AppConstants.userKey, jsonEncode(userData));
  }

  Map<String, dynamic>? getUser() {
    final userStr = _prefs!.getString(AppConstants.userKey);
    if (userStr == null) return null;
    try {
      return jsonDecode(userStr) as Map<String, dynamic>;
    } catch (_) {
      return null;
    }
  }

  Future<void> removeUser() async {
    await _prefs!.remove(AppConstants.userKey);
  }

  // Generic string
  Future<void> setString(String key, String value) async {
    await _prefs!.setString(key, value);
  }

  String? getString(String key) {
    return _prefs!.getString(key);
  }

  // Generic bool
  Future<void> setBool(String key, bool value) async {
    await _prefs!.setBool(key, value);
  }

  bool? getBool(String key) {
    return _prefs!.getBool(key);
  }

  // Clear all
  Future<void> clearAll() async {
    await _prefs!.clear();
  }

  // Clear auth data only
  Future<void> clearAuth() async {
    await removeToken();
    await removeUser();
  }
}
