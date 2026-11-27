import 'dart:async';
import 'package:app_links/app_links.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';
import 'config/theme.dart';
import 'config/routes.dart';
import 'providers/auth_provider.dart';
import 'providers/cart_provider.dart';
import 'providers/messages_provider.dart';
import 'providers/notification_provider.dart';
import 'providers/products_provider.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();

  await SystemChrome.setPreferredOrientations([
    DeviceOrientation.portraitUp,
    DeviceOrientation.portraitDown,
  ]);

  SystemChrome.setSystemUIOverlayStyle(
    const SystemUiOverlayStyle(
      statusBarColor: Colors.transparent,
      statusBarIconBrightness: Brightness.dark,
      systemNavigationBarColor: Colors.white,
      systemNavigationBarIconBrightness: Brightness.dark,
    ),
  );

  runApp(const OmniCartApp());
}

class OmniCartApp extends StatefulWidget {
  const OmniCartApp({super.key});

  @override
  State<OmniCartApp> createState() => _OmniCartAppState();
}

class _OmniCartAppState extends State<OmniCartApp> {
  late final AuthProvider _authProvider;
  late final CartProvider _cartProvider;
  late final ProductsProvider _productsProvider;
  late final MessagesProvider _messagesProvider;
  late final NotificationProvider _notifProvider;

  @override
  void initState() {
    super.initState();
    _authProvider = AuthProvider();
    _cartProvider = CartProvider();
    _productsProvider = ProductsProvider();
    _messagesProvider = MessagesProvider();
    _notifProvider = NotificationProvider();
    _notifProvider.initialize();
  }

  @override
  void dispose() {
    _messagesProvider.dispose();
    _notifProvider.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return MultiProvider(
      providers: [
        ChangeNotifierProvider<AuthProvider>.value(value: _authProvider),
        ChangeNotifierProvider<CartProvider>.value(value: _cartProvider),
        ChangeNotifierProvider<ProductsProvider>.value(value: _productsProvider),
        ChangeNotifierProvider<MessagesProvider>.value(value: _messagesProvider),
        ChangeNotifierProvider<NotificationProvider>.value(value: _notifProvider),
      ],
      child: const _AppRouter(),
    );
  }
}

class _AppRouter extends StatefulWidget {
  const _AppRouter();

  @override
  State<_AppRouter> createState() => _AppRouterState();
}

class _AppRouterState extends State<_AppRouter> {
  GoRouter? _router;
  StreamSubscription<Uri>? _deepLinkSub;

  @override
  void initState() {
    super.initState();
    _setupDeepLinks();
  }

  void _setupDeepLinks() {
    final appLinks = AppLinks();
    _deepLinkSub = appLinks.uriLinkStream.listen((uri) {
      if (_router == null) return;
      // omnicart://orders/CMD123 → host='orders', path='/CMD123'
      // Reconstruct as /orders/CMD123 for GoRouter
      final routePath = uri.host.isNotEmpty
          ? '/${uri.host}${uri.path}'
          : (uri.path.isNotEmpty ? uri.path : '/home');
      _router!.go(routePath);
    });
  }

  @override
  void dispose() {
    _deepLinkSub?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    _router ??= buildRouter(context);
    return MaterialApp.router(
      title: 'OmniCart',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.lightTheme,
      routerConfig: _router!,
      builder: (context, child) {
        return MediaQuery(
          data: MediaQuery.of(context).copyWith(
            textScaler: const TextScaler.linear(1.0),
          ),
          child: child!,
        );
      },
    );
  }
}
