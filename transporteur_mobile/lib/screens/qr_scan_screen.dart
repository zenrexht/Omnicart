import 'package:flutter/material.dart';
import 'package:mobile_scanner/mobile_scanner.dart';
import 'package:provider/provider.dart';
import '../providers/auth_provider.dart';
import '../providers/mission_provider.dart';
import '../services/api_service.dart';
import 'mission_detail_screen.dart';

const _orange = Color(0xFFFF7700);
const _indigo = Color(0xFF1A237E);

class QrScanScreen extends StatefulWidget {
  final MissionProvider provider;
  final ApiService api;

  const QrScanScreen({
    super.key,
    required this.provider,
    required this.api,
  });

  @override
  State<QrScanScreen> createState() => _QrScanScreenState();
}

class _QrScanScreenState extends State<QrScanScreen> {
  bool _processing = false;
  bool _scanned    = false;

  // Saisie manuelle
  final _codeController = TextEditingController();
  bool _showManual = false;

  @override
  void dispose() {
    _codeController.dispose();
    super.dispose();
  }

  // ── Résolution commune : mission_id ou tracking_code ─────────────────────

  Future<void> _resolveCode(String raw) async {
    if (_processing) return;
    setState(() => _processing = true);

    try {
      final mission = await _fetchMission(raw.trim());
      if (!mounted) return;

      // Vérifier que la mission a été acceptée par le livreur connecté
      final currentUser = context.read<AuthProvider>().user;
      final myId        = currentUser?.id;

      if (mission.livreurId == null || mission.livreurId!.isEmpty) {
        // Mission non encore acceptée par personne
        _showAccessDenied(
          'Mission non assignée',
          'Cette mission n\'a pas encore été acceptée par un livreur.',
        );
        return;
      }

      if (myId != null && mission.livreurId != myId) {
        // Mission acceptée par un autre livreur
        _showAccessDenied(
          'Mission non autorisée',
          'Cette mission a été acceptée par un autre livreur.\nVous ne pouvez pas y accéder.',
        );
        return;
      }

      await Navigator.of(context).push(
        MaterialPageRoute(
          builder: (_) => MissionDetailScreen(
            mission:  mission,
            provider: widget.provider,
          ),
        ),
      );
      setState(() {
        _processing = false;
        _scanned    = false;
        _codeController.clear();
      });
    } catch (e) {
      if (!mounted) return;
      _showError(e.toString().replaceFirst('Exception: ', ''));
      setState(() {
        _processing = false;
        _scanned    = false;
      });
    }
  }

