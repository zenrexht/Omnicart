import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';
import '../../config/theme.dart';
import '../../providers/auth_provider.dart';
import '../../providers/cart_provider.dart';
import '../../providers/messages_provider.dart';
import '../../providers/notification_provider.dart';
import '../../providers/products_provider.dart';
import '../../widgets/product_card.dart';
import '../../widgets/loading_shimmer.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  final _searchController = TextEditingController();
  final _scrollController = ScrollController();

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      context.read<ProductsProvider>().initialize();
    });
    _scrollController.addListener(_onScroll);
  }

  void _onScroll() {
    if (_scrollController.position.pixels >=
        _scrollController.position.maxScrollExtent - 200) {
      context.read<ProductsProvider>().loadMore();
    }
  }

  @override
  void dispose() {
    _searchController.dispose();
    _scrollController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final authProvider = context.watch<AuthProvider>();
    final productsProvider = context.watch<ProductsProvider>();

    return Scaffold(
      backgroundColor: AppTheme.background,
      body: SafeArea(
        child: RefreshIndicator(
          color: AppTheme.primary,
          onRefresh: () => productsProvider.refresh(),
          child: CustomScrollView(
            controller: _scrollController,
            slivers: [
              // App bar
              SliverAppBar(
                backgroundColor: AppTheme.background,
                floating: true,
                snap: true,
                elevation: 0,
                automaticallyImplyLeading: false,
                title: Row(
                  children: [
                    Container(
                      width: 36,
                      height: 36,
                      decoration: BoxDecoration(
                        color: AppTheme.primary,
                        borderRadius: BorderRadius.circular(10),
                      ),
                      child: const Center(
                        child: Text(
                          'OC',
                          style: TextStyle(
                            fontSize: 13,
                            fontWeight: FontWeight.w800,
                            color: Colors.white,
                          ),
                        ),
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'Bonjour, ${authProvider.user?.fullName.split(' ').first ?? 'Visiteur'} 👋',
                            style: const TextStyle(
                              fontSize: 13,
                              color: AppTheme.textMuted,
                            ),
                          ),
                          const Text(
                            'OmniCart',
                            style: TextStyle(
                              fontSize: 16,
                              fontWeight: FontWeight.w700,
                              color: AppTheme.primary,
                            ),
                          ),
                        ],
                      ),
                    ),
                    _NotificationBell(),
                  ],
                ),
              ),
              // Search bar
              SliverToBoxAdapter(
                child: Padding(
                  padding: const EdgeInsets.fromLTRB(16, 8, 16, 8),
                  child: TextField(
                    controller: _searchController,
                    decoration: InputDecoration(
                      hintText: 'Rechercher des produits...',
                      prefixIcon: const Icon(Icons.search_rounded, color: AppTheme.textMuted),
                      suffixIcon: _searchController.text.isNotEmpty
                          ? IconButton(
                              icon: const Icon(Icons.clear_rounded, color: AppTheme.textMuted),
                              onPressed: () {
                                _searchController.clear();
                                productsProvider.setSearch('');
                              },
                            )
                          : null,
                    ),
                    onChanged: (value) => productsProvider.setSearch(value),
                  ),
                ),
              ),
              // Category chips
              if (productsProvider.categories.isNotEmpty)
                SliverToBoxAdapter(
                  child: SizedBox(
                    height: 44,
                    child: ListView.separated(
                      scrollDirection: Axis.horizontal,
                      padding: const EdgeInsets.symmetric(horizontal: 16),
                      separatorBuilder: (_, __) => const SizedBox(width: 8),
                      itemCount: productsProvider.categories.length + 1,
                      itemBuilder: (context, index) {
                        if (index == 0) {
                          return FilterChip(
                            label: const Text('Tous'),
                            selected: productsProvider.selectedCategoryId == null,
                            onSelected: (_) => productsProvider.setCategory(null),
                            selectedColor: AppTheme.primary,
                            labelStyle: TextStyle(
                              color: productsProvider.selectedCategoryId == null
                                  ? Colors.white
                                  : AppTheme.textMuted,
                              fontSize: 13,
                              fontWeight: FontWeight.w500,
                            ),
                            checkmarkColor: Colors.white,
                          );
                        }
                        final category = productsProvider.categories[index - 1];
                        final isSelected = productsProvider.selectedCategoryId == category.id;
                        return FilterChip(
                          label: Text(category.name),
                          selected: isSelected,
                          onSelected: (_) => productsProvider.setCategory(
                            isSelected ? null : category.id,
                          ),
                          selectedColor: AppTheme.primary,
                          labelStyle: TextStyle(
                            color: isSelected ? Colors.white : AppTheme.textMuted,
                            fontSize: 13,
                            fontWeight: FontWeight.w500,
                          ),
                          checkmarkColor: Colors.white,
                        );
                      },
                    ),
                  ),
                ),
              const SliverToBoxAdapter(child: SizedBox(height: 8)),
              // Section title
              SliverToBoxAdapter(
                child: Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                  child: Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Text(
                        productsProvider.searchQuery.isNotEmpty
                            ? 'Résultats pour "${productsProvider.searchQuery}"'
                            : productsProvider.selectedCategoryId != null
                                ? 'Produits filtrés'
                                : 'Tous les produits',
                        style: Theme.of(context).textTheme.titleLarge,
                      ),
                      if (productsProvider.totalCount > 0)
                        Text(
                          '${productsProvider.totalCount} produits',
                          style: Theme.of(context).textTheme.bodySmall,
                        ),
                    ],
                  ),
                ),
              ),
              // Products
              if (productsProvider.isLoading && productsProvider.products.isEmpty)
                const SliverToBoxAdapter(child: ProductGridShimmer()),
              if (productsProvider.error != null && productsProvider.products.isEmpty)
                SliverFillRemaining(
                  child: ErrorStateWidget(
                    message: productsProvider.error!,
                    onRetry: () => productsProvider.refresh(),
                  ),
                ),
              if (!productsProvider.isLoading && productsProvider.products.isEmpty && productsProvider.error == null)
                const SliverFillRemaining(
                  child: EmptyStateWidget(
                    message: 'Aucun produit trouvé',
                    subMessage: 'Essayez de modifier votre recherche ou votre filtre',
                    icon: Icons.search_off_rounded,
                  ),
                ),
              if (productsProvider.products.isNotEmpty)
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
                        final product = productsProvider.products[index];
                        return ProductCard(
                          product: product,
                          onAddToCart: () async {
                            final success = await context
                                .read<CartProvider>()
                                .addItem(productId: product.id, quantity: 1);
                            if (!context.mounted) return;
                            if (!context.mounted) return;
                            final cartProvider = context.read<CartProvider>();
                            ScaffoldMessenger.of(context).showSnackBar(
                              SnackBar(
                                content: Text(
                                  success
                                      ? '${product.name} ajouté au panier'
                                      : cartProvider.lastErrorMessage ?? 'Erreur lors de l\'ajout au panier',
                                ),
                                backgroundColor: success ? AppTheme.secondary : AppTheme.error,
                                duration: const Duration(seconds: 4),
                              ),
                            );
                          },
                        );
                      },
                      childCount: productsProvider.products.length,
                    ),
                  ),
                ),
              if (productsProvider.isLoading && productsProvider.products.isNotEmpty)
                const SliverToBoxAdapter(
                  child: Padding(
                    padding: EdgeInsets.all(16),
                    child: Center(
                      child: CircularProgressIndicator(color: AppTheme.primary),
                    ),
                  ),
                ),
              const SliverToBoxAdapter(child: SizedBox(height: 16)),
            ],
          ),
        ),
      ),
    );
  }
}

class _NotificationBell extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    final unread = context.watch<NotificationProvider>().unreadCount
        + context.watch<MessagesProvider>().unreadCount;
    return Stack(
      clipBehavior: Clip.none,
      children: [
        IconButton(
          icon: const Icon(Icons.notifications_outlined),
          onPressed: () => context.push('/notifications'),
        ),
        if (unread > 0)
          Positioned(
            right: 6,
            top: 6,
            child: Container(
              width: 16,
              height: 16,
              decoration: BoxDecoration(
                color: AppTheme.error,
                shape: BoxShape.circle,
                border: Border.all(color: Colors.white, width: 1.5),
              ),
              child: Center(
                child: Text(
                  unread > 9 ? '9+' : '$unread',
                  style: const TextStyle(
                    color: Colors.white,
                    fontSize: 8,
                    fontWeight: FontWeight.w800,
                  ),
                ),
              ),
            ),
          ),
      ],
    );
  }
}
