import 'api_service.dart';
import 'storage_service.dart';
import '../models/user.dart';

class AuthService {
  final ApiService _api;
  final StorageService _storage;

  AuthService(this._api, this._storage);

  Future<User> login(String email, String password) async {
    final data = await _api.login(email, password);
    final token = data['access_token'] ?? data['token'] ?? '';
    await _storage.saveToken(token);
    final userData = data['user'] as Map<String, dynamic>? ?? data;
    final user = User.fromJson(userData);
    await _storage.saveUser(user.toJson());
    return user;
  }

  Future<User> register({
    required String fullName,
    required String email,
    required String password,
    String cguVersion = '1.0',
    bool marketingOptIn = false,
  }) async {
    final data = await _api.register(
      fullName: fullName,
      email: email,
      password: password,
      cguVersion: cguVersion,
      marketingOptIn: marketingOptIn,
    );
    final token = data['access_token'] ?? data['token'];
    if (token != null) {
      await _storage.saveToken(token as String);
    }
    final userData = data['user'] as Map<String, dynamic>? ?? data;
    final user = User.fromJson(userData);
    await _storage.saveUser(user.toJson());
    return user;
  }

  Future<User> getMe() async {
    final data = await _api.getMe();
    final user = User.fromJson(data);
    await _storage.saveUser(user.toJson());
    return user;
  }

  Future<void> logout() async {
    await _storage.clearAuth();
  }

  User? getCachedUser() {
    final userData = _storage.getUser();
    if (userData == null) return null;
    return User.fromJson(userData);
  }

  bool isLoggedIn() {
    return _storage.getToken() != null;
  }
}
