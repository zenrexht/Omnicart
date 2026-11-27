enum TransactionType { credit, debit, withdrawal, refund, payment }

extension TransactionTypeExtension on TransactionType {
  String get label {
    switch (this) {
      case TransactionType.credit:
        return 'Crédit';
      case TransactionType.debit:
        return 'Débit';
      case TransactionType.withdrawal:
        return 'Retrait';
      case TransactionType.refund:
        return 'Remboursement';
      case TransactionType.payment:
        return 'Paiement';
    }
  }

  static TransactionType fromString(String type) {
    switch (type.toLowerCase()) {
      case 'credit':
        return TransactionType.credit;
      case 'debit':
        return TransactionType.debit;
      case 'withdrawal':
        return TransactionType.withdrawal;
      case 'refund':
        return TransactionType.refund;
      case 'payment':
        return TransactionType.payment;
      default:
        return TransactionType.debit;
    }
  }
}

class WalletTransaction {
  final String id;
  final TransactionType type;
  final double amount;
  final String description;
  final DateTime createdAt;
  final String? referenceId;
  final String status;

  WalletTransaction({
    required this.id,
    required this.type,
    required this.amount,
    required this.description,
    required this.createdAt,
    this.referenceId,
    required this.status,
  });

  factory WalletTransaction.fromJson(Map<String, dynamic> json) {
    return WalletTransaction(
      id: json['id']?.toString() ?? '',
      type: TransactionTypeExtension.fromString(json['type'] ?? 'debit'),
      amount: (json['amount'] ?? 0).toDouble(),
      description: json['description'] ?? '',
      createdAt: DateTime.tryParse(json['created_at'] ?? '') ?? DateTime.now(),
      referenceId: json['reference_id']?.toString(),
      status: json['status'] ?? 'completed',
    );
  }

  bool get isCredit =>
      type == TransactionType.credit || type == TransactionType.refund;
}
