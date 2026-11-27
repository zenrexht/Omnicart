import 'package:cached_network_image/cached_network_image.dart';
import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';
import '../../config/theme.dart';
import '../../models/message.dart';
import '../../providers/messages_provider.dart';
import '../../providers/notification_provider.dart';
import '../../widgets/loading_shimmer.dart';

class ConversationsScreen extends StatefulWidget {
  const ConversationsScreen({super.key});

  @override
  State<ConversationsScreen> createState() => _ConversationsScreenState();
}

class _ConversationsScreenState extends State<ConversationsScreen> {
  final _searchController = TextEditingController();
  String _search = '';

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final notifProvider = context.read<NotificationProvider>();
      context.read<MessagesProvider>().initialize(notifProvider: notifProvider);
    });
    _searchController.addListener(() => setState(() => _search = _searchController.text));
  }

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  String _formatTime(DateTime date) {
    final now = DateTime.now();
    final diff = now.difference(date);
    if (diff.inMinutes < 1) return 'À l\'instant';
    if (now.year == date.year && now.month == date.month && now.day == date.day) {
      return '${date.hour.toString().padLeft(2, '0')}:${date.minute.toString().padLeft(2, '0')}';
    }
    if (diff.inDays == 1) return 'Hier';
    if (diff.inDays < 7) {
      const days = ['Lun', 'Mar', 'Mer', 'Jeu', 'Ven', 'Sam', 'Dim'];
      return days[date.weekday - 1];
    }
    return '${date.day.toString().padLeft(2, '0')}/${date.month.toString().padLeft(2, '0')}';
  }

  @override
  Widget build(BuildContext context) {
    final mp = context.watch<MessagesProvider>();
    final isConnected = mp.wsService.isConnected;

    final filtered = _search.isEmpty
        ? mp.conversations
        : mp.conversations
            .where((c) => c.otherUserName.toLowerCase().contains(_search.toLowerCase()))
            .toList();

    return Scaffold(
      backgroundColor: AppTheme.background,
      appBar: AppBar(
        automaticallyImplyLeading: false,
        title: Row(
          children: [
            const Text('Messages'),
            if (mp.unreadCount > 0) ...[
              const SizedBox(width: 8),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                decoration: BoxDecoration(
                  color: AppTheme.primary,
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Text(
                  '${mp.unreadCount}',
                  style: const TextStyle(
                    color: Colors.white, fontSize: 11, fontWeight: FontWeight.w700,
                  ),
                ),
              ),
            ],
          ],
        ),
        actions: [
          Padding(
            padding: const EdgeInsets.only(right: 14),
            child: Icon(
              isConnected ? Icons.wifi_rounded : Icons.wifi_off_rounded,
              size: 18,
              color: isConnected ? AppTheme.secondary : AppTheme.textMuted,
            ),
          ),
        ],
        bottom: PreferredSize(
          preferredSize: const Size.fromHeight(58),
          child: Padding(
            padding: const EdgeInsets.fromLTRB(14, 0, 14, 10),
            child: TextField(
              controller: _searchController,
              decoration: InputDecoration(
                hintText: 'Rechercher...',
                hintStyle: const TextStyle(fontSize: 13),
                prefixIcon: const Icon(Icons.search_rounded, size: 18, color: AppTheme.textMuted),
                filled: true,
                fillColor: const Color(0xFFF3F4F6),
                contentPadding: const EdgeInsets.symmetric(vertical: 0),
                border: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(24),
                  borderSide: BorderSide.none,
                ),
                suffixIcon: _search.isNotEmpty
                    ? IconButton(
                        icon: const Icon(Icons.clear_rounded, size: 16),
                        onPressed: _searchController.clear,
                      )
                    : null,
              ),
            ),
          ),
        ),
      ),
      body: mp.isLoading
          ? const ListShimmer(count: 6, itemHeight: 72)
          : mp.error != null
              ? ErrorStateWidget(
                  message: mp.error!,
                  onRetry: () => mp.fetchConversations(),
                )
              : filtered.isEmpty
                  ? EmptyStateWidget(
                      message: _search.isNotEmpty ? 'Aucun résultat' : 'Aucune conversation',
                      subMessage: _search.isNotEmpty
                          ? 'Essayez un autre nom'
                          : 'Contactez un vendeur depuis la page d\'un produit',
                      icon: Icons.chat_bubble_outline_rounded,
                    )
                  : RefreshIndicator(
                      color: AppTheme.primary,
                      onRefresh: () => mp.fetchConversations(),
                      child: ListView.separated(
                        padding: const EdgeInsets.symmetric(vertical: 6),
                        separatorBuilder: (_, __) =>
                            const Divider(indent: 80, height: 1),
                        itemCount: filtered.length,
                        itemBuilder: (_, i) => _buildTile(filtered[i], mp),
                      ),
                    ),
    );
  }

  Widget _buildTile(Conversation conv, MessagesProvider mp) {
    final isOnline = mp.isOnline(conv.otherUserId);
    final hasUnread = conv.unreadCount > 0;

    return InkWell(
      onTap: () {
        mp.setActiveConversation(conv.otherUserId);
        context.push(
          '/messages/${conv.otherUserId}?name=${Uri.encodeComponent(conv.otherUserName)}',
        );
      },
      child: Container(
        color: hasUnread
            ? AppTheme.primary.withValues(alpha: 0.04)
            : Colors.transparent,
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
        child: Row(
          children: [
            // Avatar with online dot
            Stack(
              children: [
                CircleAvatar(
                  radius: 26,
                  backgroundColor: AppTheme.primary.withValues(alpha: 0.10),
                  backgroundImage: conv.otherUserAvatar != null
                      ? CachedNetworkImageProvider(conv.otherUserAvatar!)
                      : null,
                  child: conv.otherUserAvatar == null
                      ? Text(
                          _initials(conv.otherUserName),
                          style: const TextStyle(
                            color: AppTheme.primary,
                            fontWeight: FontWeight.w700,
                            fontSize: 16,
                          ),
                        )
                      : null,
                ),
                if (isOnline)
                  Positioned(
                    right: 1,
                    bottom: 1,
                    child: Container(
                      width: 12,
                      height: 12,
                      decoration: BoxDecoration(
                        color: AppTheme.secondary,
                        shape: BoxShape.circle,
                        border: Border.all(color: Colors.white, width: 2),
                      ),
                    ),
                  ),
              ],
            ),
            const SizedBox(width: 12),
            // Content
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Expanded(
                        child: Text(
                          conv.otherUserName,
                          overflow: TextOverflow.ellipsis,
                          style: TextStyle(
                            fontWeight: hasUnread ? FontWeight.w700 : FontWeight.w500,
                            fontSize: 14,
                          ),
                        ),
                      ),
                      const SizedBox(width: 8),
                      Text(
                        _formatTime(conv.lastMessageAt),
                        style: TextStyle(
                          fontSize: 11,
                          color: hasUnread ? AppTheme.primary : AppTheme.textMuted,
                          fontWeight: hasUnread ? FontWeight.w600 : FontWeight.w400,
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 3),
                  Row(
                    children: [
                      Expanded(
                        child: Text(
                          _preview(conv),
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: TextStyle(
                            fontSize: 13,
                            color: hasUnread ? AppTheme.onBackground : AppTheme.textMuted,
                            fontWeight: hasUnread ? FontWeight.w500 : FontWeight.w400,
                          ),
                        ),
                      ),
                      if (conv.unreadCount > 0) ...[
                        const SizedBox(width: 8),
                        Container(
                          constraints: const BoxConstraints(minWidth: 20),
                          height: 20,
                          padding: const EdgeInsets.symmetric(horizontal: 5),
                          decoration: BoxDecoration(
                            color: AppTheme.primary,
                            borderRadius: BorderRadius.circular(10),
                          ),
                          alignment: Alignment.center,
                          child: Text(
                            conv.unreadCount > 9 ? '9+' : '${conv.unreadCount}',
                            style: const TextStyle(
                              color: Colors.white, fontSize: 10, fontWeight: FontWeight.w700,
                            ),
                          ),
                        ),
                      ],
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

  String _initials(String name) {
    final parts = name.trim().split(' ').where((p) => p.isNotEmpty).toList();
    if (parts.isEmpty) return '?';
    if (parts.length == 1) return parts[0][0].toUpperCase();
    return '${parts[0][0]}${parts.last[0]}'.toUpperCase();
  }

  String _preview(Conversation conv) {
    final isFromOther = conv.lastMessageSenderId == conv.otherUserId;
    final prefix = isFromOther ? '' : 'Vous : ';
    return '$prefix${conv.lastMessageContent.isEmpty ? '...' : conv.lastMessageContent}';
  }
}
