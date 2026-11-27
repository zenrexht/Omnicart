import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';
import 'package:url_launcher/url_launcher.dart';
import '../../config/theme.dart';
import '../../models/checkout_data.dart';
import '../../providers/auth_provider.dart';
import '../../providers/cart_provider.dart';
import '../../services/api_service.dart';
import '../../utils/format.dart';
import '../../widgets/custom_button.dart';

class CheckoutScreen extends StatefulWidget {
  final CheckoutData data;
  const CheckoutScreen({super.key, required this.data});

  @override
  State<CheckoutScreen> createState() => _CheckoutScreenState();
}

class _CheckoutScreenState extends State<CheckoutScreen> {
  String _paymentMethod = 'moncash';
  // 0 = payment selection, 1 = crypto network confirmation
  int _step = 0;
  bool _isLoading = false;
  Map<String, dynamic>? _cryptoInfo;
  String _cryptoNetwork = 'TRC20';
  String? _pendingOrderId;

  CheckoutData get _data => widget.data;

  @override
  void initState() {
    super.initState();
    _loadCryptoInfo();
  }

  Future<void> _loadCryptoInfo() async {
    try {
      final api = await ApiService.getInstance();
      final info = await api.getCryptoInfo();
      if (mounted) setState(() => _cryptoInfo = info);
    } catch (_) {}
  }

  bool get _cryptoAvailable => _cryptoInfo?['available'] == true;
  double? get _cryptoRate =>
      (_cryptoInfo?['rate_htg_per_usdt'] as num?)?.toDouble();
  double? get _usdtAmount =>
      _cryptoRate != null ? _data.total / _cryptoRate! : null;

  Future<void> _openUrl(String url) async {
    final uri = Uri.tryParse(url);
    if (uri == null) return;
    if (await canLaunchUrl(uri)) {
      await launchUrl(uri, mode: LaunchMode.externalApplication);
    }
  }

  String _parseApiError(dynamic e) {
    final str = e.toString();
    if (str.contains('"detail"')) {
      final start = str.indexOf('"detail"') + 10;
      final end = str.indexOf('"', start);
      if (end > start) return str.substring(start, end);
    }
    return 'Erreur lors de la commande. Réessayez.';
  }

