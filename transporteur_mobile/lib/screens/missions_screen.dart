import 'package:flutter/material.dart';
import '../models/mission.dart';
import '../providers/mission_provider.dart';
import '../widgets/mission_bottom_sheet.dart';

const _orange = Color(0xFFFF7700);

class MissionsScreen extends StatefulWidget {
  final MissionProvider provider;
  const MissionsScreen({super.key, required this.provider});

  @override
  State<MissionsScreen> createState() => _MissionsScreenState();
}

class _MissionsScreenState extends State<MissionsScreen> {
  String _filter = 'all';

  static const _filters = [
    ('all',        'Toutes',       Colors.black87),
    ('available',  'Disponibles',  Colors.green),
    ('accepted',   'Acceptées',    Colors.blue),
    ('in_transit', 'En route',     Colors.orange),
    ('delivered',  'Livrées',      Colors.teal),
    ('cancelled',  'Annulées',     Colors.red),
  ];

  List<Mission> get _filtered {
    final all = [...widget.provider.available, ...widget.provider.mine];
    if (_filter == 'all') return all;
    return all.where((m) => m.status == _filter).toList();
  }

  String _statusLabel(String s) {
    return switch (s) {
      'available'  => 'Disponible',
      'accepted'   => 'Acceptée',
      'in_transit' => 'En route',
      'delivered'  => 'Livrée',
      'cancelled'  => 'Annulée',
      _            => s,
    };
  }

  Color _statusColor(String s) {
    return switch (s) {
      'available'  => Colors.green,
      'accepted'   => Colors.blue,
      'in_transit' => Colors.orange,
      'delivered'  => Colors.teal,
      'cancelled'  => Colors.red,
      _            => Colors.grey,
    };
  }

  IconData _statusIcon(String s) {
    return switch (s) {
      'available'  => Icons.inbox_outlined,
      'accepted'   => Icons.check_circle_outline,
      'in_transit' => Icons.directions_bike,
      'delivered'  => Icons.done_all,
      'cancelled'  => Icons.cancel_outlined,
      _            => Icons.circle_outlined,
    };
  }

  void _openSheet(Mission m) {
    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (_) => DraggableScrollableSheet(
        initialChildSize: 0.75,
        minChildSize:     0.40,
        maxChildSize:     0.95,
        snap:             true,
        snapSizes:        const [0.40, 0.75, 0.95],
        builder: (ctx, scrollCtrl) => MissionBottomSheet(
          mission:          m,
          scrollController: scrollCtrl,
          onAccept: m.isAvailable
              ? () async {
                  Navigator.pop(context);
                  final ok = await widget.provider.acceptMission(m.id);
                  if (mounted) {
                    ScaffoldMessenger.of(context).showSnackBar(SnackBar(
                      content: Text(ok
                          ? 'Mission acceptée !'
                          : widget.provider.error ?? 'Erreur'),
                      backgroundColor: ok ? Colors.green : Colors.red,
                    ));
                  }
                }
              : null,
          onReject: () => Navigator.pop(context),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: widget.provider,
      builder: (context, _) {
        final missions = _filtered;
        return Column(
          children: [
            // ── Filtres ────────────────────────────────────────────────────
            Container(
              color: Colors.white,
              padding: const EdgeInsets.fromLTRB(12, 12, 12, 4),
              child: SingleChildScrollView(
                scrollDirection: Axis.horizontal,
                child: Row(
                  children: _filters.map((f) {
                    final (value, label, color) = f;
                    final active = _filter == value;
                    final count  = value == 'all'
                        ? (widget.provider.available.length +
                            widget.provider.mine.length)
                        : [...widget.provider.available,
                              ...widget.provider.mine]
                            .where((m) => m.status == value)
                            .length;
                    return Padding(
                      padding: const EdgeInsets.only(right: 8),
                      child: GestureDetector(
                        onTap: () => setState(() => _filter = value),
                        child: AnimatedContainer(
                          duration: const Duration(milliseconds: 150),
                          padding: const EdgeInsets.symmetric(
                              horizontal: 14, vertical: 8),
                          decoration: BoxDecoration(
                            color: active
                                ? (value == 'all' ? _orange : color)
                                    .withValues(alpha: 0.12)
                                : const Color(0xFFF5F5F5),
                            borderRadius: BorderRadius.circular(20),
                            border: Border.all(
                              color: active
                                  ? (value == 'all' ? _orange : color)
                                  : Colors.transparent,
                              width: 1.5,
                            ),
                          ),
                          child: Row(children: [
                            Text(
                              label,
                              style: TextStyle(
                                fontSize: 13,
                                fontWeight: active
                                    ? FontWeight.bold
                                    : FontWeight.normal,
                                color: active
                                    ? (value == 'all' ? _orange : color)
                                    : Colors.black54,
                              ),
                            ),
                            const SizedBox(width: 5),
                            Container(
                              padding: const EdgeInsets.symmetric(
                                  horizontal: 6, vertical: 1),
                              decoration: BoxDecoration(
                                color: active
                                    ? (value == 'all' ? _orange : color)
                                    : Colors.black12,
                                borderRadius: BorderRadius.circular(8),
                              ),
                              child: Text(
                                '$count',
                                style: TextStyle(
                                  fontSize: 11,
                                  fontWeight: FontWeight.bold,
                                  color: active
                                      ? Colors.white
                                      : Colors.black54,
                                ),
                              ),
                            ),
                          ]),
                        ),
                      ),
                    );
                  }).toList(),
                ),
              ),
            ),
            const Divider(height: 1),

            // ── Liste ──────────────────────────────────────────────────────
            Expanded(
              child: missions.isEmpty
                  ? _EmptyState(filter: _filter)
                  : RefreshIndicator(
                      color: _orange,
                      onRefresh: widget.provider.loadMissions,
                      child: ListView.separated(
                        padding: const EdgeInsets.fromLTRB(12, 12, 12, 80),
                        itemCount:   missions.length,
                        separatorBuilder: (_, idx) =>
                            const SizedBox(height: 8),
                        itemBuilder:     (_, i) {
                          final m = missions[i];
                          return _MissionListTile(
                            mission:      m,
                            statusLabel:  _statusLabel(m.status),
                            statusColor:  _statusColor(m.status),
                            statusIcon:   _statusIcon(m.status),
                            onTap:        () => _openSheet(m),
                          );
                        },
                      ),
                    ),
            ),
          ],
        );
      },
    );
  }
}

// ── Widgets ───────────────────────────────────────────────────────────────────

class _MissionListTile extends StatelessWidget {
  final Mission    mission;
  final String     statusLabel;
  final Color      statusColor;
  final IconData   statusIcon;
  final VoidCallback onTap;

