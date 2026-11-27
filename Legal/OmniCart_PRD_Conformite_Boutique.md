# PRD — OmniCart : Conformité légale, KYC, Contrat Vendeur & Parcours de création de Boutique

**Statut :** Brouillon de travail — à affiner avec l'équipe engineering avant sprint planning.
**Audience :** Claude Code, sur la base de code existant d'OmniCart (web + application mobile Flutter).
**Nature de ce document :** OmniCart est déjà entièrement construit. Ce PRD n'est **pas** une spécification de démarrage à zéro — c'est une **mise à jour incrémentale** portant sur la conformité légale et les mécanismes qui en découlent (KYC, signature de contrat, revente, séquestre, wallet, frais d'abonnement). Les noms de champs, tables et écrans ci-dessous sont indicatifs : adapter aux conventions déjà en place dans le code existant plutôt que d'imposer une nomenclature différente sans raison. Le paiement (MonCash, carte) est déjà implémenté — voir section 2 pour le hors-scope explicite.
**Plateformes concernées :** toute modification doit être appliquée à la fois sur le web et sur l'application mobile Flutter (actuellement publiée sur Android, potentiellement iOS à l'avenir vu qu'il s'agit d'un même code Flutter) — jamais l'un sans l'autre.
**Documents légaux de référence :** voir section 3. Toute divergence entre ce PRD et un document légal doit être résolue en faveur du document légal — signaler la divergence plutôt que trancher silencieusement.

---

## 1. Contexte

OmniCart est une marketplace haïtienne permettant l'achat/vente de Produits et de Services Artisanaux, avec un mécanisme de revente sans achat préalable (Fournisseur → Vendeur Revendeur → Acheteur). La plateforme est accessible via un site web et une application mobile Flutter.

Le produit fonctionne déjà (création de boutique, ajout de produits simples et à variantes, paramétrage boutique, paiement) — l'ensemble a été construit par Claude Code à partir d'une itération précédente de ce travail. Ce PRD couvre la couche qui manque, à ajouter par-dessus l'existant : conformité légale (consentement CGU, KYC, signature de contrat), et les mécanismes financiers/opérationnels qui en découlent (séquestre, wallet, litiges, revente, frais d'abonnement).

## 2. Objectifs

1. Rendre l'inscription et la création de boutique conformes aux documents légaux d'OmniCart (consentement explicite, traçable, versionné).
2. Remplacer le formulaire de création de boutique actuel (accès direct) par un parcours en plusieurs étapes avec KYC et signature de contrat obligatoires.
3. Implémenter le mécanisme Fournisseur / Vendeur Revendeur (revente sans achat préalable).
4. Implémenter le séquestre des paiements, le Wallet OmniCart, et le parcours de retour/litige.
5. Fournir aux modérateurs OmniCart les outils nécessaires pour arbitrer KYC et litiges.
6. **Faire apparaître chaque document légal au bon endroit, avec la bonne portion de texte, au bon moment du parcours** — pas seulement les stocker et les lier en pied de page. La section 3.1 ci-dessous sert de check-list pour ce point précis.

