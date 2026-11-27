import 'package:flutter/material.dart';
import '../models/mission.dart';

class MissionCard extends StatelessWidget {
  final Mission mission;
  final VoidCallback? onTap;
  final VoidCallback? onAccept;

  const MissionCard({
    super.key,
    required this.mission,
    this.onTap,
    this.onAccept,
  });

  Color get _statusColor {
    switch (mission.status) {
      case 'available':   return Colors.green;
      case 'accepted':    return Colors.blue;
      case 'in_transit':  return Colors.orange;
      case 'delivered':   return Colors.teal;
      default:            return Colors.grey;
    }
  }

  String get _statusLabel {
    switch (mission.status) {
      case 'available':   return 'Disponible';
      case 'accepted':    return 'Acceptée';
      case 'in_transit':  return 'En route';
      case 'delivered':   return 'Livrée';
      case 'cancelled':   return 'Annulée';
      default:            return mission.status;
    }
  }

  @override
  Widget build(BuildContext context) {
    return Card(
      margin: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
      elevation: 2,
      child: InkWell(
        borderRadius: BorderRadius.circular(12),
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // En-tête : express badge + statut + montant
              Row(children: [
                if (mission.isExpress)
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                    decoration: BoxDecoration(
                      color: Colors.orange,
                      borderRadius: BorderRadius.circular(6),
                    ),
                    child: const Text('EXPRESS',
                        style: TextStyle(color: Colors.white,
                            fontSize: 11, fontWeight: FontWeight.bold)),
                  ),
                if (mission.isExpress) const SizedBox(width: 8),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                  decoration: BoxDecoration(
                    color: _statusColor.withValues(alpha: 0.12),
                    borderRadius: BorderRadius.circular(6),
                  ),
                  child: Text(_statusLabel,
                      style: TextStyle(color: _statusColor,
                          fontSize: 11, fontWeight: FontWeight.w600)),
                ),
              ]),

              const SizedBox(height: 10),

              // Trajet
              _AddressRow(
                icon: Icons.radio_button_checked,
                iconColor: Colors.green,
                label: mission.fromName,
                address: mission.fromAddress,
              ),
              Padding(
                padding: const EdgeInsets.only(left: 11),
                child: Container(width: 1.5, height: 14, color: Colors.grey.shade300),
              ),
              _AddressRow(
                icon: Icons.location_on,
                iconColor: Colors.red,
                label: mission.toName ?? 'Client',
                address: mission.toAddress,
              ),

              // Distance + boutique
              if (mission.distanceKm != null || mission.storeName != null) ...[
                const SizedBox(height: 8),
                Row(children: [
                  if (mission.distanceKm != null) ...[
                    const Icon(Icons.straighten, size: 14, color: Colors.grey),
                    const SizedBox(width: 4),
                    Text('${mission.distanceKm!.toStringAsFixed(1)} km',
                        style: const TextStyle(fontSize: 12, color: Colors.grey)),
                    const SizedBox(width: 12),
                  ],
                  if (mission.storeName != null) ...[
                    const Icon(Icons.store, size: 14, color: Colors.grey),
                    const SizedBox(width: 4),
                    Text(mission.storeName!,
                        style: const TextStyle(fontSize: 12, color: Colors.grey)),
                  ],
                ]),
              ],

              // Bouton accepter (missions disponibles)
              if (onAccept != null && mission.isAvailable) ...[
                const SizedBox(height: 12),
                SizedBox(
                  width: double.infinity,
                  child: ElevatedButton.icon(
                    onPressed: onAccept,
                    icon: const Icon(Icons.check_circle_outline, size: 18),
                    label: const Text('Accepter la mission'),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: const Color(0xFF1A237E),
                      foregroundColor: Colors.white,
                      shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(8)),
                      padding: const EdgeInsets.symmetric(vertical: 10),
                    ),
                  ),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}

class _AddressRow extends StatelessWidget {
  final IconData icon;
  final Color iconColor;
  final String label;
  final String address;
  const _AddressRow({
    required this.icon,
    required this.iconColor,
    required this.label,
    required this.address,
  });

  @override
  Widget build(BuildContext context) {
    return Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Icon(icon, size: 18, color: iconColor),
      const SizedBox(width: 8),
      Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(label,
            style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13)),
        Text(address,
            style: const TextStyle(fontSize: 12, color: Colors.black54),
            maxLines: 1, overflow: TextOverflow.ellipsis),
      ])),
    ]);
  }
}
