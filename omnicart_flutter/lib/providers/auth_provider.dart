import 'package:flutter/foundation.dart';
import '../models/user.dart';
import '../models/address.dart';
import '../services/auth_service.dart';
import '../services/api_service.dart';
import '../services/storage_service.dart';

class AuthProvider extends ChangeNotifier {
  User? _user;
  bool _isLoading = true;
  String? _error;
  bool _isAuthenticated = false;

  late AuthService _authService;
  late ApiService _apiService;
  late StorageService _storageService;

  User? get user => _user;
  bool get isLoading => _isLoading;
  String? get error => _error;
  bool get isAuthenticated => _isAuthenticated;

  Future<void> initialize() async {
    _isLoading = true;
    notifyListeners();
    try {
      _storageService = await StorageService.getInstance();
      _apiService = await ApiService.getInstance();
      _authService = AuthService(_apiService, _storageService);

      if (_authService.isLoggedIn()) {
        try {
          _user = await _authService.getMe();
          _isAuthenticated = true;
        } catch (_) {
          // Cached user fallback
          _user = _authService.getCachedUser();
          _isAuthenticated = _user != null;
        }
      }
    } catch (e) {
      _isAuthenticated = false;
      _user = null;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<bool> login(String email, String password) async {
    _isLoading = true;
    _error = null;
    notifyListeners();
    try {
      _user = await _authService.login(email, password);
      _isAuthenticated = true;
      _isLoading = false;
      notifyListeners();
      return true;
    } catch (e) {
      _error = _parseError(e);
      _isAuthenticated = false;
      _isLoading = false;
      notifyListeners();
      return false;
    }
  }

  Future<bool> register({
    required String fullName,
    required String email,
    required String password,
    String cguVersion = '1.0',
    bool marketingOptIn = false,
  }) async {
    _isLoading = true;
    _error = null;
    notifyListeners();
    try {
      _user = await _authService.register(
        fullName: fullName,
        email: email,
        password: password,
        cguVersion: cguVersion,
        marketingOptIn: marketingOptIn,
      );
      _isAuthenticated = _storageService.getToken() != null;
      _isLoading = false;
      notifyListeners();
      return true;
    } catch (e) {
      _error = _parseError(e);
      _isLoading = false;
      notifyListeners();
      return false;
    }
  }

  Future<void> logout() async {
    await _authService.logout();
    _user = null;
    _isAuthenticated = false;
    notifyListeners();
  }

  Future<void> refreshUser() async {
    try {
      _user = await _authService.getMe();
      notifyListeners();
    } catch (_) {}
  }

  void updateUser(User user) {
    _user = user;
    notifyListeners();
  }

  void clearError() {
    _error = null;
    notifyListeners();
  }

  List<Address> get savedAddresses => _user?.savedAddresses ?? [];

  Future<bool> saveAddresses(List<Address> addresses) async {
    try {
      final data = await _apiService.updateSavedAddresses(
        addresses.map((a) => a.toJson()).toList(),
      );
      _user = User.fromJson(data);
      notifyListeners();
      return true;
    } catch (_) {
      // Optimistic update — keep local state even if API fails
      if (_user != null) {
        _user = _user!.copyWith(savedAddresses: addresses);
        notifyListeners();
      }
      return false;
    }
  }

  String _parseError(dynamic e) {
    if (e is Exception) {
      final msg = e.toString();
      if (msg.contains('401') || msg.contains('Unauthorized')) {
        return 'Email ou mot de passe incorrect';
      }
      if (msg.contains('400')) {
        return 'Données invalides. Vérifiez vos informations.';
      }
      if (msg.contains('409') || msg.contains('already')) {
        return 'Un compte existe déjà avec cet email';
      }
      if (msg.contains('SocketException') || msg.contains('connection')) {
        return 'Impossible de se connecter au serveur';
      }
    }
    return 'Une erreur est survenue. Veuillez réessayer.';
  }
}