**Hors scope explicite :** le traitement du paiement (MonCash, carte bancaire) est déjà implémenté dans l'application. Ce PRD ne couvre pas son intégration technique — seulement la logique de gating qui s'appuie dessus (frais d'abonnement, séquestre, retrait). Ne pas reconstruire la couche de paiement existante.

**Ce que ce PRD doit produire au final :** une application qui se comporte comme une plateforme professionnelle et légalement sérieuse — chaque écran sensible (inscription, KYC, signature, paiement, retour) explique clairement à l'utilisateur ce qui se passe et pourquoi, plutôt que de le faire deviner. Si un écran décrit dans ce document ne peut pas raisonnablement expliquer son propre objectif à l'utilisateur en une ou deux phrases, il est mal conçu et doit être revu avant implémentation.

## 3. Documents légaux de référence

| Document | Rôle | Sections clés référencées dans ce PRD |
|---|---|---|
| Conditions Générales d'Utilisation (CGU) | Cadre général, définitions, rôle d'OmniCart | Art. 2 (définitions), 3 (consentement), 8 (paiement/séquestre), 9 (livraison), 10 (rétractation) |
| Politique de confidentialité | Données collectées, y compris app mobile | Art. 3 (données collectées), 7 (hébergement) |
| Contrat Vendeur/Artisan (+ Partie II Revente) | Relation contractuelle avec les Vendeurs | Art. 2 (éligibilité), 5-6 (commissions/paiement), 14-22 (Fournisseur/Revendeur) |
| Politique des Produits et Services Interdits | Catalogue autorisé | Toutes sections |
| Annexe Commissions | Taux et historique de versions | Art. 2 (taux), 4 (historique) |
| Annexe Frais Boutique | Montant du frais d'abonnement annuel et palier gratuit | Art. 2 (montant), 4 (historique) |
| Politique de retour standard | Retour, litige, wallet | Art. 3 (séquestre), 5-10 (procédure, litige, remboursement) |
| Mentions légales | Identité légale affichée | — |

**Règle d'implémentation générale :** chaque fois qu'un consentement (CGU, Contrat Vendeur) ou un paramètre versionné (taux de commission) est affiché à l'utilisateur, le backend doit enregistrer la version exacte du document présentée, pas seulement "accepté = true".

### 3.1 Table de correspondance : où chaque document légal apparaît dans l'application

Cette table est la check-list de conformité de ce PRD. Un écran qui manipule un sujet couvert par un document légal mais n'y figure pas ci-dessous est un oubli à signaler, pas à improviser.

| Écran / moment | Document(s) affiché(s) ou référencé(s) | Ce qui doit être visible à l'utilisateur | Champ(s) capturé(s) |
|---|---|---|---|
| Inscription (formulaire) | CGU + Politique de confidentialité | Lien direct vers chaque document, pas juste "CGU" en toutes lettres — le nom complet | `cgu_version`, `cgu_accepted_at` |
| Email de vérification | Mentions légales (identité) | Nom légal OmniCart, adresse, lien de désinscription | — |
| Bienvenue (création boutique) | Aucun document affiché directement | Annonce des 3 étapes à venir (KYC, contrat, boutique) — prépare l'utilisateur, ne le surprend pas | — |
| Étape KYC | Politique de confidentialité (rappel ciblé, pas le document entier) | Phrase courte expliquant pourquoi ces documents précis sont demandés | `kyc_submissions.*` |
| Étape signature du contrat | Contrat Vendeur/Artisan (version intégrale + résumé par article) **et** Annexe Commissions **et** Annexe Frais Boutique **et** rappel de la Politique des Produits et Services Interdits | Taux de commission et montant du frais d'abonnement **en vigueur au moment de la signature** affichés en clair, pas juste liés | `vendor_contract_signatures.*` (voir 7.4, inclut désormais `fee_annex_version`) |
| Paramètres boutique — activer mode Fournisseur/Revendeur | Contrat Vendeur/Artisan, Partie II (rappel ciblé articles 14-22) | Explication courte du mécanisme de prix plancher avant activation | Horodatage d'activation |
| Paramètres boutique — abonnement / paiement du frais | Annexe Frais Boutique | Montant en vigueur, date de prochaine échéance | `shop_subscriptions.*` |
| Checkout (avant validation de commande) | Lien vers la Politique de retour standard | Rappel bref du délai de rétractation applicable | — |
| Détail commande — bouton retour | Politique de retour standard (résumé des étapes) | Statut du retour toujours visible (`Initié → … → Remboursé`) | `returns.*` |
| Fil de litige | Politique de retour standard, art. 5-10 (rappel du rôle du modérateur) | Rôle de chaque participant clairement badgé (Acheteur / Vendeur ou Fournisseur / Modérateur OmniCart) | `disputes.*` |
| Wallet / demande de retrait | Politique de retour standard, art. 9 | Délai de traitement manuel annoncé (5 jours ouvrables) — **ne jamais présenter le Wallet comme un compte bancaire** | `withdrawal_requests.*` |
| Notification de changement de taux/frais | Annexe Commissions ou Annexe Frais Boutique (nouvelle version) | Ancien taux/montant vs. nouveau, date d'entrée en vigueur, préavis respecté (30 jours) | — |
| Pied de page (site) et fiche Google Play | Mentions légales, Politique de confidentialité | Liens toujours accessibles, y compris depuis la fiche de l'application sur le Play Store | — |

## 4. Glossaire (aligné sur les documents légaux)

| Terme | Définition |
|---|---|
| Vendeur | Utilisateur ayant créé une Boutique. |
| Fournisseur | Vendeur proposant ses Produits en gros avec MOQ, pouvant autoriser la revente. |
| Vendeur Revendeur | Vendeur qui liste un Produit d'un Fournisseur sans achat préalable, sans MOQ. |
| Produit en Revente | Produit d'un Fournisseur listé sur la Boutique d'un Vendeur Revendeur. |
| MOQ | Quantité minimale de commande imposée par un Fournisseur. |
| Wallet OmniCart | Solde interne (Acheteur ou Vendeur), non connecté directement à un rail de paiement externe — retrait uniquement manuel. |
| Séquestre | Rétention des fonds d'une commande par OmniCart jusqu'à expiration du délai de rétractation ou résolution d'un litige. |
| KYC | Vérification d'identité obligatoire avant ouverture de boutique (pièce d'identité + selfie + justificatif d'adresse). |

## 5. Principes transverses

- **Aucun consentement implicite.** Toute case liée à un engagement contractuel (CGU, Contrat Vendeur) est décochée par défaut.
- **Le mécanisme de consentement n'est volontairement pas uniforme — ne pas l'harmoniser en implémentation :**
  - **Acheteur (CGU + Politique de confidentialité)** → case à cocher, suffisant pour un engagement standard d'utilisateur.
  - **Vendeur/Fournisseur/Artisan (Contrat Vendeur/Artisan)** → **saisie du nom complet en guise de signature**, délibérément plus engageante qu'une case à cocher, parce que ce contrat porte sur de l'argent réel (commissions, frais) et doit donner une sensation sérieuse et légale au signataire — pas un simple clic qu'on oublie une seconde après.
- **Tout consentement/signature est versionné et horodaté**, avec l'IP de la requête pour les signatures de contrat.
- **KYC et signature de contrat sont obligatoires pour ouvrir une Boutique**, mais ne bloquent pas la préparation du catalogue en mode brouillon (voir 7.7).
- **Le Wallet OmniCart n'est pas un service de paiement externe.** Aucun retrait automatique. Tout retrait est manuel, avec vérification d'identité — ce point reste signalé comme sujet à validation juridique (Circulaire 121 BRH) et ne doit pas être présenté comme un compte bancaire dans l'UI.
- **Un seul accent visuel par écran** (bouton principal), cohérent avec le reste de la plateforme.
- **Toute personne inscrite est un Client/Acheteur par défaut.** OmniCart n'invite jamais proactivement un nouvel inscrit à créer une boutique — cette action reste à l'initiative de l'utilisateur, déclenchée ailleurs dans l'application (menu, profil), jamais poussée pendant ou juste après l'inscription.

---

## 6. Flux A — Inscription utilisateur

### A1. Formulaire d'inscription

Champs : email, mot de passe (+ éventuel numéro de téléphone).

En bas du formulaire, deux cases distinctes :

1. **Case obligatoire, décochée par défaut** : « J'accepte les [Conditions générales d'utilisation] et la [Politique de confidentialité] * » — bloque la soumission si non cochée, message d'erreur inline (pas de modale).
2. **Case optionnelle, décochée par défaut** : « Je souhaite recevoir les offres et nouveautés d'OmniCart par email »

