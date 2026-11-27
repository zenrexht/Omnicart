class DeliveryOption {
  final String id;
  final String name;
  final double price;
  final String type;
  final String? estimatedTime;
  final int? estimatedDays;
  final bool disabled;
  final bool isEstimated;
  final bool allowExpress;
  final Map<String, dynamic> details;

  DeliveryOption({
    required this.id,
    required this.name,
    required this.price,
    required this.type,
    this.estimatedTime,
    this.estimatedDays,
    this.disabled = false,
    this.isEstimated = false,
    this.allowExpress = false,
    this.details = const {},
  });

  factory DeliveryOption.fromJson(Map<String, dynamic> json) {
    return DeliveryOption(
      id: json['id']?.toString() ?? 'option',
      name: json['name'] ?? 'Livraison',
      price: (json['price'] as num?)?.toDouble() ?? 0.0,
      type: json['type'] ?? 'STORE_DELIVERY',
      estimatedTime: json['estimated_time'],
      estimatedDays: json['estimated_days'] as int?,
      disabled: json['disabled'] == true || json['type'] == 'UNAVAILABLE',
      isEstimated: json['is_estimated'] == true,
      allowExpress: json['allow_express'] == true,
      details: (json['details'] as Map<String, dynamic>?) ?? {},
    );
  }

  bool get isFree => price == 0 && !disabled;
  bool get isUnavailable => disabled || type == 'UNAVAILABLE';

  String get deliveryIcon {
    switch (type) {
      case 'TRANSPORT': return '🚚';
      case 'EXPRESS': return '⚡';
      case 'PICKUP': return '📦';
      case 'MIXED': return '🔀';
      case 'UNAVAILABLE': return '⚠️';
      default: return '🏪';
    }
  }

  String get displayPrice {
    if (isUnavailable) return 'Non disponible';
    if (isFree) return 'GRATUIT';
    return '${price.toStringAsFixed(0)} HTG';
  }
}

class DeliverySelection {
  final String optionId;
  final String name;
  final double price;
  final String type;
  final String urgency;
  final Map<String, dynamic> details;

  DeliverySelection({
    required this.optionId,
    required this.name,
    required this.price,
    required this.type,
    this.urgency = 'normal',
    this.details = const {},
  });

  factory DeliverySelection.fromOption(DeliveryOption opt) {
    return DeliverySelection(
      optionId: opt.id,
      name: opt.name,
      price: opt.price,
      type: opt.type,
      details: opt.details,
    );
  }

  Map<String, dynamic> toShippingInfo() => {
        'price': price,
        'type': type,
        'name': name,
        'urgency': urgency,
        'carrier_fee': (details['carrier_fee'] as num?)?.toDouble() ?? 0.0,
        'store_contribution': (details['store_contribution'] as num?)?.toDouble() ?? 0.0,
        'contribution_pct': (details['contribution_pct'] as num?)?.toDouble() ?? 0.0,
        'carrier_name': details['carrier_name'],
        'covered_by': ((details['carrier_fee'] as num?)?.toDouble() ?? 0) > 0 ? 'CARRIER' : 'CUSTOMER',
      };
}
