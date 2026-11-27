import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:dio/dio.dart';
import 'package:shared_preferences/shared_preferences.dart';
import '../models/cart.dart';
import '../services/api_service.dart';

class CartProvider extends ChangeNotifier {
  Cart _cart = Cart.empty();
  bool _isLoading = false;
  String? _error;
  List<SavedCartItem> _savedForLater = [];

  static const _savedKey = 'omnicart_saved_for_later';

  Cart get cart => _cart;
  bool get isLoading => _isLoading;
  String? get error => _error;
  int get itemCount => _cart.itemCount;
  List<SavedCartItem> get savedForLater => List.unmodifiable(_savedForLater);
  int get savedCount => _savedForLater.length;

  ApiService? _api;

  Future<ApiService> get _apiService async {
    _api ??= await ApiService.getInstance();
    return _api!;
  }

  Future<void> initialize() async {
    _api = await ApiService.getInstance();
    await Future.wait([fetchCart(), _loadSaved()]);
  }

  Future<void> fetchCart() async {
    _isLoading = true;
    _error = null;
    notifyListeners();
    try {
      final api = await _apiService;
      final data = await api.getCart();
      _cart = Cart.fromJson(data);
    } catch (e) {
      _error = 'Impossible de charger le panier';
      _cart = Cart.empty();
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  // ── Saved for later (local, SharedPreferences) ────────────────────────────

  Future<void> _loadSaved() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final raw = prefs.getString(_savedKey);
      if (raw != null) {
        final list = jsonDecode(raw) as List;
        _savedForLater = list
            .whereType<Map<String, dynamic>>()
            .map((j) => SavedCartItem.fromJson(j))
            .toList();
        notifyListeners();
      }
    } catch (_) {}
  }

  Future<void> _persistSaved() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString(
        _savedKey,
        jsonEncode(_savedForLater.map((s) => s.toJson()).toList()),
      );
    } catch (_) {}
  }

  Future<void> saveForLater(CartItem item) async {
    try {
      final api = await _apiService;
      await api.removeCartItem(item.id);
      // Avoid duplicates
      _savedForLater.removeWhere((s) => s.productId == item.productId);
      _savedForLater.add(SavedCartItem.fromCartItem(item));
      await Future.wait([fetchCart(), _persistSaved()]);
    } catch (e) {
      _error = 'Impossible d\'enregistrer l\'article';
      notifyListeners();
    }
  }

  Future<void> moveToCart(SavedCartItem saved) async {
    try {
      final api = await _apiService;
      await api.addToCart(productId: saved.productId, quantity: saved.quantity);
      _savedForLater.removeWhere((s) => s.productId == saved.productId);
      await Future.wait([fetchCart(), _persistSaved()]);
    } on DioException catch (e) {
      final detail = e.response?.data is Map
          ? (e.response!.data['detail'] ?? e.response!.data.toString())
          : e.message ?? 'Erreur réseau';
      _error = detail.toString();
      notifyListeners();
    } catch (e) {
      _error = 'Impossible de remettre l\'article au panier';
      notifyListeners();
    }
  }

  Future<void> removeSaved(String productId) async {
    _savedForLater.removeWhere((s) => s.productId == productId);
    notifyListeners();
    await _persistSaved();
  }

  // ── Cart mutations ─────────────────────────────────────────────────────────

  String? lastErrorMessage;

  Future<bool> addItem({required String productId, required int quantity}) async {
    lastErrorMessage = null;
    try {
      final api = await _apiService;
      await api.addToCart(productId: productId, quantity: quantity);
      await fetchCart();
      return true;
    } on DioException catch (e) {
      final detail = e.response?.data is Map
          ? (e.response!.data['detail'] ?? e.response!.data.toString())
          : e.message ?? 'Erreur réseau';
      lastErrorMessage = detail.toString();
      _error = lastErrorMessage;
      notifyListeners();
      return false;
    } catch (e) {
      lastErrorMessage = e.toString();
      _error = 'Impossible d\'ajouter au panier';
      notifyListeners();
      return false;
    }
  }

  Future<bool> updateItem({required String itemId, required int quantity}) async {
    try {
      if (quantity <= 0) return removeItem(itemId);
      final api = await _apiService;
      await api.updateCartItem(itemId: itemId, quantity: quantity);
      await fetchCart();
      return true;
    } catch (e) {
      _error = 'Impossible de mettre à jour le panier';
      notifyListeners();
      return false;
    }
  }

  Future<bool> removeItem(String itemId) async {
    try {
      final api = await _apiService;
      await api.removeCartItem(itemId);
      await fetchCart();
      return true;
    } catch (e) {
      _error = 'Impossible de supprimer l\'article';
      notifyListeners();
      return false;
    }
  }

  Future<bool> clearCart() async {
    try {
      final api = await _apiService;
      await api.clearCart();
      _cart = Cart.empty();
      notifyListeners();
      return true;
    } catch (e) {
      _error = 'Impossible de vider le panier';
      notifyListeners();
      return false;
    }
  }

  void clearError() {
    _error = null;
    notifyListeners();
  }

  void reset() {
    _cart = Cart.empty();
    _error = null;
    notifyListeners();
  }

  /// Clears all locally-held state (cart, saved-for-later, errors) so the
  /// provider starts fresh for the next logged-in user — used on logout.
  Future<void> logoutReset() async {
    _cart = Cart.empty();
    _savedForLater = [];
    _error = null;
    lastErrorMessage = null;
    await _persistSaved();
    notifyListeners();
  }
}
