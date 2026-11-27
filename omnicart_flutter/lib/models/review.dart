class Review {
  final String id;
  final String productId;
  final String userId;
  final String? userName;
  final String? userAvatarUrl;
  final double rating;
  final String? comment;
  final DateTime createdAt;
  final List<String>? images;

  Review({
    required this.id,
    required this.productId,
    required this.userId,
    this.userName,
    this.userAvatarUrl,
    required this.rating,
    this.comment,
    required this.createdAt,
    this.images,
  });

  factory Review.fromJson(Map<String, dynamic> json) {
    final user = json['user'] as Map<String, dynamic>?;
    return Review(
      id: json['id']?.toString() ?? '',
      productId: json['product_id']?.toString() ?? '',
      userId: json['user_id']?.toString() ?? user?['id']?.toString() ?? '',
      userName: user?['full_name'] ?? json['user_name'] ?? json['userName'],
      userAvatarUrl: user?['avatar_url'] ?? json['user_avatar'],
      rating: (json['rating'] ?? 0).toDouble(),
      comment: json['comment'],
      createdAt: DateTime.tryParse(json['created_at'] ?? '') ?? DateTime.now(),
      images: json['images'] != null
          ? List<String>.from(json['images'] as List)
          : null,
    );
  }
}
