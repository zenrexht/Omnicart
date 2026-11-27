import 'package:flutter/material.dart';
import 'package:cached_network_image/cached_network_image.dart';
import 'package:go_router/go_router.dart';
import 'package:url_launcher/url_launcher.dart';
import '../../config/theme.dart';
import '../../models/order.dart';
import '../../services/api_service.dart';
import '../../utils/format.dart';
import '../../widgets/custom_button.dart';
import '../../widgets/loading_shimmer.dart';
import '../../widgets/order_status_badge.dart';

class OrderDetailScreen extends StatefulWidget {
  final String orderId;

  const OrderDetailScreen({super.key, required this.orderId});

  @override
  State<OrderDetailScreen> createState() => _OrderDetailScreenState();
}

class _OrderDetailScreenState extends State<OrderDetailScreen> {
  Order? _order;
  bool _isLoading = true;
  String? _error;
  bool _isConfirming = false;
  bool _isRetryingPayment = false;

  @override
  void initState() {
    super.initState();
    _loadOrder();
  }

  Future<void> _loadOrder() async {
    setState(() {
      _isLoading = true;
      _error = null;
    });
    try {
      final api = await ApiService.getInstance();
      final data = await api.getOrder(widget.orderId);
      if (!mounted) return;
      setState(() {
        _order = Order.fromJson(data);
        _isLoading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = 'Impossible de charger la commande';
        _isLoading = false;
      });
    }
  }

