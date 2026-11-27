import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';
import '../models/mission.dart';
import '../providers/mission_provider.dart';
import '../widgets/mission_bottom_sheet.dart';

const _orange   = Color(0xFFFF7700);
const _indigo   = Color(0xFF1A237E);
const _cream    = Color(0xFFFFF8F0);
const _defaultCenter = LatLng(18.5432, -72.3395);

class HomeScreen extends StatefulWidget {
  final MissionProvider provider;
  const HomeScreen({super.key, required this.provider});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  final MapController _mapCtrl = MapController();
  Mission? _selected;

  void _focusMission(Mission m) {
    if (m.fromLat != null && m.fromLng != null) {
      _mapCtrl.move(LatLng(m.fromLat!, m.fromLng!), 14.0);
    }
  }

  void _openBottomSheet(Mission m) {
    setState(() => _selected = m);
    _focusMission(m);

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
          onAccept: () async {
            Navigator.pop(context);
            final ok = await widget.provider.acceptMission(m.id);
            if (mounted) {
              ScaffoldMessenger.of(context).showSnackBar(SnackBar(
                content: Text(ok ? 'Mission acceptée !' : widget.provider.error ?? 'Erreur'),
                backgroundColor: ok ? Colors.green : Colors.red,
              ));
            }
          },
          onReject: () => Navigator.pop(context),
        ),
      ),
    ).then((_) {
      if (mounted) setState(() => _selected = null);
    });
  }

  @override
  Widget build(BuildContext context) {
    final mp       = widget.provider;
    final missions = mp.available;

    return ListenableBuilder(
      listenable: mp,
      builder: (context, _) {
        return Stack(
          children: [
            // ── Carte OSM ─────────────────────────────────────────────────
            FlutterMap(
              mapController: _mapCtrl,
              options: const MapOptions(
                initialCenter: _defaultCenter,
                initialZoom:   13.0,
              ),
              children: [
                TileLayer(
                  urlTemplate: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
                  userAgentPackageName: 'ht.buymore.transporteur',
                ),
                MarkerLayer(
                  markers: missions
                      .where((m) => m.fromLat != null && m.fromLng != null)
                      .map((m) => Marker(
                            point: LatLng(m.fromLat!, m.fromLng!),
                            width: 44, height: 44,
                            child: GestureDetector(
                              onTap: () => _openBottomSheet(m),
                              child: _MapPin(express: m.isExpress,
                                  selected: _selected?.id == m.id),
                            ),
                          ))
                      .toList(),
                ),
              ],
            ),

            // ── Top bar ───────────────────────────────────────────────────
            Positioned(
              top: 0, left: 0, right: 0,
              child: SafeArea(
                child: Padding(
                  padding: const EdgeInsets.fromLTRB(16, 8, 16, 0),
                  child: Row(children: [
                    _TopPill(
                      icon:  mp.wsConnected ? Icons.wifi : Icons.wifi_off,
                      label: mp.wsConnected ? 'En ligne' : 'Reconnexion…',
                      color: mp.wsConnected ? Colors.green : Colors.orange,
                    ),
                    const Spacer(),
                    _IconBtn(Icons.refresh, onTap: mp.loadMissions),
                  ]),
                ),
              ),
            ),

            // ── Panel missions ────────────────────────────────────────────
            DraggableScrollableSheet(
              initialChildSize: 0.42,
              minChildSize:     0.14,
              maxChildSize:     0.82,
              snap:             true,
              snapSizes:        const [0.14, 0.42, 0.82],
              builder: (ctx, scrollCtrl) => Container(
                decoration: const BoxDecoration(
                  color: Colors.white,
                  borderRadius: BorderRadius.vertical(top: Radius.circular(28)),
                  boxShadow: [BoxShadow(
                      color: Color(0x28000000), blurRadius: 20, offset: Offset(0, -4))],
                ),
                child: Column(
                  children: [
                    // Drag handle
                    GestureDetector(
                      onVerticalDragUpdate: (d) =>
                          scrollCtrl.position.moveTo(
                              scrollCtrl.offset - d.delta.dy, clamp: false),
                      child: const _DragHandle(),
                    ),

                    // Header
                    Padding(
                      padding: const EdgeInsets.fromLTRB(16, 0, 16, 10),
                      child: Row(children: [
                        const Text('Missions disponibles',
                            style: TextStyle(
                                fontSize: 17,
                                fontWeight: FontWeight.bold,
                                color: Color(0xFF1A1A2E))),
                        const SizedBox(width: 8),
                        _CountBadge(count: missions.length),
                      ]),
                    ),

                    // Grille 2 colonnes style carte référence
                    Expanded(
                      child: missions.isEmpty
                          ? const _EmptyState()
                          : GridView.builder(
                              controller: scrollCtrl,
                              padding: const EdgeInsets.fromLTRB(12, 0, 12, 90),
                              gridDelegate:
                                  const SliverGridDelegateWithFixedCrossAxisCount(
                                crossAxisCount:   2,
                                crossAxisSpacing: 12,
                                mainAxisSpacing:  12,
                                childAspectRatio: 0.88,
                              ),
                              itemCount: missions.length,
                              itemBuilder: (_, i) => _MissionCard(
                                mission:  missions[i],
                                selected: _selected?.id == missions[i].id,
                                onTap: () => _openBottomSheet(missions[i]),
                              ),
                            ),
                    ),
                  ],
                ),
              ),
            ),
          ],
        );
      },
    );
  }
}

