class OrderItem {
  final String id;
  final String productId;
  final String productName;
  final String? productImage;
  final double price;
  final int quantity;
  final double subtotal;

  OrderItem({
    required this.id,
    required this.productId,
    required this.productName,
    this.productImage,
    required this.price,
    required this.quantity,
    required this.subtotal,
  });

  factory OrderItem.fromJson(Map<String, dynamic> json) {
    // Backend uses unit_price, product_title, product_image (flat fields)
    // product_image may be a relative URL starting with /
    String? imageUrl = json['product_image'] as String?;
    if (imageUrl != null && imageUrl.startsWith('/')) {
      imageUrl = 'https://dev.infinity-cycle.com$imageUrl';
    }

    final qty = (json['quantity'] ?? 1) as int;
    final unitPrice = (json['unit_price'] ?? json['price'] ?? 0 as num).toDouble();

    return OrderItem(
      id: json['id']?.toString() ?? '',
      productId: json['product_id']?.toString() ?? '',
      // backend: product_title (flat) or nested product.title
      productName: json['product_title'] as String? ??
          (json['product'] as Map?)?['title'] as String? ??
          (json['product'] as Map?)?['name'] as String? ??
          '',
      productImage: imageUrl,
      price: unitPrice,
      quantity: qty,
      subtotal: (json['subtotal'] as num?)?.toDouble() ?? unitPrice * qty,
    );
  }
}

class ShippingAddress {
  final String? name;
  final String address;
  final String? city;
  final String? department;
  final String? phone;

  ShippingAddress({
    this.name,
    required this.address,
    this.city,
    this.department,
    this.phone,
  });

  factory ShippingAddress.fromJson(Map<String, dynamic> json) {
    return ShippingAddress(
      name: json['name'],
      address: json['address'] ?? '',
      city: json['city'],
      department: json['department'],
      phone: json['phone'],
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'name': name,
      'address': address,
      'city': city,
      'department': department,
      'phone': phone,
    };
  }
}

enum OrderStatus {
  pending,
  confirmed,
  processing,
  shipped,
  delivered,
  cancelled,
  disputed,
  refunded,
}

extension OrderStatusExtension on OrderStatus {
  String get label {
    switch (this) {
      case OrderStatus.pending:
        return 'En attente';
      case OrderStatus.confirmed:
        return 'Confirmée';
      case OrderStatus.processing:
        return 'En traitement';
      case OrderStatus.shipped:
        return 'Expédiée';
      case OrderStatus.delivered:
        return 'Livrée';
      case OrderStatus.cancelled:
        return 'Annulée';
      case OrderStatus.disputed:
        return 'En litige';
      case OrderStatus.refunded:
        return 'Remboursée';
    }
  }

  static OrderStatus fromString(String status) {
    switch (status.toLowerCase()) {
      case 'pending':
        return OrderStatus.pending;
      case 'confirmed':
        return OrderStatus.confirmed;
      case 'processing':
        return OrderStatus.processing;
      case 'shipped':
        return OrderStatus.shipped;
      case 'delivered':
        return OrderStatus.delivered;
      case 'cancelled':
        return OrderStatus.cancelled;
      case 'disputed':
        return OrderStatus.disputed;
      case 'refunded':
        return OrderStatus.refunded;
      default:
        return OrderStatus.pending;
    }
  }
}

class Order {
  final String id;
  final String orderNumber;
  final OrderStatus status;
  final List<OrderItem> items;
  final double subtotal;
  final double deliveryFee;
  final double total;
  final ShippingAddress? shippingAddress;
  final String? paymentMethod;
  final String? paymentStatus;
  final DateTime createdAt;
  final DateTime? updatedAt;
  final String? trackingNumber;
  final String? storeId;
  final String? storeName;

  Order({
    required this.id,
    required this.orderNumber,
    required this.status,
    required this.items,
    required this.subtotal,
    required this.deliveryFee,
    required this.total,
    this.shippingAddress,
    this.paymentMethod,
    this.paymentStatus,
    required this.createdAt,
    this.updatedAt,
    this.trackingNumber,
    this.storeId,
    this.storeName,
  });

  factory Order.fromJson(Map<String, dynamic> json) {
    final items = (json['items'] as List? ?? [])
        .map((item) => OrderItem.fromJson(item as Map<String, dynamic>))
        .toList();

    // Backend uses order_status not status, total_amount not total
    final computedSubtotal = items.fold<double>(0, (s, i) => s + i.subtotal);

    // Delivery fee: try explicit fields first, then sum shipping_info[store_id]["price"]
    // (the backend stores the chosen delivery option price in shipping_info, not travel_fee)
    double shippingInfoFee = 0.0;
    final sInfo = json['shipping_info'];
    if (sInfo is Map) {
      for (final entry in sInfo.entries) {
        final val = entry.value;
        if (val is Map) {
          shippingInfoFee += (val['price'] as num?)?.toDouble() ?? 0.0;
        }
      }
    }

    // Derive store info from first item when not on order root
    final firstItem = items.isNotEmpty ? items.first : null;

    return Order(
      id: json['id']?.toString() ?? '',
      orderNumber: json['order_number'] ?? json['orderNumber'] ?? json['id']?.toString() ?? '',
      // backend: order_status string
      status: OrderStatusExtension.fromString(
          json['order_status'] ?? json['status'] ?? 'pending'),
      items: items,
      subtotal: (json['subtotal'] as num?)?.toDouble() ?? computedSubtotal,
      deliveryFee: (json['delivery_fee'] as num?)?.toDouble()
          ?? (json['travel_fee'] as num?)?.toDouble()
          ?? (json['deliveryFee'] as num?)?.toDouble()
          ?? shippingInfoFee,
      // backend: total_amount
      total: (json['total_amount'] ?? json['total'] ?? computedSubtotal as num).toDouble(),
      shippingAddress: json['shipping_address'] != null
          ? ShippingAddress.fromJson(json['shipping_address'] as Map<String, dynamic>)
          : null,
      paymentMethod: json['payment_method'] ?? json['paymentMethod'],
      paymentStatus: json['payment_status'] ?? json['paymentStatus'],
      createdAt: DateTime.tryParse(json['created_at'] ?? '') ?? DateTime.now(),
      updatedAt: json['updated_at'] != null
          ? DateTime.tryParse(json['updated_at'] as String)
          : null,
      trackingNumber: json['tracking_number'] ?? json['trackingNumber'],
      storeId: json['store_id']?.toString() ??
          json['storeId']?.toString() ??
          firstItem?.id,
      storeName: json['store_name'] ??
          json['storeName'] ??
          (items.isNotEmpty ? (json['items'] as List?)?.first['store_name'] : null),
    );
  }
}