  Future<void> _confirmReceipt() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Confirmer la réception'),
        content: const Text(
            'Confirmez-vous avoir bien reçu votre commande en bon état ?'),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Non'),
          ),
          ElevatedButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Oui, confirmer'),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;

    setState(() => _isConfirming = true);
    try {
      final api = await ApiService.getInstance();
      await api.confirmOrder(widget.orderId);
      await _loadOrder();
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Réception confirmée avec succès !'),
          backgroundColor: AppTheme.secondary,
        ),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Erreur lors de la confirmation'),
          backgroundColor: AppTheme.error,
        ),
      );
    } finally {
      if (mounted) setState(() => _isConfirming = false);
    }
  }

  bool get _isPaymentPending {
    final status = _order?.paymentStatus;
    return status == 'pending' || status == 'awaiting_payment';
  }

  bool get _canRetryPayment {
    final method = _order?.paymentMethod;
    return _isPaymentPending &&
        (method == 'moncash' || (method?.startsWith('crypto') ?? false));
  }

  Future<void> _retryPayment() async {
    final order = _order;
    if (order == null || _isRetryingPayment) return;

    setState(() => _isRetryingPayment = true);
    try {
      final api = await ApiService.getInstance();
      String? url;
      if (order.paymentMethod == 'moncash') {
        final res = await api.initiateMonCash(order.id);
        url = res['payment_url'] as String?;
      } else if (order.paymentMethod?.startsWith('crypto') ?? false) {
        final network = order.paymentMethod == 'crypto_bep20' ? 'BEP20' : 'TRC20';
        final res = await api.initiateCryptoPayment(orderId: order.id, network: network);
        url = res['checkout_url'] as String?;
      }

      if (url != null && url.isNotEmpty) {
        final uri = Uri.tryParse(url);
        if (uri != null) await launchUrl(uri, mode: LaunchMode.externalApplication);
      } else if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Lien de paiement indisponible. Réessayez plus tard.'),
            backgroundColor: AppTheme.error,
          ),
        );
      }
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Paiement indisponible. Réessayez dans quelques instants.'),
          backgroundColor: Colors.orange,
        ),
      );
    } finally {
      if (mounted) setState(() => _isRetryingPayment = false);
    }
  }

  Future<void> _openDispute() async {
    final reasonController = TextEditingController();
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Ouvrir un litige'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Text('Décrivez le problème avec votre commande:'),
            const SizedBox(height: 12),
            TextField(
              controller: reasonController,
              maxLines: 3,
              decoration: const InputDecoration(
                hintText: 'Décrivez votre problème...',
              ),
            ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Annuler'),
          ),
          ElevatedButton(
            onPressed: () => Navigator.pop(context, true),
            style: ElevatedButton.styleFrom(backgroundColor: AppTheme.error),
            child: const Text('Ouvrir le litige'),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;

    try {
      final api = await ApiService.getInstance();
      await api.openDispute(widget.orderId, reasonController.text);
      await _loadOrder();
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Litige ouvert avec succès. Notre équipe vous contactera.'),
          backgroundColor: AppTheme.secondary,
        ),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Erreur lors de l\'ouverture du litige'),
          backgroundColor: AppTheme.error,
        ),
      );
    }
  }

  String _formatPrice(double price) => formatPrice(price);

  String _formatDate(DateTime date) {
    final months = ['jan', 'fév', 'mar', 'avr', 'mai', 'juin', 'juil', 'août', 'sep', 'oct', 'nov', 'déc'];
    return '${date.day} ${months[date.month - 1]} ${date.year} à ${date.hour}h${date.minute.toString().padLeft(2, '0')}';
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.background,
      appBar: AppBar(
        leading: BackButton(onPressed: () => context.pop()),
        title: const Text('Détail commande'),
      ),
      body: _isLoading
          ? const ListShimmer(count: 5, itemHeight: 80)
          : _error != null
              ? ErrorStateWidget(message: _error!, onRetry: _loadOrder)
              : _buildContent(),
    );
  }

  Widget _buildContent() {
    final order = _order!;
    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Order header
          Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(16),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(
                      '#${order.orderNumber}',
                      style: const TextStyle(
                        fontSize: 18,
                        fontWeight: FontWeight.w800,
                        color: AppTheme.primary,
                      ),
                    ),
                    OrderStatusBadge(status: order.status, large: true),
                  ],
                ),
                const SizedBox(height: 8),
                Text(
                  'Passée le ${_formatDate(order.createdAt)}',
                  style: const TextStyle(fontSize: 13, color: AppTheme.textMuted),
                ),
              ],
            ),
          ),
          const SizedBox(height: 12),

          // Status timeline
          Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(16),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('Suivi de commande', style: Theme.of(context).textTheme.titleLarge),
                const SizedBox(height: 16),
                _buildTimeline(order),
              ],
            ),
          ),
          const SizedBox(height: 12),

          // Items
          Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(16),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Articles (${order.items.length})',
                  style: Theme.of(context).textTheme.titleLarge,
                ),
                const SizedBox(height: 12),
                ...order.items.map((item) => _buildOrderItem(item)),
              ],
            ),
          ),
          const SizedBox(height: 12),

          // Shipping address
          if (order.shippingAddress != null)
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(16),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text('Adresse de livraison', style: Theme.of(context).textTheme.titleLarge),
                  const SizedBox(height: 12),
                  Row(
                    children: [
                      const Icon(Icons.location_on_outlined, color: AppTheme.secondary, size: 20),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          [
                            order.shippingAddress!.name,
                            order.shippingAddress!.address,
                            order.shippingAddress!.city,
                            order.shippingAddress!.department,
                          ].where((s) => s != null && s.isNotEmpty).join(', '),
                          style: const TextStyle(fontSize: 14),
                        ),
                      ),
                    ],
                  ),
                  if (order.shippingAddress!.phone != null) ...[
                    const SizedBox(height: 8),
                    Row(
                      children: [
                        const Icon(Icons.phone_outlined, color: AppTheme.secondary, size: 20),
                        const SizedBox(width: 8),
                        Text(order.shippingAddress!.phone!, style: const TextStyle(fontSize: 14)),
                      ],
                    ),
                  ],
                ],
              ),
            ),
          const SizedBox(height: 12),

          // Price summary
          Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(16),
            ),
            child: Column(
              children: [
                _summaryRow('Sous-total', _formatPrice(order.subtotal)),
                const SizedBox(height: 8),
                _summaryRow('Livraison', _formatPrice(order.deliveryFee)),
                const Divider(height: 16),
                _summaryRow('Total', _formatPrice(order.total), bold: true),
              ],
            ),
          ),
          const SizedBox(height: 20),

          // Retry payment banner — pending MonCash/crypto payments
          if (_canRetryPayment) ...[
            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: AppTheme.primary.withValues(alpha: 0.06),
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: AppTheme.primary.withValues(alpha: 0.2)),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      const Icon(Icons.timer_outlined, size: 18, color: AppTheme.primary),
                      const SizedBox(width: 10),
                      Expanded(
                        child: Text(
                          order.paymentMethod == 'moncash'
                              ? 'Paiement MonCash en attente. Si le paiement a échoué ou expiré, relancez-le ci-dessous.'
                              : 'Paiement crypto en attente. Si le paiement a échoué ou expiré, relancez-le ci-dessous.',
                          style: const TextStyle(fontSize: 12, color: AppTheme.primary),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 12),
                  CustomButton(
                    label: _isRetryingPayment ? 'Ouverture…' : 'Relancer le paiement',
                    icon: Icons.refresh_rounded,
                    isLoading: _isRetryingPayment,
                    onPressed: _retryPayment,
                  ),
                ],
              ),
            ),
            const SizedBox(height: 12),
          ],

          // Action buttons
          if (order.status == OrderStatus.shipped ||
              order.status == OrderStatus.delivered) ...[
            if (order.status == OrderStatus.shipped)
              CustomButton(
                label: 'Confirmer la réception',
                icon: Icons.check_circle_outline_rounded,
                isLoading: _isConfirming,
                onPressed: _confirmReceipt,
              ),
            const SizedBox(height: 12),
            if (order.status != OrderStatus.disputed &&
                order.status != OrderStatus.refunded)
              CustomButton(
                label: 'Ouvrir un litige',
                variant: ButtonVariant.danger,
                icon: Icons.report_outlined,
                onPressed: _openDispute,
              ),
          ],
          const SizedBox(height: 32),
        ],
      ),
    );
  }

  Widget _buildTimeline(Order order) {
    final steps = [
      _TimelineStep(
        title: 'Commande passée',
        isCompleted: true,
        date: order.createdAt,
      ),
      _TimelineStep(
        title: 'Confirmée',
        isCompleted: [
          OrderStatus.confirmed,
          OrderStatus.processing,
          OrderStatus.shipped,
          OrderStatus.delivered
        ].contains(order.status),
      ),
      _TimelineStep(
        title: 'En préparation',
        isCompleted: [
          OrderStatus.processing,
          OrderStatus.shipped,
          OrderStatus.delivered
        ].contains(order.status),
      ),
      _TimelineStep(
        title: 'Expédiée',
        isCompleted: [OrderStatus.shipped, OrderStatus.delivered].contains(order.status),
        trackingNumber: order.trackingNumber,
      ),
      _TimelineStep(
        title: 'Livrée',
        isCompleted: order.status == OrderStatus.delivered,
      ),
    ];

    return Column(
      children: List.generate(steps.length, (index) {
        final step = steps[index];
        final isLast = index == steps.length - 1;
        return Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Column(
              children: [
                Container(
                  width: 24,
                  height: 24,
                  decoration: BoxDecoration(
                    color: step.isCompleted ? AppTheme.secondary : const Color(0xFFE5E7EB),
                    shape: BoxShape.circle,
                  ),
                  child: Icon(
                    step.isCompleted ? Icons.check_rounded : Icons.circle_outlined,
                    size: 14,
                    color: step.isCompleted ? Colors.white : AppTheme.textMuted,
                  ),
                ),
                if (!isLast)
                  Container(
                    width: 2,
                    height: 36,
                    color: step.isCompleted ? AppTheme.secondary : const Color(0xFFE5E7EB),
                  ),
              ],
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Padding(
                padding: const EdgeInsets.only(top: 2, bottom: 12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      step.title,
                      style: TextStyle(
                        fontWeight: FontWeight.w600,
                        fontSize: 14,
                        color: step.isCompleted ? AppTheme.onBackground : AppTheme.textMuted,
                      ),
                    ),
                    if (step.date != null)
                      Text(
                        _formatDate(step.date!),
                        style: const TextStyle(fontSize: 11, color: AppTheme.textMuted),
                      ),
                    if (step.trackingNumber != null) ...[
                      const SizedBox(height: 2),
                      Text(
                        'N° suivi: ${step.trackingNumber}',
                        style: const TextStyle(fontSize: 11, color: AppTheme.secondary),
                      ),
                    ],
                  ],
                ),
              ),
            ),
          ],
        );
      }),
    );
  }

  Widget _buildOrderItem(OrderItem item) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Row(
        children: [
          ClipRRect(
            borderRadius: BorderRadius.circular(8),
            child: item.productImage != null
                ? CachedNetworkImage(
                    imageUrl: item.productImage!,
                    width: 64,
                    height: 64,
                    fit: BoxFit.cover,
                    placeholder: (context, url) =>
                        Container(width: 64, height: 64, color: const Color(0xFFF3F4F6)),
                    errorWidget: (context, url, error) =>
                        Container(width: 64, height: 64, color: const Color(0xFFF3F4F6)),
                  )
                : Container(
                    width: 64,
                    height: 64,
                    color: const Color(0xFFF3F4F6),
                    child: const Icon(Icons.shopping_bag_outlined, color: Color(0xFFD1D5DB)),
                  ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  item.productName,
                  style: const TextStyle(fontWeight: FontWeight.w500, fontSize: 14),
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                ),
                Text(
                  'Quantité: ${item.quantity}',
                  style: const TextStyle(fontSize: 12, color: AppTheme.textMuted),
                ),
              ],
            ),
          ),
          Text(
            _formatPrice(item.subtotal),
            style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 14),
          ),
        ],
      ),
    );
  }

  Widget _summaryRow(String label, String value, {bool bold = false}) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      children: [
        Text(
          label,
          style: TextStyle(
            fontWeight: bold ? FontWeight.w700 : FontWeight.w400,
            fontSize: bold ? 16 : 14,
          ),
        ),
        Text(
          value,
          style: TextStyle(
            fontWeight: bold ? FontWeight.w800 : FontWeight.w600,
            fontSize: bold ? 18 : 14,
            color: bold ? AppTheme.primary : AppTheme.onBackground,
          ),
        ),
      ],
    );
  }
}

class _TimelineStep {
  final String title;
  final bool isCompleted;
  final DateTime? date;
  final String? trackingNumber;

  _TimelineStep({
    required this.title,
    required this.isCompleted,
    this.date,
    this.trackingNumber,
  });
}