  void _showAccessDenied(String title, String message) {
    setState(() {
      _processing = false;
      _scanned    = false;
    });
    showDialog<void>(
      context: context,
      builder: (_) => AlertDialog(
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
        title: Row(children: [
          const Icon(Icons.lock_outline, color: Colors.red),
          const SizedBox(width: 10),
          Text(title, style: const TextStyle(fontSize: 16)),
        ]),
        content: Text(message, style: const TextStyle(fontSize: 14)),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('OK', style: TextStyle(color: _orange)),
          ),
        ],
      ),
    );
  }

  /// Détecte automatiquement le format du code et charge la mission.
  /// Formats acceptés :
  ///   - IC_MISSION:{uuid}  → mission_id direct (format QR)
  ///   - IC-XXXX-XXXX       → tracking code (format étiquette)
  ///   - {uuid}             → mission_id direct
  Future<dynamic> _fetchMission(String code) {
    if (code.startsWith('IC_MISSION:')) {
      final id = code.substring('IC_MISSION:'.length).trim();
      return widget.api.getMissionById(id);
    }
    if (code.toUpperCase().startsWith('IC-')) {
      return widget.api.getMissionByTrackingCode(code.toUpperCase());
    }
    // Fallback : essayer comme mission_id directement
    return widget.api.getMissionById(code);
  }

  // ── Détection QR ─────────────────────────────────────────────────────────

  Future<void> _onDetect(BarcodeCapture capture) async {
    if (_processing || _scanned || _showManual) return;
    final raw = capture.barcodes.firstOrNull?.rawValue;
    if (raw == null || raw.isEmpty) return;
    setState(() => _scanned = true);
    await _resolveCode(raw);
  }

  // ── Validation saisie manuelle ────────────────────────────────────────────

  Future<void> _submitManual() async {
    final code = _codeController.text.trim();
    if (code.isEmpty) return;
    FocusScope.of(context).unfocus();
    await _resolveCode(code);
  }

  void _showError(String msg) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(msg),
        backgroundColor: Colors.red.shade700,
        behavior: SnackBarBehavior.floating,
      ),
    );
  }

  // ── UI ───────────────────────────────────────────────────────────────────

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.black,
      appBar: AppBar(
        backgroundColor: _indigo,
        foregroundColor: Colors.white,
        title: Text(_showManual ? 'Saisie manuelle' : 'Scanner un colis'),
        actions: [
          if (_processing)
            const Padding(
              padding: EdgeInsets.only(right: 16),
              child: Center(
                child: SizedBox(
                  width: 20, height: 20,
                  child: CircularProgressIndicator(
                    color: Colors.white, strokeWidth: 2,
                  ),
                ),
              ),
            )
          else
            IconButton(
              tooltip: _showManual ? 'Scanner' : 'Saisie manuelle',
              icon: Icon(_showManual ? Icons.qr_code_scanner : Icons.keyboard),
              onPressed: () {
                setState(() {
                  _showManual = !_showManual;
                  _codeController.clear();
                  _scanned = false;
                });
              },
            ),
        ],
      ),

      body: _showManual ? _buildManualInput() : _buildScanner(),
    );
  }

  // ── Mode caméra ───────────────────────────────────────────────────────────

  Widget _buildScanner() {
    return Stack(
      children: [
        MobileScanner(onDetect: _onDetect),

        // Cadre de scan
        Center(
          child: Container(
            width: 250, height: 250,
            decoration: BoxDecoration(
              border: Border.all(color: _orange, width: 3),
              borderRadius: BorderRadius.circular(12),
            ),
            child: Stack(children: [
              _Corner(top: true,  left: true),
              _Corner(top: true,  left: false),
              _Corner(top: false, left: true),
              _Corner(top: false, left: false),
            ]),
          ),
        ),

        // Instructions + bouton saisie manuelle
        Positioned(
          bottom: 48,
          left: 0, right: 0,
          child: Column(
            children: [
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 10),
                margin: const EdgeInsets.symmetric(horizontal: 40),
                decoration: BoxDecoration(
                  color: Colors.black.withValues(alpha: 0.6),
                  borderRadius: BorderRadius.circular(8),
                ),
                child: const Text(
                  'Pointez la caméra sur le QR code\ndu bon de livraison',
                  textAlign: TextAlign.center,
                  style: TextStyle(color: Colors.white, fontSize: 14),
                ),
              ),
              const SizedBox(height: 16),
              TextButton.icon(
                onPressed: () => setState(() {
                  _showManual = true;
                  _scanned    = false;
                }),
                icon: const Icon(Icons.keyboard, color: _orange),
                label: const Text(
                  'Scanner ne fonctionne pas ? Saisir le code',
                  style: TextStyle(color: _orange, fontSize: 13),
                ),
              ),
            ],
          ),
        ),

        if (_processing)
          Container(
            color: Colors.black.withValues(alpha: 0.45),
            child: const Center(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  CircularProgressIndicator(color: _orange),
                  SizedBox(height: 16),
                  Text(
                    'Chargement de la mission...',
                    style: TextStyle(color: Colors.white, fontSize: 16),
                  ),
                ],
              ),
            ),
          ),
      ],
    );
  }

  // ── Mode saisie manuelle ──────────────────────────────────────────────────

  Widget _buildManualInput() {
    return Container(
      color: const Color(0xFF0F0C29),
      child: SingleChildScrollView(
        padding: const EdgeInsets.all(24),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
          const SizedBox(height: 24),

          // Icône
          const Icon(Icons.qr_code_2, size: 64, color: _orange),
          const SizedBox(height: 24),

          // Titre
          const Text(
            'Entrer le code manuellement',
            textAlign: TextAlign.center,
            style: TextStyle(
              color: Colors.white,
              fontSize: 18,
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 8),
          const Text(
            'Tapez le code imprimé sous le QR code\ndu bon de livraison',
            textAlign: TextAlign.center,
            style: TextStyle(color: Colors.white54, fontSize: 13),
          ),

          const SizedBox(height: 32),

          // Champ de saisie
          Container(
            decoration: BoxDecoration(
              color: Colors.white.withValues(alpha: 0.1),
              borderRadius: BorderRadius.circular(16),
              border: Border.all(color: _orange.withValues(alpha: 0.5)),
            ),
            child: TextField(
              controller: _codeController,
              autofocus: true,
              textCapitalization: TextCapitalization.characters,
              textAlign: TextAlign.center,
              style: const TextStyle(
                color: Colors.white,
                fontSize: 20,
                fontWeight: FontWeight.bold,
                letterSpacing: 2,
              ),
              decoration: const InputDecoration(
                hintText: 'IC-XXXX-XXXX',
                hintStyle: TextStyle(
                  color: Colors.white30,
                  fontSize: 18,
                  letterSpacing: 2,
                ),
                border: InputBorder.none,
                contentPadding: EdgeInsets.symmetric(
                  horizontal: 20, vertical: 18,
                ),
              ),
              onSubmitted: (_) => _submitManual(),
            ),
          ),

          const SizedBox(height: 8),
          const Text(
            'Format accepté : IC-XXXX-XXXX ou code mission',
            textAlign: TextAlign.center,
            style: TextStyle(color: Colors.white30, fontSize: 11),
          ),

          const SizedBox(height: 24),

          // Bouton rechercher
          SizedBox(
            height: 52,
            child: ElevatedButton.icon(
              onPressed: _processing ? null : _submitManual,
              icon: _processing
                  ? const SizedBox(
                      width: 18, height: 18,
                      child: CircularProgressIndicator(
                        color: Colors.white, strokeWidth: 2,
                      ),
                    )
                  : const Icon(Icons.search),
              label: Text(
                _processing ? 'Recherche...' : 'Trouver la mission',
                style: const TextStyle(fontSize: 16),
              ),
              style: ElevatedButton.styleFrom(
                backgroundColor: _orange,
                foregroundColor: Colors.white,
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(14),
                ),
              ),
            ),
          ),

          const SizedBox(height: 16),

          // Retour scanner
          TextButton.icon(
            onPressed: () => setState(() {
              _showManual = false;
              _codeController.clear();
            }),
            icon: const Icon(Icons.qr_code_scanner, color: Colors.white38),
            label: const Text(
              'Revenir au scanner',
              style: TextStyle(color: Colors.white38),
            ),
          ),
          ],
        ),      // Column
      ),        // SingleChildScrollView
    );          // Container
  }
}

class _Corner extends StatelessWidget {
  final bool top;
  final bool left;
  const _Corner({required this.top, required this.left});

  @override
  Widget build(BuildContext context) {
    return Positioned(
      top:    top  ? -1 : null,
      bottom: top  ? null : -1,
      left:   left ? -1 : null,
      right:  left ? null : -1,
      child: Container(
        width: 24, height: 24,
        decoration: BoxDecoration(
          border: Border(
            top:    top  ? const BorderSide(color: Colors.white, width: 4) : BorderSide.none,
            bottom: !top ? const BorderSide(color: Colors.white, width: 4) : BorderSide.none,
            left:   left  ? const BorderSide(color: Colors.white, width: 4) : BorderSide.none,
            right:  !left ? const BorderSide(color: Colors.white, width: 4) : BorderSide.none,
          ),
        ),
      ),
    );
  }
}
