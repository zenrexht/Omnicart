import 'dart:async';
import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';
import '../../config/theme.dart';
import '../../models/message.dart';
import '../../providers/auth_provider.dart';
import '../../providers/messages_provider.dart';
import '../../providers/notification_provider.dart';

class ChatScreen extends StatefulWidget {
  final String otherUserId;
  final String otherUserName;
  final String? relatedEntityId; // e.g. order ID context

  const ChatScreen({
    super.key,
    required this.otherUserId,
    required this.otherUserName,
    this.relatedEntityId,
  });

  @override
  State<ChatScreen> createState() => _ChatScreenState();
}

class _ChatScreenState extends State<ChatScreen> {
  final _inputController = TextEditingController();
  final _scrollController = ScrollController();
  StreamSubscription? _wsSub;
  bool _isSending = false;
  bool _loadingMore = false;
  String? _pendingRelatedEntityId;
  // Saved reference — context is invalid in dispose()
  MessagesProvider? _mp;

  @override
  void initState() {
    super.initState();
    _pendingRelatedEntityId = widget.relatedEntityId;
    WidgetsBinding.instance.addPostFrameCallback((_) => _initChat());
  }

  Future<void> _initChat() async {
    if (!mounted) return;
    _mp = context.read<MessagesProvider>();
    final notifProvider = context.read<NotificationProvider>();
    await _mp!.initialize(notifProvider: notifProvider);

    _mp!.setActiveConversation(widget.otherUserId);
    await _mp!.fetchHistory(widget.otherUserId);
    _scrollToBottom(jump: true);

    _wsSub = _mp!.wsService.events.listen((event) {
      if (!mounted) return;
      if (event.type == 'message' || event.type == 'read_ack') {
        setState(() {});
        if (event.type == 'message') _scrollToBottom();
      }
    });
  }

  @override
  void dispose() {
    _wsSub?.cancel();
    _inputController.dispose();
    _scrollController.dispose();
    // Use saved reference — context is deactivated here
    _mp?.setActiveConversation(null);
    super.dispose();
  }

