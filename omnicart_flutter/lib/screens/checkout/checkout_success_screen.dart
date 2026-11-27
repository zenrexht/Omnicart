import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:url_launcher/url_launcher.dart';
import '../../config/theme.dart';
import '../../services/api_service.dart';
import '../../widgets/custom_button.dart';

class CheckoutSuccessScreen extends StatefulWidget {
  final String orderId;
  final String paymentMethod;
  final bool mcOpened;

  const CheckoutSuccessScreen({
    super.key,
    required this.orderId,
    this.paymentMethod = '',
    this.mcOpened = true,
  });

  @override
  State<CheckoutSuccessScreen> createState() => _CheckoutSuccessScreenState();
}

class _CheckoutSuccessScreenState extends State<CheckoutSuccessScreen>
    with SingleTickerProviderStateMixin {
  late AnimationController _controller;
  late Animation<double> _scaleAnimation;
  late Animation<double> _fadeAnimation;
  bool _mcRetrying = false;

  bool get _isPendingExternal =>
      widget.paymentMethod == 'moncash' || widget.paymentMethod == 'crypto';

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 800),
    );
    _scaleAnimation = Tween<double>(begin: 0.0, end: 1.0).animate(
      CurvedAnimation(parent: _controller, curve: Curves.elasticOut),
    );
    _fadeAnimation = Tween<double>(begin: 0.0, end: 1.0).animate(
      CurvedAnimation(parent: _controller, curve: Curves.easeIn),
    );
    _controller.forward();
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  // ── Method-specific configs ───────────────────────────────────────────────

  Color get _iconBgColor {
    switch (widget.paymentMethod) {
      case 'moncash':
        return AppTheme.primary.withValues(alpha: 0.1);
      case 'crypto':
        return const Color(0xFF2563EB).withValues(alpha: 0.1);
      default:
        return AppTheme.secondary.withValues(alpha: 0.1);
    }
  }

  Color get _iconColor {
    switch (widget.paymentMethod) {
      case 'moncash':
        return AppTheme.primary;
      case 'crypto':
        return const Color(0xFF2563EB);
      default:
        return AppTheme.secondary;
    }
  }

  IconData get _icon {
    switch (widget.paymentMethod) {
      case 'moncash':
        return Icons.phone_android_rounded;
      case 'crypto':
        return Icons.currency_bitcoin_rounded;
      default:
        return Icons.check_circle_rounded;
    }
  }

  String get _title {
    switch (widget.paymentMethod) {
      case 'moncash':
        return 'Finalisez sur MonCash';
      case 'crypto':
        return 'Finalisez sur CoinPayments';
      default:
        return 'Commande confirmée !';
    }
  }

  String get _subtitle {
    switch (widget.paymentMethod) {
      case 'moncash':
        return 'Votre commande est créée. Finalisez le paiement dans l\'onglet MonCash ouvert. Elle sera confirmée automatiquement après réception.';
      case 'crypto':
        return 'Votre commande est créée. Finalisez le paiement USDT sur CoinPayments. La confirmation est automatique après réception des fonds.';
      default:
        return 'Votre commande a été passée avec succès. Vous recevrez une confirmation par email.';
    }
  }

  Future<void> _retryMonCash() async {
    if (widget.orderId.isEmpty) return;
    setState(() => _mcRetrying = true);
    try {
      final api = await ApiService.getInstance();
      final mcRes = await api.initiateMonCash(widget.orderId);
      final url = mcRes['payment_url'] as String?;
      if (url != null && url.isNotEmpty) {
        final uri = Uri.tryParse(url);
        if (uri != null) await launchUrl(uri, mode: LaunchMode.externalApplication);
      }
    } catch (_) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('MonCash indisponible. Réessayez dans quelques secondes.'),
            backgroundColor: Colors.orange,
          ),
        );
      }
    } finally {
      if (mounted) setState(() => _mcRetrying = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.background,
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              const SizedBox(height: 32),
              ScaleTransition(
                scale: _scaleAnimation,
                child: Container(
                  width: 120,
                  height: 120,
                  decoration: BoxDecoration(
                    color: _iconBgColor,
                    shape: BoxShape.circle,
                  ),
                  child: Icon(_icon, size: 64, color: _iconColor),
                ),
              ),
              const SizedBox(height: 32),
              FadeTransition(
                opacity: _fadeAnimation,
                child: Column(
                  children: [
                    Text(
                      _title,
                      style: Theme.of(context).textTheme.displaySmall,
                      textAlign: TextAlign.center,
                    ),
                    const SizedBox(height: 12),
                    Text(
                      _subtitle,
                      style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                            color: AppTheme.textMuted,
                          ),
                      textAlign: TextAlign.center,
                    ),

                    // Order ID badge
                    if (widget.orderId.isNotEmpty) ...[
                      const SizedBox(height: 24),
                      Container(
                        padding: const EdgeInsets.symmetric(
                            horizontal: 20, vertical: 12),
                        decoration: BoxDecoration(
                          color: _iconColor.withValues(alpha: 0.05),
                          borderRadius: BorderRadius.circular(12),
                          border: Border.all(
                              color: _iconColor.withValues(alpha: 0.2)),
                        ),
                        child: Column(
                          children: [
                            const Text(
                              'Numéro de commande',
                              style: TextStyle(
                                  fontSize: 12, color: AppTheme.textMuted),
                            ),
                            const SizedBox(height: 4),
                            Text(
                              '#${widget.orderId.toUpperCase()}',
                              style: TextStyle(
                                fontSize: 18,
                                fontWeight: FontWeight.w800,
                                color: _iconColor,
                                letterSpacing: 1,
                              ),
                            ),
                          ],
                        ),
                      ),
                    ],

                    // Pending payment banner for redirect methods
                    if (_isPendingExternal) ...[
                      const SizedBox(height: 16),
                      Container(
                        padding: const EdgeInsets.all(14),
                        decoration: BoxDecoration(
                          color: _iconColor.withValues(alpha: 0.06),
                          borderRadius: BorderRadius.circular(12),
                          border: Border.all(
                              color: _iconColor.withValues(alpha: 0.2)),
                        ),
                        child: Row(
                          children: [
                            Icon(Icons.timer_outlined,
                                size: 18, color: _iconColor),
                            const SizedBox(width: 10),
                            Expanded(
                              child: Text(
                                widget.paymentMethod == 'moncash'
                                    ? 'Paiement en attente — terminez sur MonCash et revenez suivre votre commande ici.'
                                    : 'Paiement en attente — envoyez les USDT sur CoinPayments pour confirmer la commande.',
                                style: TextStyle(
                                    fontSize: 12, color: _iconColor),
                              ),
                            ),
                          ],
                        ),
                      ),
                      // Show retry button if MonCash portal wasn't opened
                      if (widget.paymentMethod == 'moncash' && !widget.mcOpened) ...[
                        const SizedBox(height: 12),
                        SizedBox(
                          width: double.infinity,
                          child: ElevatedButton.icon(
                            onPressed: _mcRetrying ? null : _retryMonCash,
                            icon: _mcRetrying
                                ? const SizedBox(
                                    width: 16,
                                    height: 16,
                                    child: CircularProgressIndicator(
                                      strokeWidth: 2,
                                      color: Colors.white,
                                    ),
                                  )
                                : const Icon(Icons.phone_android_rounded, size: 18),
                            label: Text(
                              _mcRetrying ? 'Ouverture…' : 'Ouvrir MonCash',
                            ),
                            style: ElevatedButton.styleFrom(
                              backgroundColor: AppTheme.primary,
                              foregroundColor: Colors.white,
                              padding: const EdgeInsets.symmetric(vertical: 14),
                              shape: RoundedRectangleBorder(
                                borderRadius: BorderRadius.circular(12),
                              ),
                            ),
                          ),
                        ),
                      ],
                    ],

                    const SizedBox(height: 32),

                    // Next steps (only for confirmed payments)
                    if (!_isPendingExternal) ...[
                      _buildInfoStep(
                        icon: Icons.inventory_2_outlined,
                        title: 'En cours de traitement',
                        subtitle: 'Le vendeur prépare votre commande',
                      ),
                      const SizedBox(height: 12),
                      _buildInfoStep(
                        icon: Icons.local_shipping_outlined,
                        title: 'Livraison',
                        subtitle:
                            'Votre commande sera livrée selon le délai sélectionné',
                      ),
                      const SizedBox(height: 12),
                      _buildInfoStep(
                        icon: Icons.notifications_outlined,
                        title: 'Notifications',
                        subtitle:
                            'Vous serez notifié à chaque étape de votre livraison',
                      ),
                      const SizedBox(height: 32),
                    ],

                    if (widget.orderId.isNotEmpty)
                      CustomButton(
                        label: 'Suivre ma commande',
                        icon: Icons.track_changes_rounded,
                        onPressed: () =>
                            context.go('/orders/${widget.orderId}'),
                      ),
                    const SizedBox(height: 12),
                    CustomButton(
                      label: 'Continuer les achats',
                      variant: ButtonVariant.outlined,
                      onPressed: () => context.go('/home'),
                    ),
                    const SizedBox(height: 24),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildInfoStep({
    required IconData icon,
    required String title,
    required String subtitle,
  }) {
    return Row(
      children: [
        Container(
          width: 40,
          height: 40,
          decoration: BoxDecoration(
            color: AppTheme.secondary.withValues(alpha: 0.1),
            borderRadius: BorderRadius.circular(10),
          ),
          child: Icon(icon, color: AppTheme.secondary, size: 20),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(title,
                  style: const TextStyle(
                      fontWeight: FontWeight.w600, fontSize: 14)),
              Text(subtitle,
                  style: const TextStyle(
                      fontSize: 12, color: AppTheme.textMuted)),
            ],
          ),
        ),
      ],
    );
  }
}
