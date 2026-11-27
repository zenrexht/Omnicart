class Store {
  final String id;
  final String name;
  final String slug;
  final String? description;
  final String? logoUrl;
  final String? bannerUrl;
  final double? rating;
  final int? reviewCount;
  final int? productCount;
  final bool isVerified;
  final bool isOmnicartVisited;
  final bool hasLegalDocs;
  final String? ownerId;
  final String? ownerName;
  final String? location;
  final bool isFollowing;

  Store({
    required this.id,
    required this.name,
    required this.slug,
    this.description,
    this.logoUrl,
    this.bannerUrl,
    this.rating,
    this.reviewCount,
    this.productCount,
    required this.isVerified,
    this.isOmnicartVisited = false,
    this.hasLegalDocs = false,
    this.ownerId,
    this.ownerName,
    this.location,
    this.isFollowing = false,
  });

  factory Store.fromJson(Map<String, dynamic> json) {
    return Store(
      id: json['id']?.toString() ?? '',
      name: json['name'] ?? '',
      slug: json['slug'] ?? '',
      description: json['description'],
      logoUrl: json['logo_url'] ?? json['logoUrl'],
      bannerUrl: json['banner_url'] ?? json['bannerUrl'],
      rating: (json['rating'] ?? 0).toDouble(),
      reviewCount: json['review_count'] ?? json['reviewCount'] ?? 0,
      productCount: json['product_count'] ?? json['productCount'] ?? 0,
      isVerified: json['is_verified'] ?? json['isVerified'] ?? false,
      isOmnicartVisited: json['is_omnicart_visited'] ?? false,
      hasLegalDocs: json['has_legal_docs'] ?? false,
      ownerId: json['owner_id']?.toString() ?? json['ownerId']?.toString(),
      ownerName: json['owner_name'] ?? json['ownerName'],
      location: json['location'],
      isFollowing: json['is_following'] ?? json['isFollowing'] ?? false,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'name': name,
      'slug': slug,
      'description': description,
      'logo_url': logoUrl,
      'banner_url': bannerUrl,
      'rating': rating,
      'review_count': reviewCount,
      'product_count': productCount,
      'is_verified': isVerified,
      'is_omnicart_visited': isOmnicartVisited,
      'has_legal_docs': hasLegalDocs,
      'owner_id': ownerId,
      'owner_name': ownerName,
      'location': location,
      'is_following': isFollowing,
    };
  }

  Store copyWith({bool? isFollowing}) {
    return Store(
      id: id,
      name: name,
      slug: slug,
      description: description,
      logoUrl: logoUrl,
      bannerUrl: bannerUrl,
      rating: rating,
      reviewCount: reviewCount,
      productCount: productCount,
      isVerified: isVerified,
      isOmnicartVisited: isOmnicartVisited,
      hasLegalDocs: hasLegalDocs,
      ownerId: ownerId,
      ownerName: ownerName,
      location: location,
      isFollowing: isFollowing ?? this.isFollowing,
    );
  }
}
