import 'package:flutter/material.dart';
import 'package:cached_network_image/cached_network_image.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';
import '../../config/theme.dart';
import '../../models/store.dart';
import '../../models/product.dart';
import '../../providers/cart_provider.dart';
import '../../services/api_service.dart';
import '../../widgets/product_card.dart';
import '../../widgets/loading_shimmer.dart';

class SellerStoreScreen extends StatefulWidget {
  final String storeSlug;

  const SellerStoreScreen({super.key, required this.storeSlug});

  @override
  State<SellerStoreScreen> createState() => _SellerStoreScreenState();
}

class _SellerStoreScreenState extends State<SellerStoreScreen> {
  Store? _store;
  List<Product> _products = [];
  bool _isLoading = true;
  bool _isLoadingProducts = false;
  String? _error;
  bool _isFollowing = false;

  @override
  void initState() {
    super.initState();
    _loadStore();
  }

  Future<void> _loadStore() async {
    setState(() {
      _isLoading = true;
      _error = null;
    });
    try {
      final api = await ApiService.getInstance();
      final data = await api.getStore(widget.storeSlug);
      if (!mounted) return;
      setState(() {
        _store = Store.fromJson(data);
        _isFollowing = _store!.isFollowing;
        _isLoading = false;
      });
      _loadProducts();
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = 'Impossible de charger la boutique';
        _isLoading = false;
      });
    }
  }

  Future<void> _loadProducts() async {
    if (_store == null) return;
    setState(() => _isLoadingProducts = true);
    try {
      final api = await ApiService.getInstance();
      final data = await api.getProducts(storeId: _store!.id);
      if (!mounted) return;
      final results = data['results'] as List? ?? [];
      setState(() {
        _products = results.map((e) => Product.fromJson(e as Map<String, dynamic>)).toList();
        _isLoadingProducts = false;
      });
    } catch (_) {
      if (mounted) setState(() => _isLoadingProducts = false);
    }
  }

  Future<void> _toggleFollow() async {
    setState(() => _isFollowing = !_isFollowing);
    // Optimistic update — actual follow API call would go here
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(_isFollowing
            ? 'Vous suivez maintenant ${_store?.name}'
            : 'Vous ne suivez plus ${_store?.name}'),
        backgroundColor: AppTheme.secondary,
        duration: const Duration(seconds: 2),
      ),
    );
  }

  void _showBadgeInfo(
    BuildContext context, {
    required IconData icon,
    required Color color,
    required String title,
    required String description,
  }) {
    showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
        contentPadding: const EdgeInsets.fromLTRB(24, 20, 24, 8),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(icon, color: color, size: 40),
            const SizedBox(height: 12),
            Text(title, style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16), textAlign: TextAlign.center),
            const SizedBox(height: 8),
            Text(description, style: const TextStyle(fontSize: 14, color: Color(0xFF6B7280), height: 1.5), textAlign: TextAlign.center),
          ],
        ),
        actions: [
          TextButton(onPressed: () => Navigator.of(ctx).pop(), child: const Text('OK')),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.background,
      body: _isLoading
          ? const Center(child: CircularProgressIndicator(color: AppTheme.primary))
          : _error != null
              ? ErrorStateWidget(message: _error!, onRetry: _loadStore)
              : _buildContent(),
    );
  }

  Widget _buildContent() {
    final store = _store!;

    return CustomScrollView(
      slivers: [
        // Store banner app bar
        SliverAppBar(
          leading: Container(
            margin: const EdgeInsets.all(8),
            decoration: const BoxDecoration(color: Colors.white, shape: BoxShape.circle),
            child: BackButton(color: AppTheme.primary, onPressed: () => context.pop()),
          ),
          backgroundColor: AppTheme.primary,
          expandedHeight: 200,
          pinned: true,
          flexibleSpace: FlexibleSpaceBar(
            background: store.bannerUrl != null
                ? CachedNetworkImage(
                    imageUrl: store.bannerUrl!,
                    fit: BoxFit.cover,
                    placeholder: (ctx, url) => Container(color: AppTheme.primary),
                    errorWidget: (ctx, url, err) => Container(color: AppTheme.primary),
                  )
                : Container(
                    decoration: const BoxDecoration(
                      gradient: LinearGradient(
                        begin: Alignment.topLeft,
                        end: Alignment.bottomRight,
                        colors: [AppTheme.primary, Color(0xFF2A0060)],
                      ),
                    ),
                  ),
          ),
        ),

        // Store info
        SliverToBoxAdapter(
          child: Container(
            color: Colors.white,
            padding: const EdgeInsets.all(20),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    // Logo
                    Container(
                      width: 72,
                      height: 72,
                      decoration: BoxDecoration(
                        color: Colors.white,
                        borderRadius: BorderRadius.circular(16),
                        border: Border.all(color: AppTheme.divider, width: 2),
                        boxShadow: const [
                          BoxShadow(color: Color(0x14000000), blurRadius: 8),
                        ],
                      ),
                      child: ClipRRect(
                        borderRadius: BorderRadius.circular(14),
                        child: store.logoUrl != null
                            ? CachedNetworkImage(
                                imageUrl: store.logoUrl!,
                                fit: BoxFit.cover,
                                placeholder: (ctx, url) => Container(color: const Color(0xFFF3F4F6)),
                                errorWidget: (ctx, url, err) => const Icon(Icons.store_outlined, color: AppTheme.primary, size: 32),
                              )
                            : const Icon(Icons.store_outlined, color: AppTheme.primary, size: 32),
                      ),
                    ),
                    const SizedBox(width: 16),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            children: [
                              Expanded(
                                child: Text(
                                  store.name,
                                  style: Theme.of(context).textTheme.headlineSmall,
                                ),
                              ),
                              if (store.isVerified)
                                const Icon(Icons.verified_rounded, color: AppTheme.secondary, size: 20),
                              if (store.isOmnicartVisited) ...[
                                const SizedBox(width: 6),
                                GestureDetector(
                                  onTap: () => _showBadgeInfo(
                                    context,
                                    icon: Icons.shield_rounded,
                                    color: const Color(0xFF4F46E5),
                                    title: 'Visité par OmniCart',
                                    description: 'Un membre de l\'équipe OmniCart a visité physiquement cette boutique et confirmé son existence.',
                                  ),
                                  child: const Icon(Icons.shield_rounded, color: Color(0xFF4F46E5), size: 20),
                                ),
                              ],
                              if (store.hasLegalDocs) ...[
                                const SizedBox(width: 6),
                                GestureDetector(
                                  onTap: () => _showBadgeInfo(
                                    context,
                                    icon: Icons.description_rounded,
                                    color: const Color(0xFF16A34A),
                                    title: 'Documents légaux vérifiés',
                                    description: 'Cette boutique a fourni tous ses documents légaux (patente, NIF, etc.) et ils ont été vérifiés par OmniCart.',
                                  ),
                                  child: const Icon(Icons.description_rounded, color: Color(0xFF16A34A), size: 20),
                                ),
                              ],
                            ],
                          ),
                          if (store.location != null) ...[
                            const SizedBox(height: 4),
                            Row(
                              children: [
                                const Icon(Icons.location_on_outlined, size: 14, color: AppTheme.textMuted),
                                const SizedBox(width: 4),
                                Text(store.location!, style: const TextStyle(fontSize: 13, color: AppTheme.textMuted)),
                              ],
                            ),
                          ],
                        ],
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 16),
                // Stats row
                Row(
                  children: [
                    _buildStatChip(Icons.shopping_bag_outlined, '${store.productCount ?? 0}', 'produits'),
                    const SizedBox(width: 16),
                    if (store.rating != null) ...[
                      _buildStatChip(Icons.star_rounded, store.rating!.toStringAsFixed(1), 'note'),
                      const SizedBox(width: 16),
                    ],
                    _buildStatChip(Icons.rate_review_outlined, '${store.reviewCount ?? 0}', 'avis'),
                  ],
                ),
                if (store.description != null && store.description!.isNotEmpty) ...[
                  const SizedBox(height: 12),
                  Text(
                    store.description!,
                    style: const TextStyle(fontSize: 14, color: Color(0xFF4B5563), height: 1.5),
                  ),
                ],
                const SizedBox(height: 16),
                // Action buttons
                Row(
                  children: [
                    Expanded(
                      child: ElevatedButton.icon(
                        onPressed: _toggleFollow,
                        icon: Icon(
                          _isFollowing ? Icons.favorite_rounded : Icons.favorite_border_rounded,
                          size: 18,
                        ),
                        label: Text(_isFollowing ? 'Suivi' : 'Suivre'),
                        style: ElevatedButton.styleFrom(
                          backgroundColor: _isFollowing ? AppTheme.secondary : AppTheme.primary,
                          minimumSize: const Size(0, 44),
                        ),
                      ),
                    ),
                    const SizedBox(width: 12),
                    if (store.ownerId != null)
                      Expanded(
                        child: OutlinedButton.icon(
                          onPressed: () {
                            context.push(
                              '/messages/${store.ownerId}?name=${Uri.encodeComponent(store.name)}',
                            );
                          },
                          icon: const Icon(Icons.chat_outlined, size: 18),
                          label: const Text('Message'),
                          style: OutlinedButton.styleFrom(
                            minimumSize: const Size(0, 44),
                          ),
                        ),
                      ),
                  ],
                ),
              ],
            ),
          ),
        ),

        // Products section header
        SliverToBoxAdapter(
          child: Padding(
            padding: const EdgeInsets.fromLTRB(16, 20, 16, 8),
            child: Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text('Produits', style: Theme.of(context).textTheme.titleLarge),
                Text('${_products.length} articles', style: Theme.of(context).textTheme.bodySmall),
              ],
            ),
          ),
        ),

        // Products grid
        if (_isLoadingProducts)
          const SliverToBoxAdapter(child: ProductGridShimmer(count: 4)),
        if (!_isLoadingProducts && _products.isEmpty)
          const SliverFillRemaining(
            child: EmptyStateWidget(
              message: 'Aucun produit disponible',
              subMessage: 'Cette boutique n\'a pas encore ajouté de produits',
              icon: Icons.shopping_bag_outlined,
            ),
          ),
        if (_products.isNotEmpty)
          SliverPadding(
            padding: const EdgeInsets.all(16),
            sliver: SliverGrid(
              gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
                crossAxisCount: 2,
                childAspectRatio: 0.52,
                crossAxisSpacing: 12,
                mainAxisSpacing: 12,
              ),
              delegate: SliverChildBuilderDelegate(
                (context, index) {
                  final product = _products[index];
                  return ProductCard(
                    product: product,
                    onAddToCart: () async {
                      await context
                          .read<CartProvider>()
                          .addItem(productId: product.id, quantity: 1);
                      if (!context.mounted) return;
                      ScaffoldMessenger.of(context).showSnackBar(
                        SnackBar(
                          content: Text('${product.name} ajouté au panier'),
                          backgroundColor: AppTheme.secondary,
                          duration: const Duration(seconds: 2),
                        ),
                      );
                    },
                  );
                },
                childCount: _products.length,
              ),
            ),
          ),
        const SliverToBoxAdapter(child: SizedBox(height: 32)),
      ],
    );
  }

  Widget _buildStatChip(IconData icon, String value, String label) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
      decoration: BoxDecoration(
        color: const Color(0xFFF8F6FF),
        borderRadius: BorderRadius.circular(10),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 14, color: AppTheme.secondary),
          const SizedBox(width: 4),
          Text(
            value,
            style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13),
          ),
          const SizedBox(width: 4),
          Text(label, style: const TextStyle(fontSize: 12, color: AppTheme.textMuted)),
        ],
      ),
    );
  }
}