  Future<void> _placeOrder() async {
    setState(() => _isLoading = true);
    final cartProvider = context.read<CartProvider>();
    try {
      final api = await ApiService.getInstance();
      final payload = _data.toOrderPayload(_paymentMethod);
      final result = await api.createOrder(payload);
      final orderId =
          result['id']?.toString() ?? result['order_id']?.toString() ?? '';

      // ── MonCash: open payment portal ──────────────────────────────────
      if (_paymentMethod == 'moncash') {
        bool mcOpened = false;
        if (orderId.isNotEmpty) {
          try {
            final mcRes = await api.initiateMonCash(orderId);
            final url = mcRes['payment_url'] as String?;
            if (url != null && url.isNotEmpty) {
              await _openUrl(url);
              mcOpened = true;
            }
          } catch (e) {
            if (mounted) {
              ScaffoldMessenger.of(context).showSnackBar(
                SnackBar(
                  content: Text(
                    _parseApiError(e) == 'Erreur lors de la commande. Réessayez.'
                        ? 'MonCash indisponible. Votre commande est créée — réessayez le paiement depuis le bouton ci-dessous.'
                        : _parseApiError(e),
                  ),
                  backgroundColor: Colors.orange.shade700,
                  duration: const Duration(seconds: 6),
                ),
              );
            }
          }
        }
        await cartProvider.clearCart();
        if (!mounted) return;
        context.go('/checkout/success?orderId=$orderId&method=moncash&mcOpened=${mcOpened ? '1' : '0'}');
        return;
      }

      // ── Crypto: clear cart at order creation, then go to network selection ──
      if (_paymentMethod == 'crypto') {
        await cartProvider.clearCart();
        if (!mounted) return;
        setState(() {
          _pendingOrderId = orderId;
          _step = 1;
          _isLoading = false;
        });
        return;
      }

      // ── Wallet / Card: direct success ─────────────────────────────────
      await cartProvider.clearCart();
      if (!mounted) return;
      context.go('/checkout/success?orderId=$orderId');
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(_parseApiError(e)),
          backgroundColor: AppTheme.error,
        ),
      );
      setState(() => _isLoading = false);
    }
  }

  Future<void> _confirmCrypto() async {
    if (_pendingOrderId == null) return;
    setState(() => _isLoading = true);
    try {
      final api = await ApiService.getInstance();
      final res = await api.initiateCryptoPayment(
        orderId: _pendingOrderId!,
        network: _cryptoNetwork,
      );
      final url = res['checkout_url'] as String?;
      if (url != null && url.isNotEmpty) await _openUrl(url);
      if (!mounted) return;
      context.go('/checkout/success?orderId=$_pendingOrderId&method=crypto');
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(_parseApiError(e)),
          backgroundColor: AppTheme.error,
        ),
      );
      setState(() => _isLoading = false);
    }
  }

  // ─────────────────────────────────────────────────────────────────────────
  // Build
  // ─────────────────────────────────────────────────────────────────────────

  @override
  Widget build(BuildContext context) {
    final authProvider = context.watch<AuthProvider>();

    return Scaffold(
      backgroundColor: const Color(0xFFF5F5F7),
      appBar: AppBar(
        backgroundColor: Colors.white,
        elevation: 0,
        leading: BackButton(
          onPressed: () {
            if (_step == 1) {
              setState(() {
                _step = 0;
                _isLoading = false;
              });
            } else {
              context.pop();
            }
          },
        ),
        title: Text(
          _step == 1 ? 'Paiement USDT' : 'Paiement',
          style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w700),
        ),
      ),
      body: Stack(
        children: [
          Column(
            children: [
              Expanded(
                child: SingleChildScrollView(
                  padding: const EdgeInsets.all(12),
                  child: _step == 0
                      ? _buildPaymentStep(authProvider)
                      : _buildCryptoStep(),
                ),
              ),
              _buildBottomBar(),
            ],
          ),
          if (_isLoading)
            Container(
              color: Colors.black26,
              child: const Center(
                child: Card(
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.all(Radius.circular(16)),
                  ),
                  child: Padding(
                    padding:
                        EdgeInsets.symmetric(horizontal: 32, vertical: 28),
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        CircularProgressIndicator(color: AppTheme.primary),
                        SizedBox(height: 16),
                        Text(
                          'Traitement en cours…',
                          style: TextStyle(fontWeight: FontWeight.w600),
                        ),
                        SizedBox(height: 4),
                        Text(
                          'Ne fermez pas l\'application',
                          style: TextStyle(
                              fontSize: 12, color: AppTheme.textMuted),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }

  // ── STEP 0: Order summary + payment selection ─────────────────────────────

  Widget _buildPaymentStep(AuthProvider authProvider) {
    return Column(
      children: [
        _buildOrderSummaryCard(),
        const SizedBox(height: 8),
        _buildPaymentCard(authProvider),
        const SizedBox(height: 8),
      ],
    );
  }

  Widget _buildOrderSummaryCard() {
    final a = _data.address;
    final storeCount = _data.shippingByStore.length;
    final itemCount = _data.items.fold(0, (s, i) => s + i.quantity);

    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(14),
        boxShadow: const [
          BoxShadow(color: Color(0x08000000), blurRadius: 6, offset: Offset(0, 2))
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text('Récapitulatif',
              style: TextStyle(fontSize: 15, fontWeight: FontWeight.w700)),
          const SizedBox(height: 14),

          // Shipping address
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Icon(Icons.location_on_outlined,
                  size: 16, color: AppTheme.secondary),
              const SizedBox(width: 8),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(a.label,
                        style: const TextStyle(
                            fontWeight: FontWeight.w600, fontSize: 13)),
                    Text(
                      '${a.recipientName} · ${a.street}, ${a.city}',
                      style: const TextStyle(
                          fontSize: 12, color: AppTheme.textMuted),
                      maxLines: 2,
                    ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 10),

          // Item count
          Row(
            children: [
              const Icon(Icons.shopping_bag_outlined,
                  size: 16, color: AppTheme.textMuted),
              const SizedBox(width: 8),
              Text(
                '$itemCount article${itemCount > 1 ? 's' : ''} · $storeCount boutique${storeCount > 1 ? 's' : ''}',
                style:
                    const TextStyle(fontSize: 12, color: AppTheme.textMuted),
              ),
            ],
          ),
          const SizedBox(height: 10),

          // Delivery per store
          ..._data.shippingByStore.entries.map((e) {
            final storeId = e.key;
            final sel = e.value;
            final storeName = _data.items
                    .firstWhere((i) => i.storeId == storeId,
                        orElse: () => _data.items.first)
                    .storeName ??
                'Boutique';
            return Padding(
              padding: const EdgeInsets.only(bottom: 4),
              child: Row(
                children: [
                  const Icon(Icons.local_shipping_outlined,
                      size: 14, color: AppTheme.textMuted),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Text(
                      '$storeName · ${sel.name}',
                      style: const TextStyle(
                          fontSize: 12, color: AppTheme.textMuted),
                      overflow: TextOverflow.ellipsis,
                    ),
                  ),
                  Text(
                    sel.price == 0 ? 'Gratuit' : formatPrice(sel.price),
                    style: TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.w600,
                      color: sel.price == 0
                          ? AppTheme.secondary
                          : AppTheme.onBackground,
                    ),
                  ),
                ],
              ),
            );
          }),

          const Divider(height: 20),
          _summaryRow('Sous-total', formatPrice(_data.subtotal)),
          const SizedBox(height: 6),
          _summaryRow('Livraison', formatPrice(_data.shippingTotal)),
          const SizedBox(height: 6),
          _summaryRow('Taxes', formatPrice(0)),
          const Divider(height: 16),
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              const Text('Total à payer',
                  style:
                      TextStyle(fontWeight: FontWeight.w700, fontSize: 15)),
              Text(
                formatPrice(_data.total),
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
        Text(label,
            style:
                const TextStyle(fontSize: 13, color: AppTheme.textMuted)),
        Text(value,
            style: const TextStyle(
                fontSize: 13, fontWeight: FontWeight.w600)),
      ],
    );
  }

  Widget _buildPaymentCard(AuthProvider authProvider) {
    final walletBalance = authProvider.user?.walletBalance ?? 0;
    final canUseWallet = walletBalance >= _data.total;

    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(14),
        boxShadow: const [
          BoxShadow(color: Color(0x08000000), blurRadius: 6, offset: Offset(0, 2))
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text('Méthode de paiement',
              style: TextStyle(fontSize: 15, fontWeight: FontWeight.w700)),
          const SizedBox(height: 14),

          // MonCash (recommended)
          _buildPaymentTile(
            value: 'moncash',
            emoji: '📱',
            label: 'MonCash',
            subtitle: 'Paiement mobile Digicel — redirigé vers MonCash',
            badge: 'Recommandé',
            accentColor: AppTheme.primary,
          ),
          const SizedBox(height: 10),

          // USDT Crypto (only if backend says available)
          if (_cryptoAvailable) ...[
            _buildPaymentTile(
              value: 'crypto',
              emoji: '💎',
              label: 'USDT (Crypto)',
              subtitle: _usdtAmount != null
                  ? 'TRC20 / BEP20 — ≈ ${_usdtAmount!.toStringAsFixed(2)} USDT via CoinPayments'
                  : 'TRC20 ou BEP20 — via CoinPayments',
              accentColor: const Color(0xFF2563EB),
            ),
            const SizedBox(height: 10),
          ],

          // Carte Bancaire
          _buildPaymentTile(
            value: 'card',
            emoji: '💳',
            label: 'Carte Bancaire',
            subtitle: 'Visa, Mastercard, etc.',
            accentColor: const Color(0xFF374151),
          ),
          const SizedBox(height: 10),

          // Portefeuille OmniCart
          _buildPaymentTile(
            value: 'wallet',
            emoji: '👛',
            label: 'Portefeuille OmniCart',
            subtitle: 'Solde : ${formatPrice(walletBalance)}',
            disabled: !canUseWallet,
            disabledReason: canUseWallet ? null : 'Solde insuffisant',
            accentColor: const Color(0xFF059669),
          ),
        ],
      ),
    );
  }

  Widget _buildPaymentTile({
    required String value,
    required String emoji,
    required String label,
    required String subtitle,
    String? badge,
    Color accentColor = AppTheme.primary,
    bool disabled = false,
    String? disabledReason,
  }) {
    final isSelected = _paymentMethod == value && !disabled;

    return GestureDetector(
      onTap: disabled ? null : () => setState(() => _paymentMethod = value),
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 180),
        padding: const EdgeInsets.all(14),
        decoration: BoxDecoration(
          color: isSelected
              ? accentColor.withValues(alpha: 0.04)
              : Colors.white,
          borderRadius: BorderRadius.circular(12),
          border: Border.all(
            color: disabled
                ? const Color(0xFFE5E7EB)
                : isSelected
                    ? accentColor
                    : const Color(0xFFE5E7EB),
            width: isSelected ? 2 : 1,
          ),
        ),
        child: Row(
          children: [
            // Emoji icon
            Container(
              width: 44,
              height: 44,
              decoration: BoxDecoration(
                color: disabled
                    ? const Color(0xFFF3F4F6)
                    : isSelected
                        ? accentColor.withValues(alpha: 0.12)
                        : const Color(0xFFF3F4F6),
                borderRadius: BorderRadius.circular(10),
              ),
              alignment: Alignment.center,
              child: Text(emoji, style: const TextStyle(fontSize: 20)),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Flexible(
                        child: Text(
                          label,
                          style: TextStyle(
                            fontWeight: FontWeight.w600,
                            fontSize: 14,
                            color: disabled
                                ? AppTheme.textMuted
                                : AppTheme.onBackground,
                          ),
                        ),
                      ),
                      if (badge != null && isSelected) ...[
                        const SizedBox(width: 6),
                        Container(
                          padding: const EdgeInsets.symmetric(
                              horizontal: 7, vertical: 2),
                          decoration: BoxDecoration(
                            color: accentColor,
                            borderRadius: BorderRadius.circular(20),
                          ),
                          child: Text(
                            badge,
                            style: const TextStyle(
                              fontSize: 10,
                              fontWeight: FontWeight.w600,
                              color: Colors.white,
                            ),
                          ),
                        ),
                      ],
                    ],
                  ),
                  const SizedBox(height: 2),
                  Text(
                    disabledReason ?? subtitle,
                    style: TextStyle(
                      fontSize: 12,
                      color: disabledReason != null
                          ? AppTheme.error
                          : AppTheme.textMuted,
                    ),
                  ),
                ],
              ),
            ),
            Radio<String>(
              value: value,
              groupValue: _paymentMethod,
              onChanged:
                  disabled ? null : (v) => setState(() => _paymentMethod = v!),
              activeColor: accentColor,
            ),
          ],
        ),
      ),
    );
  }

  // ── STEP 1: Crypto network selection ──────────────────────────────────────

  Widget _buildCryptoStep() {
    return Column(
      children: [
        // Amount card (blue)
        Container(
          width: double.infinity,
          padding: const EdgeInsets.all(24),
          decoration: BoxDecoration(
            color: const Color(0xFFEFF6FF),
            borderRadius: BorderRadius.circular(14),
            border: Border.all(color: const Color(0xFFBFDBFE)),
          ),
          child: Column(
            children: [
              const Text(
                'Montant à payer',
                style: TextStyle(fontSize: 13, color: Color(0xFF2563EB)),
              ),
              const SizedBox(height: 10),
              Row(
                mainAxisAlignment: MainAxisAlignment.center,
                crossAxisAlignment: CrossAxisAlignment.baseline,
                textBaseline: TextBaseline.alphabetic,
                children: [
                  Text(
                    _usdtAmount != null
                        ? _usdtAmount!.toStringAsFixed(2)
                        : '—',
                    style: const TextStyle(
                      fontSize: 42,
                      fontWeight: FontWeight.w800,
                      color: Color(0xFF1E3A8A),
                    ),
                  ),
                  const SizedBox(width: 6),
                  const Text(
                    'USDT',
                    style: TextStyle(
                      fontSize: 20,
                      fontWeight: FontWeight.w600,
                      color: Color(0xFF2563EB),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 4),
              Text(
                formatPrice(_data.total),
                style: const TextStyle(
                  fontSize: 14,
                  fontWeight: FontWeight.w600,
                  color: Color(0xFF2563EB),
                ),
              ),
              if (_cryptoRate != null) ...[
                const SizedBox(height: 4),
                Text(
                  'Taux : 1 USDT = ${_cryptoRate!.toStringAsFixed(0)} HTG',
                  style: const TextStyle(
                      fontSize: 11, color: Color(0xFF60A5FA)),
                ),
              ],
            ],
          ),
        ),
        const SizedBox(height: 12),

        // Network selection
        Container(
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.circular(14),
            boxShadow: const [
              BoxShadow(
                  color: Color(0x08000000),
                  blurRadius: 6,
                  offset: Offset(0, 2))
            ],
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text('Réseau de paiement',
                  style: TextStyle(
                      fontSize: 15, fontWeight: FontWeight.w700)),
              const SizedBox(height: 12),
              _buildNetworkTile(
                value: 'TRC20',
                label: 'USDT TRC20 — Tron',
                subtitle: 'Plus répandu, frais réduits',
              ),
              const SizedBox(height: 8),
              _buildNetworkTile(
                value: 'BEP20',
                label: 'USDT BEP20 — BNB Smart Chain',
                subtitle: 'Compatible BSC',
              ),
              const SizedBox(height: 12),
              Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: const Color(0xFFF9FAFB),
                  borderRadius: BorderRadius.circular(10),
                  border: Border.all(color: const Color(0xFFE5E7EB)),
                ),
                child: const Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Icon(Icons.info_outline_rounded,
                        size: 15, color: AppTheme.textMuted),
                    SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        'Vous serez redirigé vers CoinPayments pour finaliser le paiement. La confirmation est automatique après réception des fonds.',
                        style: TextStyle(
                            fontSize: 12, color: AppTheme.textMuted),
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _buildNetworkTile({
    required String value,
    required String label,
    required String subtitle,
  }) {
    final isSelected = _cryptoNetwork == value;
    return GestureDetector(
      onTap: () => setState(() => _cryptoNetwork = value),
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 150),
        padding: const EdgeInsets.all(14),
        decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(10),
          border: Border.all(
            color: isSelected
                ? const Color(0xFF2563EB)
                : const Color(0xFFE5E7EB),
            width: isSelected ? 2 : 1,
          ),
          color: isSelected ? const Color(0xFFEFF6FF) : Colors.white,
        ),
        child: Row(
          children: [
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    label,
                    style: TextStyle(
                      fontWeight: FontWeight.w600,
                      fontSize: 13,
                      color: isSelected
                          ? const Color(0xFF1E3A8A)
                          : AppTheme.onBackground,
                    ),
                  ),
                  const SizedBox(height: 2),
                  Text(subtitle,
                      style: const TextStyle(
                          fontSize: 11, color: AppTheme.textMuted)),
                ],
              ),
            ),
            Radio<String>(
              value: value,
              groupValue: _cryptoNetwork,
              onChanged: (v) => setState(() => _cryptoNetwork = v!),
              activeColor: const Color(0xFF2563EB),
            ),
          ],
        ),
      ),
    );
  }

  // ── Bottom bar ─────────────────────────────────────────────────────────────

  Widget _buildBottomBar() {
    String label;
    IconData icon;

    if (_step == 1) {
      final amountStr = _usdtAmount != null
          ? '${_usdtAmount!.toStringAsFixed(2)} USDT'
          : '';
      label = 'Payer $amountStr via CoinPayments'.trim();
      icon = Icons.open_in_new_rounded;
    } else {
      switch (_paymentMethod) {
        case 'moncash':
          label = 'Payer via MonCash';
          icon = Icons.phone_android_rounded;
          break;
        case 'crypto':
          label = 'Continuer vers la crypto';
          icon = Icons.arrow_forward_rounded;
          break;
        case 'wallet':
          label = 'Payer avec mon portefeuille';
          icon = Icons.account_balance_wallet_outlined;
          break;
        default:
          label = 'Payer ${formatPrice(_data.total)}';
          icon = Icons.check_circle_outline_rounded;
      }
    }

    return Container(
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
          label: label,
          icon: icon,
          iconTrailing: true,
          isLoading: _isLoading,
          onPressed: _isLoading
              ? null
              : _step == 1
                  ? _confirmCrypto
                  : _placeOrder,
        ),
      ),
    );
  }
}
