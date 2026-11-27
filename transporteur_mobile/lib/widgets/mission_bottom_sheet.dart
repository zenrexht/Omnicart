import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:http/http.dart' as http;
import 'package:latlong2/latlong.dart';
import '../models/mission.dart';

const _orange = Color(0xFFFF7700);

class MissionBottomSheet extends StatefulWidget {
  final Mission mission;
  final VoidCallback? onAccept;
  final VoidCallback? onReject;
  final ScrollController? scrollController;

  const MissionBottomSheet({
    super.key,
    required this.mission,
    this.onAccept,
    this.onReject,
    this.scrollController,
  });

  @override
  State<MissionBottomSheet> createState() => _MissionBottomSheetState();
}

class _MissionBottomSheetState extends State<MissionBottomSheet> {
  List<LatLng>? _route;
  bool _loadingRoute = true;

  // ── Helpers ──────────────────────────────────────────────────────────────

  Mission get m => widget.mission;

  LatLng get _pickup   => LatLng(m.fromLat ?? 18.5432, m.fromLng ?? -72.3395);
  LatLng get _delivery => LatLng(
      m.toLat ?? (m.fromLat ?? 18.5432) + 0.02,
      m.toLng ?? (m.fromLng ?? -72.3395) + 0.02);
  LatLng get _center   => LatLng(
      (_pickup.latitude  + _delivery.latitude)  / 2,
      (_pickup.longitude + _delivery.longitude) / 2);

  double get _zoom {
    final d = m.distanceKm;
    if (d == null) return 13.0;
    if (d < 2)  return 15.0;
    if (d < 5)  return 14.0;
    if (d < 15) return 13.0;
    if (d < 30) return 12.0;
    return 11.0;
  }

  // ── Route OSRM ───────────────────────────────────────────────────────────

  @override
  void initState() {
    super.initState();
    _fetchRoute();
  }

  Future<void> _fetchRoute() async {
    // Coordonnées valides requises
    if (m.fromLat == null || m.fromLng == null ||
        m.toLat   == null || m.toLng   == null) {
      setState(() { _route = [_pickup, _delivery]; _loadingRoute = false; });
      return;
    }

    try {
      // OSRM public API (OpenStreetMap, gratuit, pas de clé)
      final url = Uri.parse(
        'http://router.project-osrm.org/route/v1/driving/'
        '${m.fromLng},${m.fromLat};${m.toLng},${m.toLat}'
        '?overview=full&geometries=geojson',
      );
      final res = await http.get(url).timeout(const Duration(seconds: 10));
      if (res.statusCode == 200) {
        final data  = jsonDecode(res.body) as Map<String, dynamic>;
        final coords = (data['routes'] as List).first['geometry']['coordinates'] as List;
        final points = coords
            .map((c) => LatLng((c[1] as num).toDouble(), (c[0] as num).toDouble()))
            .toList();
        if (mounted) setState(() { _route = points; _loadingRoute = false; });
        return;
      }
    } catch (_) {
      // Fallback : ligne droite si OSRM inaccessible
    }
    if (mounted) {
      setState(() { _route = [_pickup, _delivery]; _loadingRoute = false; });
    }
  }

  Marker _marker(LatLng pos, Color color, IconData icon) => Marker(
        point: pos, width: 36, height: 36,
        child: Icon(icon, color: color, size: 32),
      );

  // ── Build ────────────────────────────────────────────────────────────────