  void _scrollToBottom({bool jump = false}) {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!_scrollController.hasClients) return;
      final max = _scrollController.position.maxScrollExtent;
      if (jump) {
        _scrollController.jumpTo(max);
      } else {
        _scrollController.animateTo(
          max,
          duration: const Duration(milliseconds: 280),
          curve: Curves.easeOut,
        );
      }
    });
  }

  Future<void> _loadMore() async {
    if (_loadingMore) return;
    setState(() => _loadingMore = true);
    final mp = _mp ?? context.read<MessagesProvider>();
    final prevCount = mp.getHistory(widget.otherUserId).length;
    await mp.loadMoreHistory(widget.otherUserId);
    final newCount = mp.getHistory(widget.otherUserId).length;
    final added = newCount - prevCount;
    if (mounted) {
      setState(() => _loadingMore = false);
      // Keep scroll position after prepend
      if (added > 0 && _scrollController.hasClients) {
        final oldOffset = _scrollController.offset;
        WidgetsBinding.instance.addPostFrameCallback((_) {
          if (_scrollController.hasClients) {
            _scrollController.jumpTo(
              _scrollController.offset + (added * 72.0) - oldOffset,
            );
          }
        });
      }
    }
  }

  Future<void> _send() async {
    final text = _inputController.text.trim();
    if (text.isEmpty || _isSending) return;

    final entityId = _pendingRelatedEntityId;
    _pendingRelatedEntityId = null; // consumed

    _inputController.clear();
    setState(() => _isSending = true);

    await (_mp ?? context.read<MessagesProvider>()).sendMessage(
      recipientId: widget.otherUserId,
      content: text,
      relatedEntityId: entityId,
    );

    if (mounted) {
      setState(() => _isSending = false);
      _scrollToBottom();
    }
  }

  String _formatTime(DateTime date) =>
      '${date.hour.toString().padLeft(2, '0')}:${date.minute.toString().padLeft(2, '0')}';

  bool _isSameDay(DateTime a, DateTime b) =>
      a.year == b.year && a.month == b.month && a.day == b.day;

  String _dayLabel(DateTime date) {
    final now = DateTime.now();
    if (_isSameDay(date, now)) return 'Aujourd\'hui';
    final yesterday = now.subtract(const Duration(days: 1));
    if (_isSameDay(date, yesterday)) return 'Hier';
    const months = ['jan', 'fév', 'mar', 'avr', 'mai', 'juin', 'juil', 'août', 'sep', 'oct', 'nov', 'déc'];
    return '${date.day} ${months[date.month - 1]}';
  }

  @override
  Widget build(BuildContext context) {
    final mp = context.watch<MessagesProvider>();
    final auth = context.watch<AuthProvider>();
    final currentUserId = auth.user?.id ?? '';
    final messages = mp.getHistory(widget.otherUserId);
    final isConnected = mp.wsService.isConnected;
    final isOnline = mp.isOnline(widget.otherUserId);
    final hasMore = mp.hasMoreHistory(widget.otherUserId);

    return Scaffold(
      backgroundColor: const Color(0xFFF0EDF8),
      appBar: AppBar(
        leading: BackButton(onPressed: () {
          mp.setActiveConversation(null);
          context.pop();
        }),
        title: Row(
          children: [
            CircleAvatar(
              radius: 18,
              backgroundColor: AppTheme.primary.withValues(alpha: 0.12),
              child: Text(
                _initials(widget.otherUserName),
                style: const TextStyle(
                  color: AppTheme.primary, fontWeight: FontWeight.w700, fontSize: 14,
                ),
              ),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    widget.otherUserName,
                    style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600),
                  ),
                  Row(
                    children: [
                      Container(
                        width: 7,
                        height: 7,
                        margin: const EdgeInsets.only(right: 5),
                        decoration: BoxDecoration(
                          color: isOnline ? AppTheme.secondary : AppTheme.textMuted,
                          shape: BoxShape.circle,
                        ),
                      ),
                      Text(
                        isOnline ? 'En ligne' : 'Hors ligne',
                        style: TextStyle(
                          fontSize: 11,
                          color: isOnline ? AppTheme.secondary : AppTheme.textMuted,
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
      body: Column(
        children: [
          // ── Message list ────────────────────────────────────────────────
          Expanded(
            child: messages.isEmpty
                ? Center(
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        Icon(Icons.chat_bubble_outline_rounded,
                            size: 64,
                            color: Colors.grey.withValues(alpha: 0.35)),
                        const SizedBox(height: 12),
                        Text(
                          'Commencez la conversation',
                          style: TextStyle(color: Colors.grey.withValues(alpha: 0.6)),
                        ),
                      ],
                    ),
                  )
                : ListView.builder(
                    controller: _scrollController,
                    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 16),
                    itemCount: messages.length + (hasMore ? 1 : 0),
                    itemBuilder: (_, i) {
                      // "Load more" button at index 0
                      if (hasMore && i == 0) {
                        return Padding(
                          padding: const EdgeInsets.only(bottom: 12),
                          child: Center(
                            child: TextButton.icon(
                              onPressed: _loadingMore ? null : _loadMore,
                              icon: _loadingMore
                                  ? const SizedBox(
                                      width: 14, height: 14,
                                      child: CircularProgressIndicator(strokeWidth: 2),
                                    )
                                  : const Icon(Icons.keyboard_arrow_up_rounded, size: 18),
                              label: Text(
                                _loadingMore ? 'Chargement…' : 'Messages précédents',
                                style: const TextStyle(fontSize: 12),
                              ),
                              style: TextButton.styleFrom(foregroundColor: AppTheme.textMuted),
                            ),
                          ),
                        );
                      }
                      final msgIndex = hasMore ? i - 1 : i;
                      final msg = messages[msgIndex];
                      final isMe = msg.senderId == currentUserId;
                      final showDate = msgIndex == 0 ||
                          !_isSameDay(messages[msgIndex - 1].createdAt, msg.createdAt);
                      return Column(
                        children: [
                          if (showDate) _buildDateSeparator(msg.createdAt),
                          _buildBubble(msg, isMe),
                        ],
                      );
                    },
                  ),
          ),

          // ── Input area ──────────────────────────────────────────────────
          Container(
            color: Colors.white,
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
            child: SafeArea(
              top: false,
              child: Column(
                children: [
                  // WS disconnected banner
                  if (!isConnected)
                    Padding(
                      padding: const EdgeInsets.only(bottom: 6),
                      child: Row(
                        mainAxisAlignment: MainAxisAlignment.center,
                        children: [
                          const Icon(Icons.wifi_off_rounded, size: 13, color: AppTheme.textMuted),
                          const SizedBox(width: 5),
                          Text(
                            'Reconnexion en cours…',
                            style: TextStyle(
                              fontSize: 11,
                              color: Colors.grey.withValues(alpha: 0.7),
                            ),
                          ),
                        ],
                      ),
                    ),
                  Row(
                    crossAxisAlignment: CrossAxisAlignment.end,
                    children: [
                      Expanded(
                        child: TextField(
                          controller: _inputController,
                          maxLines: 5,
                          minLines: 1,
                          textInputAction: TextInputAction.newline,
                          onSubmitted: (_) => _send(),
                          decoration: InputDecoration(
                            hintText: 'Écrire un message…',
                            filled: true,
                            fillColor: const Color(0xFFF3F4F6),
                            contentPadding: const EdgeInsets.symmetric(
                              horizontal: 16, vertical: 10,
                            ),
                            border: OutlineInputBorder(
                              borderRadius: BorderRadius.circular(24),
                              borderSide: BorderSide.none,
                            ),
                          ),
                          onChanged: (_) => setState(() {}),
                        ),
                      ),
                      const SizedBox(width: 8),
                      GestureDetector(
                        onTap: _inputController.text.trim().isEmpty ? null : _send,
                        child: AnimatedContainer(
                          duration: const Duration(milliseconds: 180),
                          width: 46,
                          height: 46,
                          decoration: BoxDecoration(
                            color: _inputController.text.trim().isEmpty
                                ? AppTheme.textMuted
                                : AppTheme.primary,
                            shape: BoxShape.circle,
                          ),
                          child: _isSending
                              ? const Padding(
                                  padding: EdgeInsets.all(12),
                                  child: CircularProgressIndicator(
                                    strokeWidth: 2, color: Colors.white,
                                  ),
                                )
                              : const Icon(
                                  Icons.send_rounded, color: Colors.white, size: 20,
                                ),
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }

  // ── Widgets ─────────────────────────────────────────────────────────────────

  Widget _buildDateSeparator(DateTime date) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 10),
      child: Center(
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 4),
          decoration: BoxDecoration(
            color: Colors.white.withValues(alpha: 0.75),
            borderRadius: BorderRadius.circular(12),
          ),
          child: Text(
            _dayLabel(date),
            style: const TextStyle(fontSize: 11, color: AppTheme.textMuted),
          ),
        ),
      ),
    );
  }

  Widget _buildBubble(Message msg, bool isMe) {
    return Column(
      crossAxisAlignment: isMe ? CrossAxisAlignment.end : CrossAxisAlignment.start,
      children: [
        // Related entity badge (order context)
        if (msg.relatedEntityId != null && msg.relatedEntityId!.isNotEmpty)
          Padding(
            padding: const EdgeInsets.only(bottom: 4),
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
              decoration: BoxDecoration(
                color: isMe
                    ? AppTheme.primary.withValues(alpha: 0.12)
                    : Colors.grey.withValues(alpha: 0.12),
                borderRadius: BorderRadius.circular(10),
              ),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  const Text('📦', style: TextStyle(fontSize: 11)),
                  const SizedBox(width: 4),
                  Text(
                    'Commande #${msg.relatedEntityId!.substring(0, 8)}',
                    style: TextStyle(
                      fontSize: 10,
                      color: isMe ? AppTheme.primary : AppTheme.textMuted,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ],
              ),
            ),
          ),
        // Message bubble
        Align(
          alignment: isMe ? Alignment.centerRight : Alignment.centerLeft,
          child: Container(
            constraints: BoxConstraints(
              maxWidth: MediaQuery.of(context).size.width * 0.72,
            ),
            margin: const EdgeInsets.only(bottom: 3),
            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
            decoration: BoxDecoration(
              color: isMe ? AppTheme.primary : Colors.white,
              borderRadius: BorderRadius.only(
                topLeft: const Radius.circular(18),
                topRight: const Radius.circular(18),
                bottomLeft: Radius.circular(isMe ? 18 : 4),
                bottomRight: Radius.circular(isMe ? 4 : 18),
              ),
              boxShadow: const [
                BoxShadow(color: Color(0x10000000), blurRadius: 4, offset: Offset(0, 2)),
              ],
            ),
            child: Column(
              crossAxisAlignment: isMe ? CrossAxisAlignment.end : CrossAxisAlignment.start,
              children: [
                Text(
                  msg.content,
                  style: TextStyle(
                    color: isMe ? Colors.white : AppTheme.onBackground,
                    fontSize: 14,
                    height: 1.4,
                  ),
                ),
                const SizedBox(height: 4),
                Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Text(
                      _formatTime(msg.createdAt),
                      style: TextStyle(
                        fontSize: 10,
                        color: isMe ? Colors.white60 : AppTheme.textMuted,
                      ),
                    ),
                    if (isMe) ...[
                      const SizedBox(width: 3),
                      Text(
                        msg.isRead ? '✓✓' : '✓',
                        style: TextStyle(
                          fontSize: 10,
                          color: msg.isRead
                              ? Colors.lightBlueAccent.withValues(alpha: 0.9)
                              : Colors.white60,
                        ),
                      ),
                    ],
                  ],
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }

  String _initials(String name) {
    final parts = name.trim().split(' ').where((p) => p.isNotEmpty).toList();
    if (parts.isEmpty) return '?';
    if (parts.length == 1) return parts[0][0].toUpperCase();
    return '${parts[0][0]}${parts.last[0]}'.toUpperCase();
  }
}
