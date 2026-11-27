# TransporteurPro Mobile — Application Flutter Livreur

Application mobile Flutter pour les livreurs BuyMoreEasy.
Gestion des missions, scan QR + saisie manuelle, GPS temps-réel, preuve d'identité à la livraison.

---

## Stack

| Composant | Technologie |
|-----------|-------------|
| Framework | Flutter / Dart 3.x |
| State management | Provider (`ChangeNotifier`) |
| GPS | `geolocator` |
| QR Scanner | `mobile_scanner` |
| Photo / caméra | `image_picker` |
| Notifications | `flutter_local_notifications` |
| HTTP | `http` |
| WebSocket | `dart:io` WebSocket |

---

## Structure

```
lib/
├── config.dart                    # kBaseUrl (URL backend port 8004)
├── main.dart
├── models/
│   ├── mission.dart               # Mission (fromJson) — inclut delivery_proof_url
│   └── user.dart
├── providers/
│   ├── auth_provider.dart         # JWT, login, logout, token, user.id
│   └── mission_provider.dart      # Liste missions, actions, WS, currentToken getter
├── screens/
│   ├── login_screen.dart          # Style Natcash : silk curves, champs arrondis
│   ├── register_screen.dart       # Idem + sélecteur indicatif +509
│   ├── dashboard_screen.dart      # Onglets Disponibles/Mes missions + FAB QR
│   ├── mission_detail_screen.dart # Détail + actions + GPS 30 s + preuve identité
│   └── qr_scan_screen.dart        # Scanner caméra + saisie manuelle
└── services/
    ├── api_service.dart            # REST : missions, location, earnings, upload
    ├── ws_service.dart             # WebSocket livreur
    └── location_service.dart       # Permissions GPS + tracking continu
```

---

## Fonctionnalités

### Authentification
- Login / Register style Natcash (fond dégradé pêche/orange, courbes Bézier)

### Dashboard
- Onglet **Disponibles** + **Mes missions**
- FAB orange → scanner QR
- WebSocket : nouvelles missions en temps-réel

### Scanner QR + Saisie manuelle
- **Mode caméra** : scan `IC_MISSION:{uuid}` → mission directe
- **Mode saisie** : icône clavier dans AppBar bascule vers champ texte centré
  - `IC-XXXX-XXXX` → tracking code → lookup public → mission complète
  - UUID brut → mission ID direct
- Vérification que la mission a été acceptée par le livreur connecté avant navigation

### Détail mission + Actions
- Trajet (départ, arrivée, distance), produits, statut
- `available` → **Accepter** (génère IC-XXXX-XXXX)
- `accepted` → **Colis récupéré**
- `in_transit` → **Confirmer la livraison** (flow 3 étapes ci-dessous)
- GPS envoyé toutes les 30 s si `accepted` ou `in_transit`

### Preuve d'identité à la livraison (obligatoire)
Quand le livreur appuie sur "Confirmer la livraison" :
1. **Dialog instructions** — photographier CIN / passeport / permis du destinataire
2. **Caméra native** via `image_picker` (80% qualité, max 1280px)
3. **Aperçu photo** — confirmer ou reprendre
4. **Upload** `POST /api/missions/{id}/delivery-proof` → `delivery_proof_url` stocké
5. **`POST /api/missions/{id}/deliver`** — bloqué si pas de proof URL

---

## Configuration

Modifier `lib/config.dart` :
```dart
const kBaseUrl = 'http://192.168.x.x:8004';
```

---

## Démarrage

```bash
cd transporteur_mobile
flutter pub get
flutter run
```

## Build production

```bash
flutter build apk --release
# APK : build/app/outputs/flutter-apk/app-release.apk
```

---

## Dépendances principales (pubspec.yaml)

```yaml
dependencies:
  flutter:
  provider:
  http:
  geolocator:
  mobile_scanner:
  image_picker:          # ← preuve identité livraison
  flutter_local_notifications:
  shared_preferences:
  web_socket_channel:
```

---

## Cycle de vie mission

```
available ──(accepter)──► accepted ──(récupérer)──► in_transit ──(livrer*)──► delivered
               ↓ génère IC-XXXX-XXXX                                ↑
               ↓ email tracking client                    photo pièce identité
               ↓ GPS 30 s activé                         obligatoire avant confirm
```

*`deliver` nécessite `delivery_proof_url` défini en DB.
