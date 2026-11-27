import 'dart:async';
import 'dart:io';
import 'package:flutter/material.dart';
import 'package:geolocator/geolocator.dart';
import 'package:image_picker/image_picker.dart';
import '../models/mission.dart';
import '../providers/mission_provider.dart';
import '../services/api_service.dart';

class MissionDetailScreen extends StatefulWidget {
  final Mission mission;
  final MissionProvider provider;

  const MissionDetailScreen({
    super.key,
    required this.mission,
    required this.provider,
  });

  @override
  State<MissionDetailScreen> createState() => _MissionDetailScreenState();
}

class _MissionDetailScreenState extends State<MissionDetailScreen> {
  late Mission _mission;
  bool _loading = false;
  Timer? _locationTimer;

  static const _activeStatuses = {'accepted', 'in_transit'};

  @override
  void initState() {
    super.initState();
    _mission = widget.mission;
    if (_activeStatuses.contains(_mission.status)) {
      _startLocationUpdates();
    }
  }

  @override
  void dispose() {
    _locationTimer?.cancel();
    super.dispose();
  }

  void _startLocationUpdates() {
    _locationTimer?.cancel();
    _sendLocation(); // envoi immédiat
    _locationTimer = Timer.periodic(const Duration(seconds: 30), (_) => _sendLocation());
  }

  Future<void> _sendLocation() async {
    try {
      final permission = await Geolocator.checkPermission();
      if (permission == LocationPermission.denied ||
          permission == LocationPermission.deniedForever) { return; }

      final pos = await Geolocator.getCurrentPosition(
        locationSettings: const LocationSettings(accuracy: LocationAccuracy.high),
      );

      final api = ApiService(widget.provider.currentToken);
      await api.updateMissionLocation(_mission.id, pos.latitude, pos.longitude);
    } catch (_) {
      // Erreurs GPS silencieuses (pas de GPS, pas de connexion)
    }
  }

  Future<void> _accept() async {
    setState(() => _loading = true);
    final ok = await widget.provider.acceptMission(_mission.id);
    if (mounted) {
      setState(() => _loading = false);
      if (ok) {
        _updateMission();
        _snack('Mission acceptée !', Colors.green);
      } else {
        _snack(widget.provider.error ?? 'Erreur', Colors.red);
      }
    }
  }

  Future<void> _pickup() async {
    setState(() => _loading = true);
    final ok = await widget.provider.pickupMission(_mission.id);
    if (mounted) {
      setState(() => _loading = false);
      if (ok) {
        _updateMission();
        _snack('Colis récupéré — en route !', Colors.blue);
      } else {
        _snack(widget.provider.error ?? 'Erreur', Colors.red);
      }
    }
  }

  // ── Livraison avec preuve d'identité ────────────────────────────────────────

  Future<void> _deliver() async {
    // Étape 1 : instructions
    final proceed = await showDialog<bool>(
      context: context,
      barrierDismissible: false,
      builder: (_) => AlertDialog(
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
        title: const Row(children: [
          Icon(Icons.badge_outlined, color: Color(0xFF1A237E)),
          SizedBox(width: 10),
          Text('Vérification identité', style: TextStyle(fontSize: 16)),
        ]),
        content: const Text(
          'Avant de confirmer la livraison, vous devez photographier '
          'la pièce d\'identité du destinataire (CIN, passeport ou permis).\n\n'
          'La livraison ne sera validée qu\'après cette étape.',
          style: TextStyle(fontSize: 14),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Annuler'),
          ),
          ElevatedButton.icon(
            icon: const Icon(Icons.camera_alt),
            label: const Text('Prendre la photo'),
            style: ElevatedButton.styleFrom(
              backgroundColor: const Color(0xFF1A237E),
              foregroundColor: Colors.white,
            ),
            onPressed: () => Navigator.pop(context, true),
          ),
        ],
      ),
    );
    if (proceed != true || !mounted) return;

    // Étape 2 : capture photo via caméra
    final picker = ImagePicker();
    final XFile? photo = await picker.pickImage(
      source: ImageSource.camera,
      imageQuality: 80,
      maxWidth: 1280,
    );
    if (photo == null || !mounted) return;

    final photoFile = File(photo.path);

