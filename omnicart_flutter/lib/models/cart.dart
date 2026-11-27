class CartItem {
  final String id;
  final String productId;
  final String productName;
  final String? productImage;
  final double price;
  int quantity;
  final String? storeId;
  final String? storeName;
  final int? maxStock;
  final List<String> allowedDeliveryTypes;
  final double weightLb;

  CartItem({
    required this.id,
    required this.productId,
    required this.productName,
    this.productImage,
    required this.price,
    required this.quantity,
    this.storeId,
    this.storeName,
    this.maxStock,
    this.allowedDeliveryTypes = const [],
    this.weightLb = 0.5,
  });

  factory CartItem.fromJson(Map<String, dynamic> json) {
    final product = json['product'] as Map<String, dynamic>?;
    final storeObj = product?['store'] as Map<String, dynamic>?;

    String? imageUrl;
    if (product != null) {
      final images = product['images'] as List?;
      if (images != null && images.isNotEmpty) {
        final first = images.first;
        if (first is String) {
          imageUrl = first;
        } else if (first is Map) {
          imageUrl = first['url']?.toString();
        }
      } else {
        imageUrl = product['image_url'] as String?;
      }
    }
    if (imageUrl != null && imageUrl.startsWith('/')) {
      imageUrl = 'https://dev.infinity-cycle.com$imageUrl';
    }

    final rawPrice = (product?['price'] ?? 0 as num).toDouble();
    final discountPrice = product?['discount_price'] != null
        ? (product!['discount_price'] as num).toDouble()
        : null;
    final displayPrice = (discountPrice != null && discountPrice > 0 && discountPrice < rawPrice)
        ? discountPrice
        : rawPrice;

    final rawTypes = product?['allowed_delivery_types'];
    final allowedTypes = rawTypes is List
        ? rawTypes.whereType<String>().toList()
        : <String>[];

    final deliverySettings = product?['delivery_settings'] as Map<String, dynamic>?;
    final weight = deliverySettings?['weight'] != null
        ? (deliverySettings!['weight'] as num).toDouble()
        : 0.5;

    return CartItem(
      id: json['id']?.toString() ?? '',
      productId: json['product_id']?.toString() ?? product?['id']?.toString() ?? '',
      productName: product?['title'] ?? product?['name'] ?? json['product_name'] ?? '',
      productImage: imageUrl,
      price: displayPrice,
      quantity: json['quantity'] ?? 1,
      storeId: json['store_id']?.toString() ??
          product?['store_id']?.toString() ??
          storeObj?['id']?.toString(),
      storeName: json['store_name'] ??
          product?['store_name'] ??
          storeObj?['name'],
      maxStock: json['max_stock'] ?? product?['stock_quantity'] ?? product?['stock'],
      allowedDeliveryTypes: allowedTypes,
      weightLb: weight,
    );
  }

  double get subtotal => price * quantity;

  CartItem copyWith({int? quantity}) {
    return CartItem(
      id: id,
      productId: productId,
      productName: productName,
      productImage: productImage,
      price: price,
      quantity: quantity ?? this.quantity,
      storeId: storeId,
      storeName: storeName,
      maxStock: maxStock,
      allowedDeliveryTypes: allowedDeliveryTypes,
      weightLb: weightLb,
    );
  }
}

// Item saved for later (local-only, persisted in SharedPreferences)
class SavedCartItem {
  final String productId;
  final String productName;
  final String? productImage;
  final double price;
  final int quantity;
  final String? storeId;
  final String? storeName;

  const SavedCartItem({
    required this.productId,
    required this.productName,
    this.productImage,
    required this.price,
    required this.quantity,
    this.storeId,
    this.storeName,
  });

  double get subtotal => price * quantity;

  factory SavedCartItem.fromCartItem(CartItem item) => SavedCartItem(
        productId: item.productId,
        productName: item.productName,
        productImage: item.productImage,
        price: item.price,
        quantity: item.quantity,
        storeId: item.storeId,
        storeName: item.storeName,
      );

  factory SavedCartItem.fromJson(Map<String, dynamic> json) => SavedCartItem(
        productId: json['productId'] as String? ?? '',
        productName: json['productName'] as String? ?? '',
        productImage: json['productImage'] as String?,
        price: (json['price'] as num? ?? 0).toDouble(),
        quantity: json['quantity'] as int? ?? 1,
        storeId: json['storeId'] as String?,
        storeName: json['storeName'] as String?,
      );

  Map<String, dynamic> toJson() => {
        'productId': productId,
        'productName': productName,
        if (productImage != null) 'productImage': productImage,
        'price': price,
        'quantity': quantity,
        if (storeId != null) 'storeId': storeId,
        if (storeName != null) 'storeName': storeName,
      };
}

class Cart {
  final String? id;
  final List<CartItem> items;
  final double subtotal;
  final double taxes;
  final double? deliveryFee;
  final double total;

  Cart({
    this.id,
    required this.items,
    required this.subtotal,
    this.taxes = 0,
    this.deliveryFee,
    required this.total,
  });

  factory Cart.fromJson(Map<String, dynamic> json) {
    final items = (json['items'] as List? ?? [])
        .map((item) => CartItem.fromJson(item as Map<String, dynamic>))
        .toList();
    final computed = items.fold<double>(0, (sum, item) => sum + item.subtotal);
    final subtotal = (json['subtotal'] as num?)?.toDouble() ?? computed;
    // Taxes from backend or computed at 6% (matching web behaviour)
    final taxes = (json['taxes'] as num?)?.toDouble() ?? subtotal * 0.06;
    return Cart(
      id: json['id']?.toString(),
      items: items,
      subtotal: subtotal,
      taxes: taxes,
      deliveryFee: (json['delivery_fee'] as num?)?.toDouble(),
      total: (json['total'] as num?)?.toDouble() ?? computed,
    );
  }

  factory Cart.empty() => Cart(items: [], subtotal: 0, taxes: 0, total: 0);

  int get itemCount => items.fold(0, (sum, item) => sum + item.quantity);
}
