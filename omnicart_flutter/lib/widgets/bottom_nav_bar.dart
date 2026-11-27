import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';
import 'package:badges/badges.dart' as badges;
import '../config/theme.dart';
import '../providers/cart_provider.dart';
import '../providers/messages_provider.dart';

class MainScaffold extends StatefulWidget {
  final Widget child;

  const MainScaffold({super.key, required this.child});

  @override
  State<MainScaffold> createState() => _MainScaffoldState();
}

class _MainScaffoldState extends State<MainScaffold> {
  int _currentIndex = 0;

  final List<String> _routes = [
    '/home',
    '/cart',
    '/orders',
    '/messages',
    '/profile',
  ];

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: widget.child,
      bottomNavigationBar: _buildBottomNav(context),
    );
  }

  Widget _buildBottomNav(BuildContext context) {
    final cartProvider = context.watch<CartProvider>();
    final messagesProvider = context.watch<MessagesProvider>();

    return Container(
      decoration: const BoxDecoration(
        border: Border(
          top: BorderSide(color: Color(0xFFE5E7EB), width: 0.5),
        ),
      ),
      child: BottomNavigationBar(
        currentIndex: _currentIndex,
        onTap: (index) {
          setState(() => _currentIndex = index);
          context.go(_routes[index]);
        },
        items: [
          const BottomNavigationBarItem(
            icon: Icon(Icons.store_outlined),
            activeIcon: Icon(Icons.store_rounded),
            label: 'Boutique',
          ),
          BottomNavigationBarItem(
            icon: badges.Badge(
              showBadge: cartProvider.itemCount > 0,
              badgeContent: Text(
                cartProvider.itemCount.toString(),
                style: const TextStyle(
                  color: Colors.white,
                  fontSize: 10,
                  fontWeight: FontWeight.w700,
                ),
              ),
              badgeStyle: const badges.BadgeStyle(
                badgeColor: AppTheme.accent,
                padding: EdgeInsets.all(4),
              ),
              child: const Icon(Icons.shopping_cart_outlined),
            ),
            activeIcon: badges.Badge(
              showBadge: cartProvider.itemCount > 0,
              badgeContent: Text(
                cartProvider.itemCount.toString(),
                style: const TextStyle(
                  color: Colors.white,
                  fontSize: 10,
                  fontWeight: FontWeight.w700,
                ),
              ),
              badgeStyle: const badges.BadgeStyle(
                badgeColor: AppTheme.accent,
                padding: EdgeInsets.all(4),
              ),
              child: const Icon(Icons.shopping_cart_rounded),
            ),
            label: 'Panier',
          ),
          const BottomNavigationBarItem(
            icon: Icon(Icons.receipt_long_outlined),
            activeIcon: Icon(Icons.receipt_long_rounded),
            label: 'Commandes',
          ),
          BottomNavigationBarItem(
            icon: badges.Badge(
              showBadge: messagesProvider.unreadCount > 0,
              badgeContent: Text(
                messagesProvider.unreadCount > 9
                    ? '9+'
                    : messagesProvider.unreadCount.toString(),
                style: const TextStyle(
                  color: Colors.white,
                  fontSize: 10,
                  fontWeight: FontWeight.w700,
                ),
              ),
              badgeStyle: const badges.BadgeStyle(
                badgeColor: AppTheme.error,
                padding: EdgeInsets.all(4),
              ),
              child: const Icon(Icons.chat_outlined),
            ),
            activeIcon: badges.Badge(
              showBadge: messagesProvider.unreadCount > 0,
              badgeContent: Text(
                messagesProvider.unreadCount > 9
                    ? '9+'
                    : messagesProvider.unreadCount.toString(),
                style: const TextStyle(
                  color: Colors.white,
                  fontSize: 10,
                  fontWeight: FontWeight.w700,
                ),
              ),
              badgeStyle: const badges.BadgeStyle(
                badgeColor: AppTheme.error,
                padding: EdgeInsets.all(4),
              ),
              child: const Icon(Icons.chat_rounded),
            ),
            label: 'Messages',
          ),
          const BottomNavigationBarItem(
            icon: Icon(Icons.person_outlined),
            activeIcon: Icon(Icons.person_rounded),
            label: 'Profil',
          ),
        ],
      ),
    );
  }
}

void updateBottomNavIndex(BuildContext context, String location) {
  // Helper to sync nav index with router location
}
