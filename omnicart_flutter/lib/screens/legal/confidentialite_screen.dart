import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

class ConfidentialiteScreen extends StatelessWidget {
  const ConfidentialiteScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        leading: BackButton(onPressed: () => context.pop()),
        title: const Text('Politique de confidentialité'),
      ),
      body: const SingleChildScrollView(
        padding: EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            _Header(
              title: 'Politique de confidentialité',
              subtitle: 'OmniCart — Marketplace de produits et de services artisanaux · Version 1.0',
            ),
            _Section(
              title: '1. Préambule et champ d\'application',
              content: 'La présente Politique de confidentialité a pour objet d\'informer les Utilisateurs de la plateforme OmniCart — accessible via le site web et l\'application mobile Android — des modalités de collecte, de traitement et de protection de leurs données personnelles, ainsi que des droits dont ils disposent à cet égard.\n\nElle complète les Conditions Générales d\'Utilisation d\'OmniCart et doit être lue conjointement avec celles-ci.',
            ),
            _Section(
              title: '2. Responsable du traitement',
              content: 'Le responsable du traitement des données personnelles collectées sur OmniCart est OMNICART, immatriculée sous le numéro NIF 000-879-198-8, dont le siège social est situé à Léogâne, Siguenau, Haïti.\n\nPour toute question relative à cette Politique ou à l\'exercice de vos droits, contactez OmniCart à l\'adresse support@omnicarthaiti.com.',
            ),
            _Section(
              title: '3. Données collectées',
              content: 'OmniCart collecte les catégories de données suivantes, selon votre usage de la plateforme :\n\n• Données de compte : nom, prénom, adresse email, mot de passe (stocké chiffré), numéro de téléphone.\n• Données de boutique (pour les Vendeurs/Artisans) : nom commercial, adresse de la boutique, description de l\'activité.\n• Données de commande et de paiement : historique des commandes, montants, adresse de livraison. Les données bancaires ne sont pas stockées par OmniCart.\n• Données de navigation : adresse IP, type d\'appareil et de navigateur, pages consultées.\n• Données de l\'application mobile Android : selon les autorisations accordées — accès à la caméra, au stockage, jeton de notification push, et géolocalisation.',
            ),
            _Section(
              title: '4. Finalités du traitement',
              content: 'Les données collectées sont utilisées pour :\n\n• la création et la gestion du Compte et de la Boutique ;\n• le traitement des commandes, paiements et livraisons ;\n• la communication avec l\'Utilisateur (confirmations, support client, notifications) ;\n• la prévention de la fraude et le respect des obligations légales ;\n• l\'amélioration de la plateforme et, sous réserve du consentement, l\'envoi de communications marketing.',
            ),
            _Section(
              title: '5. Base légale du traitement',
              content: 'Selon la finalité concernée, le traitement des données repose sur :\n\n• l\'exécution du contrat conclu avec l\'Utilisateur ;\n• le consentement de l\'Utilisateur (communications marketing) ;\n• une obligation légale (conservation de documents comptables) ;\n• l\'intérêt légitime d\'OmniCart (sécurité de la plateforme, prévention de la fraude).',
            ),
            _Section(
              title: '6. Destinataires des données',
              content: 'Les données personnelles peuvent être communiquées, dans la limite strictement nécessaire, aux catégories suivantes :\n\n• le personnel d\'OmniCart habilité (support client, gestion des litiges) ;\n• les Vendeurs, pour les données nécessaires à l\'exécution d\'une commande ;\n• les prestataires de paiement partenaires (MonCash, prestataire de carte bancaire) ;\n• les prestataires techniques d\'hébergement ;\n• toute autorité habilitée, sur réquisition légale.\n\nOmniCart ne vend ni ne loue les données personnelles de ses Utilisateurs à des tiers à des fins commerciales.',
            ),
            _Section(
              title: '7. Hébergement et transfert de données',
              content: 'Les données personnelles collectées par OmniCart sont hébergées sur des serveurs situés aux États-Unis, via le prestataire d\'hébergement Hostinger. OmniCart s\'assure que son prestataire met en œuvre des mesures de sécurité conformes aux standards internationaux.',
            ),
            _Section(
              title: '8. Durée de conservation',
              content: '• Données de compte : pendant toute la durée d\'activité du Compte, puis 3 à 6 mois après sa clôture.\n• Données de commande et de facturation : conservées pendant cinq (5) ans, conformément aux obligations comptables et fiscales applicables en Haïti.\n• Preuve de consentement aux CGU : conformément à l\'article 3 des CGU.',
            ),
            _Section(
              title: '9. Sécurité des données',
              content: 'OmniCart met en œuvre des mesures techniques et organisationnelles pour protéger les données personnelles des Utilisateurs, notamment :\n\n• le chiffrement des mots de passe et des communications ;\n• une restriction d\'accès aux données aux seuls membres du personnel habilités ;\n• des sauvegardes régulières des données hébergées.',
            ),
            _Section(
              title: '10. Droits des utilisateurs',
              content: 'Tout Utilisateur dispose des droits suivants sur ses données personnelles :\n\n• Droit d\'accès : obtenir la confirmation que ses données sont traitées et en obtenir une copie.\n• Droit de rectification : demander la correction de données inexactes ou incomplètes.\n• Droit de suppression : demander la suppression de ses données, sous réserve des obligations légales.\n• Droit d\'opposition : s\'opposer à l\'utilisation de ses données à des fins de communication marketing.\n\nCes droits peuvent être exercés en contactant OmniCart à l\'adresse support@omnicarthaiti.com. OmniCart s\'engage à répondre dans un délai de 24 à 72 heures.',
            ),
            _Section(
              title: '11. Cookies et traceurs',
              content: 'À la date des présentes, OmniCart n\'utilise que des cookies strictement nécessaires au fonctionnement de la plateforme (maintien de la session, sécurité du Compte). OmniCart prévoit, à l\'avenir, la mise en place d\'outils de mesure d\'audience — le cas échéant, l\'Utilisateur en sera informé et pourra accepter ou refuser ces cookies non essentiels.',
            ),
            _Section(
              title: '12. Mineurs',
              content: 'OmniCart est réservée aux personnes physiques majeures disposant de la pleine capacité juridique. OmniCart ne collecte pas sciemment de données personnelles concernant des mineurs.',
            ),
            _Section(
              title: '13. Modification de la politique',
              content: 'OmniCart se réserve le droit de modifier la présente Politique de confidentialité à tout moment. Toute modification substantielle est portée à la connaissance des Utilisateurs par voie électronique avant son entrée en vigueur.',
            ),
            _Section(
              title: '14. Contact',
              content: 'Par email : support@omnicarthaiti.com\nPar courrier : OmniCart, Léogâne, Siguenau, Haïti',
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
