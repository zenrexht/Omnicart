class Mission {
  final String id;
  final String? livreurId;
  final String? orderRef;
  final String? storeName;
  final String fromName;
  final String fromAddress;
  final double? fromLat;
  final double? fromLng;
  final String? toName;
  final String toAddress;
  final double? toLat;
  final double? toLng;
  final double? distanceKm;
  final double fee;
  final String urgency;
  final String status;
  final String? notes;
  final Map<String, dynamic>? productInfo;
  final DateTime createdAt;
  final DateTime? acceptedAt;
  final DateTime? pickupAt;
  final DateTime? deliveredAt;

  const Mission({
    required this.id,
    this.livreurId,
    this.orderRef,
    this.storeName,
    required this.fromName,
    required this.fromAddress,
    this.fromLat,
    this.fromLng,
    this.toName,
    required this.toAddress,
    this.toLat,
    this.toLng,
    this.distanceKm,
    required this.fee,
    required this.urgency,
    required this.status,
    this.notes,
    this.productInfo,
    required this.createdAt,
    this.acceptedAt,
    this.pickupAt,
    this.deliveredAt,
  });

  bool get isExpress   => urgency.toLowerCase() == 'express';
  bool get isAvailable => status.toLowerCase() == 'available';

  factory Mission.fromJson(Map<String, dynamic> j) => Mission(
        id:          j['id'] as String,
        livreurId:   j['livreur_id'] as String?,
        orderRef:    j['order_ref'] as String?,
        storeName:   j['store_name'] as String?,
        fromName:    (j['from_name'] ?? '') as String,
        fromAddress: (j['from_address'] ?? '') as String,
        fromLat:     (j['from_lat'] as num?)?.toDouble(),
        fromLng:     (j['from_lng'] as num?)?.toDouble(),
        toName:      j['to_name'] as String?,
        toAddress:   (j['to_address'] ?? '') as String,
        toLat:       (j['to_lat'] as num?)?.toDouble(),
        toLng:       (j['to_lng'] as num?)?.toDouble(),
        distanceKm:  (j['distance_km'] as num?)?.toDouble(),
        fee:         (j['fee'] as num).toDouble(),
        urgency:     (j['urgency'] ?? 'normal') as String,
        status:      (j['status'] ?? 'available') as String,
        notes:       j['notes'] as String?,
        productInfo: j['product_info'] is Map<String, dynamic>
            ? j['product_info'] as Map<String, dynamic>
            : null,
        createdAt:   DateTime.parse(j['created_at'] as String),
        acceptedAt:  j['accepted_at'] != null ? DateTime.parse(j['accepted_at'] as String) : null,
        pickupAt:    j['pickup_at']   != null ? DateTime.parse(j['pickup_at']   as String) : null,
        deliveredAt: j['delivered_at'] != null ? DateTime.parse(j['delivered_at'] as String) : null,
      );
}