  const _MissionListTile({
    required this.mission,
    required this.statusLabel,
    required this.statusColor,
    required this.statusIcon,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: onTap,
      child: Container(
        padding: const EdgeInsets.all(14),
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(14),
          boxShadow: const [
            BoxShadow(
                color: Color(0x0F000000), blurRadius: 8, offset: Offset(0, 2))
          ],
        ),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          // Ligne 1 : status + montant
          Row(children: [
            Container(
              padding:
                  const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
              decoration: BoxDecoration(
                color: statusColor.withValues(alpha: 0.12),
                borderRadius: BorderRadius.circular(6),
              ),
              child: Row(mainAxisSize: MainAxisSize.min, children: [
                Icon(statusIcon, size: 12, color: statusColor),
                const SizedBox(width: 4),
                Text(statusLabel,
                    style: TextStyle(
                        color: statusColor,
                        fontSize: 11,
                        fontWeight: FontWeight.w600)),
              ]),
            ),
            if (mission.isExpress) ...[
              const SizedBox(width: 6),
              Container(
                padding: const EdgeInsets.symmetric(
                    horizontal: 6, vertical: 3),
                decoration: BoxDecoration(
                  color: Colors.orange.shade50,
                  borderRadius: BorderRadius.circular(6),
                ),
                child: const Row(mainAxisSize: MainAxisSize.min, children: [
                  Icon(Icons.bolt, size: 12, color: Colors.orange),
                  Text('EXPRESS',
                      style: TextStyle(
                          color: Colors.orange,
                          fontSize: 10,
                          fontWeight: FontWeight.bold)),
                ]),
              ),
            ],
          ]),

          const SizedBox(height: 10),

          // Ligne 2 : trajet
          Row(children: [
            const Icon(Icons.radio_button_checked,
                size: 14, color: Colors.green),
            const SizedBox(width: 6),
            Expanded(
              child: Text(
                mission.fromAddress,
                style:    const TextStyle(fontSize: 13),
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
              ),
            ),
          ]),
          Padding(
            padding: const EdgeInsets.only(left: 6),
            child: Container(
                width: 1.5, height: 10, color: Colors.grey.shade200),
          ),
          Row(children: [
            const Icon(Icons.location_on, size: 14, color: Colors.red),
            const SizedBox(width: 6),
            Expanded(
              child: Text(
                mission.toAddress,
                style:    const TextStyle(fontSize: 13),
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
              ),
            ),
          ]),

          // Ligne 3 : distance + date
          const SizedBox(height: 8),
          Row(children: [
            if (mission.distanceKm != null) ...[
              const Icon(Icons.straighten, size: 12, color: Colors.grey),
              const SizedBox(width: 4),
              Text('${mission.distanceKm!.toStringAsFixed(1)} km',
                  style: const TextStyle(
                      fontSize: 11, color: Colors.grey)),
              const SizedBox(width: 12),
            ],
            const Icon(Icons.access_time, size: 12, color: Colors.grey),
            const SizedBox(width: 4),
            Text(
              _fmtDate(mission.createdAt),
              style: const TextStyle(fontSize: 11, color: Colors.grey),
            ),
          ]),
        ]),
      ),
    );
  }

  String _fmtDate(DateTime dt) {
    final now = DateTime.now();
    if (dt.year == now.year &&
        dt.month == now.month &&
        dt.day == now.day) {
      return '${dt.hour.toString().padLeft(2, '0')}:${dt.minute.toString().padLeft(2, '0')}';
    }
    return '${dt.day}/${dt.month}/${dt.year}';
  }
}

class _EmptyState extends StatelessWidget {
  final String filter;
  const _EmptyState({required this.filter});

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Column(mainAxisAlignment: MainAxisAlignment.center, children: [
        Icon(Icons.inbox_outlined,
            size: 64, color: Colors.grey.shade200),
        const SizedBox(height: 12),
        Text(
          filter == 'all'
              ? 'Aucune mission'
              : 'Aucune mission "$filter"',
          style: TextStyle(color: Colors.grey.shade400, fontSize: 15),
        ),
      ]),
    );
  }
}
