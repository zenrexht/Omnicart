# TransporteurPro — Écosystème Livreur BuyMoreEasy

Application de gestion des livreurs partenaires BuyMoreEasy.

---

## Sous-projets

| Dossier | Technologie | Port | État |
|---------|-------------|------|------|
| `transporteur/` (ce dossier) | Vue 3 + Pinia + Tailwind | `3001` | UI complète |
| `transporteur/backend/` | FastAPI + SQLModel | `8004` | Backend complet |
| `transporteur_mobile/` | Flutter (Android/iOS) | APK | App complète |

---

## Frontend (Vue 3)

### Stack
- Vue 3 (Composition API)
- Vue Router 4
- Pinia (state management)
- Tailwind CSS 3
- Vite 5
- Axios

### Structure
```
transporteur/
└── src/
    ├── views/
    │   ├── public/
    │   │   ├── HomePage.vue
    │   │   ├── LoginPage.vue
    │   │   ├── RegisterPage.vue
    │   │   └── ContactPage.vue
    │   └── dashboard/
    │       ├── DashboardPage.vue
    │       ├── MesLivraisonsPage.vue
    │       ├── ParametresPage.vue
    │       └── ProfilPage.vue
    ├── stores/auth.js
    └── router/index.js
```

### Démarrage
```bash
cd transporteur
npm install
npm run dev       # → http://localhost:3001
```

---

## Backend (FastAPI — port 8004)

### Stack
- FastAPI + Python
- SQLModel + SQLite (dev) / MySQL (prod)
- JWT + bcrypt
- APScheduler

### Endpoints principaux

| Méthode | Endpoint | Auth | Description |
|---------|----------|------|-------------|
| POST | `/api/auth/login` | Public | Login livreur → JWT |
| POST | `/api/auth/register` | Public | Inscription livreur |
| GET | `/api/missions/overview` | JWT | Dashboard opérateur (pipeline, KPIs, top livreurs) |
| GET | `/api/missions` | JWT | Missions disponibles |
| GET | `/api/missions/mes` | JWT | Mes missions |
| GET | `/api/missions/admin/all` | JWT | Toutes missions (web opérateur) |
| POST | `/api/missions/{id}/accept` | JWT | Accepter → génère `IC-XXXX-XXXX` |
| POST | `/api/missions/{id}/pickup` | JWT | Colis récupéré → `in_transit` |
| POST | `/api/missions/{id}/delivery-proof` | JWT | Upload photo pièce identité destinataire |
| POST | `/api/missions/{id}/deliver` | JWT | Livraison confirmée (bloqué sans proof) → earnings |
| POST | `/api/missions/{id}/assign` | JWT | Assigner un livreur spécifique (opérateur) |
| POST | `/api/missions/{id}/location` | JWT | Mise à jour GPS |
| PATCH | `/api/missions/{id}/weight` | JWT | Modifier poids colis |
| GET | `/api/missions/track/{code}` | Public | Suivi par tracking code (retourne `mission_id`) |
| GET | `/api/missions/internal/{id}` | Admin-Key | Détail mission (inter-services) |
| POST | `/api/missions/internal/{id}/cancel` | Admin-Key | Annuler mission depuis backend principal |
| GET | `/api/livreurs/active` | JWT | Livreurs actifs (dropdown assignation) |
| GET | `/api/keys/platform` | JWT | Clé API plateforme partagée |
| POST | `/api/keys/platform/generate` | JWT+AdminKey | Régénérer clé API (clé admin requise) |
| GET | `/api/earnings` | JWT | Historique gains livreur |

### Démarrage
```bash
cd transporteur/backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8004
```

### Variables d'environnement
```env
SECRET_KEY=...
ADMIN_SECRET_KEY=...              # clé admin pour API & Intégration + endpoints internes
TRANSPORTEUR_WEBHOOK_SECRET=...   # clé HMAC partagée avec le backend principal
MAIN_BACKEND_URL=http://localhost:8002
DATABASE_URL=mysql+aiomysql://...
```

### Migrations DB (8 au total)
```bash
cd transporteur/backend
python migrate.py
# 001: tables initiales
# 002: api_keys colonnes
# 003: livreurs.roles + missions.product_info
# 004: missions.ready_at / available_at
# 005: missions.tracking_code + GPS
# 006: missions.total_weight_lb
# 007: table platform_api_keys
# 008: missions.delivery_proof_url  ← dernière
```

---

## Webhook → Plateforme principale

Lorsqu'un livreur change le statut d'une mission (acceptée, en transit, livrée), le backend TransporteurPro envoie un webhook signé HMAC-SHA256 vers le backend BuyMoreEasy.

Le backend principal (`backend/routers/webhooks.py`) :
1. Vérifie la signature `X-Transporteur-Signature`
2. Localise la commande par `order_ref`
3. Met à jour les `OrderItem` et `shipping_info`
4. Envoie un push WebSocket au client
5. Crée une notification in-app
6. Envoie un email de tracking (sur `accepted` + tracking code)

---

## Cycle de vie d'une mission

```
waiting → ready → available → accepted → in_transit ──(photo ID)──► delivered
                                ↑                         ↑
                   scan QR / saisie manuelle          preuve identité obligatoire
```

- `accepted` : tracking code `IC-XXXX-XXXX` généré, email envoyé au client
- `in_transit` : GPS mis à jour toutes les 30 s depuis l'app mobile
- `deliver` : bloqué si `delivery_proof_url` absent → livreur doit photographier la pièce d'identité du destinataire
- `delivered` : gains crédités dans `earnings`, commande marquée livrée, webhook envoyé

## Fonctionnalités avancées

| Fonctionnalité | Endpoint |
|----------------|----------|
| Saisie manuelle code (app mobile) | `GET /api/missions/track/{code}` → retourne `mission_id` |
| Dashboard opérateur | `GET /api/missions/overview` |
| Assignation forcée | `POST /api/missions/{id}/assign` + body `{livreur_id}` |
| Disponible pour tous | `POST /api/missions/{id}/set-available` (accepte `waiting` ET `ready`) |
| Clé API plateforme | `GET /api/keys/platform` / `POST /api/keys/platform/generate` |
| Annulation inter-service | `POST /api/missions/internal/{id}/cancel` (X-Admin-Key) |
