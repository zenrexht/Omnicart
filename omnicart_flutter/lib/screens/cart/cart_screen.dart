import 'package:flutter/material.dart';
import 'package:cached_network_image/cached_network_image.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';
import '../../config/theme.dart';
import '../../models/cart.dart';
import '../../providers/cart_provider.dart';
import '../../services/api_service.dart';
import '../../utils/format.dart';
import '../../widgets/custom_button.dart';
import '../../widgets/loading_shimmer.dart';
import '../checkout/address_selection_sheet.dart';

class CartScreen extends StatefulWidget {
  const CartScreen({super.key});

  @override
  State<CartScreen> createState() => _CartScreenState();
}

class _CartScreenState extends State<CartScreen> {
  List<Map<String, dynamic>> _recommendations = [];

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      context.read<CartProvider>().fetchCart();
      _fetchRecommendations();
    });
  }

  Future<void> _fetchRecommendations() async {
    // Capture synchronously before any await
    final cartIds = context.read<CartProvider>().cart.items.map((i) => i.productId).toSet();
    try {
      final api = await ApiService.getInstance();
      final data = await api.getProducts(pageSize: 12);
      final results = (data['results'] as List? ?? [])
          .whereType<Map<String, dynamic>>()
          .where((p) => !cartIds.contains(p['id']?.toString()))
          .take(6)
          .toList();

      if (mounted) setState(() => _recommendations = results);
    } catch (_) {}
  }

  Map<String, List<CartItem>> _groupByStore(List<CartItem> items) {
    final Map<String, List<CartItem>> groups = {};
    for (final item in items) {
      groups.putIfAbsent(item.storeId ?? '_unknown', () => []).add(item);
    }
    return groups;
  }

  Future<void> _removeItem(CartItem item) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Supprimer l\'article'),
        content: Text('Supprimer "${item.productName}" du panier ?'),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, false),
            child: const Text('Annuler'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(ctx, true),
            style: TextButton.styleFrom(foregroundColor: AppTheme.error),
            child: const Text('Supprimer'),
          ),
        ],
      ),
    );
    if (confirmed == true && mounted) {
      await context.read<CartProvider>().removeItem(item.id);
    }
  }

  Future<void> _saveForLater(CartItem item) async {
    await context.read<CartProvider>().saveForLater(item);
    if (mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: const Text('Article enregistré pour plus tard'),
          action: SnackBarAction(
            label: 'Annuler',
            onPressed: () {
              final saved = context.read<CartProvider>().savedForLater
                  .where((s) => s.productId == item.productId)
                  .firstOrNull;
              if (saved != null) {
                context.read<CartProvider>().moveToCart(saved);
              }
            },
          ),
          duration: const Duration(seconds: 4),
        ),
      );
    }
  }

  Future<void> _clearCart() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Vider le panier'),
        content: const Text('Êtes-vous sûr de vouloir vider votre panier ?'),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, false),
            child: const Text('Annuler'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(ctx, true),
            style: TextButton.styleFrom(foregroundColor: AppTheme.error),
            child: const Text('Vider'),
          ),
        ],
      ),
    );
    if (confirmed == true && mounted) {
      await context.read<CartProvider>().clearCart();
    }
  }

  @override
  Widget build(BuildContext context) {
    final cartProvider = context.watch<CartProvider>();

    return Scaffold(
      backgroundColor: const Color(0xFFF5F5F7),
      appBar: AppBar(
        backgroundColor: Colors.white,
        elevation: 0,
        automaticallyImplyLeading: false,
        title: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Votre panier',
              style: TextStyle(fontSize: 20, fontWeight: FontWeight.w700),
            ),
            if (cartProvider.savedCount > 0)
              Text(
                '${cartProvider.savedCount} enregistré${cartProvider.savedCount > 1 ? 's' : ''} pour plus tard',
                style: const TextStyle(fontSize: 11, color: AppTheme.textMuted, fontWeight: FontWeight.w400),
              ),
          ],
        ),
      ),
      body: cartProvider.isLoading
          ? const ListShimmer(count: 3, itemHeight: 120)
          : cartProvider.error != null
              ? ErrorStateWidget(
                  message: cartProvider.error!,
                  onRetry: () => context.read<CartProvider>().fetchCart(),
                )
              : cartProvider.cart.items.isEmpty && cartProvider.savedCount == 0
                  ? EmptyStateWidget(
                      message: 'Votre panier est vide',
                      subMessage: 'Ajoutez des produits pour commencer vos achats',
                      icon: Icons.shopping_cart_outlined,
                      onAction: () => context.go('/home'),
                      actionLabel: 'Continuer les achats',
                    )
                  : _buildCartContent(cartProvider),
    );
  }

  Widget _buildCartContent(CartProvider cartProvider) {
    final groups = _groupByStore(cartProvider.cart.items);

    return Column(
      children: [
        if (cartProvider.cart.items.isNotEmpty)
          Container(
            width: double.infinity,
            color: Colors.white,
            padding: const EdgeInsets.fromLTRB(16, 0, 16, 12),
            child: Text(
              '${cartProvider.cart.itemCount} article${cartProvider.cart.itemCount > 1 ? 's' : ''} dans votre panier',
              style: const TextStyle(fontSize: 13, color: AppTheme.textMuted),
            ),
          ),
        Expanded(
          child: ListView(
            padding: const EdgeInsets.fromLTRB(12, 8, 12, 16),
            children: [
              // ── Cart items grouped by store ────────────────────────────
              ...groups.entries.map(
                (e) => _buildStoreGroup(e.key, e.value, cartProvider),
              ),
              if (cartProvider.cart.items.isNotEmpty) ...[
                const SizedBox(height: 4),
                _buildSummary(cartProvider),
                const SizedBox(height: 4),
                Center(
                  child: TextButton.icon(
                    onPressed: _clearCart,
                    icon: const Icon(Icons.delete_outline_rounded, size: 16, color: AppTheme.error),
                    label: const Text(
                      'Vider le panier',
                      style: TextStyle(color: AppTheme.error, fontSize: 13),
                    ),
                  ),
                ),
              ],

              // ── Saved for later ───────────────────────────────────────
              if (cartProvider.savedCount > 0) ...[
                const SizedBox(height: 8),
                _buildSavedSection(cartProvider),
              ],

              // ── Recommendations ───────────────────────────────────────
              if (_recommendations.isNotEmpty) ...[
                const SizedBox(height: 16),
                _buildRecommendations(),
              ],
              const SizedBox(height: 8),
            ],
          ),
        ),

        // ── Bottom CTA (only when cart has items) ─────────────────────
        if (cartProvider.cart.items.isNotEmpty)
          Container(
            padding: const EdgeInsets.fromLTRB(16, 12, 16, 0),
            decoration: BoxDecoration(
              color: Colors.white,
              boxShadow: [
                BoxShadow(
                  color: Colors.black.withValues(alpha: 0.06),
                  blurRadius: 12,
                  offset: const Offset(0, -3),
                ),
              ],
            ),
            child: SafeArea(
              top: false,
              child: CustomButton(
                label: 'Passer la commande',
                icon: Icons.arrow_forward_rounded,
                iconTrailing: true,
                onPressed: () async {
                  final address = await AddressSelectionSheet.show(context);
                  if (address != null) {
                    if (context.mounted) context.push('/order-preview', extra: address);
                  }
                },
              ),
            ),
          ),
      ],
    );
  }

  // ── Store group ───────────────────────────────────────────────────────────

  Widget _buildStoreGroup(String storeKey, List<CartItem> items, CartProvider cartProvider) {
    final storeName = items.first.storeName ?? 'Boutique';

    return Container(
      margin: const EdgeInsets.only(bottom: 10),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        boxShadow: const [
          BoxShadow(color: Color(0x08000000), blurRadius: 6, offset: Offset(0, 2)),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(14, 14, 14, 10),
            child: Row(
              children: [
                Container(
                  width: 34,
                  height: 34,
                  decoration: BoxDecoration(
                    color: AppTheme.primary.withValues(alpha: 0.08),
                    borderRadius: BorderRadius.circular(9),
                  ),
                  child: const Icon(Icons.store_outlined, size: 18, color: AppTheme.primary),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        storeName,
                        style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 14),
                      ),
                      Text(
                        '${items.length} article${items.length > 1 ? 's' : ''}',
                        style: const TextStyle(fontSize: 11, color: AppTheme.textMuted),
                      ),
                    ],
                  ),
                ),
                const Text(
                  'Frais calculés à l\'étape suivante',
                  style: TextStyle(fontSize: 10, color: AppTheme.secondary),
                ),
              ],
            ),
          ),
          const Divider(height: 1, thickness: 1, color: Color(0xFFF3F4F6)),
          ...items.map((item) => _buildCartItem(item, cartProvider)),
        ],
      ),
    );
  }

  // ── Cart item row ─────────────────────────────────────────────────────────

  Widget _buildCartItem(CartItem item, CartProvider cartProvider) {
    return Padding(
      padding: const EdgeInsets.all(14),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Image
          ClipRRect(
            borderRadius: BorderRadius.circular(10),
            child: item.productImage != null
                ? CachedNetworkImage(
                    imageUrl: item.productImage!,
                    width: 80,
                    height: 80,
                    fit: BoxFit.cover,
                    placeholder: (_, __) => Container(
                      width: 80, height: 80, color: const Color(0xFFF3F4F6),
                    ),
                    errorWidget: (_, __, ___) => Container(
                      width: 80, height: 80, color: const Color(0xFFF3F4F6),
                      child: const Icon(Icons.image_outlined, color: Color(0xFFD1D5DB)),
                    ),
                  )
                : Container(
                    width: 80, height: 80, color: const Color(0xFFF3F4F6),
                    child: const Icon(Icons.shopping_bag_outlined, color: Color(0xFFD1D5DB)),
                  ),
          ),
          const SizedBox(width: 12),
          // Info
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                if (item.storeName != null) ...[
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                    decoration: BoxDecoration(
                      color: AppTheme.primary.withValues(alpha: 0.08),
                      borderRadius: BorderRadius.circular(4),
                    ),
                    child: Text(
                      item.storeName!.toUpperCase(),
                      style: const TextStyle(
                        fontSize: 9, fontWeight: FontWeight.w700,
                        color: AppTheme.primary, letterSpacing: 0.5,
                      ),
                    ),
                  ),
                  const SizedBox(height: 4),
                ],
                Text(
                  item.productName,
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(
                    fontWeight: FontWeight.w600, fontSize: 13, color: AppTheme.onBackground,
                  ),
                ),
                const SizedBox(height: 4),
                // Price line: unit price left, multiplication right
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  crossAxisAlignment: CrossAxisAlignment.baseline,
                  textBaseline: TextBaseline.alphabetic,
                  children: [
                    Text(
                      formatPrice(item.price),
                      style: const TextStyle(
                        fontWeight: FontWeight.w700, fontSize: 15, color: AppTheme.primary,
                      ),
                    ),
                    if (item.quantity > 1)
                      Text(
                        '× ${item.quantity} = ${formatPrice(item.subtotal)}',
                        style: const TextStyle(
                          fontWeight: FontWeight.w500, fontSize: 12, color: AppTheme.textMuted,
                        ),
                      ),
                  ],
                ),
                const SizedBox(height: 2),
                const Row(
                  children: [
                    Icon(Icons.local_shipping_outlined, size: 12, color: AppTheme.textMuted),
                    SizedBox(width: 4),
                    Text(
                      '+ Livraison calculée',
                      style: TextStyle(fontSize: 11, color: AppTheme.textMuted),
                    ),
                  ],
                ),
                const SizedBox(height: 10),
                Row(
                  children: [
                    // Qty controls
                    Container(
                      decoration: BoxDecoration(
                        border: Border.all(color: const Color(0xFFE5E7EB)),
                        borderRadius: BorderRadius.circular(8),
                      ),
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          _qtyBtn(
                            Icons.remove_rounded,
                            () => cartProvider.updateItem(
                              itemId: item.id, quantity: item.quantity - 1,
                            ),
                          ),
                          SizedBox(
                            width: 32,
                            child: Text(
                              '${item.quantity}',
                              textAlign: TextAlign.center,
                              style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 14),
                            ),
                          ),
                          _qtyBtn(
                            Icons.add_rounded,
                            () => cartProvider.updateItem(
                              itemId: item.id, quantity: item.quantity + 1,
                            ),
                            disabled: item.maxStock != null && item.quantity >= item.maxStock!,
                          ),
                        ],
                      ),
                    ),
                    const Spacer(),
                    // Garder + Supprimer on same line, text-only to avoid overflow
                    GestureDetector(
                      onTap: () => _saveForLater(item),
                      child: const Text(
                        'Garder',
                        style: TextStyle(fontSize: 12, color: AppTheme.textMuted),
                      ),
                    ),
                    const SizedBox(width: 16),
                    GestureDetector(
                      onTap: () => _removeItem(item),
                      child: const Text(
                        'Supprimer',
                        style: TextStyle(fontSize: 12, color: AppTheme.error),
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _qtyBtn(IconData icon, VoidCallback onTap, {bool disabled = false}) {
    return GestureDetector(
      onTap: disabled ? null : onTap,
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 7),
        child: Icon(icon, size: 16, color: disabled ? AppTheme.textMuted : AppTheme.primary),
      ),
    );
  }

  // ── Summary card ──────────────────────────────────────────────────────────

  Widget _buildSummary(CartProvider cartProvider) {
    final cart = cartProvider.cart;
    final hasDelivery = cart.deliveryFee != null && cart.deliveryFee! > 0;
    final estimatedTotal = cart.subtotal + cart.taxes;

    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        boxShadow: const [
          BoxShadow(color: Color(0x08000000), blurRadius: 6, offset: Offset(0, 2)),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text('Résumé', style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700)),
          const SizedBox(height: 14),
          _summaryRow(
            'Sous-total (${cart.itemCount} article${cart.itemCount > 1 ? 's' : ''})',
            formatPrice(cart.subtotal),
          ),
          const SizedBox(height: 8),
          _summaryRow('Taxes', formatPrice(cart.taxes)),
          const SizedBox(height: 8),
          _summaryRow(
            'Livraison',
            hasDelivery ? formatPrice(cart.deliveryFee!) : 'Calculée à l\'étape suivante',
            valueItalic: !hasDelivery,
          ),
          const Divider(height: 20),
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              const Text(
                'Total estimé',
                style: TextStyle(fontWeight: FontWeight.w700, fontSize: 15),
              ),
              Text(
                formatPrice(estimatedTotal),
                style: const TextStyle(
                  fontSize: 18, fontWeight: FontWeight.w800, color: AppTheme.primary,
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _summaryRow(String label, String value, {bool valueItalic = false}) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      children: [
        Text(label, style: const TextStyle(fontSize: 13, color: AppTheme.textMuted)),
        Text(
          value,
          style: TextStyle(
            fontSize: 13,
            fontWeight: valueItalic ? FontWeight.w400 : FontWeight.w600,
            fontStyle: valueItalic ? FontStyle.italic : FontStyle.normal,
            color: valueItalic ? AppTheme.textMuted : AppTheme.onBackground,
          ),
        ),
      ],
    );
  }

  // ── Saved for later section ───────────────────────────────────────────────

  Widget _buildSavedSection(CartProvider cartProvider) {
    final saved = cartProvider.savedForLater;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 6),
          child: Row(
            children: [
              const Icon(Icons.bookmark_rounded, size: 16, color: AppTheme.textMuted),
              const SizedBox(width: 8),
              const Text(
                'Enregistrés pour plus tard',
                style: TextStyle(fontSize: 15, fontWeight: FontWeight.w700),
              ),
              const SizedBox(width: 6),
              Text(
                '(${saved.length})',
                style: const TextStyle(fontSize: 13, color: AppTheme.textMuted),
              ),
            ],
          ),
        ),
        ...saved.map((item) => _buildSavedItem(item, cartProvider)),
      ],
    );
  }

  Widget _buildSavedItem(SavedCartItem item, CartProvider cartProvider) {
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: const Color(0xFFE5E7EB)),
        boxShadow: const [
          BoxShadow(color: Color(0x06000000), blurRadius: 4, offset: Offset(0, 1)),
        ],
      ),
      child: Row(
        children: [
          // Image
          ClipRRect(
            borderRadius: BorderRadius.circular(8),
            child: item.productImage != null
                ? CachedNetworkImage(
                    imageUrl: item.productImage!,
                    width: 60,
                    height: 60,
                    fit: BoxFit.cover,
                    errorWidget: (_, __, ___) => Container(
                      width: 60, height: 60, color: const Color(0xFFF3F4F6),
                      child: const Icon(Icons.image_outlined, size: 20, color: Color(0xFFD1D5DB)),
                    ),
                  )
                : Container(
                    width: 60, height: 60, color: const Color(0xFFF3F4F6),
                    child: const Icon(Icons.shopping_bag_outlined, size: 20, color: Color(0xFFD1D5DB)),
                  ),
          ),
          const SizedBox(width: 12),
          // Info
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                if (item.storeName != null)
                  Text(
                    item.storeName!.toUpperCase(),
                    style: const TextStyle(
                      fontSize: 9, fontWeight: FontWeight.w700,
                      color: AppTheme.primary, letterSpacing: 0.5,
                    ),
                  ),
                Text(
                  item.productName,
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13),
                ),
                const SizedBox(height: 2),
                Row(
                  children: [
                    Text(
                      formatPrice(item.price),
                      style: const TextStyle(
                        fontWeight: FontWeight.w700, fontSize: 13, color: AppTheme.primary,
                      ),
                    ),
                    if (item.quantity > 1)
                      Text(
                        ' × ${item.quantity}',
                        style: const TextStyle(fontSize: 12, color: AppTheme.textMuted),
                      ),
                  ],
                ),
              ],
            ),
          ),
          const SizedBox(width: 8),
          // Actions
          Column(
            children: [
              SizedBox(
                height: 32,
                child: ElevatedButton.icon(
                  onPressed: () => cartProvider.moveToCart(item),
                  icon: const Icon(Icons.shopping_cart_rounded, size: 13),
                  label: const Text('Remettre', style: TextStyle(fontSize: 11)),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: AppTheme.primary,
                    foregroundColor: Colors.white,
                    padding: const EdgeInsets.symmetric(horizontal: 10),
                    minimumSize: Size.zero,
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                  ),
                ),
              ),
              const SizedBox(height: 6),
              GestureDetector(
                onTap: () => cartProvider.removeSaved(item.productId),
                child: const Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Icon(Icons.delete_outline_rounded, size: 13, color: AppTheme.error),
                    SizedBox(width: 3),
                    Text('Supprimer', style: TextStyle(fontSize: 11, color: AppTheme.error)),
                  ],
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  // ── Recommendations ───────────────────────────────────────────────────────

  Widget _buildRecommendations() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Padding(
          padding: EdgeInsets.only(left: 4, bottom: 10),
          child: Text(
            'Vous aimerez aussi',
            style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
          ),
        ),
        SizedBox(
          height: 210,
          child: ListView.separated(
            scrollDirection: Axis.horizontal,
            itemCount: _recommendations.length,
            separatorBuilder: (_, __) => const SizedBox(width: 10),
            itemBuilder: (_, i) => _buildRecommendationCard(_recommendations[i]),
          ),
        ),
      ],
    );
  }

  Widget _buildRecommendationCard(Map<String, dynamic> product) {
    final title = product['title'] as String? ?? product['name'] as String? ?? '';
    final price = (product['price'] as num?)?.toDouble() ?? 0;
    final discountPrice = (product['discount_price'] as num?)?.toDouble();
    final displayPrice = (discountPrice != null && discountPrice > 0 && discountPrice < price)
        ? discountPrice
        : price;
    final images = product['images'] as List?;
    String? imageUrl;
    if (images != null && images.isNotEmpty) {
      final first = images.first;
      imageUrl = first is String ? first : (first as Map?)?['url']?.toString();
    }
    if (imageUrl != null && imageUrl.startsWith('/')) {
      imageUrl = 'https://dev.infinity-cycle.com$imageUrl';
    }
    final storeName = (product['store'] as Map?)?['name'] as String?
        ?? product['store_name'] as String?;
    final productId = product['id']?.toString() ?? '';

    return GestureDetector(
      onTap: () => context.push('/product/$productId'),
      child: Container(
        width: 145,
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(14),
          boxShadow: const [
            BoxShadow(color: Color(0x08000000), blurRadius: 6, offset: Offset(0, 2)),
          ],
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Image
            ClipRRect(
              borderRadius: const BorderRadius.vertical(top: Radius.circular(14)),
              child: imageUrl != null
                  ? CachedNetworkImage(
                      imageUrl: imageUrl,
                      height: 110,
                      width: double.infinity,
                      fit: BoxFit.cover,
                      errorWidget: (_, __, ___) => Container(
                        height: 110, color: const Color(0xFFF3F4F6),
                        child: const Icon(Icons.image_outlined, color: Color(0xFFD1D5DB)),
                      ),
                    )
                  : Container(
                      height: 110, color: const Color(0xFFF3F4F6),
                      child: const Icon(Icons.shopping_bag_outlined, color: Color(0xFFD1D5DB)),
                    ),
            ),
            Padding(
              padding: const EdgeInsets.all(10),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  if (storeName != null)
                    Text(
                      storeName.toUpperCase(),
                      style: const TextStyle(
                        fontSize: 8, fontWeight: FontWeight.w700,
                        color: AppTheme.primary, letterSpacing: 0.4,
                      ),
                    ),
                  Text(
                    title,
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600),
                  ),
                  const SizedBox(height: 4),
                  Row(
                    children: [
                      Expanded(
                        child: Text(
                          formatPrice(displayPrice),
                          style: const TextStyle(
                            fontSize: 13, fontWeight: FontWeight.w700, color: AppTheme.primary,
                          ),
                        ),
                      ),
                      if (discountPrice != null && discountPrice < price)
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 1),
                          decoration: BoxDecoration(
                            color: AppTheme.error.withValues(alpha: 0.1),
                            borderRadius: BorderRadius.circular(4),
                          ),
                          child: Text(
                            '-${((1 - discountPrice / price) * 100).round()}%',
                            style: const TextStyle(
                              fontSize: 9, fontWeight: FontWeight.w700, color: AppTheme.error,
                            ),
                          ),
                        ),
                    ],
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}