    // Étape 3 : aperçu + confirmation finale
    final confirmed = await showDialog<bool>(
      context: context,
      barrierDismissible: false,
      builder: (_) => AlertDialog(
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
        title: const Text('Vérifier la photo', style: TextStyle(fontSize: 16)),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            ClipRRect(
              borderRadius: BorderRadius.circular(10),
              child: Image.file(photoFile, height: 200, fit: BoxFit.cover),
            ),
            const SizedBox(height: 12),
            const Text(
              'La pièce d\'identité est-elle lisible et complète ?',
              style: TextStyle(fontSize: 13),
              textAlign: TextAlign.center,
            ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Reprendre'),
          ),
          ElevatedButton(
            style: ElevatedButton.styleFrom(
              backgroundColor: Colors.teal,
              foregroundColor: Colors.white,
            ),
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Confirmer la livraison'),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;

    // Étape 4 : upload preuve + marquer livré
    setState(() => _loading = true);
    try {
      final api = ApiService(widget.provider.currentToken);
      await api.uploadDeliveryProof(_mission.id, photoFile);

      final ok = await widget.provider.deliverMission(_mission.id);
      if (!mounted) return;
      if (ok) {
        _updateMission();
        _snack('Livraison confirmée !', Colors.teal);
      } else {
        _snack(widget.provider.error ?? 'Erreur lors de la livraison', Colors.red);
      }
    } catch (e) {
      if (mounted) {
        _snack('Erreur : ${e.toString().replaceFirst("Exception: ", "")}', Colors.red);
      }
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  void _updateMission() {
    final updated = widget.provider.mine
        .where((m) => m.id == _mission.id)
        .firstOrNull;
    if (updated != null) setState(() => _mission = updated);
  }

  void _snack(String msg, Color color) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(msg), backgroundColor: color),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text(_mission.orderRef ?? 'Mission'),
        backgroundColor: const Color(0xFF1A237E),
        foregroundColor: Colors.white,
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Statut + montant
            _StatusBanner(mission: _mission),
            const SizedBox(height: 16),

            // Trajet
            _Section(title: 'Trajet', children: [
              _InfoRow(icon: Icons.radio_button_checked,
                  iconColor: Colors.green,
                  label: 'Collecte',
                  value: '${_mission.fromName}\n${_mission.fromAddress}'),
              const Divider(),
              _InfoRow(icon: Icons.location_on,
                  iconColor: Colors.red,
                  label: 'Livraison',
                  value: '${_mission.toName ?? "Client"}\n${_mission.toAddress}'),
              if (_mission.distanceKm != null) ...[
                const Divider(),
                _InfoRow(icon: Icons.straighten,
                    label: 'Distance',
                    value: '${_mission.distanceKm!.toStringAsFixed(1)} km'),
              ],
            ]),

            const SizedBox(height: 12),

            // Infos colis / produits
            if (_mission.productInfo != null)
              _ProductInfoSection(info: _mission.productInfo!),

            const SizedBox(height: 12),

            // Notes
            if (_mission.notes != null && _mission.notes!.isNotEmpty)
              _Section(title: 'Notes', children: [
                Text(_mission.notes!,
                    style: const TextStyle(fontSize: 14, color: Colors.black87)),
              ]),

            const SizedBox(height: 24),

            // Boutons d'action
            _ActionButtons(
              mission: _mission,
              loading: _loading,
              onAccept:  _accept,
              onPickup:  _pickup,
              onDeliver: _deliver,
            ),
          ],
        ),
      ),
    );
  }
}

// ── Widgets internes ──────────────────────────────────────────────────────────

class _StatusBanner extends StatelessWidget {
  final Mission mission;
  const _StatusBanner({required this.mission});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: const Color(0xFF1A237E).withValues(alpha: 0.07),
        borderRadius: BorderRadius.circular(12),
      ),
      child: Row(children: [
        Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          if (mission.storeName != null)
            Text(mission.storeName!,
                style: const TextStyle(fontSize: 12, color: Colors.grey)),
          Text(mission.orderRef ?? mission.id.substring(0, 8),
              style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
          const SizedBox(height: 4),
          if (mission.isExpress)
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
              decoration: BoxDecoration(
                color: Colors.orange,
                borderRadius: BorderRadius.circular(4),
              ),
              child: const Text('EXPRESS',
                  style: TextStyle(color: Colors.white,
                      fontSize: 11, fontWeight: FontWeight.bold)),
            ),
        ])),
      ]),
    );
  }
}