  @override
  Widget build(BuildContext context) {
    final routePoints = _route ?? [_pickup, _delivery];

    return Container(
      decoration: const BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
      child: Column(
        children: [
          const _DragHandle(),

          // ── Mini-carte avec la route réelle ─────────────────────────────
          SizedBox(
            height: 220,
            child: ClipRRect(
              borderRadius:
                  const BorderRadius.vertical(top: Radius.circular(24)),
              child: Stack(
                children: [
                  FlutterMap(
                    options: MapOptions(
                      initialCenter: _center,
                      initialZoom:   _zoom,
                      interactionOptions: const InteractionOptions(
                        flags: InteractiveFlag.none,
                      ),
                    ),
                    children: [
                      TileLayer(
                        urlTemplate:
                            'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
                        userAgentPackageName: 'ht.buymore.transporteur',
                      ),
                      PolylineLayer(polylines: [
                        Polyline(
                          points:      routePoints,
                          color:       _orange,
                          strokeWidth: 4.5,
                          strokeCap:   StrokeCap.round,
                          strokeJoin:  StrokeJoin.round,
                        ),
                      ]),
                      MarkerLayer(markers: [
                        _marker(_pickup,   Colors.green, Icons.radio_button_checked),
                        _marker(_delivery, Colors.red,   Icons.location_on),
                      ]),
                    ],
                  ),
                  // Indicateur de chargement de la route
                  if (_loadingRoute)
                    Positioned(
                      top: 8, right: 8,
                      child: Container(
                        padding: const EdgeInsets.all(6),
                        decoration: BoxDecoration(
                          color: Colors.white,
                          borderRadius: BorderRadius.circular(8),
                        ),
                        child: const SizedBox(
                          width: 14, height: 14,
                          child: CircularProgressIndicator(
                              strokeWidth: 2, color: _orange),
                        ),
                      ),
                    ),
                ],
              ),
            ),
          ),

          // ── Détails scrollables ──────────────────────────────────────────
          Expanded(
            child: SingleChildScrollView(
              controller: widget.scrollController,
              padding: const EdgeInsets.fromLTRB(20, 16, 20, 8),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  // En-tête : montant + badges
                  Row(children: [
                    Expanded(
                      child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                        if (m.storeName != null)
                          Text(m.storeName!,
                              style: const TextStyle(
                                  fontSize: 12, color: Colors.grey)),
                        Text(m.orderRef ?? 'Mission',
                            style: const TextStyle(
                                fontSize: 18,
                                fontWeight: FontWeight.bold)),
                      ]),
                    ),
                  ]),

                  if (m.isExpress) ...[
                    const SizedBox(height: 6),
                    Container(
                      padding: const EdgeInsets.symmetric(
                          horizontal: 10, vertical: 3),
                      decoration: BoxDecoration(
                        color: Colors.orange.shade50,
                        borderRadius: BorderRadius.circular(6),
                        border: Border.all(color: Colors.orange.shade200),
                      ),
                      child: const Row(mainAxisSize: MainAxisSize.min, children: [
                        Icon(Icons.bolt, size: 14, color: Colors.orange),
                        SizedBox(width: 4),
                        Text('EXPRESS',
                            style: TextStyle(
                                color: Colors.orange,
                                fontSize: 12,
                                fontWeight: FontWeight.bold)),
                      ]),
                    ),
                  ],

                  const SizedBox(height: 16),
                  const Divider(),
                  const SizedBox(height: 8),

                  // Trajet
                  _RouteRow(
                    icon: Icons.radio_button_checked,
                    color: Colors.green,
                    label: 'Ramassage',
                    name: m.fromName,
                    address: m.fromAddress,
                  ),
                  Padding(
                    padding: const EdgeInsets.only(left: 11),
                    child: Container(width: 2, height: 20,
                        color: Colors.grey.shade200),
                  ),
                  _RouteRow(
                    icon: Icons.location_on,
                    color: Colors.red,
                    label: 'Livraison',
                    name: m.toName ?? 'Client',
                    address: m.toAddress,
                  ),

                  if (m.distanceKm != null) ...[
                    const SizedBox(height: 12),
                    Row(children: [
                      const Icon(Icons.straighten, size: 16, color: Colors.grey),
                      const SizedBox(width: 6),
                      Text('${m.distanceKm!.toStringAsFixed(1)} km',
                          style: const TextStyle(
                              color: Colors.grey, fontSize: 13)),
                    ]),
                  ],

                  // Produits
                  if (m.productInfo != null) ...[
                    const SizedBox(height: 14),
                    const Divider(),
                    const SizedBox(height: 8),
                    const Text('Produits',
                        style: TextStyle(
                            fontSize: 13,
                            fontWeight: FontWeight.bold,
                            color: Colors.black54)),
                    const SizedBox(height: 6),
                    _ProductInfoWidget(info: m.productInfo!),
                  ],

                  // Notes
                  if (m.notes != null && m.notes!.isNotEmpty) ...[
                    const SizedBox(height: 12),
                    const Divider(),
                    const SizedBox(height: 8),
                    const Text('Notes',
                        style: TextStyle(
                            fontSize: 13,
                            fontWeight: FontWeight.bold,
                            color: Colors.black54)),
                    const SizedBox(height: 4),
                    Text(m.notes!,
                        style: const TextStyle(
                            fontSize: 13, color: Colors.black87)),
                  ],

                  const SizedBox(height: 20),
                ],
              ),
            ),
          ),

