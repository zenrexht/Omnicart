import 'package:flutter/material.dart';
import 'package:cached_network_image/cached_network_image.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';
import '../../config/theme.dart';
import '../../models/address.dart';
import '../../models/cart.dart';
import '../../models/checkout_data.dart';
import '../../models/delivery_option.dart';
import '../../providers/cart_provider.dart';
import '../../services/api_service.dart';
import '../../utils/format.dart';
import '../../widgets/custom_button.dart';

class OrderPreviewScreen extends StatefulWidget {
  final Address selectedAddress;

  const OrderPreviewScreen({super.key, required this.selectedAddress});

  @override
  State<OrderPreviewScreen> createState() => _OrderPreviewScreenState();
}

class _OrderPreviewScreenState extends State<OrderPreviewScreen> {
  // storeId → list of available options
  final Map<String, List<DeliveryOption>> _options = {};
  // storeId → user-selected option
  final Map<String, DeliveryOption?> _selected = {};
  // storeId → loading state
  final Map<String, bool> _loading = {};
  // storeId → error
  final Map<String, String?> _errors = {};

  Map<String, List<CartItem>> get _groups {
    final Map<String, List<CartItem>> out = {};
    for (final item in context.read<CartProvider>().cart.items) {
      final key = item.storeId ?? '_unknown';
      out.putIfAbsent(key, () => []).add(item);
    }
    return out;
  }

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _calculateAll());
  }

  Future<void> _calculateAll() async {
    final groups = _groups;
    if (groups.isEmpty) return;
    await Future.wait(groups.keys.map((storeId) => _calculateForStore(storeId, groups[storeId]!)));
  }

  Future<void> _calculateForStore(String storeId, List<CartItem> items) async {
    setState(() {
      _loading[storeId] = true;
      _errors[storeId] = null;
    });

    // Use each item's actual allowed delivery type (matches web behaviour)
    final deliveryItems = items.map((item) => {
          'product_id': item.productId,
          'quantity': item.quantity,
          'weight_lb': item.weightLb,
          'selected_mode': item.allowedDeliveryTypes.isNotEmpty
              ? item.allowedDeliveryTypes.first
              : 'STORE_DELIVERY',
        }).toList();

    // Detect transport/express modes (same as web)
    final selectedModes = items
        .map((i) => i.allowedDeliveryTypes.isNotEmpty ? i.allowedDeliveryTypes.first : 'STORE_DELIVERY')
        .toSet();
    final hasTransport = selectedModes.contains('TRANSPORT') || selectedModes.contains('EXPRESS');
    final nonTransportModes =
        selectedModes.where((m) => m != 'TRANSPORT' && m != 'EXPRESS').toSet();

    final addr = widget.selectedAddress;
    final location = {
      'latitude': addr.lat,
      'longitude': addr.lng,
      'address': addr.geocodeQuery,
    };

    try {
      final api = await ApiService.getInstance();

      // If no GPS coordinates, try to geocode first
      if (!addr.hasCoordinates) {
        try {
          final coords = await api.geocodeAddress(addr.geocodeQuery);
          if (coords != null) {
            location['latitude'] = coords.lat;
            location['longitude'] = coords.lng;
          }
        } catch (_) {}
      }

      // Build parallel calls: standard + mixed, plus transport if needed
      final futures = <Future<Map<String, dynamic>>>[
        api.calculateStoreDelivery(storeId: storeId, items: deliveryItems, location: location)
            .catchError((_) => <String, dynamic>{'options': [], 'delivery_fee': 0, 'is_eligible': false}),
        api.calculateMixedDelivery(storeId: storeId, items: deliveryItems, location: location)
            .catchError((_) => <String, dynamic>{'delivery_fee': 0, 'is_eligible': false}),
      ];

      if (hasTransport) {
        final urgency = selectedModes.contains('EXPRESS') ? 'express' : 'normal';
        futures.add(
          api.calculateTransportDelivery(
            storeId: storeId,
            latitude: location['latitude'] as double?,
            longitude: location['longitude'] as double?,
            urgency: urgency,
            items: deliveryItems.map((i) => {'weight_lb': i['weight_lb'] ?? 0.5}).toList(),
          ).catchError((_) => <String, dynamic>{}),
        );
      }

      final results = await Future.wait(futures);
      final stdResult = results[0];
      final mixedResult = results[1];
      final transportResult = results.length > 2 ? results[2] : null;

      List<DeliveryOption> opts = [];

      // If backend says ineligible (no coords or out of range), use its message
      if (stdResult['is_eligible'] == false) {
        final msg = stdResult['message'] as String? ?? 'Livraison non disponible pour cette adresse.';
        final rawOpts = stdResult['options'] as List? ?? [];
        if (rawOpts.isNotEmpty) {
          opts = rawOpts
              .whereType<Map<String, dynamic>>()
              .map((o) => DeliveryOption.fromJson(o))
              .toList();
        } else {
          opts = [
            DeliveryOption(
              id: 'unavailable',
              name: msg,
              price: 999,
              type: 'UNAVAILABLE',
              disabled: true,
            ),
          ];
        }
      } else {
        // Parse standard options
        final rawOptions = stdResult['options'] as List? ?? [];
        opts = rawOptions
            .whereType<Map<String, dynamic>>()
            .map((o) => DeliveryOption.fromJson(o))
            .toList();

        // Inject transport API option when applicable (matches web behaviour)
        if (hasTransport && transportResult != null && transportResult.isNotEmpty) {
          final urgency = selectedModes.contains('EXPRESS') ? 'express' : 'normal';
          final isOutOfRange =
              transportResult['out_of_range'] == true || transportResult['available'] == false;
          final apiPrice = (!isOutOfRange && transportResult['fee'] != null)
              ? (transportResult['fee'] as num).toDouble()
              : null;
          final price = isOutOfRange
              ? 999.0
              : (apiPrice ?? (mixedResult['delivery_fee'] as num?)?.toDouble() ?? 0.0);
          final carrierName = transportResult['carrier_name'] as String? ?? 'Transporteur';

          final transportOpt = DeliveryOption(
            id: 'transport_$urgency',
            name: isOutOfRange
                ? '⚠️ $carrierName — Hors zone'
                : urgency == 'express'
                    ? '⚡ $carrierName Express'
                    : '🚚 $carrierName',
            price: price,
            type: urgency == 'express' ? 'EXPRESS' : 'TRANSPORT',
            estimatedTime: transportResult['delivery_time'] as String?,
            disabled: isOutOfRange,
            isEstimated: !addr.hasCoordinates,
            allowExpress: transportResult['allow_express'] == true && !isOutOfRange,
            details: Map<String, dynamic>.from(transportResult),
          );

          // Insert before existing transport options (or at end)
          final insertIdx =
              opts.indexWhere((o) => o.type == 'TRANSPORT' || o.type == 'EXPRESS');
          if (insertIdx >= 0) {
            opts.insert(insertIdx, transportOpt);
          } else {
            opts.add(transportOpt);
          }
        }

        // Mixed option — same condition as web:
        // needed when multiple non-transport modes, or when combined with transport
        final needsMixed = nonTransportModes.length > 1 ||
            (nonTransportModes.length == 1 && selectedModes.length > 1) ||
            (nonTransportModes.length == 1 &&
                !opts.any((o) => o.type == nonTransportModes.first));

        if (needsMixed) {
          final mixedFee = (mixedResult['delivery_fee'] as num?)?.toDouble() ?? 0.0;
          final mixedOk = mixedResult['is_eligible'] != false && mixedFee < 999;
          if (mixedOk) {
            final breakdown = (mixedResult['breakdown'] as List?)?.join(' • ');
            opts.insert(
              0,
              DeliveryOption(
                id: 'mixed_delivery',
                name: 'Livraison personnalisée',
                price: mixedFee,
                type: 'MIXED',
                estimatedTime: breakdown,
                details: Map<String, dynamic>.from(mixedResult),
              ),
            );
          }
        }

        // Fallback when still empty
        if (opts.isEmpty) {
          final mixedFee = (mixedResult['delivery_fee'] as num?)?.toDouble() ?? 0.0;
          final mixedOk = mixedResult['is_eligible'] != false && mixedFee < 999;
          if (mixedOk) {
            opts = [
              DeliveryOption(
                id: 'mixed_fallback',
                name: 'Livraison standard',
                price: mixedFee,
                type: 'MIXED',
              ),
            ];
          } else {
            opts = [
              DeliveryOption(
                id: 'unavailable',
                name: 'Livraison non disponible pour cette adresse',
                price: 999,
                type: 'UNAVAILABLE',
                disabled: true,
              ),
            ];
          }
        }
      }

      if (mounted) {
        setState(() {
          _options[storeId] = opts;
          final firstAvailable = opts.firstWhere((o) => !o.isUnavailable, orElse: () => opts.first);
          _selected[storeId] = firstAvailable;
          _loading[storeId] = false;
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _options[storeId] = [
            DeliveryOption(
              id: 'error',
              name: 'Erreur de calcul — réessayez',
              price: 0,
              type: 'UNAVAILABLE',
              disabled: true,
            ),
          ];
          _selected[storeId] = _options[storeId]!.first;
          _errors[storeId] = e.toString();
          _loading[storeId] = false;
        });
      }
    }
  }

  double get _shippingTotal {
    return _selected.values.fold(0.0, (sum, opt) => sum + (opt?.price ?? 0));
  }

  bool get _canProceed {
    final groups = _groups;
    return groups.keys.every((sid) {
      final opt = _selected[sid];
      return opt != null && !opt.isUnavailable;
    });
  }

  void _proceed() {
    final cartItems = context.read<CartProvider>().cart.items;
    final subtotal = cartItems.fold<double>(0, (s, i) => s + i.subtotal);
    final shipping = _shippingTotal;

    final shippingByStore = Map.fromEntries(
      _selected.entries
          .where((e) => e.value != null)
          .map((e) => MapEntry(e.key, DeliverySelection.fromOption(e.value!))),
    );

    final data = CheckoutData(
      address: widget.selectedAddress,
      items: cartItems,
      shippingByStore: shippingByStore,
      subtotal: subtotal,
      shippingTotal: shipping,
      total: subtotal + shipping,
    );

    context.push('/checkout', extra: data);
  }

  @override
  Widget build(BuildContext context) {
    final cartProvider = context.watch<CartProvider>();
    final groups = <String, List<CartItem>>{};
    for (final item in cartProvider.cart.items) {
      groups.putIfAbsent(item.storeId ?? '_unknown', () => []).add(item);
    }
    final subtotal = cartProvider.cart.subtotal;

    return Scaffold(
      backgroundColor: const Color(0xFFF5F5F7),
      appBar: AppBar(
        backgroundColor: Colors.white,
        elevation: 0,
        leading: BackButton(onPressed: () => context.pop()),
        title: const Text(
          'Aperçu de la commande',
          style: TextStyle(fontSize: 17, fontWeight: FontWeight.w700),
        ),
      ),
      body: Column(
        children: [
          Expanded(
            child: ListView(
              padding: const EdgeInsets.all(12),
              children: [
                _buildAddressCard(),
                const SizedBox(height: 8),
                ...groups.entries.map((e) => _buildStoreGroup(e.key, e.value)),
                const SizedBox(height: 8),
                _buildSummary(subtotal),
                const SizedBox(height: 8),
              ],
            ),
          ),
          _buildBottomBar(),
        ],
      ),
    );
  }

  Widget _buildAddressCard() {
    final a = widget.selectedAddress;
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(14),
        boxShadow: const [BoxShadow(color: Color(0x08000000), blurRadius: 6, offset: Offset(0, 2))],
      ),
      child: Row(
        children: [
          Container(
            width: 38,
            height: 38,
            decoration: BoxDecoration(
              color: AppTheme.secondary.withOpacity(0.1),
              borderRadius: BorderRadius.circular(10),
            ),
            child: const Icon(Icons.location_on_rounded, color: AppTheme.secondary, size: 20),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Text(
                      a.label,
                      style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13),
                    ),
                    const SizedBox(width: 6),
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                      decoration: BoxDecoration(
                        color: AppTheme.secondary.withOpacity(0.1),
                        borderRadius: BorderRadius.circular(4),
                      ),
                      child: const Text(
                        'Livraison',
                        style: TextStyle(fontSize: 9, color: AppTheme.secondary, fontWeight: FontWeight.w600),
                      ),
                    ),
                  ],
                ),
                Text(
                  '${a.recipientName} · ${a.phone}',
                  style: const TextStyle(fontSize: 12, color: AppTheme.textMuted),
                ),
                Text(
                  a.fullAddress,
                  style: const TextStyle(fontSize: 12, color: AppTheme.textMuted),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                ),
              ],
            ),
          ),
          const Icon(Icons.check_circle_rounded, color: AppTheme.secondary, size: 18),
        ],
      ),
    );
  }

  Widget _buildStoreGroup(String storeId, List<CartItem> items) {
    final storeName = items.first.storeName ?? 'Boutique';
    final isLoading = _loading[storeId] == true;
    final storeOptions = _options[storeId] ?? [];
    final selectedOpt = _selected[storeId];
    final storeSubtotal = items.fold<double>(0, (s, i) => s + i.subtotal);

    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(14),
        boxShadow: const [BoxShadow(color: Color(0x08000000), blurRadius: 6, offset: Offset(0, 2))],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Store header
          Padding(
            padding: const EdgeInsets.fromLTRB(14, 14, 14, 10),
            child: Row(
              children: [
                Container(
                  width: 32,
                  height: 32,
                  decoration: BoxDecoration(
                    color: AppTheme.primary.withOpacity(0.08),
                    borderRadius: BorderRadius.circular(8),
                  ),
                  child: const Icon(Icons.store_outlined, size: 16, color: AppTheme.primary),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: Text(
                    storeName,
                    style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 14),
                  ),
                ),
                Text(
                  formatPrice(storeSubtotal),
                  style: const TextStyle(
                    fontWeight: FontWeight.w700,
                    fontSize: 13,
                    color: AppTheme.primary,
                  ),
                ),
              ],
            ),
          ),
          const Divider(height: 1, color: Color(0xFFF3F4F6)),

          // Items
          ...items.map((item) => _buildItemRow(item)),

          const Divider(height: 1, color: Color(0xFFF3F4F6)),

          // Delivery options
          Padding(
            padding: const EdgeInsets.fromLTRB(14, 12, 14, 14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    const Icon(Icons.local_shipping_outlined, size: 14, color: AppTheme.textMuted),
                    const SizedBox(width: 6),
                    const Text(
                      'MODE DE LIVRAISON',
                      style: TextStyle(
                        fontSize: 10,
                        fontWeight: FontWeight.w700,
                        color: AppTheme.textMuted,
                        letterSpacing: 0.5,
                      ),
                    ),
                    const Spacer(),
                    if (isLoading)
                      const SizedBox(
                        width: 14,
                        height: 14,
                        child: CircularProgressIndicator(strokeWidth: 2, color: AppTheme.primary),
                      ),
                  ],
                ),
                const SizedBox(height: 10),
                if (isLoading)
                  const Center(
                    child: Padding(
                      padding: EdgeInsets.symmetric(vertical: 8),
                      child: Text(
                        'Calcul en cours…',
                        style: TextStyle(fontSize: 12, color: AppTheme.textMuted, fontStyle: FontStyle.italic),
                      ),
                    ),
                  )
                else
                  ...storeOptions.map((opt) => _buildDeliveryOptionTile(storeId, opt, selectedOpt)),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildItemRow(CartItem item) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(14, 10, 14, 4),
      child: Row(
        children: [
          ClipRRect(
            borderRadius: BorderRadius.circular(8),
            child: item.productImage != null
                ? CachedNetworkImage(
                    imageUrl: item.productImage!,
                    width: 52,
                    height: 52,
                    fit: BoxFit.cover,
                    errorWidget: (_, __, ___) => _imagePlaceholder(52),
                  )
                : _imagePlaceholder(52),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  item.productName,
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w500),
                ),
                Text(
                  'Qté: ${item.quantity} × ${formatPrice(item.price)}',
                  style: const TextStyle(fontSize: 11, color: AppTheme.textMuted),
                ),
              ],
            ),
          ),
          Text(
            formatPrice(item.subtotal),
            style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13, color: AppTheme.primary),
          ),
        ],
      ),
    );
  }

  Widget _imagePlaceholder(double size) => Container(
        width: size,
        height: size,
        decoration: BoxDecoration(
          color: const Color(0xFFF3F4F6),
          borderRadius: BorderRadius.circular(8),
        ),
        child: const Icon(Icons.image_outlined, color: Color(0xFFD1D5DB), size: 20),
      );

  Widget _buildDeliveryOptionTile(String storeId, DeliveryOption opt, DeliveryOption? selected) {
    final isSelected = selected?.id == opt.id;
    final isUnavailable = opt.isUnavailable;

    return GestureDetector(
      onTap: isUnavailable ? null : () => setState(() => _selected[storeId] = opt),
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 160),
        margin: const EdgeInsets.only(bottom: 6),
        padding: const EdgeInsets.all(11),
        decoration: BoxDecoration(
          color: isUnavailable
              ? const Color(0xFFFEF2F2)
              : isSelected
                  ? AppTheme.primary.withOpacity(0.05)
                  : const Color(0xFFF9FAFB),
          borderRadius: BorderRadius.circular(10),
          border: Border.all(
            color: isUnavailable
                ? AppTheme.error.withOpacity(0.4)
                : isSelected
                    ? AppTheme.primary
                    : const Color(0xFFE5E7EB),
            width: isSelected ? 1.5 : 1,
          ),
        ),
        child: Row(
          children: [
            // Radio indicator
            Container(
              width: 18,
              height: 18,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                border: Border.all(
                  color: isUnavailable
                      ? AppTheme.error.withOpacity(0.5)
                      : isSelected
                          ? AppTheme.primary
                          : const Color(0xFFD1D5DB),
                  width: isSelected ? 5 : 2,
                ),
                color: isSelected ? AppTheme.primary : Colors.white,
              ),
            ),
            const SizedBox(width: 10),
            // Icon
            Text(opt.deliveryIcon, style: const TextStyle(fontSize: 16)),
            const SizedBox(width: 8),
            // Info
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    opt.name,
                    style: TextStyle(
                      fontSize: 13,
                      fontWeight: FontWeight.w600,
                      color: isUnavailable ? AppTheme.error : AppTheme.onBackground,
                    ),
                  ),
                  if (opt.estimatedTime != null && !isUnavailable)
                    Text(
                      opt.estimatedTime!,
                      style: const TextStyle(fontSize: 11, color: AppTheme.textMuted),
                      maxLines: 2,
                    )
                  else if (opt.estimatedDays != null && !isUnavailable)
                    Text(
                      '${opt.estimatedDays} jour${opt.estimatedDays! > 1 ? 's' : ''}',
                      style: const TextStyle(fontSize: 11, color: AppTheme.textMuted),
                    ),
                  if (opt.isEstimated)
                    const Text(
                      '📍 Estimé · ajoutez une adresse précise pour un tarif exact',
                      style: TextStyle(fontSize: 10, color: Color(0xFFD97706)),
                    ),
                ],
              ),
            ),
            // Price
            Text(
              opt.displayPrice,
              style: TextStyle(
                fontSize: 13,
                fontWeight: FontWeight.w700,
                color: isUnavailable
                    ? AppTheme.error
                    : opt.isFree
                        ? AppTheme.secondary
                        : AppTheme.primary,
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildSummary(double subtotal) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(14),
        boxShadow: const [BoxShadow(color: Color(0x08000000), blurRadius: 6, offset: Offset(0, 2))],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text('Récapitulatif', style: TextStyle(fontSize: 15, fontWeight: FontWeight.w700)),
          const SizedBox(height: 12),
          _summaryRow('Sous-total', formatPrice(subtotal)),
          const SizedBox(height: 8),
          _summaryRow(
            'Frais de livraison',
            _loading.values.any((v) => v == true) ? '…' : formatPrice(_shippingTotal),
          ),
          const SizedBox(height: 8),
          _summaryRow('Taxes', formatPrice(0)),
          const Divider(height: 20),
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              const Text('Total estimé', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 15)),
              Text(
                _loading.values.any((v) => v == true)
                    ? '…'
                    : formatPrice(subtotal + _shippingTotal),
                style: const TextStyle(
                  fontSize: 20,
                  fontWeight: FontWeight.w800,
                  color: AppTheme.primary,
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _summaryRow(String label, String value) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      children: [
        Text(label, style: const TextStyle(fontSize: 13, color: AppTheme.textMuted)),
        Text(value, style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600)),
      ],
    );
  }

  Widget _buildBottomBar() {
    final isCalculating = _loading.values.any((v) => v == true);
    final canGo = _canProceed && !isCalculating;

    return Container(
      padding: const EdgeInsets.fromLTRB(16, 12, 16, 0),
      decoration: BoxDecoration(
        color: Colors.white,
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.06),
            blurRadius: 12,
            offset: const Offset(0, -3),
          ),
        ],
      ),
      child: SafeArea(
        top: false,
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            if (!_canProceed && !isCalculating)
              Container(
                margin: const EdgeInsets.only(bottom: 8),
                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                decoration: BoxDecoration(
                  color: AppTheme.error.withOpacity(0.08),
                  borderRadius: BorderRadius.circular(8),
                  border: Border.all(color: AppTheme.error.withOpacity(0.2)),
                ),
                child: const Row(
                  children: [
                    Icon(Icons.warning_amber_rounded, size: 14, color: AppTheme.error),
                    SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        'Certaines boutiques ne livrent pas à cette adresse.',
                        style: TextStyle(fontSize: 11, color: AppTheme.error),
                      ),
                    ),
                  ],
                ),
              ),
            CustomButton(
              label: isCalculating ? 'Calcul en cours…' : 'Confirmer et payer',
              icon: Icons.arrow_forward_rounded,
              iconTrailing: true,
              isLoading: isCalculating,
              onPressed: canGo ? _proceed : null,
            ),
          ],
        ),
      ),
    );
  }
}
