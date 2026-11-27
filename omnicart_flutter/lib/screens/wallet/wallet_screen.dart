import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';
import '../../config/theme.dart';
import '../../models/wallet.dart';
import '../../providers/auth_provider.dart';
import '../../services/api_service.dart';
import '../../widgets/custom_button.dart';
import '../../widgets/loading_shimmer.dart';

class WalletScreen extends StatefulWidget {
  const WalletScreen({super.key});

  @override
  State<WalletScreen> createState() => _WalletScreenState();
}

class _WalletScreenState extends State<WalletScreen> {
  List<WalletTransaction> _transactions = [];
  bool _isLoading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _loadHistory();
  }

  Future<void> _loadHistory() async {
    setState(() {
      _isLoading = true;
      _error = null;
    });
    try {
      final api = await ApiService.getInstance();
      final data = await api.getWalletHistory();
      if (!mounted) return;
      setState(() {
        _transactions = data
            .map((e) => WalletTransaction.fromJson(e as Map<String, dynamic>))
            .toList();
        _isLoading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = 'Impossible de charger l\'historique';
        _isLoading = false;
      });
    }
  }

  String _formatPrice(double price) {
    final formatted = price.abs().toStringAsFixed(0).replaceAllMapped(
          RegExp(r'(\d{1,3})(?=(\d{3})+(?!\d))'),
          (match) => '${match[1]},',
        );
    return '$formatted G';
  }

  String _formatDate(DateTime date) {
    final months = ['jan', 'fév', 'mar', 'avr', 'mai', 'juin', 'juil', 'août', 'sep', 'oct', 'nov', 'déc'];
    return '${date.day} ${months[date.month - 1]} ${date.year}';
  }

  void _showWithdrawDialog() {
    final amountController = TextEditingController();
    final accountController = TextEditingController();
    String method = 'moncash';

    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
      builder: (ctx) {
        return StatefulBuilder(
          builder: (ctx, setModalState) {
            return Padding(
              padding: EdgeInsets.only(
                bottom: MediaQuery.of(ctx).viewInsets.bottom + 20,
                left: 20,
                right: 20,
                top: 20,
              ),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Text('Effectuer un retrait', style: Theme.of(ctx).textTheme.titleLarge),
                      IconButton(
                        icon: const Icon(Icons.close_rounded),
                        onPressed: () => Navigator.pop(ctx),
                      ),
                    ],
                  ),
                  const SizedBox(height: 16),
                  TextFormField(
                    controller: amountController,
                    keyboardType: TextInputType.number,
                    decoration: const InputDecoration(
                      labelText: 'Montant (Gourdes)',
                      prefixIcon: Icon(Icons.attach_money_rounded),
                      suffixText: 'G',
                    ),
                  ),
                  const SizedBox(height: 12),
                  // Method selection
                  Row(
                    children: [
                      Expanded(
                        child: GestureDetector(
                          onTap: () => setModalState(() => method = 'moncash'),
                          child: Container(
                            padding: const EdgeInsets.all(12),
                            decoration: BoxDecoration(
                              border: Border.all(
                                color: method == 'moncash' ? AppTheme.primary : AppTheme.divider,
                                width: method == 'moncash' ? 2 : 1,
                              ),
                              borderRadius: BorderRadius.circular(10),
                            ),
                            child: Row(
                              children: [
                                Radio<String>(
                                  value: 'moncash',
                                  groupValue: method,
                                  onChanged: (v) => setModalState(() => method = v!),
                                  activeColor: AppTheme.primary,
                                ),
                                const Text('MonCash', style: TextStyle(fontWeight: FontWeight.w500)),
                              ],
                            ),
                          ),
                        ),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: GestureDetector(
                          onTap: () => setModalState(() => method = 'bank'),
                          child: Container(
                            padding: const EdgeInsets.all(12),
                            decoration: BoxDecoration(
                              border: Border.all(
                                color: method == 'bank' ? AppTheme.primary : AppTheme.divider,
                                width: method == 'bank' ? 2 : 1,
                              ),
                              borderRadius: BorderRadius.circular(10),
                            ),
                            child: Row(
                              children: [
                                Radio<String>(
                                  value: 'bank',
                                  groupValue: method,
                                  onChanged: (v) => setModalState(() => method = v!),
                                  activeColor: AppTheme.primary,
                                ),
                                const Text('Banque', style: TextStyle(fontWeight: FontWeight.w500)),
                              ],
                            ),
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 12),
                  TextFormField(
                    controller: accountController,
                    decoration: InputDecoration(
                      labelText: method == 'moncash' ? 'Numéro MonCash' : 'Numéro de compte bancaire',
                      prefixIcon: const Icon(Icons.account_circle_outlined),
                    ),
                  ),
                  const SizedBox(height: 20),
                  ElevatedButton(
                    onPressed: () async {
                      final amount = double.tryParse(amountController.text);
                      if (amount == null || amount <= 0) {
                        ScaffoldMessenger.of(ctx).showSnackBar(
                          const SnackBar(content: Text('Montant invalide'), backgroundColor: AppTheme.error),
                        );
                        return;
                      }
                      try {
                        final api = await ApiService.getInstance();
                        await api.withdrawWallet(
                          amount: amount,
                          method: method,
                          accountNumber: accountController.text,
                        );
                        if (ctx.mounted) {
                          Navigator.pop(ctx);
                          ScaffoldMessenger.of(context).showSnackBar(
                            const SnackBar(
                              content: Text('Demande de retrait soumise !'),
                              backgroundColor: AppTheme.secondary,
                            ),
                          );
                          _loadHistory();
                          context.read<AuthProvider>().refreshUser();
                        }
                      } catch (e) {
                        if (ctx.mounted) {
                          ScaffoldMessenger.of(ctx).showSnackBar(
                            const SnackBar(
                              content: Text('Erreur lors du retrait'),
                              backgroundColor: AppTheme.error,
                            ),
                          );
                        }
                      }
                    },
                    style: ElevatedButton.styleFrom(minimumSize: const Size(double.infinity, 52)),
                    child: const Text('Confirmer le retrait'),
                  ),
                ],
              ),
            );
          },
        );
      },
    );
  }

  @override
  Widget build(BuildContext context) {
    final authProvider = context.watch<AuthProvider>();
    final balance = authProvider.user?.walletBalance ?? 0;

    return Scaffold(
      backgroundColor: AppTheme.background,
      appBar: AppBar(
        leading: BackButton(onPressed: () => context.pop()),
        title: const Text('Mon Portefeuille'),
      ),
      body: Column(
        children: [
          // Balance header
          Container(
            width: double.infinity,
            padding: const EdgeInsets.all(24),
            decoration: const BoxDecoration(
              color: AppTheme.secondary,
            ),
            child: Column(
              children: [
                const Text(
                  'Solde disponible',
                  style: TextStyle(color: Colors.white70, fontSize: 14),
                ),
                const SizedBox(height: 8),
                Text(
                  _formatPrice(balance),
                  style: const TextStyle(
                    color: Colors.white,
                    fontSize: 36,
                    fontWeight: FontWeight.w800,
                  ),
                ),
                const SizedBox(height: 20),
                CustomButton(
                  label: 'Effectuer un retrait',
                  icon: Icons.arrow_upward_rounded,
                  variant: ButtonVariant.outlined,
                  onPressed: balance > 0 ? _showWithdrawDialog : null,
                ),
              ],
            ),
          ),

          // Transaction history
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 20, 16, 8),
            child: Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text('Historique des transactions', style: Theme.of(context).textTheme.titleLarge),
                TextButton(
                  onPressed: _loadHistory,
                  child: const Text('Actualiser'),
                ),
              ],
            ),
          ),

          Expanded(
            child: _isLoading
                ? const ListShimmer(count: 5, itemHeight: 72)
                : _error != null
                    ? ErrorStateWidget(message: _error!, onRetry: _loadHistory)
                    : _transactions.isEmpty
                        ? const EmptyStateWidget(
                            message: 'Aucune transaction',
                            subMessage: 'Votre historique apparaîtra ici',
                            icon: Icons.receipt_outlined,
                          )
                        : RefreshIndicator(
                            color: AppTheme.primary,
                            onRefresh: _loadHistory,
                            child: ListView.separated(
                              padding: const EdgeInsets.symmetric(horizontal: 16),
                              separatorBuilder: (_, __) => const Divider(height: 1),
                              itemCount: _transactions.length,
                              itemBuilder: (context, index) =>
                                  _buildTransactionTile(_transactions[index]),
                            ),
                          ),
          ),
        ],
      ),
    );
  }

  Widget _buildTransactionTile(WalletTransaction tx) {
    final isCredit = tx.isCredit;
    return Container(
      padding: const EdgeInsets.symmetric(vertical: 12),
      child: Row(
        children: [
          Container(
            width: 44,
            height: 44,
            decoration: BoxDecoration(
              color: isCredit
                  ? AppTheme.secondary.withOpacity(0.1)
                  : AppTheme.error.withOpacity(0.1),
              borderRadius: BorderRadius.circular(12),
            ),
            child: Icon(
              isCredit ? Icons.arrow_downward_rounded : Icons.arrow_upward_rounded,
              color: isCredit ? AppTheme.secondary : AppTheme.error,
              size: 20,
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  tx.description,
                  style: const TextStyle(fontWeight: FontWeight.w500, fontSize: 14),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                ),
                Text(
                  _formatDate(tx.createdAt),
                  style: const TextStyle(fontSize: 12, color: AppTheme.textMuted),
                ),
              ],
            ),
          ),
          Text(
            '${isCredit ? '+' : '-'}${_formatPrice(tx.amount)}',
            style: TextStyle(
              fontWeight: FontWeight.w700,
              fontSize: 15,
              color: isCredit ? AppTheme.secondary : AppTheme.error,
            ),
          ),
        ],
      ),
    );
  }
}