class _Section extends StatelessWidget {
  final String title;
  final List<Widget> children;
  const _Section({required this.title, required this.children});

  @override
  Widget build(BuildContext context) {
    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Text(title,
          style: const TextStyle(
              fontSize: 13, fontWeight: FontWeight.bold,
              color: Colors.grey, letterSpacing: 0.5)),
      const SizedBox(height: 8),
      Card(
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
        elevation: 1,
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Column(children: children),
        ),
      ),
    ]);
  }
}

class _InfoRow extends StatelessWidget {
  final IconData icon;
  final Color? iconColor;
  final String label;
  final String value;
  const _InfoRow({required this.icon, this.iconColor,
      required this.label, required this.value});

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Icon(icon, size: 18, color: iconColor ?? Colors.grey),
        const SizedBox(width: 10),
        Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(label,
              style: const TextStyle(fontSize: 11,
                  color: Colors.grey, fontWeight: FontWeight.w500)),
          Text(value, style: const TextStyle(fontSize: 13)),
        ])),
      ]),
    );
  }
}

class _ProductInfoSection extends StatelessWidget {
  final Map<String, dynamic> info;
  const _ProductInfoSection({required this.info});

  @override
  Widget build(BuildContext context) {
    final items = (info['items'] as List?) ?? [];

    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      const Text('Produits',
          style: TextStyle(fontSize: 13, fontWeight: FontWeight.bold,
              color: Colors.grey, letterSpacing: 0.5)),
      const SizedBox(height: 8),
      Card(
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
        elevation: 1,
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Column(children: [
            ...items.map((item) => Padding(
              padding: const EdgeInsets.symmetric(vertical: 3),
              child: Row(children: [
                const Icon(Icons.inventory_2_outlined,
                    size: 16, color: Colors.grey),
                const SizedBox(width: 8),
                Expanded(child: Text(
                    '${item['name']} × ${item['quantity']}',
                    style: const TextStyle(fontSize: 13))),
              ]),
            )),
          ]),
        ),
      ),
    ]);
  }
}

class _ActionButtons extends StatelessWidget {
  final Mission mission;
  final bool loading;
  final VoidCallback onAccept;
  final VoidCallback onPickup;
  final VoidCallback onDeliver;

  const _ActionButtons({
    required this.mission,
    required this.loading,
    required this.onAccept,
    required this.onPickup,
    required this.onDeliver,
  });

  @override
  Widget build(BuildContext context) {
    if (loading) {
      return const Center(child: CircularProgressIndicator());
    }

    return switch (mission.status) {
      'available' => _btn('Accepter la mission',
          Icons.check_circle_outline, Colors.green, onAccept),
      'accepted'  => _btn('Colis récupéré — En route',
          Icons.directions_bike, Colors.blue, onPickup),
      'in_transit' => _btn('Confirmer la livraison',
          Icons.done_all, const Color(0xFF1A237E), onDeliver),
      'delivered'  => _delivered(),
      _ => const SizedBox(),
    };
  }

  Widget _btn(String label, IconData icon, Color color, VoidCallback onTap) {
    return SizedBox(
      width: double.infinity,
      height: 52,
      child: ElevatedButton.icon(
        onPressed: onTap,
        icon: Icon(icon),
        label: Text(label, style: const TextStyle(fontSize: 15)),
        style: ElevatedButton.styleFrom(
          backgroundColor: color,
          foregroundColor: Colors.white,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
        ),
      ),
    );
  }

  Widget _delivered() {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.teal.shade50,
        borderRadius: BorderRadius.circular(10),
      ),
      child: const Row(mainAxisAlignment: MainAxisAlignment.center, children: [
        Icon(Icons.check_circle, color: Colors.teal),
        SizedBox(width: 8),
        Text('Mission terminée',
            style: TextStyle(color: Colors.teal, fontWeight: FontWeight.w600)),
      ]),
    );
  }
}
