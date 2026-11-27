import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'providers/auth_provider.dart';
import 'screens/splash_screen.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(
    ChangeNotifierProvider(
      create: (_) => AuthProvider()..init(),
      child: const TransporteurApp(),
    ),
  );
}

class TransporteurApp extends StatelessWidget {
  const TransporteurApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Sure More',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        colorSchemeSeed: const Color(0xFFFF7700),
        useMaterial3: true,
      ),
      // Le SplashScreen gère lui-même la redirection (login ou dashboard)
      home: const SplashScreen(),
    );
  }
}


// UPDATE paiements
// SET paiement_details = JSON_MERGE_PATCH(
//     paiement_details,
//     JSON_OBJECT(
//         'paiement_details', JSON_OBJECT(
//             'info_paiement', JSON_OBJECT(
//                 '12-05-2026 08:41', JSON_OBJECT(
//                     'status_paiement', JSON_ARRAY('Acqt: 4ème Versement'),
//                     'total_verse', 36000,
//                     'total_annuel', 36000,
//                     'balance', 0,
//                     'Versement_4_8ef65c55-8166-4557-bc2f-5482d605cd76', 4500
//                 )
//             ),
//             'mois', JSON_OBJECT(
//                 'Versement_4_8ef65c55-8166-4557-bc2f-5482d605cd76', 4500
//             )
//         )
//     )
// ),
// mois = JSON_MERGE_PATCH(
//     mois,
//     JSON_OBJECT(
//         'Versement_4_8ef65c55-8166-4557-bc2f-5482d605cd76', 4500
//     )
// ),
// updated_at = NOW()

// WHERE id = 'add74abb-3be6-467c-a682-1942fc95cf5c';