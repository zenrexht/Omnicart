import 'address.dart';

class User {
  final String id;
  final String email;
  final String fullName;
  final String? phone;
  final String? avatarUrl;
  final bool isEmailVerified;
  final String role;
  final double walletBalance;
  final DateTime? createdAt;
  final List<Address> savedAddresses;

  User({
    required this.id,
    required this.email,
    required this.fullName,
    this.phone,
    this.avatarUrl,
    required this.isEmailVerified,
    required this.role,
    required this.walletBalance,
    this.createdAt,
    this.savedAddresses = const [],
  });

  factory User.fromJson(Map<String, dynamic> json) {
    final rawAddresses = json['saved_addresses'];
    final addresses = (rawAddresses is List)
        ? rawAddresses
            .whereType<Map<String, dynamic>>()
            .map((a) => Address.fromJson(a))
            .toList()
        : <Address>[];
    return User(
      id: json['id']?.toString() ?? '',
      email: json['email'] ?? '',
      fullName: json['full_name'] ?? json['fullName'] ?? '',
      phone: json['phone'],
      avatarUrl: json['avatar_url'] ?? json['avatarUrl'],
      isEmailVerified: json['is_email_verified'] ?? json['isEmailVerified'] ?? false,
      role: json['role'] ?? 'customer',
      walletBalance: (json['wallet_balance'] ?? json['walletBalance'] ?? 0).toDouble(),
      createdAt: json['created_at'] != null
          ? DateTime.tryParse(json['created_at'])
          : null,
      savedAddresses: addresses,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'email': email,
      'full_name': fullName,
      'phone': phone,
      'avatar_url': avatarUrl,
      'is_email_verified': isEmailVerified,
      'role': role,
      'wallet_balance': walletBalance,
      'created_at': createdAt?.toIso8601String(),
      'saved_addresses': savedAddresses.map((a) => a.toJson()).toList(),
    };
  }

  User copyWith({
    String? id,
    String? email,
    String? fullName,
    String? phone,
    String? avatarUrl,
    bool? isEmailVerified,
    String? role,
    double? walletBalance,
    DateTime? createdAt,
    List<Address>? savedAddresses,
  }) {
    return User(
      id: id ?? this.id,
      email: email ?? this.email,
      fullName: fullName ?? this.fullName,
      phone: phone ?? this.phone,
      avatarUrl: avatarUrl ?? this.avatarUrl,
      isEmailVerified: isEmailVerified ?? this.isEmailVerified,
      role: role ?? this.role,
      walletBalance: walletBalance ?? this.walletBalance,
      createdAt: createdAt ?? this.createdAt,
      savedAddresses: savedAddresses ?? this.savedAddresses,
    );
  }
}
