class AppConstants {
  // API
  static const String baseUrl =
      'https://dev.infinity-cycle.com'; //'http://localhost:8002';
  static const String wsUrl =
      'wss://dev.infinity-cycle.com'; //'ws://localhost:8002';

  // Storage keys
  static const String tokenKey = 'auth_token';
  static const String userKey = 'user_data';
  static const String themeKey = 'app_theme';

  // App info
  static const String appName = 'OmniCart';
  static const String currencySymbol = 'G';
  static const String locale = 'fr_HT';

  // Pagination
  static const int defaultPageSize = 20;

  // Timeouts
  static const int connectTimeout = 30000;
  static const int receiveTimeout = 30000;

  // Routes
  static const String splashRoute = '/';
  static const String loginRoute = '/login';
  static const String registerRoute = '/register';
  static const String verifyEmailRoute = '/verify-email';
  static const String forgotPasswordRoute = '/forgot-password';
  static const String resetPasswordRoute = '/reset-password';
  static const String homeRoute = '/home';
  static const String productDetailRoute = '/product/:id';
  static const String cartRoute = '/cart';
  static const String checkoutRoute = '/checkout';
  static const String checkoutSuccessRoute = '/checkout/success';
  static const String ordersRoute = '/orders';
  static const String orderDetailRoute = '/orders/:id';
  static const String conversationsRoute = '/messages';
  static const String chatRoute = '/messages/:userId';
  static const String profileRoute = '/profile';
  static const String walletRoute = '/wallet';
  static const String addressBookRoute = '/addresses';
  static const String notificationsRoute = '/notifications';
  static const String sellerStoreRoute = '/store/:slug';
}
