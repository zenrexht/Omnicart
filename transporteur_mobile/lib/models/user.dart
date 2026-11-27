class User {
  final String id;
  final String email;
  final String firstName;
  final String lastName;
  final String? phone;
  final String? companyName;
  final String? coverageZone;
  final String? avatarUrl;
  final List<String> roles;
  final String status;
  final bool isOnline;
  final bool isActive;
  final double ratingAvg;
  final int totalDeliveries;
  final double totalEarnings;

  const User({
    required this.id,
    required this.email,
    required this.firstName,
    required this.lastName,
    this.phone,
    this.companyName,
    this.coverageZone,
    this.avatarUrl,
    required this.roles,
    required this.status,
    required this.isOnline,
    required this.isActive,
    required this.ratingAvg,
    required this.totalDeliveries,
    required this.totalEarnings,
  });

  String get fullName => '$firstName $lastName';

  factory User.fromJson(Map<String, dynamic> j) => User(
        id:               j['id'] as String,
        email:            j['email'] as String,
        firstName:        j['first_name'] as String,
        lastName:         j['last_name'] as String,
        phone:            j['phone'] as String?,
        companyName:      j['company_name'] as String?,
        coverageZone:     j['coverage_zone'] as String?,
        avatarUrl:        j['avatar_url'] as String?,
        roles:            List<String>.from(j['roles'] ?? ['livreur']),
        status:           j['status'] as String,
        isOnline:         j['is_online'] as bool? ?? false,
        isActive:         j['is_active'] as bool? ?? false,
        ratingAvg:        (j['rating_avg'] as num?)?.toDouble() ?? 0.0,
        totalDeliveries:  j['total_deliveries'] as int? ?? 0,
        totalEarnings:    (j['total_earnings'] as num?)?.toDouble() ?? 0.0,
      );
}