          // ── Boutons ──────────────────────────────────────────────────────
          if (m.isAvailable)
            Padding(
              padding: const EdgeInsets.fromLTRB(20, 0, 20, 20),
              child: Row(children: [
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: widget.onReject,
                    icon: const Icon(Icons.close, size: 18),
                    label: const Text('Refuser'),
                    style: OutlinedButton.styleFrom(
                      foregroundColor: Colors.red,
                      side: const BorderSide(color: Colors.red),
                      padding: const EdgeInsets.symmetric(vertical: 14),
                      shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(12)),
                    ),
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  flex: 2,
                  child: ElevatedButton.icon(
                    onPressed: widget.onAccept,
                    icon: const Icon(Icons.check, size: 18),
                    label: const Text('Accepter',
                        style: TextStyle(
                            fontSize: 15, fontWeight: FontWeight.bold)),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: _orange,
                      foregroundColor: Colors.white,
                      elevation: 0,
                      padding: const EdgeInsets.symmetric(vertical: 14),
                      shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(12)),
                    ),
                  ),
                ),
              ]),
            ),

          SizedBox(height: MediaQuery.of(context).padding.bottom + 8),
        ],
      ),
    );
  }
}

// ── Widgets privés ────────────────────────────────────────────────────────────

class _DragHandle extends StatelessWidget {
  const _DragHandle();
  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.only(top: 10, bottom: 4),
        child: Center(
          child: Container(
            width: 36, height: 4,
            decoration: BoxDecoration(
                color: Colors.grey.shade300,
                borderRadius: BorderRadius.circular(2)),
          ),
        ),
      );
}

class _ProductInfoWidget extends StatelessWidget {
  final Map<String, dynamic> info;
  const _ProductInfoWidget({required this.info});

  @override
  Widget build(BuildContext context) {
    final items = info['items'];
    if (items is List) {
      return Column(
        children: items.map<Widget>((item) => Padding(
          padding: const EdgeInsets.symmetric(vertical: 2),
          child: Row(children: [
            const Icon(Icons.inventory_2_outlined, size: 14, color: Colors.grey),
            const SizedBox(width: 6),
            Expanded(child: Text(
              item is Map
                  ? '${item['name'] ?? item} × ${item['quantity'] ?? ''}'
                  : item.toString(),
              style: const TextStyle(fontSize: 13),
            )),
          ]),
        )).toList(),
      );
    }
    final display = items != null
        ? items.toString()
        : info.entries.map((e) => '${e.key}: ${e.value}').join(' · ');
    return Row(children: [
      const Icon(Icons.inventory_2_outlined, size: 14, color: Colors.grey),
      const SizedBox(width: 6),
      Expanded(child: Text(display, style: const TextStyle(fontSize: 13))),
    ]);
  }
}

class _RouteRow extends StatelessWidget {
  final IconData icon;
  final Color    color;
  final String   label;
  final String   name;
  final String   address;

  const _RouteRow({
    required this.icon,
    required this.color,
    required this.label,
    required this.name,
    required this.address,
  });

  @override
  Widget build(BuildContext context) {
    return Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Icon(icon, color: color, size: 20),
      const SizedBox(width: 10),
      Expanded(child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
        Text(label,
            style: const TextStyle(
                fontSize: 11, color: Colors.grey, fontWeight: FontWeight.w500)),
        Text(name,
            style: const TextStyle(
                fontSize: 14, fontWeight: FontWeight.w600)),
        Text(address,
            style: const TextStyle(fontSize: 12, color: Colors.black54),
            maxLines: 2, overflow: TextOverflow.ellipsis),
      ])),
    ]);
  }
}
