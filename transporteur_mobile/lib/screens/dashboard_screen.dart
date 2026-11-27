import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../providers/auth_provider.dart';
import '../providers/mission_provider.dart';
import '../services/api_service.dart';
import 'home_screen.dart';
import 'missions_screen.dart';
import 'wallet_screen.dart';
import 'login_screen.dart';
import 'qr_scan_screen.dart';

const _orange = Color(0xFFFF7700);
const _indigo = Color(0xFF1A237E);

// Labels et icônes des pages
const _pages = [
  (label: 'Accueil',   icon: Icons.map_outlined,                    iconFilled: Icons.map),
  (label: 'Missions',  icon: Icons.local_shipping_outlined,          iconFilled: Icons.local_shipping),
  (label: 'Wallet',    icon: Icons.account_balance_wallet_outlined,  iconFilled: Icons.account_balance_wallet),
];

class DashboardScreen extends StatefulWidget {
  const DashboardScreen({super.key});

  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  int              _tab = 0;
  MissionProvider? _mp;

  // Clé globale pour ouvrir le drawer depuis HomeScreen (qui n'a pas d'AppBar)
  final GlobalKey<ScaffoldState> _scaffoldKey = GlobalKey<ScaffoldState>();

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _init());
  }

  void _init() {
    final auth = context.read<AuthProvider>();
    if (auth.token == null) return;
    setState(() {
      _mp = MissionProvider(ApiService(auth.token!), auth.token!);
    });
    _mp!.init();
  }

  @override
  void dispose() {
    _mp?.dispose();
    super.dispose();
  }

  Future<void> _logout() async {
    Navigator.of(context).pop(); // ferme le drawer
    await context.read<AuthProvider>().logout();
    if (!mounted) return;
    Navigator.of(context).pushAndRemoveUntil(
      MaterialPageRoute(builder: (_) => const LoginScreen()),
      (_) => false,
    );
  }

  void _goTo(int index) {
    Navigator.of(context).pop(); // ferme le drawer
    setState(() => _tab = index);
  }

  @override
  Widget build(BuildContext context) {
    if (_mp == null) {
      return const Scaffold(
        body: Center(child: CircularProgressIndicator(color: _orange)),
      );
    }

    final user = context.watch<AuthProvider>().user;

    return ListenableBuilder(
      listenable: _mp!,
      builder: (context, _) {
        return Scaffold(
          key: _scaffoldKey,

          // ── AppBar (masquée sur Accueil qui a sa propre top bar) ──────────
          appBar: _tab == 0
              ? AppBar(
                  backgroundColor: Colors.transparent,
                  elevation: 0,
                  leading: IconButton(
                    icon: Container(
                      padding: const EdgeInsets.all(6),
                      decoration: BoxDecoration(
                        color: Colors.white,
                        shape: BoxShape.circle,
                        boxShadow: const [
                          BoxShadow(color: Color(0x22000000), blurRadius: 8),
                        ],
                      ),
                      child: const Icon(Icons.menu,
                          color: _indigo, size: 20),
                    ),
                    onPressed: () =>
                        _scaffoldKey.currentState?.openDrawer(),
                  ),
                )
              : AppBar(
                  backgroundColor: _indigo,
                  foregroundColor: Colors.white,
                  elevation: 0,
                  title: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        _pages[_tab].label,
                        style: const TextStyle(
                            fontSize: 16, fontWeight: FontWeight.bold),
                      ),
                      if (user != null)
                        Text(user.fullName,
                            style: const TextStyle(
                                fontSize: 11, color: Colors.white60)),
                    ],
                  ),
                  actions: [
                    // Indicateur WebSocket
                    Padding(
                      padding: const EdgeInsets.only(right: 4),
                      child: Icon(
                        _mp!.wsConnected ? Icons.wifi : Icons.wifi_off,
                        size: 18,
                        color: _mp!.wsConnected
                            ? Colors.greenAccent
                            : Colors.orange,
                      ),
                    ),
                    const SizedBox(width: 8),
                  ],
                ),

          // ── Drawer ────────────────────────────────────────────────────────
          drawer: Drawer(
            backgroundColor: Colors.white,
            child: SafeArea(
              child: Column(
                children: [
                  // En-tête du drawer
                  Container(
                    width: double.infinity,
                    padding: const EdgeInsets.fromLTRB(20, 28, 20, 24),
                    decoration: const BoxDecoration(
                      gradient: LinearGradient(
                        colors: [_indigo, Color(0xFF283593)],
                        begin: Alignment.topLeft,
                        end: Alignment.bottomRight,
                      ),
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        // Avatar
                        Container(
                          width: 56,
                          height: 56,
                          decoration: BoxDecoration(
                            color: _orange,
                            shape: BoxShape.circle,
                            border: Border.all(
                                color: Colors.white, width: 2),
                          ),
                          child: const Icon(Icons.person,
                              color: Colors.white, size: 30),
                        ),
                        const SizedBox(height: 12),
                        Text(
                          user?.fullName ?? 'Livreur',
                          style: const TextStyle(
                              color: Colors.white,
                              fontSize: 16,
                              fontWeight: FontWeight.bold),
                        ),
                        const SizedBox(height: 2),
                        if (user != null)
                          Text(user.email,
                              style: const TextStyle(
                                  color: Colors.white60,
                                  fontSize: 12)),
                        const SizedBox(height: 8),
                        // Badge WS
                        Row(children: [
                          Icon(
                            _mp!.wsConnected
                                ? Icons.circle
                                : Icons.circle_outlined,
                            size: 10,
                            color: _mp!.wsConnected
                                ? Colors.greenAccent
                                : Colors.orange,
                          ),
                          const SizedBox(width: 6),
                          Text(
                            _mp!.wsConnected
                                ? 'En ligne'
                                : 'Reconnexion…',
                            style: TextStyle(
                                fontSize: 11,
                                color: _mp!.wsConnected
                                    ? Colors.greenAccent
                                    : Colors.orange),
                          ),
                        ]),
                      ],
                    ),
                  ),

                  const SizedBox(height: 8),

                  // Items de navigation
                  ..._pages.asMap().entries.map((entry) {
                    final i      = entry.key;
                    final page   = entry.value;
                    final active = _tab == i;
                    // Badge missions disponibles sur l'item Missions
                    final hasBadge =
                        i == 1 && _mp!.available.isNotEmpty;

                    return Container(
                      margin: const EdgeInsets.symmetric(
                          horizontal: 12, vertical: 2),
                      decoration: BoxDecoration(
                        color: active
                            ? _orange.withValues(alpha: 0.1)
                            : Colors.transparent,
                        borderRadius: BorderRadius.circular(12),
                      ),
                      child: ListTile(
                        shape: RoundedRectangleBorder(
                            borderRadius: BorderRadius.circular(12)),
                        leading: Icon(
                          active ? page.iconFilled : page.icon,
                          color: active ? _orange : Colors.black54,
                          size: 22,
                        ),
                        title: Text(
                          page.label,
                          style: TextStyle(
                            fontSize: 14,
                            fontWeight: active
                                ? FontWeight.bold
                                : FontWeight.normal,
                            color:
                                active ? _orange : Colors.black87,
                          ),
                        ),
                        trailing: hasBadge
                            ? Container(
                                padding: const EdgeInsets.symmetric(
                                    horizontal: 7, vertical: 2),
                                decoration: BoxDecoration(
                                  color: _orange,
                                  borderRadius:
                                      BorderRadius.circular(10),
                                ),
                                child: Text(
                                  '${_mp!.available.length}',
                                  style: const TextStyle(
                                      color: Colors.white,
                                      fontSize: 11,
                                      fontWeight: FontWeight.bold),
                                ),
                              )
                            : null,
                        onTap: () => _goTo(i),
                      ),
                    );
                  }),

                  const Divider(height: 32, indent: 20, endIndent: 20),

                  // Déconnexion
                  Container(
                    margin: const EdgeInsets.symmetric(
                        horizontal: 12, vertical: 2),
                    child: ListTile(
                      shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(12)),
                      leading: const Icon(Icons.logout,
                          color: Colors.red, size: 22),
                      title: const Text('Déconnexion',
                          style: TextStyle(
                              color: Colors.red,
                              fontSize: 14,
                              fontWeight: FontWeight.w500)),
                      onTap: _logout,
                    ),
                  ),

                  const Spacer(),

                  // Version
                  Padding(
                    padding: const EdgeInsets.only(bottom: 16),
                    child: Text('Sure More v1.0',
                        style: TextStyle(
                            fontSize: 11,
                            color: Colors.grey.shade400)),
                  ),
                ],
              ),
            ),
          ),

          // ── Scanner QR ────────────────────────────────────────────────────
          floatingActionButton: FloatingActionButton(
            backgroundColor: _orange,
            foregroundColor: Colors.white,
            tooltip: 'Scanner un colis',
            onPressed: () {
              final token = context.read<AuthProvider>().token ?? '';
              Navigator.of(context).push(
                MaterialPageRoute(
                  builder: (_) => QrScanScreen(
                    provider: _mp!,
                    api: ApiService(token),
                  ),
                ),
              );
            },
            child: const Icon(Icons.qr_code_scanner, size: 28),
          ),

          // ── Corps ─────────────────────────────────────────────────────────
          body: IndexedStack(
            index: _tab,
            children: [
              HomeScreen(provider: _mp!),
              MissionsScreen(provider: _mp!),
              const WalletScreen(),
            ],
          ),
        );
      },
    );
  }
}
