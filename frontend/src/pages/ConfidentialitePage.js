import Navbar from "../components/Navbar";
import Footer from "../components/Footer";

export default function ConfidentialitePage() {
  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      <Navbar />
      <main className="flex-1 max-w-3xl mx-auto w-full px-4 py-10">
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-8">
          <h1 className="text-2xl font-bold text-gray-900 mb-1">Politique de confidentialité</h1>
          <p className="text-sm text-gray-500 mb-8">OmniCart — Marketplace de produits et de services artisanaux · Version 1.0</p>

          <Section title="1. Préambule et champ d'application">
            <p>La présente Politique de confidentialité a pour objet d'informer les Utilisateurs de la plateforme OmniCart — accessible via le site web et l'application mobile Android — des modalités de collecte, de traitement et de protection de leurs données personnelles, ainsi que des droits dont ils disposent à cet égard.</p>
            <p>Elle complète les <a href="/legal/cgu" className="text-orange-500 hover:underline">Conditions Générales d'Utilisation</a> d'OmniCart et doit être lue conjointement avec celles-ci.</p>
          </Section>

          <Section title="2. Responsable du traitement">
            <p>Le responsable du traitement des données personnelles collectées sur OmniCart est <strong>OMNICART</strong>, immatriculée sous le numéro NIF <strong>000-879-198-8</strong>, dont le siège social est situé à <strong>Léogâne, Siguenau, Haïti</strong>.</p>
            <p>Pour toute question relative à cette Politique ou à l'exercice de vos droits, contactez OmniCart à l'adresse <strong>support@omnicarthaiti.com</strong>.</p>
          </Section>

          <Section title="3. Données collectées">
            <p>OmniCart collecte les catégories de données suivantes, selon votre usage de la plateforme :</p>
            <ul className="list-disc pl-5 space-y-2">
              <li><strong>Données de compte</strong> : nom, prénom, adresse email, mot de passe (stocké chiffré), numéro de téléphone.</li>
              <li><strong>Données de boutique</strong> (pour les Vendeurs/Artisans) : nom commercial, adresse de la boutique, description de l'activité, éventuellement numéro NIF/Patente.</li>
              <li><strong>Données de commande et de paiement</strong> : historique des commandes, montants, adresse de livraison. Les données bancaires ne sont pas stockées par OmniCart — elles sont traitées directement par les prestataires de paiement partenaires.</li>
              <li><strong>Données de navigation</strong> : adresse IP, type d'appareil et de navigateur, pages consultées.</li>
              <li><strong>Données de l'application mobile Android</strong> : selon les autorisations accordées — accès à la caméra, au stockage, jeton de notification push, et géolocalisation. Chacune peut être refusée ou révoquée depuis les paramètres de l'appareil.</li>
            </ul>
          </Section>

          <Section title="4. Finalités du traitement">
            <p>Les données collectées sont utilisées pour :</p>
            <ul className="list-disc pl-5 space-y-1">
              <li>la création et la gestion du Compte et de la Boutique ;</li>
              <li>le traitement des commandes, paiements et livraisons ;</li>
              <li>la communication avec l'Utilisateur (confirmations, support client, notifications) ;</li>
              <li>la prévention de la fraude et le respect des obligations légales ;</li>
              <li>l'amélioration de la plateforme et, sous réserve du consentement, l'envoi de communications marketing.</li>
            </ul>
          </Section>

          <Section title="5. Base légale du traitement">
            <p>Selon la finalité concernée, le traitement des données repose sur :</p>
            <ul className="list-disc pl-5 space-y-1">
              <li><strong>l'exécution du contrat</strong> conclu avec l'Utilisateur ;</li>
              <li><strong>le consentement de l'Utilisateur</strong> (communications marketing) ;</li>
              <li><strong>une obligation légale</strong> (conservation de documents comptables) ;</li>
              <li><strong>l'intérêt légitime d'OmniCart</strong> (sécurité de la plateforme, prévention de la fraude).</li>
            </ul>
          </Section>

          <Section title="6. Destinataires des données">
            <p>Les données personnelles peuvent être communiquées, dans la limite strictement nécessaire, aux catégories suivantes :</p>
            <ul className="list-disc pl-5 space-y-1">
              <li>le personnel d'OmniCart habilité (support client, gestion des litiges) ;</li>
              <li>les Vendeurs, pour les données nécessaires à l'exécution d'une commande ;</li>
              <li>le Fournisseur, lors d'un achat via le mécanisme de revente sans achat préalable ;</li>
              <li>les prestataires de paiement partenaires (MonCash, prestataire de carte bancaire) ;</li>
              <li>les prestataires techniques d'hébergement ;</li>
              <li>toute autorité habilitée, sur réquisition légale.</li>
            </ul>
            <p>OmniCart ne vend ni ne loue les données personnelles de ses Utilisateurs à des tiers à des fins commerciales.</p>
          </Section>

          <Section title="7. Hébergement et transfert de données">
            <p>Les données personnelles collectées par OmniCart sont hébergées sur des serveurs situés <strong>aux États-Unis</strong>, via le prestataire d'hébergement <strong>Hostinger</strong>. OmniCart s'assure que son prestataire met en œuvre des mesures de sécurité conformes aux standards internationaux.</p>
          </Section>

          <Section title="8. Durée de conservation">
            <ul className="list-disc pl-5 space-y-2">
              <li><strong>Données de compte</strong> : pendant toute la durée d'activité du Compte, puis 3 à 6 mois après sa clôture.</li>
              <li><strong>Données de commande et de facturation</strong> : conservées pendant <strong>cinq (5) ans</strong>, conformément aux obligations comptables et fiscales applicables en Haïti.</li>
              <li><strong>Preuve de consentement aux CGU</strong> : conformément à l'article 3 des CGU.</li>
            </ul>
          </Section>

          <Section title="9. Sécurité des données">
            <p>OmniCart met en œuvre des mesures techniques et organisationnelles pour protéger les données personnelles des Utilisateurs, notamment :</p>
            <ul className="list-disc pl-5 space-y-1">
              <li>le chiffrement des mots de passe et des communications ;</li>
              <li>une restriction d'accès aux données aux seuls membres du personnel habilités ;</li>
              <li>des sauvegardes régulières des données hébergées.</li>
            </ul>
          </Section>

          <Section title="10. Droits des utilisateurs">
            <p>Tout Utilisateur dispose des droits suivants sur ses données personnelles :</p>
            <ul className="list-disc pl-5 space-y-2">
              <li><strong>Droit d'accès</strong> : obtenir la confirmation que ses données sont traitées et en obtenir une copie.</li>
              <li><strong>Droit de rectification</strong> : demander la correction de données inexactes ou incomplètes.</li>
              <li><strong>Droit de suppression</strong> : demander la suppression de ses données, sous réserve des obligations légales de conservation.</li>
              <li><strong>Droit d'opposition</strong> : s'opposer à l'utilisation de ses données à des fins de communication marketing.</li>
            </ul>
            <p>Ces droits peuvent être exercés en contactant OmniCart à l'adresse <strong>support@omnicarthaiti.com</strong>. OmniCart s'engage à répondre dans un délai de 24 à 72 heures.</p>
          </Section>

          <Section title="11. Cookies et traceurs">
            <p>À la date des présentes, OmniCart n'utilise que des cookies strictement nécessaires au fonctionnement de la plateforme (maintien de la session, sécurité du Compte). OmniCart prévoit, à l'avenir, la mise en place d'outils de mesure d'audience — le cas échéant, l'Utilisateur en sera informé et pourra accepter ou refuser ces cookies non essentiels.</p>
          </Section>

          <Section title="12. Mineurs">
            <p>OmniCart est réservée aux personnes physiques majeures disposant de la pleine capacité juridique. OmniCart ne collecte pas sciemment de données personnelles concernant des mineurs.</p>
          </Section>

          <Section title="13. Modification de la politique">
            <p>OmniCart se réserve le droit de modifier la présente Politique de confidentialité à tout moment. Toute modification substantielle est portée à la connaissance des Utilisateurs par voie électronique avant son entrée en vigueur.</p>
          </Section>

          <Section title="14. Contact">
            <ul className="list-disc pl-5 space-y-1">
              <li>Par email : <strong>support@omnicarthaiti.com</strong></li>
              <li>Par courrier : <strong>OmniCart, Léogâne, Siguenau, Haïti</strong></li>
            </ul>
          </Section>
        </div>
      </main>
      <Footer />
    </div>
  );
}

function Section({ title, children }) {
  return (
    <div className="mb-8">
      <h2 className="text-base font-semibold text-gray-800 mb-3 pb-1 border-b border-gray-100">{title}</h2>
      <div className="space-y-3 text-sm text-gray-700 leading-relaxed">{children}</div>
    </div>
  );
}
