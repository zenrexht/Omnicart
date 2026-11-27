import 'package:flutter/foundation.dart' hide Category;
import '../models/product.dart';
import '../models/category.dart';
import '../services/api_service.dart';

class ProductsProvider extends ChangeNotifier {
  List<Product> _products = [];
  List<Category> _categories = [];
  bool _isLoading = false;
  bool _isCategoryLoading = false;
  String? _error;
  String? _selectedCategoryId;
  String _searchQuery = '';
  int _totalCount = 0;
  bool _hasMore = true;
  int _currentPage = 1;

  List<Product> get products => _products;
  List<Category> get categories => _categories;
  bool get isLoading => _isLoading;
  bool get isCategoryLoading => _isCategoryLoading;
  String? get error => _error;
  String? get selectedCategoryId => _selectedCategoryId;
  String get searchQuery => _searchQuery;
  int get totalCount => _totalCount;
  bool get hasMore => _hasMore;

  late ApiService _api;
  bool _initialized = false;

  Future<void> initialize() async {
    if (_initialized) return;
    _api = await ApiService.getInstance();
    _initialized = true;
    await Future.wait([fetchCategories(), fetchProducts(reset: true)]);
  }

  Future<void> fetchCategories() async {
    _isCategoryLoading = true;
    notifyListeners();
    try {
      final data = await _api.getCategories();
      _categories = data
          .map((e) => Category.fromJson(e as Map<String, dynamic>))
          .toList();
    } catch (e) {
      // silently fail for categories
    } finally {
      _isCategoryLoading = false;
      notifyListeners();
    }
  }

  Future<void> fetchProducts({bool reset = false}) async {
    if (_isLoading) return;
    if (reset) {
      _currentPage = 1;
      _hasMore = true;
      _products = [];
    }
    if (!_hasMore) return;

    _isLoading = true;
    _error = null;
    notifyListeners();

    try {
      final data = await _api.getProducts(
        search: _searchQuery.isEmpty ? null : _searchQuery,
        categoryId: _selectedCategoryId,
        page: _currentPage,
        pageSize: 20,
      );

      final results = (data['results'] as List? ?? data['items'] as List? ?? [])
          .map((e) => Product.fromJson(e as Map<String, dynamic>))
          .toList();

      final rawCount = data['count'] as int? ?? results.length;

      if (reset) {
        _products = results;
      } else {
        _products.addAll(results);
      }

      if (rawCount >= 0) {
        // Paginated backend with total count
        _totalCount = rawCount;
        _hasMore = _products.length < _totalCount;
      } else {
        // Backend returned a raw list without total count (-1 sentinel).
        // Assume there are more pages only when a full page was returned.
        _totalCount = _products.length;
        _hasMore = results.length >= 20;
      }
      _currentPage++;
    } catch (e) {
      _error = 'Impossible de charger les produits';
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<void> loadMore() async {
    if (!_isLoading && _hasMore) {
      await fetchProducts();
    }
  }

  void setCategory(String? categoryId) {
    if (_selectedCategoryId == categoryId) return;
    _selectedCategoryId = categoryId;
    fetchProducts(reset: true);
  }

  void setSearch(String query) {
    if (_searchQuery == query) return;
    _searchQuery = query;
    fetchProducts(reset: true);
  }

  Future<void> refresh() async {
    await fetchProducts(reset: true);
  }

  void clearError() {
    _error = null;
    notifyListeners();
  }
}