// ── Widgets privés ────────────────────────────────────────────────────────────

class _MapPin extends StatelessWidget {
  final bool express;
  final bool selected;
  const _MapPin({required this.express, required this.selected});

  @override
  Widget build(BuildContext context) => AnimatedContainer(
        duration: const Duration(milliseconds: 200),
        decoration: BoxDecoration(
          color: express ? _orange : _indigo,
          shape: BoxShape.circle,
          border: Border.all(
              color: selected ? Colors.white : Colors.white, width: 2.5),
          boxShadow: [BoxShadow(
              color: (express ? _orange : _indigo).withValues(alpha: 0.4),
              blurRadius: selected ? 12 : 6)],
        ),
        child: const Icon(Icons.local_shipping, color: Colors.white, size: 20),
      );
}

class _TopPill extends StatelessWidget {
  final IconData icon;
  final String label;
  final Color color;
  const _TopPill({required this.icon, required this.label, required this.color});

  @override
  Widget build(BuildContext context) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 7),
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(20),
          boxShadow: const [BoxShadow(color: Color(0x22000000), blurRadius: 8)],
        ),
        child: Row(mainAxisSize: MainAxisSize.min, children: [
          Icon(icon, size: 15, color: color),
          const SizedBox(width: 6),
          Text(label, style: TextStyle(
              fontSize: 12, fontWeight: FontWeight.w600, color: color)),
        ]),
      );
}

class _IconBtn extends StatelessWidget {
  final IconData icon;
  final VoidCallback onTap;
  const _IconBtn(this.icon, {required this.onTap});

  @override
  Widget build(BuildContext context) => GestureDetector(
        onTap: onTap,
        child: Container(
          padding: const EdgeInsets.all(9),
          decoration: BoxDecoration(
            color: Colors.white,
            shape: BoxShape.circle,
            boxShadow: const [BoxShadow(color: Color(0x22000000), blurRadius: 8)],
          ),
          child: Icon(icon, size: 20, color: _indigo),
        ),
      );
}

class _CountBadge extends StatelessWidget {
  final int count;
  const _CountBadge({required this.count});

  @override
  Widget build(BuildContext context) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 3),
        decoration: BoxDecoration(
            color: _orange, borderRadius: BorderRadius.circular(12)),
        child: Text('$count',
            style: const TextStyle(
                color: Colors.white, fontSize: 12, fontWeight: FontWeight.bold)),
      );
}

class _DragHandle extends StatelessWidget {
  const _DragHandle();
  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.only(top: 12, bottom: 8),
        child: Center(
          child: Container(
            width: 38, height: 4,
            decoration: BoxDecoration(
                color: Colors.grey.shade300,
                borderRadius: BorderRadius.circular(2)),
          ),
        ),
      );
}

class _EmptyState extends StatelessWidget {
  const _EmptyState();
  @override
  Widget build(BuildContext context) => const Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Icon(Icons.inbox_outlined, size: 44, color: Color(0xFFDDDDDD)),
          SizedBox(height: 10),
          Text('Aucune mission disponible',
              style: TextStyle(color: Colors.black38, fontSize: 13)),
        ],
      );
}

