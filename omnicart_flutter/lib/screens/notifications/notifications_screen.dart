import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';
import '../../config/theme.dart';
import '../../providers/notification_provider.dart';
import '../../widgets/loading_shimmer.dart';

class NotificationsScreen extends StatefulWidget {
  const NotificationsScreen({super.key});

  @override
  State<NotificationsScreen> createState() => _NotificationsScreenState();
}

class _NotificationsScreenState extends State<NotificationsScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      context.read<NotificationProvider>().initialize();
    });
  }

  String _formatTime(DateTime date) {
    final now = DateTime.now();
    final diff = now.difference(date);
    if (diff.inMinutes < 1) return 'À l\'instant';
    if (diff.inHours < 1) return 'Il y a ${diff.inMinutes} min';
    if (diff.inDays < 1) return 'Il y a ${diff.inHours}h';
    if (diff.inDays < 7) return 'Il y a ${diff.inDays} jour${diff.inDays > 1 ? 's' : ''}';
    return '${date.day}/${date.month}/${date.year}';
  }

  (IconData, Color) _iconForType(AppNotification n) {
    switch (n.iconType ?? n.type) {
      case 'message':
        return (Icons.chat_rounded, AppTheme.accent);
      case 'order_confirmed':
        return (Icons.check_circle_outline_rounded, AppTheme.secondary);
      case 'order_shipped':
        return (Icons.local_shipping_outlined, const Color(0xFF3F51B5));
      case 'order_delivered':
        return (Icons.inventory_2_outlined, AppTheme.secondary);
      case 'order':
        return (Icons.receipt_long_outlined, AppTheme.primary);
      default:
        return (Icons.notifications_outlined, AppTheme.primary);
    }
  }

  void _onTap(AppNotification n, NotificationProvider provider) {
    provider.markRead(n.id);
    if (n.type == 'order' && n.referenceId != null) {
      context.push('/orders/${n.referenceId}');
    } else if (n.type == 'message' && n.referenceId != null) {
      context.go('/messages/${n.referenceId}?name=${Uri.encodeComponent(n.title)}');
    }
  }

  @override
  Widget build(BuildContext context) {
    final provider = context.watch<NotificationProvider>();

    return Scaffold(
      backgroundColor: AppTheme.background,
      appBar: AppBar(
        leading: BackButton(onPressed: () => context.pop()),
        title: Row(
          children: [
            const Text('Notifications'),
            if (provider.unreadCount > 0) ...[
              const SizedBox(width: 8),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                decoration: BoxDecoration(
                  color: AppTheme.error,
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Text(
                  '${provider.unreadCount}',
                  style: const TextStyle(
                    color: Colors.white, fontSize: 12, fontWeight: FontWeight.w700,
                  ),
                ),
              ),
            ],
          ],
        ),
        actions: [
          if (provider.unreadCount > 0)
            TextButton(
              onPressed: () => provider.markAllRead(),
              child: const Text('Tout lire'),
            ),
          if (provider.notifications.isNotEmpty)
            IconButton(
              icon: const Icon(Icons.delete_sweep_outlined, size: 22),
              tooltip: 'Tout effacer',
              onPressed: () async {
                final ok = await showDialog<bool>(
                  context: context,
                  builder: (ctx) => AlertDialog(
                    title: const Text('Effacer les notifications'),
                    content: const Text('Supprimer toutes les notifications ?'),
                    actions: [
                      TextButton(
                        onPressed: () => Navigator.pop(ctx, false),
                        child: const Text('Annuler'),
                      ),
                      TextButton(
                        onPressed: () => Navigator.pop(ctx, true),
                        style: TextButton.styleFrom(foregroundColor: AppTheme.error),
                        child: const Text('Effacer'),
                      ),
                    ],
                  ),
                );
                if (ok == true && context.mounted) provider.clearAll();
              },
            ),
        ],
      ),
      body: provider.notifications.isEmpty
          ? const EmptyStateWidget(
              message: 'Aucune notification',
              subMessage: 'Vos messages et mises à jour de commandes apparaîtront ici',
              icon: Icons.notifications_none_outlined,
            )
          : ListView.separated(
              padding: const EdgeInsets.symmetric(vertical: 8),
              separatorBuilder: (_, __) => const Divider(height: 1),
              itemCount: provider.notifications.length,
              itemBuilder: (_, i) => _buildTile(provider.notifications[i], provider),
            ),
    );
  }

  Widget _buildTile(AppNotification notif, NotificationProvider provider) {
    final (icon, color) = _iconForType(notif);
    return Dismissible(
      key: Key(notif.id),
      direction: DismissDirection.endToStart,
      background: Container(
        color: AppTheme.error,
        alignment: Alignment.centerRight,
        padding: const EdgeInsets.only(right: 20),
        child: const Icon(Icons.delete_outline_rounded, color: Colors.white),
      ),
      onDismissed: (_) => provider.deleteNotification(notif.id),
      child: InkWell(
        onTap: () => _onTap(notif, provider),
        child: Container(
          color: notif.isRead
              ? Colors.transparent
              : AppTheme.primary.withValues(alpha: 0.04),
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Container(
                width: 46,
                height: 46,
                decoration: BoxDecoration(
                  color: color.withValues(alpha: 0.10),
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Icon(icon, color: color, size: 22),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Expanded(
                          child: Text(
                            notif.title,
                            style: TextStyle(
                              fontWeight: notif.isRead ? FontWeight.w500 : FontWeight.w700,
                              fontSize: 14,
                            ),
                          ),
                        ),
                        if (!notif.isRead)
                          Container(
                            width: 8,
                            height: 8,
                            decoration: const BoxDecoration(
                              color: AppTheme.error,
                              shape: BoxShape.circle,
                            ),
                          ),
                      ],
                    ),
                    const SizedBox(height: 3),
                    Text(
                      notif.body,
                      style: const TextStyle(
                        fontSize: 13, color: AppTheme.textMuted, height: 1.4,
                      ),
                    ),
                    const SizedBox(height: 5),
                    Text(
                      _formatTime(notif.createdAt),
                      style: const TextStyle(fontSize: 11, color: AppTheme.textMuted),
                    ),
                  ],
                ),
              ),
              if (notif.type == 'order' || notif.type == 'message')
                const Padding(
                  padding: EdgeInsets.only(left: 8, top: 12),
                  child: Icon(Icons.chevron_right_rounded, size: 18, color: AppTheme.textMuted),
                ),
            ],
          ),
        ),
      ),
    );
  }
}
