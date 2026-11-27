class Message {
  final String id;
  final String senderId;
  final String recipientId;
  final String content;
  final String? relatedEntityId;
  final DateTime createdAt;
  final bool isRead;

  const Message({
    required this.id,
    required this.senderId,
    required this.recipientId,
    required this.content,
    this.relatedEntityId,
    required this.createdAt,
    required this.isRead,
  });

  factory Message.fromJson(Map<String, dynamic> j) => Message(
    id: j['id']?.toString() ?? '',
    senderId: j['sender_id']?.toString() ?? '',
    recipientId: j['recipient_id']?.toString() ?? '',
    content: j['content'] as String? ?? '',
    relatedEntityId: j['related_entity_id'] as String?,
    createdAt: DateTime.tryParse(j['created_at'] as String? ?? '') ?? DateTime.now(),
    isRead: j['is_read'] as bool? ?? false,
  );

  Message copyWith({bool? isRead}) => Message(
    id: id,
    senderId: senderId,
    recipientId: recipientId,
    content: content,
    relatedEntityId: relatedEntityId,
    createdAt: createdAt,
    isRead: isRead ?? this.isRead,
  );
}

class Conversation {
  final String otherUserId;
  final String otherUserName;
  final String? otherUserAvatar;
  final String lastMessageContent;
  final String? lastMessageSenderId;
  final DateTime lastMessageAt;
  final int unreadCount;
  final bool online;

  const Conversation({
    required this.otherUserId,
    required this.otherUserName,
    this.otherUserAvatar,
    required this.lastMessageContent,
    this.lastMessageSenderId,
    required this.lastMessageAt,
    required this.unreadCount,
    this.online = false,
  });

  // Backend returns { user: { id, first_name, last_name, avatar_url }, last_message: {...}, unread_count, online }
  factory Conversation.fromJson(Map<String, dynamic> j) {
    final user = j['user'] as Map<String, dynamic>?;
    final lm = j['last_message'] as Map<String, dynamic>?;
    final firstName = user?['first_name'] as String? ?? '';
    final lastName = user?['last_name'] as String? ?? '';
    final fullName = '${firstName.trim()} ${lastName.trim()}'.trim();
    return Conversation(
      otherUserId: user?['id']?.toString() ?? '',
      otherUserName: fullName.isEmpty ? 'Utilisateur' : fullName,
      otherUserAvatar: user?['avatar_url'] as String?,
      lastMessageContent: lm?['content'] as String? ?? '',
      lastMessageSenderId: lm?['sender_id'] as String?,
      lastMessageAt: DateTime.tryParse(lm?['created_at'] as String? ?? '') ?? DateTime.now(),
      unreadCount: j['unread_count'] as int? ?? 0,
      online: j['online'] as bool? ?? false,
    );
  }

  Conversation copyWith({
    String? lastMessageContent,
    String? lastMessageSenderId,
    DateTime? lastMessageAt,
    int? unreadCount,
    bool? online,
  }) => Conversation(
    otherUserId: otherUserId,
    otherUserName: otherUserName,
    otherUserAvatar: otherUserAvatar,
    lastMessageContent: lastMessageContent ?? this.lastMessageContent,
    lastMessageSenderId: lastMessageSenderId ?? this.lastMessageSenderId,
    lastMessageAt: lastMessageAt ?? this.lastMessageAt,
    unreadCount: unreadCount ?? this.unreadCount,
    online: online ?? this.online,
  );

  // Kept for backward-compat callers
  String get lastMessage => lastMessageContent;
  DateTime get lastMessageTime => lastMessageAt;
}
