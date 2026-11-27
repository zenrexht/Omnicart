import 'dart:io';
import 'package:dio/dio.dart';
import '../config/constants.dart';
import 'storage_service.dart';

class ApiService {
  static ApiService? _instance;
  late final Dio _dio;
  final StorageService _storage;

  ApiService._(this._storage) {
    _dio = Dio(BaseOptions(
      baseUrl: AppConstants.baseUrl,
      connectTimeout: const Duration(milliseconds: AppConstants.connectTimeout),
      receiveTimeout: const Duration(milliseconds: AppConstants.receiveTimeout),
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
      },
    ));

    _dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) async {
          final token = _storage.getToken();
          if (token != null && token.isNotEmpty) {
            options.headers['Authorization'] = 'Bearer $token';
          }
          return handler.next(options);
        },
        onError: (error, handler) async {
          if (error.response?.statusCode == 401) {
            await _storage.clearAuth();
            // Signal to app that auth is needed
            // Navigation handled by GoRouter redirect
          }
          return handler.next(error);
        },
      ),
    );

    _dio.interceptors.add(LogInterceptor(
      requestBody: true,
      responseBody: true,
      error: true,
      logPrint: (obj) => print('[API] $obj'),
    ));
  }

  static Future<ApiService> getInstance() async {
    if (_instance == null) {
      final storage = await StorageService.getInstance();
      _instance = ApiService._(storage);
    }
    return _instance!;
  }

  // Auth
  Future<Map<String, dynamic>> login(String email, String password) async {
    final response = await _dio.post('/api/auth/login', data: {
      'email': email,
      'password': password,
    });
    return response.data as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> register({
    required String fullName,
    required String email,
    required String password,
    String cguVersion = '1.0',
    bool marketingOptIn = false,
  }) async {
    final parts = fullName.trim().split(' ');
    final firstName = parts.first;
    final lastName = parts.length > 1 ? parts.sublist(1).join(' ') : '.';
    final response = await _dio.post('/api/auth/register', data: {
      'first_name': firstName,
      'last_name': lastName,
      'email': email,
      'password': password,
      'cgu_version': cguVersion,
      'marketing_opt_in': marketingOptIn,
    });
    return response.data as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> getMe() async {
    final response = await _dio.get('/api/auth/me');
    return response.data as Map<String, dynamic>;
  }

  Future<void> verifyEmail(String email, String code) async {
    await _dio.post('/api/auth/verify-email', data: {
      'email': email,
      'code': code,
    });
  }

  Future<void> sendVerificationEmail(String email) async {
    await _dio.post('/api/auth/send-verification-email', data: {
      'email': email,
    });
  }

  Future<void> forgotPassword(String email) async {
    await _dio.post('/api/auth/forgot-password', data: {
      'email': email,
    });
  }

  Future<void> resetPassword({
    required String email,
    required String code,
    required String newPassword,
  }) async {
    await _dio.post('/api/auth/reset-password', data: {
      'email': email,
      'code': code,
      'new_password': newPassword,
    });
  }

  Future<Map<String, dynamic>> updateProfile(Map<String, dynamic> data) async {
    final response = await _dio.put('/api/users/profile', data: data);
    return response.data as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> updateSavedAddresses(List<Map<String, dynamic>> addresses) async {
    final response = await _dio.put('/api/users/profile', data: {
      'saved_addresses': addresses,
    });
    return response.data as Map<String, dynamic>;
  }

  // Categories
  Future<List<dynamic>> getCategories() async {
    final response = await _dio.get('/api/categories/');
    final data = response.data;
    if (data is List) return data;
    if (data is Map && data['results'] is List) return data['results'] as List;
    return [];
  }

  // Products
  Future<Map<String, dynamic>> getProducts({
    String? search,
    String? categoryId,
    String? storeId,
    int page = 1,
    int pageSize = 20,
    String? ordering,
  }) async {
    final offset = (page - 1) * pageSize;
    final response = await _dio.get('/api/products', queryParameters: {
      if (search != null && search.isNotEmpty) 'search': search,
      if (categoryId != null) 'category_id': categoryId,
      if (storeId != null) 'store_id': storeId,
      'limit': pageSize,
      'offset': offset,
      if (ordering != null) 'ordering': ordering,
    });
    final data = response.data;
    if (data is Map) return data as Map<String, dynamic>;
    // Backend returns a raw list — wrap it. Use -1 sentinel so provider
    // knows to infer hasMore from result size.
    if (data is List) return {'results': data, 'count': -1};
    return {'results': [], 'count': 0};
  }

  Future<Map<String, dynamic>> getProduct(String productId) async {
    final response = await _dio.get('/api/products/$productId');
    return response.data as Map<String, dynamic>;
  }

  // Stores
  Future<List<dynamic>> getStores({String? search}) async {
    final response = await _dio.get('/api/stores', queryParameters: {
      if (search != null && search.isNotEmpty) 'search': search,
    });
    final data = response.data;
    if (data is List) return data;
    if (data is Map && data['results'] is List) return data['results'] as List;
    return [];
  }

  Future<Map<String, dynamic>> getStore(String slugOrId) async {
    final response = await _dio.get('/api/stores/$slugOrId');
    return response.data as Map<String, dynamic>;
  }

  // Cart
  Future<Map<String, dynamic>> getCart() async {
    final response = await _dio.get('/api/cart/');
    return response.data as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> addToCart({
    required String productId,
    required int quantity,
  }) async {
    final response = await _dio.post('/api/cart/items', data: {
      'product_id': productId,
      'quantity': quantity,
    });
    return response.data as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> updateCartItem({
    required String itemId,
    required int quantity,
  }) async {
    final response = await _dio.put('/api/cart/items/$itemId', data: {
      'quantity': quantity,
    });
    return response.data as Map<String, dynamic>;
  }

  Future<void> removeCartItem(String itemId) async {
    await _dio.delete('/api/cart/items/$itemId');
  }

  Future<void> clearCart() async {
    await _dio.delete('/api/cart/');
  }

  // Orders
  Future<List<dynamic>> getOrders() async {
    final response = await _dio.get('/api/orders');
    final data = response.data;
    if (data is List) return data;
    if (data is Map && data['results'] is List) return data['results'] as List;
    return [];
  }

  Future<Map<String, dynamic>> createOrder(Map<String, dynamic> orderData) async {
    final response = await _dio.post('/api/orders', data: orderData);
    return response.data as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> getOrder(String orderId) async {
    final response = await _dio.get('/api/orders/$orderId');
    return response.data as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> getOrderShipping(String orderId) async {
    final response = await _dio.get('/api/orders/$orderId/shipping');
    return response.data as Map<String, dynamic>;
  }

  Future<void> confirmOrder(String orderId) async {
    await _dio.post('/api/orders/$orderId/confirm');
  }

  Future<void> openDispute(String orderId, String reason) async {
    await _dio.post('/api/orders/$orderId/dispute', data: {'reason': reason});
  }

  // Reviews
  Future<Map<String, dynamic>> createReview({
    required String productId,
    required double rating,
    String? comment,
  }) async {
    final response = await _dio.post('/api/reviews/', data: {
      'product_id': productId,
      'rating': rating,
      if (comment != null) 'comment': comment,
    });
    return response.data as Map<String, dynamic>;
  }

  Future<List<dynamic>> getProductReviews(String productId) async {
    final response = await _dio.get('/api/reviews/product/$productId');
    final data = response.data;
    if (data is List) return data;
    if (data is Map && data['results'] is List) return data['results'] as List;
    return [];
  }

  // Messages
  Future<List<dynamic>> getConversations() async {
    final response = await _dio.get('/api/messages/conversations');
    final data = response.data;
    if (data is List) return data;
    if (data is Map && data['results'] is List) return data['results'] as List;
    return [];
  }

  Future<List<dynamic>> getMessageHistory(String otherUserId, {int limit = 50}) async {
    final response = await _dio.get('/api/messages/history/$otherUserId',
        queryParameters: {'limit': limit});
    final data = response.data;
    if (data is List) return data;
    if (data is Map && data['results'] is List) return data['results'] as List;
    return [];
  }

  Future<List<dynamic>> getMessageHistoryBefore({
    required String otherUserId,
    required String before,
    int limit = 50,
  }) async {
    final response = await _dio.get('/api/messages/history/$otherUserId',
        queryParameters: {'limit': limit, 'before': before});
    final data = response.data;
    if (data is List) return data;
    if (data is Map && data['results'] is List) return data['results'] as List;
    return [];
  }

  Future<Map<String, dynamic>> sendMessage({
    required String recipientId,
    required String content,
  }) async {
    final response = await _dio.post('/api/messages/send/$recipientId', data: {
      'content': content,
    });
    return response.data as Map<String, dynamic>;
  }

  // Wallet
  Future<List<dynamic>> getWalletHistory() async {
    final response = await _dio.get('/api/dashboard/wallet/history');
    final data = response.data;
    if (data is List) return data;
    if (data is Map && data['results'] is List) return data['results'] as List;
    return [];
  }

  Future<Map<String, dynamic>> withdrawWallet({
    required double amount,
    required String method,
    String? accountNumber,
  }) async {
    final response = await _dio.post('/api/wallet/withdraw', data: {
      'amount': amount,
      'method': method,
      if (accountNumber != null) 'account_number': accountNumber,
    });
    return response.data as Map<String, dynamic>;
  }

  // Delivery
  Future<Map<String, dynamic>> calculateDelivery({
    required String fromCity,
    required String toCity,
    double? weight,
  }) async {
    final response = await _dio.post('/api/delivery/calculate', data: {
      'from_city': fromCity,
      'to_city': toCity,
      if (weight != null) 'weight': weight,
    });
    return response.data as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> calculateStoreDelivery({
    required String storeId,
    required List<Map<String, dynamic>> items,
    required Map<String, dynamic> location,
  }) async {
    final response = await _dio.post('/api/delivery/calculate', data: {
      'store_id': storeId,
      'items': items,
      'location': location,
    });
    return response.data as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> calculateMixedDelivery({
    required String storeId,
    required List<Map<String, dynamic>> items,
    required Map<String, dynamic> location,
  }) async {
    final response = await _dio.post('/api/delivery/calculate-mixed', data: {
      'store_id': storeId,
      'items': items,
      'location': location,
    });
    return response.data as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> calculateTransportDelivery({
    required String storeId,
    required double? latitude,
    required double? longitude,
    required String urgency,
    required List<Map<String, dynamic>> items,
  }) async {
    final response = await _dio.post('/api/delivery/calculate-transport', data: {
      'store_id': storeId,
      'latitude': latitude,
      'longitude': longitude,
      'urgency': urgency,
      'items': items,
    });
    return response.data as Map<String, dynamic>;
  }

  // Payments
  Future<Map<String, dynamic>> initiateMonCash(String orderId) async {
    final response = await _dio.post('/api/payments/moncash/order/initiate', data: {
      'order_id': orderId,
      'source': 'mobile',
    });
    return response.data as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> getCryptoInfo() async {
    final response = await _dio.get('/api/payments/crypto/info');
    return response.data as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> initiateCryptoPayment({
    required String orderId,
    required String network,
  }) async {
    final response = await _dio.post('/api/payments/crypto/initiate', data: {
      'order_id': orderId,
      'network': network,
    });
    return response.data as Map<String, dynamic>;
  }

  // ── Google Maps Places API ────────────────────────────────────────────────
  static const _googleMapsApiKey = 'AIzaSyAf48DUfkjBUpOUCXj5NHZ85DbS9BWwaTU';

  Future<List<Map<String, dynamic>>> getPlaceSuggestions(String input) async {
    try {
      final gmaps = Dio(BaseOptions(
        baseUrl: 'https://maps.googleapis.com',
        connectTimeout: const Duration(seconds: 8),
        receiveTimeout: const Duration(seconds: 8),
      ));
      final resp = await gmaps.get('/maps/api/place/autocomplete/json', queryParameters: {
        'input': input,
        'key': _googleMapsApiKey,
        'language': 'fr',
        'components': 'country:ht',
        'types': 'geocode',
      });
      final predictions = resp.data['predictions'] as List? ?? [];
      return predictions.whereType<Map<String, dynamic>>().toList();
    } catch (_) {
      return [];
    }
  }

  Future<Map<String, dynamic>?> getPlaceDetails(String placeId) async {
    try {
      final gmaps = Dio(BaseOptions(
        baseUrl: 'https://maps.googleapis.com',
        connectTimeout: const Duration(seconds: 8),
        receiveTimeout: const Duration(seconds: 8),
      ));
      final resp = await gmaps.get('/maps/api/place/details/json', queryParameters: {
        'place_id': placeId,
        'key': _googleMapsApiKey,
        'language': 'fr',
        'fields': 'geometry,formatted_address,address_components,name',
      });
      return resp.data['result'] as Map<String, dynamic>?;
    } catch (_) {
      return null;
    }
  }

  // ── Geocoding — Nominatim OpenStreetMap (fallback, no API key) ────────────
  Future<({double lat, double lng})?> geocodeAddress(String query) async {
    try {
      final nominatim = Dio(BaseOptions(
        baseUrl: 'https://nominatim.openstreetmap.org',
        headers: {'User-Agent': 'OmniCart/1.0 (mobile)'},
        connectTimeout: const Duration(seconds: 8),
        receiveTimeout: const Duration(seconds: 8),
      ));
      final resp = await nominatim.get('/search', queryParameters: {
        'q': query,
        'format': 'json',
        'limit': 1,
        'countrycodes': 'ht',
      });
      final data = resp.data;
      if (data is List && data.isNotEmpty) {
        final lat = double.tryParse(data[0]['lat'].toString());
        final lng = double.tryParse(data[0]['lon'].toString());
        if (lat != null && lng != null) return (lat: lat, lng: lng);
      }
    } catch (_) {}
    return null;
  }

  // Uploads
  Future<String> uploadImage(File file) async {
    final formData = FormData.fromMap({
      'file': await MultipartFile.fromFile(file.path),
    });
    final response = await _dio.post('/api/uploads/', data: formData);
    return response.data['url'] as String;
  }

  // Returns
  Future<List<dynamic>> getReturnReasons() async {
    final response = await _dio.get('/api/returns/reasons');
    final data = response.data;
    if (data is List) return data;
    return [];
  }

  Future<Map<String, dynamic>> initiateReturn({
    required String orderId,
    required String reasonId,
    String? description,
  }) async {
    final response = await _dio.post('/api/returns/initiate', data: {
      'order_id': orderId,
      'reason_id': reasonId,
      if (description != null) 'description': description,
    });
    return response.data as Map<String, dynamic>;
  }

  // Dashboard
  Future<Map<String, dynamic>> getDashboardStats() async {
    final response = await _dio.get('/api/dashboard/stats');
    return response.data as Map<String, dynamic>;
  }

  // ── Generic helpers (KYC, Contract, etc.) ────────────────────────────────

  Future<String> uploadFile(File file, {String folder = 'uploads'}) async {
    final formData = FormData.fromMap({
      'file': await MultipartFile.fromFile(file.path),
      'folder': folder,
    });
    final response = await _dio.post('/api/uploads/', data: formData);
    return response.data['url'] as String;
  }

  Future<Map<String, dynamic>> post(String path, {Map<String, dynamic>? data}) async {
    final response = await _dio.post(path, data: data);
    return response.data as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> get(String path, {Map<String, dynamic>? queryParameters}) async {
    final response = await _dio.get(path, queryParameters: queryParameters);
    return response.data as Map<String, dynamic>;
  }

  String get token => _storage.getToken() ?? '';
}
