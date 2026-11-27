import 'package:flutter/material.dart';
import '../models/order.dart';

class OrderStatusBadge extends StatelessWidget {
  final OrderStatus status;
  final bool large;

  const OrderStatusBadge({
    super.key,
    required this.status,
    this.large = false,
  });

  @override
  Widget build(BuildContext context) {
    final config = _getConfig();
    return Container(
      padding: EdgeInsets.symmetric(
        horizontal: large ? 12 : 8,
        vertical: large ? 6 : 4,
      ),
      decoration: BoxDecoration(
        color: config.backgroundColor,
        borderRadius: BorderRadius.circular(20),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Container(
            width: large ? 8 : 6,
            height: large ? 8 : 6,
            decoration: BoxDecoration(
              color: config.dotColor,
              shape: BoxShape.circle,
            ),
          ),
          SizedBox(width: large ? 6 : 4),
          Text(
            status.label,
            style: TextStyle(
              fontSize: large ? 13 : 11,
              fontWeight: FontWeight.w600,
              color: config.textColor,
            ),
          ),
        ],
      ),
    );
  }

  _StatusConfig _getConfig() {
    switch (status) {
      case OrderStatus.pending:
        return _StatusConfig(
          backgroundColor: const Color(0xFFFFF8E1),
          dotColor: const Color(0xFFF59E0B),
          textColor: const Color(0xFFB45309),
        );
      case OrderStatus.confirmed:
        return _StatusConfig(
          backgroundColor: const Color(0xFFE8F5E9),
          dotColor: const Color(0xFF4CAF50),
          textColor: const Color(0xFF2E7D32),
        );
      case OrderStatus.processing:
        return _StatusConfig(
          backgroundColor: const Color(0xFFE3F2FD),
          dotColor: const Color(0xFF2196F3),
          textColor: const Color(0xFF1565C0),
        );
      case OrderStatus.shipped:
        return _StatusConfig(
          backgroundColor: const Color(0xFFE8EAF6),
          dotColor: const Color(0xFF3F51B5),
          textColor: const Color(0xFF283593),
        );
      case OrderStatus.delivered:
        return _StatusConfig(
          backgroundColor: const Color(0xFFE0F2F1),
          dotColor: const Color(0xFF009688),
          textColor: const Color(0xFF00695C),
        );
      case OrderStatus.cancelled:
        return _StatusConfig(
          backgroundColor: const Color(0xFFFFEBEE),
          dotColor: const Color(0xFFF44336),
          textColor: const Color(0xFFC62828),
        );
      case OrderStatus.disputed:
        return _StatusConfig(
          backgroundColor: const Color(0xFFFCE4EC),
          dotColor: const Color(0xFFE91E63),
          textColor: const Color(0xFF880E4F),
        );
      case OrderStatus.refunded:
        return _StatusConfig(
          backgroundColor: const Color(0xFFF3E5F5),
          dotColor: const Color(0xFF9C27B0),
          textColor: const Color(0xFF6A1B9A),
        );
    }
  }
}

class _StatusConfig {
  final Color backgroundColor;
  final Color dotColor;
  final Color textColor;

  _StatusConfig({
    required this.backgroundColor,
    required this.dotColor,
    required this.textColor,
  });
}
