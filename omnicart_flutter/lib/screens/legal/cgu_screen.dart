import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

class CguScreen extends StatelessWidget {
  const CguScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        leading: BackButton(onPressed: () => context.pop()),
        title: const Text("Conditions Générales d'Utilisation"),
      ),
      body: const SingleChildScrollView(
        padding: EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            _Header(
              title: "Conditions Générales d'Utilisation",
              subtitle: "OmniCart — Marketplace de produits et de services artisanaux · Version 1.0",
            ),
            _Section(
              title: "1. Préambule et objet",
              content: "Les présentes Conditions Générales d'Utilisation (ci-après « CGU ») ont pour objet de définir les modalités et conditions dans lesquelles OMNICART, immatriculée sous le numéro NIF 000-879-198-8, dont le siège social est situé à Léogâne, Siguenau, Haïti (ci-après « OmniCart »), met à disposition des Utilisateurs sa plateforme de commerce électronique.\n\nPour toute question relative aux présentes CGU, OmniCart est joignable à l'adresse support@omnicarthaiti.com.\n\nOmniCart agit en qualité d'intermédiaire technique entre Vendeurs et Acheteurs. Elle n'est ni propriétaire ni fabricant des produits vendus, ni prestataire des services proposés par les artisans référencés sur la plateforme, sauf mention contraire explicite.",
            ),
            _Section(
              title: "2. Définitions",
              content: "• Utilisateur : toute personne physique ou morale accédant à la plateforme OmniCart.\n• Acheteur : Utilisateur qui commande un Produit ou sollicite un Service Artisanal.\n• Vendeur : Utilisateur ayant créé une Boutique sur OmniCart.\n• Artisan : Vendeur proposant spécifiquement des Services Artisanaux.\n• Boutique : espace personnalisé créé par un Vendeur sur la plateforme.\n• Produit : bien matériel proposé à la vente par un Vendeur.\n• Service Artisanal : prestation personnalisée réalisée par un Artisan.\n• Compte : espace personnel sécurisé accessible après inscription.\n• Fournisseur : Vendeur proposant ses Produits en gros, pouvant autoriser la revente.\n• Wallet OmniCart : solde interne tenu par OmniCart pour le compte d'un Utilisateur.",
            ),
            _Section(
              title: "3. Acceptation des CGU",
              content: "L'inscription sur OmniCart est subordonnée à l'acceptation pleine et entière des présentes CGU par l'Utilisateur. Cette acceptation se matérialise par le cochage d'une case dédiée, non pré-cochée, lors du processus d'inscription.\n\nOmniCart conserve la preuve de cette acceptation, incluant la version des CGU acceptée et l'horodatage correspondant.",
            ),
            _Section(
              title: "4. Compte utilisateur",
              content: "L'inscription sur OmniCart est ouverte à toute personne physique majeure disposant de la pleine capacité juridique, ou à toute personne morale légalement constituée.\n\nL'Utilisateur s'engage à fournir des informations exactes, complètes et à jour lors de son inscription. Un Utilisateur ne peut détenir qu'un seul Compte, sauf autorisation expresse d'OmniCart.\n\nL'Utilisateur est seul responsable de la confidentialité de ses identifiants de connexion et de toute activité réalisée depuis son Compte.",
            ),
            _Section(
              title: "5. Rôle d'OmniCart",
              content: "OmniCart fournit une plateforme technique permettant la mise en relation entre Vendeurs et Acheteurs. À ce titre :\n• OmniCart n'intervient pas dans la fabrication, la conception ou la qualité des Produits ;\n• OmniCart n'intervient pas dans l'exécution des Services Artisanaux ;\n• OmniCart n'est pas partie au contrat de vente ou de prestation conclu entre Vendeur et Acheteur ;\n• OmniCart peut néanmoins intervenir en cas de litige, conformément à l'article 16.",
            ),
            _Section(
              title: "6. Boutiques et vendeurs",
              content: "Tout Utilisateur souhaitant vendre des Produits ou proposer des Services Artisanaux sur OmniCart doit créer une Boutique et accepter le Contrat Vendeur/Artisan, régissant les droits et obligations liés à l'activité de vente sur la plateforme.\n\nEn cas de contradiction entre les présentes CGU et le Contrat Vendeur/Artisan, ce dernier prévaut pour toute question relative à l'activité de vente.",
            ),
            _Section(
              title: "7. Produits et Services Artisanaux",
              content: "OmniCart distingue deux catégories d'offres :\n• Produits : biens matériels existants ou fabriqués en série, proposés à la vente.\n• Services Artisanaux : prestations personnalisées, réalisées sur mesure par un Artisan.\n\nTout Produit ou Service proposé sur OmniCart doit être conforme à la Politique des Produits et Services Interdits d'OmniCart.",
            ),
            _Section(
              title: "8. Commandes et paiement",
              content: "Toute commande passée sur OmniCart fait l'objet d'une confirmation adressée à l'Acheteur par voie électronique. Les paiements sont effectués via MonCash et carte bancaire internationale. OmniCart ne stocke pas les données bancaires des Utilisateurs.\n\nLes prix affichés sur la plateforme sont indiqués en gourdes haïtiennes (HTG).\n\nLes sommes versées par l'Acheteur sont conservées par OmniCart jusqu'à l'expiration du délai de rétractation prévu à l'article 10, ou la résolution d'un litige éventuel, avant d'être créditées au Vendeur.",
            ),
            _Section(
              title: "9. Livraison et exécution du Service Artisanal",
              content: "Pour les Produits : les délais et modalités de livraison sont définis par chaque Vendeur. Le risque de perte ou de détérioration est transféré à l'Acheteur au moment de la livraison.\n\nPour les Services Artisanaux : le délai d'exécution est convenu entre l'Artisan et l'Acheteur au moment de la commande.\n\nCas de la revente sans achat préalable : l'expédition est assurée directement par le Fournisseur à l'Acheteur.",
            ),
            _Section(
              title: "10. Rétractation et annulation",
              content: "Pour les Produits : l'Acheteur dispose d'un délai de 7 jours à compter de la réception du Produit pour exercer son droit de rétractation, sous réserve que le Produit soit retourné dans son état d'origine.\n\nPour les Services Artisanaux : en raison de leur caractère personnalisé, les Services Artisanaux ne peuvent faire l'objet d'une annulation gratuite une fois leur exécution commencée.",
            ),
            _Section(
              title: "11. Garanties et réclamations",
              content: "En cas de non-conformité d'un Produit reçu, ou d'inexécution d'un Service Artisanal, l'Acheteur peut adresser une réclamation directement au Vendeur via la messagerie de la plateforme.\n\nÀ défaut de résolution amiable, l'Acheteur peut solliciter l'intervention d'OmniCart en qualité de facilitateur, conformément à la procédure de médiation prévue à l'article 16.",
            ),
            _Section(
              title: "12. Limitation de responsabilité",
              content: "Dans la limite permise par le droit applicable, la responsabilité d'OmniCart ne saurait être engagée pour la qualité des Produits, l'exécution des Services Artisanaux, les interruptions temporaires de la plateforme, ni pour tout contenu publié par un Utilisateur.\n\nRien dans la présente clause ne saurait exclure la responsabilité d'OmniCart en cas de faute prouvée de sa part dans l'exercice de son propre rôle d'intermédiaire technique.",
            ),
            _Section(
              title: "13. Propriété intellectuelle",
              content: "La marque OmniCart, son logo, l'architecture de la plateforme, son code source et son design demeurent la propriété exclusive d'OmniCart. Toute reproduction non autorisée est interdite.\n\nChaque Vendeur demeure titulaire des droits sur les contenus qu'il publie sur sa Boutique. En publiant ce contenu, le Vendeur concède à OmniCart une licence non exclusive, gratuite, limitée à l'affichage et la promotion sur la plateforme.",
            ),
            _Section(
              title: "14. Données personnelles",
              content: "OmniCart collecte et traite les données personnelles des Utilisateurs conformément à sa Politique de confidentialité, document distinct des présentes CGU.",
            ),
            _Section(
              title: "15. Suspension et résiliation de compte",
              content: "OmniCart peut suspendre ou résilier, de plein droit et sans préavis, le Compte d'un Utilisateur en cas de manquement aux CGU, de fourniture d'informations fausses, d'activité frauduleuse ou de réclamations répétées.\n\nL'Utilisateur peut, à tout moment, demander la clôture de son propre Compte, sous réserve du règlement de toute commande ou transaction en cours.",
            ),
            _Section(
              title: "16. Droit applicable et résolution des litiges",
              content: "Les présentes CGU sont soumises au droit haïtien. En cas de différend, les parties s'engagent à rechercher en priorité une résolution amiable via la messagerie de la plateforme ou l'équipe support d'OmniCart. À défaut de résolution amiable, tout litige relève de la compétence exclusive des tribunaux haïtiens.",
            ),
            _Section(
              title: "17. Modification des CGU",
              content: "OmniCart se réserve le droit de modifier les présentes CGU à tout moment. Toute modification substantielle est portée à la connaissance des Utilisateurs par voie électronique avant son entrée en vigueur. La poursuite de l'utilisation de la plateforme vaut acceptation des CGU modifiées.",
            ),
            _Section(
              title: "18. Mentions de contact",
              content: "Par email : support@omnicarthaiti.com\nPar courrier : OmniCart, Léogâne, Siguenau, Haïti",
            ),
            SizedBox(height: 32),
          ],
        ),
      ),
    );
  }
}

class _Header extends StatelessWidget {
  final String title;
  final String subtitle;

  const _Header({required this.title, required this.subtitle});

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(title, style: Theme.of(context).textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.bold)),
        const SizedBox(height: 4),
        Text(subtitle, style: Theme.of(context).textTheme.bodySmall?.copyWith(color: Colors.grey)),
        const SizedBox(height: 24),
        const Divider(),
        const SizedBox(height: 16),
      ],
    );
  }
}

class _Section extends StatelessWidget {
  final String title;
  final String content;

  const _Section({required this.title, required this.content});

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(title, style: Theme.of(context).textTheme.titleSmall?.copyWith(fontWeight: FontWeight.w700)),
          const SizedBox(height: 8),
          Text(content, style: Theme.of(context).textTheme.bodyMedium?.copyWith(height: 1.6, color: const Color(0xFF374151))),
        ],
      ),
    );
  }
}
