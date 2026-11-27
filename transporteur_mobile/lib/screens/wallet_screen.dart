import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import '../config.dart';
import '../services/auth_service.dart';

const _orange = Color(0xFFFF7700);
const _indigo = Color(0xFF1A237E);

class WalletScreen extends StatefulWidget {
  const WalletScreen({super.key});
  @override
  State<WalletScreen> createState() => _WalletScreenState();
}

class _WalletScreenState extends State<WalletScreen> {
  // Période active : 'day' | 'month' | 'year' | 'custom'
  String _period = 'month';

  DateTimeRange? _customRange;

  List<Map<String, dynamic>> _earnings = [];
  bool    _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  // ── Calcul des bornes ──────────────────────────────────────────────────

  DateTimeRange get _range {
    final now = DateTime.now();
    return switch (_period) {
      'day'    => DateTimeRange(
          start: DateTime(now.year, now.month, now.day),
          end:   now),
      'month'  => DateTimeRange(
          start: DateTime(now.year, now.month, 1),
          end:   now),
      'year'   => DateTimeRange(
          start: DateTime(now.year, 1, 1),
          end:   now),
      'custom' => _customRange ??
          DateTimeRange(
              start: DateTime(now.year, now.month, 1),
              end:   now),
      _        => DateTimeRange(
          start: DateTime(now.year, now.month, 1),
          end:   now),
    };
  }

  String _iso(DateTime d) => d.toUtc().toIso8601String().split('T').first;

  // ── Chargement ────────────────────────────────────────────────────────

  Future<void> _load() async {
    setState(() { _loading = true; _error = null; });
    try {
      final token = await AuthService().getToken();
      if (token == null) throw Exception('Non connecté');

      final r = _range;
      final uri = Uri.parse('$kBaseUrl/api/earnings').replace(
        queryParameters: {'from': _iso(r.start), 'to': _iso(r.end)},
      );
      final res = await http.get(uri,
          headers: {'Authorization': 'Bearer $token'});

      if (res.statusCode != 200) {
        final body = jsonDecode(res.body) as Map<String, dynamic>;
        throw Exception(body['detail'] ?? 'Erreur ${res.statusCode}');
      }

      if (mounted) {
        setState(() {
          _earnings = List<Map<String, dynamic>>.from(
              jsonDecode(res.body) as List);
          _loading  = false;
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _error   = e.toString().replaceFirst('Exception: ', '');
          _loading = false;
        });
      }
    }
  }

  // ── Sélecteur de plage personnalisée ──────────────────────────────────

  Future<void> _pickCustomRange() async {
    final now = DateTime.now();
    final picked = await showDateRangePicker(
      context:      context,
      firstDate:    DateTime(now.year - 2),
      lastDate:     now,
      initialDateRange: _customRange ??
          DateTimeRange(
              start: now.subtract(const Duration(days: 30)),
              end:   now),
      builder: (ctx, child) => Theme(
        data: Theme.of(ctx).copyWith(
          colorScheme: const ColorScheme.light(primary: _orange),
        ),
        child: child!,
      ),
    );
    if (picked != null && mounted) {
      setState(() { _customRange = picked; _period = 'custom'; });
      await _load();
    }
  }

  // ── Totaux ────────────────────────────────────────────────────────────

  int get _count => _earnings.length;

  // ── UI ────────────────────────────────────────────────────────────────