### A2. Données à enregistrer à la soumission

```
users.cgu_version          -- version des CGU affichée au moment de l'inscription
users.cgu_accepted_at      -- timestamp
users.marketing_opt_in     -- boolean
users.marketing_opt_in_at  -- timestamp (null si non coché)
```

### A3. Email de vérification

Doit inclure : identité d'OmniCart (nom légal, adresse), lien de vérification, lien de désinscription pour les communications non essentielles.

### A4. Écran de confirmation

Après clic sur le lien de vérification : écran de succès avec un CTA clair — « Explorer OmniCart ». Ne jamais laisser l'utilisateur sur une page blanche ou un simple message texte.

**Toute personne inscrite est traitée par défaut comme un Client/Acheteur.** Ne pas inviter à créer une boutique à cet écran, ni ailleurs dans le parcours d'inscription — la création de boutique est une action déliberée que l'utilisateur initie lui-même plus tard (menu, profil), jamais suggérée proactivement pendant ou juste après l'inscription.

---

## 7. Flux B — Création de boutique

### 7.1 Déclenchement

Clic sur « Créer une boutique » (menu, profil, ou CTA découverte) → ouvre le parcours en 4 étapes ci-dessous. **Jamais d'accès direct à un formulaire brut.**

### 7.2 Étape 1 — Bienvenue

Écran d'intention, pas de saisie. Reprend le mockup validé dans la conversation :

- Titre : « Bienvenue, futur·e vendeur·se OmniCart »
- Sous-titre : « Avant d'ouvrir votre boutique, trois étapes courtes nous permettent de vérifier votre identité et de sécuriser votre relation avec OmniCart. »
- Trois items avec icône : Vérification d'identité / Signature du contrat vendeur / Configuration de la boutique
- Encart secondaire : « Vous pourrez commencer à préparer votre catalogue pendant la vérification de votre identité. La vente en gros et la revente de produits d'autres fournisseurs se paramètrent après l'ouverture de la boutique. »
- CTA unique : « Commencer »

Stepper visible en haut sur les 4 étapes (Bienvenue / Identité / Contrat / Boutique), présent sur toutes les étapes suivantes.

### 7.3 Étape 2 — KYC (vérification d'identité)

Champs à collecter :

