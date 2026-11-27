import '../config/constants.dart';

class Product {
  final String id;
  final String name;
  final String description;
  final double price;
  final double? compareAtPrice;
  final List<String> images;
  final String? categoryId;
  final String? categoryName;
  final String? storeId;
  final String? storeName;
  final String? storeSlug;
  final double? rating;
  final int? reviewCount;
  final int? stock;
  final bool isAvailable;
  final String? slug;
  final Map<String, dynamic>? attributes;

  Product({
    required this.id,
    required this.name,
    required this.description,
    required this.price,
    this.compareAtPrice,
    required this.images,
    this.categoryId,
    this.categoryName,
    this.storeId,
    this.storeName,
    this.storeSlug,
    this.rating,
    this.reviewCount,
    this.stock,
    required this.isAvailable,
    this.slug,
    this.attributes,
  });

  factory Product.fromJson(Map<String, dynamic> json) {
    List<String> images = [];
    String resolveUrl(dynamic raw) {
      String url = '';
      if (raw is String) url = raw;
      else if (raw is Map) url = raw['url'] as String? ?? raw['image_url'] as String? ?? '';
      if (url.startsWith('/')) url = AppConstants.baseUrl + url;
      return url;
    }

    if (json['images'] is List) {
      images = (json['images'] as List)
          .map(resolveUrl)
          .where((url) => url.isNotEmpty)
          .toList();
    } else if (json['image_url'] != null) {
      images = [resolveUrl(json['image_url'])];
    }

    // Backend uses `discount_price` as the sale price (lower than `price`).
    // Flutter's model stores the displayed price in `price` and the crossed-out
    // original price in `compareAtPrice`.
    final rawPrice = (json['price'] ?? 0).toDouble();
    final discountPrice = json['discount_price'] != null
        ? (json['discount_price'] as num).toDouble()
        : null;
    final double displayPrice;
    final double? compareAt;
    if (discountPrice != null && discountPrice > 0 && discountPrice < rawPrice) {
      displayPrice = discountPrice;
      compareAt = rawPrice;
    } else {
      displayPrice = rawPrice;
      compareAt = json['compare_at_price'] != null
          ? (json['compare_at_price'] as num).toDouble()
          : null;
    }

    // store_name may be nested in the `store` object
    final storeObj = json['store'] as Map<String, dynamic>?;
    final storeName = json['store_name'] ?? json['storeName'] ?? storeObj?['name'];
    final storeSlug = json['store_slug'] ?? json['storeSlug'] ?? storeObj?['slug'];
    final storeId = json['store_id']?.toString() ??
        json['storeId']?.toString() ??
        storeObj?['id']?.toString();

    return Product(
      id: json['id']?.toString() ?? '',
      // backend sends `title`; keep `name` fallback for future-proofing
      name: json['title'] ?? json['name'] ?? '',
      description: json['description'] ?? '',
      price: displayPrice,
      compareAtPrice: compareAt,
      images: images,
      categoryId: json['category_id']?.toString() ?? json['categoryId']?.toString(),
      categoryName: json['category_name'] ?? json['categoryName'],
      storeId: storeId,
      storeName: storeName,
      storeSlug: storeSlug,
      // backend: average_rating / rating
      rating: (json['average_rating'] ?? json['rating']) != null
          ? (json['average_rating'] ?? json['rating'] as num).toDouble()
          : null,
      // backend: total_reviews / review_count
      reviewCount: json['total_reviews'] ?? json['review_count'] ?? json['reviewCount'],
      // backend: stock_quantity / stock / quantity
      stock: json['stock_quantity'] ?? json['stock'] ?? json['quantity'],
      // backend: status == 'ACTIVE' means available
      isAvailable: json['is_available'] ??
          json['isAvailable'] ??
          (json['status'] == 'ACTIVE'),
      slug: json['slug'],
      attributes: json['specifications'] ?? json['attributes'],
    );
  }

  String get thumbnailUrl => images.isNotEmpty ? images.first : '';

  bool get hasDiscount =>
      compareAtPrice != null && compareAtPrice! > price;

  double get discountPercent =>
      hasDiscount ? ((compareAtPrice! - price) / compareAtPrice! * 100) : 0;
}