  @override
  Widget build(BuildContext context) {
    return RefreshIndicator(
      color: _orange,
      onRefresh: _load,
      child: CustomScrollView(
        slivers: [
          // ── Header avec résumé ────────────────────────────────────────
          SliverToBoxAdapter(
            child: Container(
              decoration: const BoxDecoration(
                gradient: LinearGradient(
                  colors: [_indigo, Color(0xFF283593)],
                  begin:  Alignment.topLeft,
                  end:    Alignment.bottomRight,
                ),
              ),
              padding: const EdgeInsets.fromLTRB(20, 20, 20, 28),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text('Mon Wallet',
                      style: TextStyle(
                          color: Colors.white70, fontSize: 14)),
                  const SizedBox(height: 6),
                  if (_loading)
                    const CircularProgressIndicator(color: Colors.white),
                  const SizedBox(height: 4),
                  Text(
                    '$_count livraison${_count > 1 ? 's' : ''} · ${_periodLabel()}',
                    style: const TextStyle(
                        color: Colors.white54, fontSize: 13),
                  ),
                ],
              ),
            ),
          ),

          // ── Filtres de période ────────────────────────────────────────
          SliverToBoxAdapter(
            child: Container(
              color: Colors.white,
              padding: const EdgeInsets.fromLTRB(12, 12, 12, 0),
              child: SingleChildScrollView(
                scrollDirection: Axis.horizontal,
                child: Row(children: [
                  _PeriodChip(
                    label:   "Aujourd'hui",
                    value:   'day',
                    current: _period,
                    onTap:   () => _setPeriod('day'),
                  ),
                  const SizedBox(width: 8),
                  _PeriodChip(
                    label:   'Ce mois',
                    value:   'month',
                    current: _period,
                    onTap:   () => _setPeriod('month'),
                  ),
                  const SizedBox(width: 8),
                  _PeriodChip(
                    label:   'Cette année',
                    value:   'year',
                    current: _period,
                    onTap:   () => _setPeriod('year'),
                  ),
                  const SizedBox(width: 8),
                  _PeriodChip(
                    label:   'Intervalle',
                    value:   'custom',
                    current: _period,
                    onTap:   _pickCustomRange,
                    icon:    Icons.date_range,
                  ),
                ]),
              ),
            ),
          ),

          // Plage affichée si custom
          if (_period == 'custom' && _customRange != null)
            SliverToBoxAdapter(
              child: Container(
                color: Colors.white,
                padding:
                    const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
                child: Row(children: [
                  const Icon(Icons.calendar_today,
                      size: 14, color: Colors.grey),
                  const SizedBox(width: 6),
                  Text(
                    '${_fmtDate(_customRange!.start)}  →  ${_fmtDate(_customRange!.end)}',
                    style: const TextStyle(
                        fontSize: 12, color: Colors.black54),
                  ),
                ]),
              ),
            ),

          SliverToBoxAdapter(
              child: Container(
                  color: Colors.white,
                  height: 12)),

          // ── Contenu ───────────────────────────────────────────────────
          if (_error != null)
            SliverToBoxAdapter(
              child: Padding(
                padding: const EdgeInsets.all(24),
                child: Column(children: [
                  const Icon(Icons.error_outline,
                      color: Colors.red, size: 40),
                  const SizedBox(height: 8),
                  Text(_error!,
                      textAlign: TextAlign.center,
                      style: const TextStyle(color: Colors.red)),
                  const SizedBox(height: 12),
                  TextButton(
                      onPressed: _load,
                      child: const Text('Réessayer')),
                ]),
              ),
            )
          else if (_loading)
            const SliverFillRemaining(
              child: Center(child: CircularProgressIndicator(color: _orange)),
            )
          else if (_earnings.isEmpty)
            SliverFillRemaining(
              child: Center(
                child: Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                  Icon(Icons.account_balance_wallet_outlined,
                      size: 64, color: Colors.grey.shade200),
                  const SizedBox(height: 12),
                  Text('Aucun gain pour cette période',
                      style: TextStyle(
                          color: Colors.grey.shade400, fontSize: 15)),
                ]),
              ),
            )
          else
            SliverPadding(
              padding: const EdgeInsets.fromLTRB(12, 0, 12, 80),
              sliver: SliverList.separated(
                itemCount: _earnings.length,
                separatorBuilder: (_, wi) => const SizedBox(height: 8),
                itemBuilder: (_, i) {
                  final e = _earnings[i];
                  final desc = (e['description'] as String?) ?? '—';
                  final date   = e['created_at'] != null
                      ? DateTime.tryParse(e['created_at'] as String)
                      : null;
                  final status = (e['status'] as String?) ?? 'pending';

                  return Container(
                    padding: const EdgeInsets.all(14),
                    decoration: BoxDecoration(
                      color:        Colors.white,
                      borderRadius: BorderRadius.circular(12),
                      boxShadow: const [
                        BoxShadow(
                            color:  Color(0x0A000000),
                            blurRadius: 6,
                            offset: Offset(0, 2)),
                      ],
                    ),
                    child: Row(children: [
                      // Icône statut
                      Container(
                        width: 40, height: 40,
                        decoration: BoxDecoration(
                          color: status == 'paid'
                              ? Colors.green.shade50
                              : Colors.orange.shade50,
                          shape: BoxShape.circle,
                        ),
                        child: Icon(
                          status == 'paid'
                              ? Icons.check_circle_outline
                              : Icons.hourglass_top,
                          color: status == 'paid'
                              ? Colors.green
                              : Colors.orange,
                          size: 20,
                        ),
                      ),
                      const SizedBox(width: 12),

                      // Desc + date
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(desc,
                                style: const TextStyle(
                                    fontSize: 13,
                                    fontWeight: FontWeight.w600),
                                maxLines: 2,
                                overflow: TextOverflow.ellipsis),
                            const SizedBox(height: 2),
                            Row(children: [
                              if (date != null) ...[
                                Text(_fmtDate(date),
                                    style: const TextStyle(
                                        fontSize: 11,
                                        color: Colors.black45)),
                                const SizedBox(width: 8),
                              ],
                              Container(
                                padding: const EdgeInsets.symmetric(
                                    horizontal: 6, vertical: 1),
                                decoration: BoxDecoration(
                                  color: status == 'paid'
                                      ? Colors.green.shade50
                                      : Colors.orange.shade50,
                                  borderRadius:
                                      BorderRadius.circular(4),
                                ),
                                child: Text(
                                  status == 'paid' ? 'Payé' : 'En attente',
                                  style: TextStyle(
                                      fontSize: 10,
                                      color: status == 'paid'
                                          ? Colors.green
                                          : Colors.orange,
                                      fontWeight: FontWeight.w600),
                                ),
                              ),
                            ]),
                          ],
                        ),
                      ),

                    ]),
                  );
                },
              ),
            ),
        ],
      ),
    );
  }

  void _setPeriod(String p) {
    setState(() => _period = p);
    _load();
  }

  String _periodLabel() {
    if (_period == 'custom' && _customRange != null) {
      return '${_fmtDate(_customRange!.start)} – ${_fmtDate(_customRange!.end)}';
    }
    return switch (_period) {
      'day'   => "Aujourd'hui",
      'month' => 'Ce mois',
      'year'  => 'Cette année',
      _       => '',
    };
  }

  String _fmtDate(DateTime d) =>
      '${d.day.toString().padLeft(2, '0')}/${d.month.toString().padLeft(2, '0')}/${d.year}';
}

// ── Chip période ──────────────────────────────────────────────────────────────

class _PeriodChip extends StatelessWidget {
  final String   label;
  final String   value;
  final String   current;
  final VoidCallback onTap;
  final IconData? icon;

  const _PeriodChip({
    required this.label,
    required this.value,
    required this.current,
    required this.onTap,
    this.icon,
  });

  @override
  Widget build(BuildContext context) {
    final active = current == value;
    return GestureDetector(
      onTap: onTap,
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 150),
        padding:
            const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
        decoration: BoxDecoration(
          color: active ? _orange : const Color(0xFFF5F5F5),
          borderRadius: BorderRadius.circular(20),
        ),
        child: Row(mainAxisSize: MainAxisSize.min, children: [
          if (icon != null) ...[
            Icon(icon,
                size: 14,
                color: active ? Colors.white : Colors.black54),
            const SizedBox(width: 4),
          ],
          Text(
            label,
            style: TextStyle(
                fontSize: 12,
                fontWeight:
                    active ? FontWeight.bold : FontWeight.normal,
                color: active ? Colors.white : Colors.black54),
          ),
        ]),
      ),
    );
  }
}