1. Pièce d'identité (upload photo recto/verso — CIN, passeport, ou permis)
2. Selfie (capture via caméra, pas d'upload de galerie — limite le risque de photo volée)
3. Justificatif d'adresse (upload — facture, attestation, etc.)

Comportement :

- À la soumission, statut `kyc_status = pending`.
- L'utilisateur peut continuer vers l'étape 3 immédiatement — le KYC est vérifié en tâche de fond par un modérateur (voir 13.1), pas en bloquant.
- **La vérification est effectuée manuellement par l'équipe OmniCart** — aucun prestataire tiers de vérification automatisée (type Onfido, Smile Identity) n'est prévu à ce stade. Concevoir l'interface de revue (13.1) en conséquence : outil de comparaison visuelle document/selfie pour le modérateur, pas d'attente d'un score de confiance automatique.
- Notification en temps réel (WebSocket, voir 14.6) lorsque `kyc_status` passe à `verified` ou `rejected`, en plus d'un email. Si `rejected`, motif affiché et possibilité de resoumettre.

Stockage : documents KYC chiffrés au repos, accès restreint aux modérateurs habilités uniquement (voir 14.2 — exigence de sécurité, pas une suggestion).

```
kyc_submissions.user_id
kyc_submissions.id_document_url
kyc_submissions.selfie_url
kyc_submissions.proof_of_address_url
kyc_submissions.status            -- pending | verified | rejected
kyc_submissions.rejection_reason  -- code prédéfini, nullable (voir liste ci-dessous)
kyc_submissions.rejection_note    -- texte libre optionnel, uniquement si rejection_reason = other
kyc_submissions.reviewed_by       -- moderator_id, nullable
kyc_submissions.reviewed_at       -- nullable
kyc_submissions.submitted_at
```

**Motifs de rejet prédéfinis** (`rejection_reason`, choisis par le modérateur dans une liste, pas de texte libre par défaut) :

| Code | Libellé affiché à l'utilisateur |
|---|---|
| `illegible_document` | Photo de la pièce d'identité illisible ou floue |
| `expired_document` | Pièce d'identité expirée |
| `selfie_mismatch` | Le selfie ne correspond pas visiblement à la pièce d'identité |
| `invalid_document_type` | Type de document non accepté ou non reconnu |
| `illegible_address_proof` | Justificatif d'adresse illisible ou non conforme |
| `inconsistent_information` | Informations incohérentes entre les documents fournis |
| `other` | Autre motif (le modérateur ajoute une note libre dans `rejection_note`) |

Chaque libellé doit être directement réutilisable comme texte affiché à l'utilisateur — pas besoin de traduction supplémentaire côté produit.
```

### 7.4 Étape 3 — Signature du Contrat Vendeur/Artisan

Affichage : résumé lisible du Contrat Vendeur/Artisan (peut être un accordéon par article plutôt que le texte brut complet), avec lien vers le document intégral. **Doit afficher explicitement, en clair et pas seulement en lien** :

- le taux de commission en vigueur (Annexe Commissions) ;
- le montant du frais d'abonnement annuel et le palier gratuit (Annexe Frais Boutique) ;
- un rappel explicite de la Politique des Produits et Services Interdits (paragraphe explicite dans le résumé, pas seulement un lien noyé dans le reste).

Mécanisme de signature retenu : **saisie du nom complet comme signature**, pas une case à cocher simple ni un canvas de dessin.

```
vendor_contract_signatures.user_id
vendor_contract_signatures.contract_version         -- ex. "1.0"
vendor_contract_signatures.commission_annex_version -- ex. "1.0", cf. Annexe Commissions
vendor_contract_signatures.fee_annex_version        -- ex. "1.0", cf. Annexe Frais Boutique
vendor_contract_signatures.full_name_signature      -- texte saisi par l'utilisateur
vendor_contract_signatures.signed_at                -- timestamp
vendor_contract_signatures.ip_address
```

Validation : le nom saisi n'a pas besoin de correspondre exactement au nom KYC au moment de la signature (le KYC peut encore être en cours) — mais un contrôle de cohérence a posteriori doit être exécuté une fois le KYC validé, et signalé au modérateur en cas d'écart significatif (voir 13.1).

**Cette étape est bloquante avant la création même de la Boutique** (étape 4 ci-dessous n'est atteignable qu'une fois la signature enregistrée) — il n'existe donc jamais de Boutique sans Contrat Vendeur signé, contrairement au KYC qui reste asynchrone (voir 7.7).

### 7.5 Étape 4 — Informations de la boutique

Formulaire actuel conservé (nom, adresse, type de boutique, description), avec ajout :

- Upload logo/bannière (optionnel à ce stade, complétable plus tard)
- Aucune demande de moyen de paiement/retrait à cette étape (voir rationale ci-dessous)

**Rationale sur le paiement :** demander un numéro MonCash/RIB dès la création alourdit un onboarding déjà en 4 étapes, alors que le Vendeur ne touchera aucun argent avant sa première vente (séquestre + délai de rétractation, cf. section 9). Le moyen de retrait est demandé au moment où le Vendeur effectue sa première demande de retrait depuis son Wallet (voir 11.2), pas avant.

### 7.6 Écran de succès

Ne jamais rediriger silencieusement vers le tableau de bord. Écran dédié :

- Confirmation : « Votre boutique [nom] a été créée »
- Statut affiché clairement : « En attente de validation d'identité — vous pouvez déjà préparer votre catalogue » (si KYC encore `pending`) ou « Boutique active » (si déjà `verified`)
- CTA multiples, pas un seul bouton générique : « Ajouter un produit », « Compléter mon profil boutique », « Voir ma boutique »

### 7.7 État de la boutique (state machine)

```
shops.status : draft → pending_kyc → active
                                   ↘ suspended (modération)
                                   ↘ rejected_kyc → draft (resoumission)
```

- `draft` : boutique créée, produits ajoutables, **non visible publiquement, ne peut recevoir de commande**.
- `pending_kyc` : identique à `draft` fonctionnellement, différence purement d'affichage/statut utilisateur.
- `active` : KYC vérifié → boutique publique, peut recevoir des commandes. **Le Contrat Vendeur/Artisan est nécessairement déjà signé à ce stade** — la signature est bloquante à l'étape 3 (7.4), avant même que la Boutique ne soit créée en base. Il n'existe donc jamais de Boutique sans contrat signé ; seul le KYC reste une variable asynchrone en attente.
- `suspended` / `rejected_kyc` : cf. article 11 du Contrat Vendeur/Artisan et article 15 des CGU pour les motifs.

Un produit ne peut passer en statut `published` que si `shops.status = active` — **le paiement du frais d'abonnement n'entre pas dans cette condition** (cf. 7.8) : un Vendeur avec un KYC vérifié peut gérer sa Boutique et publier son premier Produit gratuitement, indépendamment de tout paiement. Seule la publication d'un 2e produit ou plus dépend du statut d'abonnement.

### 7.8 Frais d'abonnement boutique et limite de produits

Référence légale : Contrat Vendeur/Artisan, Partie III (articles 23-26) et Annexe Frais Boutique.

- Toute Boutique peut publier **1 Produit ou Service Artisanal gratuitement**, quel que soit son statut de paiement.
- La publication d'un **2e produit ou plus** est bloquée tant que `shops.subscription_status != active`.
- Ce blocage s'applique au moment de la **publication** (passage en `published`), pas à la création en brouillon — un Vendeur peut préparer autant de fiches produits en brouillon qu'il le souhaite sans payer, seule la mise en ligne au-delà d'une fiche est limitée.

```
shop_subscriptions.shop_id
shop_subscriptions.status           -- free | active | grace_period | expired
shop_subscriptions.amount_paid
shop_subscriptions.annex_version    -- cf. Annexe Frais Boutique
shop_subscriptions.started_at
shop_subscriptions.renews_at        -- date anniversaire
shop_subscriptions.grace_period_ends_at  -- nullable, renseigné si status = grace_period
```

Logique de transition :

```
free → active            (premier paiement)
active → grace_period     (échéance dépassée, 15 jours pour régulariser)
grace_period → active     (paiement effectué pendant le délai de grâce)
grace_period → expired    (délai de grâce dépassé)
expired → active          (paiement effectué, réactivation immédiate)
```

- Au passage en `grace_period` ou `expired` : tous les produits au-delà du premier sont automatiquement dépubliés (`published → draft`), **jamais supprimés**. Notification au Vendeur à chaque transition.
- Au retour en `active` : les produits précédemment auto-dépubliés ne sont **pas** republiés automatiquement — le Vendeur les republie lui-même (évite qu'un vieux stock obsolète ne redevienne visible sans vérification).
- L'écran de gestion catalogue doit afficher clairement quels produits sont dépubliés pour cause de frais impayé, distinctement d'un brouillon volontaire (badge ou libellé différent, ex. « Masqué — abonnement à renouveler » vs. « Brouillon »).

---

## 8. Flux C — Mode Fournisseur & Mode Revendeur (revente sans achat préalable)

**✅ Déjà implémenté dans l'application existante.** Cette section sert de référence de conformité pour un audit, pas de spécification à construire. À vérifier spécifiquement contre l'implémentation actuelle :

- le prix plancher est bien `wholesale_price / 0.95` (5 % de commission, cf. section 2 — pas 0,9/10 % d'une itération précédente) ;
- la répartition à la vente correspond à 8.3 ci-dessous ;
- l'expédition reste toujours à la charge du Fournisseur, jamais du Vendeur Revendeur (8.4) ;
- le comportement de rupture de stock correspond à 8.5.

Si l'implémentation existante diverge de l'un de ces points, le corriger fait partie du scope de cette mise à jour.

Ce n'est **pas** un choix fait à la création de la boutique — c'est un paramètre activable ensuite, par produit ou globalement, depuis les paramètres boutique.

### 8.1 Activer le mode Fournisseur

Réglage boutique : « Vendre en gros ». Quand activé, chaque produit peut recevoir :

```
products.moq              -- quantité minimale, requis si is_wholesale = true
products.allow_resale      -- boolean, le Fournisseur autorise la revente sans achat préalable
```

### 8.2 Mode Revendeur — importer un produit d'un Fournisseur

Le Vendeur parcourt un catalogue de produits `allow_resale = true` et les ajoute à sa propre Boutique.

```
resale_listings.reseller_shop_id
resale_listings.supplier_product_id
resale_listings.resale_price       -- R, fixé librement par le Vendeur Revendeur
resale_listings.created_at
```

**Contrainte obligatoire à l'UI comme au backend :** `resale_price >= wholesale_price / 0.95` (prix plancher). Le champ de saisie du prix doit afficher ce plancher en temps réel et empêcher la soumission en dessous (pas seulement un message d'erreur après coup).

### 8.3 Répartition à la vente (voir aussi section 9)

À la commande d'un `resale_listing` :

```
commission_omnicart = 0.05 * R
montant_fournisseur = W  (wholesale_price du produit)
marge_revendeur      = (0.95 * R) - W
```

Prélèvement unique à l'achat, pas double prélèvement Fournisseur+Revendeur séparément.

### 8.4 Expédition

Le Fournisseur expédie toujours directement à l'Acheteur, même pour un `resale_listing`. Le Vendeur Revendeur n'a aucune interface d'expédition pour ces commandes.

### 8.5 Rupture de stock

Si le Fournisseur marque un produit en rupture après une commande passée via un `resale_listing`, la commande est annulée automatiquement, remboursement intégral à l'Acheteur, aucun frais pour le Vendeur Revendeur.

---

## 9. Flux D — Commande, paiement, séquestre

1. Acheteur paie (MonCash ou carte) → argent reçu par OmniCart via le prestataire de paiement.
2. `orders.escrow_status = held`, `orders.escrow_release_at = <date de fin de rétractation>` (J+7 pour un Produit standard ; pour un Service Artisanal, libération à confirmation d'exécution plutôt qu'à date fixe).
3. Si aucun retour ni litige n'est ouvert avant `escrow_release_at` → job automatique crédite le solde Vendeur (ou Fournisseur, si `resale_listing`), déduction faite de la commission.
4. Si un retour ou litige est ouvert avant cette date → `escrow_status = disputed`, le crédit au Vendeur est bloqué jusqu'à résolution (voir section 10).

```
orders.escrow_status : held → released
                             ↘ disputed → released | refunded
```

---

## 10. Flux E — Retour en libre-service & escalade litige

### 10.1 Retour en libre-service (style Amazon)

Depuis le détail de la commande, bouton « Retourner un article » (visible uniquement pendant la fenêtre de rétractation, cf. Politique de retour art. 2) :

1. Sélection du/des colis à retourner
2. Choix du transporteur (UPS, DHL, ou « je m'en charge moi-même »)
3. Affichage du prix d'expédition retour
4. Génération et impression de l'étiquette (si transporteur partenaire)

**Intégration API réelle requise** (pas de tarif statique/simulé) : le prix affiché à l'étape 3 et l'étiquette générée à l'étape 4 proviennent d'un appel direct aux API UPS et DHL (tarification en temps réel selon poids/dimensions/destination, génération d'étiquette officielle avec numéro de suivi). Prévoir la gestion d'erreur si l'API d'un transporteur est indisponible (proposer l'option « je m'en charge moi-même » en repli plutôt que de bloquer le retour).

Statut affiché en continu : `Initié → Colis expédié → Colis reçu → Remboursé`, idéalement mis à jour automatiquement via le suivi du transporteur (webhook ou polling API) plutôt que par action manuelle du Vendeur/Fournisseur pour les étapes logistiques.

```
returns.order_id
returns.status          -- initiated | shipped | received | refunded
returns.carrier          -- ups | dhl | self
returns.tracking_number  -- nullable, renseigné par l'API transporteur
returns.label_url        -- nullable, uniquement si carrier ≠ self
returns.return_shipping_cost
returns.created_at
```

### 10.2 Escalade vers un litige

Bouton « Signaler un problème » disponible **tant que `returns.status != refunded`**, indépendamment de l'avancement ci-dessus. Ouvre un fil de discussion à 3 :

```
disputes.order_id
disputes.buyer_id
disputes.seller_id        -- Vendeur, ou Fournisseur si resale_listing
disputes.moderator_id     -- assigné automatiquement ou manuellement
disputes.status            -- open | resolved_refund | resolved_no_refund | escalated
disputes.opened_at
```

Interface : fil de messages type chat, 3 participants visibles (Acheteur, Vendeur/Fournisseur, Modérateur OmniCart badge distinct). Le Vendeur/Fournisseur y a un bouton dédié « Rembourser » (voir 11.1).

### 10.3 Absence de réponse du Vendeur

Job planifié : si `disputes.status = open` depuis plus de 5 jours ouvrables sans action du Vendeur/Fournisseur, notifier le modérateur pour arbitrage manuel (le modérateur peut forcer le remboursement, cf. Politique de retour art. 10). Pas d'auto-remboursement sans action humaine du modérateur à ce stade.

---

## 11. Flux F — Wallet OmniCart & retrait

### 11.1 Remboursement vers le Wallet

Bouton « Rembourser » (visible par le Vendeur/Fournisseur dans un litige, ou automatiquement pour un retour standard résolu) → crédite `wallets.balance` de l'Acheteur, déduit le solde correspondant du Vendeur/Fournisseur (ou annule simplement le crédit si encore séquestré, cf. section 9).

```
wallets.user_id
wallets.balance
wallet_transactions.wallet_id
wallet_transactions.type        -- refund_credit | withdrawal | order_credit
wallet_transactions.amount
wallet_transactions.related_order_id  -- nullable
wallet_transactions.created_at
```

### 11.2 Demande de retrait

Formulaire (Acheteur ou Vendeur, première demande) : ajout d'un moyen de retrait (MonCash ou coordonnées bancaires) + vérification d'identité si pas déjà faite via le KYC boutique (cas d'un simple Acheteur sans boutique).

**Traitement différencié selon le moyen de retrait :**

- **MonCash** : peut être automatisé via l'API de paiement/décaissement MonCash déjà intégrée pour les encaissements — déclenchement automatique du transfert dès que `withdrawal_requests.status` passe à `approved`, sans attente d'une action manuelle de l'équipe OmniCart.
- **Virement bancaire** : reste **manuel**, exécuté par l'équipe OmniCart depuis la file de traitement (11.3).

```
withdrawal_requests.wallet_id
withdrawal_requests.amount
withdrawal_requests.destination_type    -- moncash | bank
withdrawal_requests.destination_details
withdrawal_requests.processing_mode     -- automatic (moncash) | manual (bank)
withdrawal_requests.status              -- pending | approved | processed | rejected
withdrawal_requests.requested_at
withdrawal_requests.processed_at        -- automatique pour moncash, saisi manuellement pour bank
```

**⚠️ Point signalé pour l'équipe engineering et produit :** ce mécanisme de retrait touche potentiellement la réglementation de la Banque de la République d'Haïti (Circulaire 121 sur les fournisseurs de services de paiement électronique). L'automatisation via l'API MonCash — un prestataire déjà agréé FSP par la BRH — est structurellement moins risquée qu'un système de décaissement propriétaire à OmniCart (cf. option 2 discutée en amont : passer par un partenaire déjà licencié plutôt que devenir soi-même FSP), mais ce n'est pas une garantie de conformité automatique. Ne pas présenter le Wallet comme un « compte » ou un produit financier dans l'UI/copie marketing tant que ce point n'est pas validé par un conseil juridique haïtien spécialisé — y compris pour la partie MonCash automatisée. Le virement bancaire manuel reste la voie la plus prudente en attendant cette validation.

### 11.3 File de traitement modérateur

Interface back-office listant les `withdrawal_requests.status = pending` (tous types) et `approved` (bank uniquement, en attente d'exécution manuelle). Pour MonCash, la file sert surtout de journal de suivi (le traitement étant automatique) ; pour bank, elle reste l'outil de travail principal avec action manuelle de marquage `processed` après exécution réelle du virement.

---

## 12. Modèle de données — résumé des entités

| Entité | Rôle |
|---|---|
| `users` | Compte, consentement CGU, opt-in marketing |
| `kyc_submissions` | Documents et statut de vérification d'identité |
| `vendor_contract_signatures` | Preuve de signature du Contrat Vendeur/Artisan |
| `shops` | Boutique, statut (`draft`/`pending_kyc`/`active`/`suspended`) |
| `products` | Catalogue, dont `moq`, `allow_resale` |
| `resale_listings` | Lien Fournisseur ↔ Vendeur Revendeur, prix de revente |
| `orders` | Commande, `escrow_status` |
| `returns` | Retour en libre-service, statut logistique |
| `disputes` | Litige à 3 parties |
| `wallets` / `wallet_transactions` | Solde interne, historique |
| `withdrawal_requests` | Demandes de retrait, traitement manuel |
| `commission_annex_versions` | Historique des taux (cf. Annexe Commissions) |
| `shop_subscriptions` | Statut du frais d'abonnement annuel, palier gratuit vs. actif (cf. Annexe Frais Boutique) |

---

## 13. Outils back-office / modérateur

### 13.1 File de revue KYC
Liste des `kyc_submissions.status = pending`, avec visualisation des documents, actions Valider/Rejeter (motif obligatoire si rejet), et alerte si écart de nom entre KYC et signature de contrat (cf. 7.4).

### 13.2 File de litiges
Liste des `disputes.status = open`, triable par ancienneté, avec accès au fil de discussion complet et bouton d'arbitrage (rembourser / clôturer sans remboursement).

### 13.3 File de retraits
Cf. 11.3.

### 13.4 Gestion de l'Annexe Commissions et de l'Annexe Frais Boutique
Interface permettant d'ajouter une nouvelle ligne de taux ou de montant avec date d'entrée en vigueur ; le système doit notifier automatiquement tous les Vendeurs actifs au moins 30 jours avant (cf. Contrat Vendeur art. 5 et 26).

### 13.5 Suivi des abonnements boutique
Vue listant les `shop_subscriptions.status = grace_period` ou `expired`, pour support proactif (relance avant dépublication automatique des produits au-delà du premier).

### 13.6 Signalements produits interdits
File des signalements utilisateurs (cf. Politique des Produits et Services Interdits art. 6), avec action de retrait produit et lien vers le dossier Vendeur concerné.

---

## 14. Exigences non-fonctionnelles

1. **Traçabilité** : tout événement de consentement, signature, changement de statut KYC/boutique/litige doit être journalisé avec horodatage et identifiant de l'acteur (utilisateur ou modérateur).
2. **Sécurité des documents KYC** : chiffrement au repos, accès restreint par rôle, jamais exposés dans une réponse API accessible côté client autrement qu'au propriétaire ou à un modérateur authentifié.
3. **Cohérence site/app** : tous les flux ci-dessus doivent être équivalents sur le site web et l'application Flutter — pas de fonctionnalité KYC/contrat disponible sur un canal et absente de l'autre. Un seul code Flutter servant potentiellement plusieurs plateformes, la parité est plus facile à garantir qu'avec deux bases natives séparées — ne pas la sacrifier pour autant.
4. **Langue** : français par défaut (cohérent avec les documents légaux), prévoir structure i18n même si une seule langue est livrée initialement.
5. **Permissions mobiles (Flutter)** : caméra (KYC + photos produits), stockage, notifications push, géolocalisation — chacune demandée au moment de l'usage réel (pas toutes au premier lancement), conformément à la Politique de confidentialité art. 3. Utiliser les plugins Flutter standards de gestion de permissions plutôt qu'une implémentation native séparée par plateforme.
6. **Notifications temps réel via WebSocket** : tous les événements qui bénéficient d'une mise à jour instantanée passent par WebSocket plutôt que par polling — en particulier le fil de litige à 3 (section 10.2), les changements de statut KYC (7.3), les changements de statut de retour (10.1), et les mises à jour du solde Wallet (11.1). Une connexion WebSocket unique par utilisateur connecté, sur web comme sur mobile Flutter, plutôt qu'une connexion par fonctionnalité.

---

## 15. Décisions actées suite à cette itération (anciennement questions ouvertes)

| Sujet | Décision | Détaillé en |
|---|---|---|
| Fournisseur KYC | Vérification manuelle par l'équipe OmniCart, pas de prestataire tiers (Onfido, Smile Identity, etc.) | 7.3, 13.1 |
| Retour transporteur (UPS/DHL) | Intégration API réelle dès la V1 (tarification temps réel, étiquette officielle, suivi) — pas de tarif statique simulé | 10.1 |
| Automatisation du retrait Wallet | MonCash : automatisable via API. Virement bancaire : reste manuel | 11.2 |
| Notifications temps réel | WebSocket, connexion unique par utilisateur, web et Flutter | 14.6 |
| Motifs de rejet KYC | Liste de codes prédéfinis, pas de texte libre par défaut (texte libre uniquement pour le code `other`) | 7.3 |

**Encore ouvert :** la validation juridique du mécanisme Wallet/retrait par un conseil haïtien spécialisé en droit bancaire/fintech (Circulaire 121 BRH) reste entière, y compris pour la partie MonCash désormais automatisable — voir l'avertissement en 11.2. Ce point ne se résout pas par une décision produit ; il nécessite un avis externe avant tout lancement à volume significatif.

---

## 16. Résumé des écrans à livrer (V1)

| Écran | Web | Mobile (Flutter) |
|---|---|---|
| Inscription avec double consentement | ✅ | ✅ |
| Confirmation d'inscription | ✅ | ✅ |
| Bienvenue (création boutique) | ✅ | ✅ |
| KYC (upload documents + selfie) | ✅ | ✅ (caméra via plugin Flutter) |
| Signature Contrat Vendeur | ✅ | ✅ |
| Informations boutique | ✅ | ✅ |
| Succès création boutique | ✅ | ✅ |
| Paramètres — mode Fournisseur / Revendeur | ✅ | ✅ |
| Détail commande — retour en libre-service | ✅ | ✅ |
| Fil de litige à 3 | ✅ | ✅ |
| Wallet + demande de retrait | ✅ | ✅ |
| Back-office modérateur (KYC, litiges, retraits, commissions, signalements) | ✅ (web uniquement) | — |
