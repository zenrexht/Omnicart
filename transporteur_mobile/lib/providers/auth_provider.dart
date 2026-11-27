import 'package:flutter/material.dart';
import '../models/user.dart';
import '../services/auth_service.dart';

class AuthProvider extends ChangeNotifier {
  final AuthService _service = AuthService();

  User?   _user;
  String? _token;
  bool    _loading = true;

  User?   get user    => _user;
  String? get token   => _token;
  bool    get loading => _loading;
  bool    get isAuth  => _user != null && _token != null;

  Future<void> init() async {
    _token = await _service.getToken();
    _user  = await _service.getSavedUser();
    _loading = false;
    notifyListeners();
  }

  Future<void> login(String email, String password) async {
    final result = await _service.login(email, password);
    _token = result.token;
    _user  = result.user;
    notifyListeners();
  }

  Future<void> logout() async {
    await _service.logout();
    _user  = null;
    _token = null;
    notifyListeners();
  }
}
