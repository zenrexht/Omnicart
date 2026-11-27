class Address {
  final String id;
  final String label;
  final String recipientName;
  final String street;
  final String city;
  final String department;
  final String country;
  final String phone;
  final String? aptSuite;
  final bool isDefault;
  // GPS coordinates (populated via geocoding when saving)
  final double? lat;
  final double? lng;

  Address({
    required this.id,
    required this.label,
    required this.recipientName,
    required this.street,
    required this.city,
    required this.department,
    this.country = 'Haiti',
    required this.phone,
    this.aptSuite,
    this.isDefault = false,
    this.lat,
    this.lng,
  });

  bool get hasCoordinates => lat != null && lng != null;

  factory Address.fromJson(Map<String, dynamic> json) {
    // Support both our format and web format (coordinates: {lat, lon})
    double? lat;
    double? lng;
    final coords = json['coordinates'];
    if (coords is Map) {
      lat = (coords['lat'] as num?)?.toDouble();
      lng = (coords['lon'] ?? coords['lng'] as num?)?.toDouble();
    } else {
      lat = (json['lat'] as num?)?.toDouble();
      lng = (json['lng'] as num?)?.toDouble();
    }

    return Address(
      id: json['id']?.toString() ?? DateTime.now().millisecondsSinceEpoch.toString(),
      label: json['label'] ?? json['name'] ?? 'Adresse',
      recipientName: json['recipient_name'] ?? json['name'] ?? '',
      street: json['street'] ?? json['address'] ?? '',
      city: json['city'] ?? '',
      department: json['department'] ?? json['region'] ?? 'Ouest',
      country: json['country'] ?? 'Haiti',
      phone: json['phone'] ?? '',
      aptSuite: json['apt_suite'] ?? json['address_details'],
      isDefault: json['is_default'] ?? false,
      lat: lat,
      lng: lng,
    );
  }

  Map<String, dynamic> toJson() => {
        'id': id,
        'label': label,
        'recipient_name': recipientName,
        'street': street,
        'city': city,
        'department': department,
        'country': country,
        'phone': phone,
        if (aptSuite != null) 'apt_suite': aptSuite,
        'is_default': isDefault,
        if (lat != null && lng != null) 'coordinates': {'lat': lat, 'lon': lng},
        if (lat != null) 'lat': lat,
        if (lng != null) 'lng': lng,
      };

  Address copyWith({
    String? id,
    String? label,
    String? recipientName,
    String? street,
    String? city,
    String? department,
    String? country,
    String? phone,
    String? aptSuite,
    bool? isDefault,
    double? lat,
    double? lng,
  }) {
    return Address(
      id: id ?? this.id,
      label: label ?? this.label,
      recipientName: recipientName ?? this.recipientName,
      street: street ?? this.street,
      city: city ?? this.city,
      department: department ?? this.department,
      country: country ?? this.country,
      phone: phone ?? this.phone,
      aptSuite: aptSuite ?? this.aptSuite,
      isDefault: isDefault ?? this.isDefault,
      lat: lat ?? this.lat,
      lng: lng ?? this.lng,
    );
  }

  String get fullAddress {
    final parts = [street, if (aptSuite != null && aptSuite!.isNotEmpty) aptSuite!, city, department, country];
    return parts.join(', ');
  }

  String get geocodeQuery {
    final parts = <String>[];
    if (street.isNotEmpty) parts.add(street);
    if (city.isNotEmpty) parts.add(city);
    if (department.isNotEmpty && department != city) parts.add(department);
    parts.add('Haiti');
    return parts.join(', ');
  }
}