// ── Card de mission (style carte référence) ───────────────────────────────────

class _MissionCard extends StatelessWidget {
  final Mission     mission;
  final bool        selected;
  final VoidCallback onTap;

  const _MissionCard({
    required this.mission,
    required this.selected,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    final isExpress = mission.isExpress;

    return GestureDetector(
      onTap: onTap,
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 180),
        decoration: BoxDecoration(
          color: selected ? _cream : Colors.white,
          borderRadius: BorderRadius.circular(20),
          border: Border.all(
            color: selected ? _orange : _orange.withValues(alpha: 0.35),
            width: selected ? 2.5 : 1.5,
          ),
          boxShadow: [
            BoxShadow(
              color: _orange.withValues(alpha: selected ? 0.18 : 0.08),
              blurRadius: selected ? 12 : 6,
              offset: const Offset(0, 3),
            ),
          ],
        ),
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [

            // ── Ligne 1 : icône store + badge prix ──────────────────────
            Row(children: [
              // Avatar store (initiales)
              Container(
                width: 44, height: 44,
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  color: isExpress
                      ? _orange.withValues(alpha: 0.12)
                      : _indigo.withValues(alpha: 0.10),
                  border: Border.all(
                    color: isExpress ? _orange : _indigo,
                    width: 2,
                  ),
                ),
                child: Center(
                  child: Text(
                    (mission.storeName ?? mission.fromName)
                        .substring(0, 1)
                        .toUpperCase(),
                    style: TextStyle(
                      fontSize: 18,
                      fontWeight: FontWeight.bold,
                      color: isExpress ? _orange : _indigo,
                    ),
                  ),
                ),
              ),

              const Spacer(),
            ]),

            const SizedBox(height: 8),

            // ── Badge type + nom store ───────────────────────────────────
            Row(children: [
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                decoration: BoxDecoration(
                  color: isExpress ? Colors.orange.shade100 : Colors.indigo.shade50,
                  borderRadius: BorderRadius.circular(6),
                ),
                child: Row(mainAxisSize: MainAxisSize.min, children: [
                  Text(
                    isExpress ? '⚡' : '📦',
                    style: const TextStyle(fontSize: 9),
                  ),
                  const SizedBox(width: 2),
                  Text(
                    isExpress ? 'EXP' : 'STD',
                    style: TextStyle(
                      fontSize: 9,
                      fontWeight: FontWeight.bold,
                      color: isExpress ? Colors.orange.shade800 : _indigo,
                    ),
                  ),
                ]),
              ),
            ]),

            const SizedBox(height: 5),

            // Nom de la boutique
            Text(
              mission.storeName ?? mission.fromName,
              style: const TextStyle(
                fontWeight: FontWeight.bold,
                fontSize: 13,
                color: Color(0xFF1A1A2E),
              ),
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
            ),

            // Adresse ramassage
            Text(
              mission.fromAddress,
              style: const TextStyle(fontSize: 10, color: Colors.black45),
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
            ),

            const Spacer(),

            // ── Ligne infos : distance + adresse livraison ──────────────
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 5),
              decoration: BoxDecoration(
                color: const Color(0xFFF5F5F5),
                borderRadius: BorderRadius.circular(10),
              ),
              child: Row(children: [
                // Distance
                if (mission.distanceKm != null) ...[
                  const Icon(Icons.near_me_outlined, size: 11, color: _orange),
                  const SizedBox(width: 3),
                  Text(
                    '${mission.distanceKm!.toStringAsFixed(1)} km',
                    style: const TextStyle(
                        fontSize: 10,
                        fontWeight: FontWeight.w600,
                        color: Color(0xFF444444)),
                  ),
                  Container(
                    margin: const EdgeInsets.symmetric(horizontal: 6),
                    width: 1, height: 10,
                    color: Colors.grey.shade300,
                  ),
                ],
                // Destination (tronquée)
                Expanded(
                  child: Text(
                    mission.toAddress,
                    style: const TextStyle(fontSize: 9, color: Colors.black54),
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                  ),
                ),
              ]),
            ),
          ],
        ),
      ),
    );
  }
}
