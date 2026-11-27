class Category {
  final String id;
  final String name;
  final String? description;
  final String? imageUrl;
  final String? slug;
  final int? productCount;

  Category({
    required this.id,
    required this.name,
    this.description,
    this.imageUrl,
    this.slug,
    this.productCount,
  });

  factory Category.fromJson(Map<String, dynamic> json) {
    return Category(
      id: json['id']?.toString() ?? '',
      name: json['name'] ?? '',
      description: json['description'],
      imageUrl: json['image_url'] ?? json['imageUrl'],
      slug: json['slug'],
      productCount: json['product_count'] ?? json['productCount'],
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'name': name,
      'description': description,
      'image_url': imageUrl,
      'slug': slug,
      'product_count': productCount,
    };
  }
}
