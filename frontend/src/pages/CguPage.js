import Navbar from "../components/Navbar";
import Footer from "../components/Footer";

export default function CguPage() {
  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      <Navbar />
      <main className="flex-1 max-w-3xl mx-auto w-full px-4 py-10">
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-8">
          <h1 className="text-2xl font-bold text-gray-900 mb-1">Conditions Générales d'Utilisation</h1>
          <p className="text-sm text-gray-500 mb-8">OmniCart — Marketplace de produits et de services artisanaux · Version 1.0</p>

          <Section title="1. Préambule et objet">
            <p>Les présentes Conditions Générales d'Utilisation (ci-après « CGU ») ont pour objet de définir les modalités et conditions dans lesquelles <strong>OMNICART</strong>, immatriculée sous le numéro NIF <strong>000-879-198-8</strong>, dont le siège social est situé à <strong>Léogâne, Siguenau, Haïti</strong> (ci-après « OmniCart »), met à disposition des Utilisateurs sa plateforme de commerce électronique, permettant l'achat et la vente de produits ainsi que la mise en relation avec des artisans proposant des services personnalisés.</p>
            <p>Pour toute question relative aux présentes CGU, OmniCart est joignable à l'adresse <strong>support@omnicarthaiti.com</strong>.</p>
            <p>OmniCart agit en qualité d'intermédiaire technique entre Vendeurs et Acheteurs. Elle n'est ni propriétaire ni fabricant des produits vendus, ni prestataire des services proposés par les artisans référencés sur la plateforme, sauf mention contraire explicite.</p>
          </Section>

          <Section title="2. Définitions">
            <ul>
              <Li term="Utilisateur">toute personne physique ou morale accédant à la plateforme OmniCart, qu'elle agisse en qualité d'Acheteur ou de Vendeur.</Li>
              <Li term="Acheteur">Utilisateur qui commande un Produit ou sollicite un Service Artisanal via la plateforme.</Li>
              <Li term="Vendeur">Utilisateur ayant créé une Boutique sur OmniCart pour proposer des Produits et/ou des Services Artisanaux.</Li>
              <Li term="Artisan">Vendeur proposant spécifiquement des Services Artisanaux.</Li>
              <Li term="Boutique">espace personnalisé créé par un Vendeur sur la plateforme, regroupant ses Produits et/ou Services Artisanaux.</Li>
              <Li term="Produit">bien matériel proposé à la vente par un Vendeur, livrable à l'Acheteur.</Li>
              <Li term="Service Artisanal">prestation personnalisée réalisée par un Artisan à la demande d'un Acheteur, ne constituant pas un bien matériel préexistant au moment de la commande.</Li>
              <Li term="Compte">espace personnel sécurisé accessible à l'Utilisateur après inscription.</Li>
              <Li term="Fournisseur">Vendeur proposant ses Produits en gros, pouvant autoriser la revente de ses Produits par d'autres Vendeurs sans achat préalable.</Li>
              <Li term="Wallet OmniCart">solde interne tenu par OmniCart pour le compte d'un Utilisateur, alimenté notamment par des remboursements, pouvant faire l'objet d'une demande de retrait.</Li>
            </ul>
          </Section>

          <Section title="3. Acceptation des CGU">
            <p>L'inscription sur OmniCart est subordonnée à l'acceptation pleine et entière des présentes CGU par l'Utilisateur. Cette acceptation se matérialise par le cochage d'une case dédiée, non pré-cochée, lors du processus d'inscription. Toute inscription réalisée sans cette acceptation explicite est réputée non valide.</p>
            <p>OmniCart conserve la preuve de cette acceptation, incluant la version des CGU acceptée et l'horodatage correspondant.</p>
          </Section>

          <Section title="4. Compte utilisateur">
            <p>L'inscription sur OmniCart est ouverte à toute personne physique majeure disposant de la pleine capacité juridique, ou à toute personne morale légalement constituée agissant par l'intermédiaire d'un représentant habilité.</p>
            <p>L'Utilisateur s'engage à fournir des informations exactes, complètes et à jour lors de son inscription, et à les maintenir à jour tout au long de l'utilisation de la plateforme. Un Utilisateur ne peut détenir qu'un seul Compte, sauf autorisation expresse d'OmniCart.</p>
            <p>L'Utilisateur est seul responsable de la confidentialité de ses identifiants de connexion et de toute activité réalisée depuis son Compte. Il s'engage à informer immédiatement OmniCart de toute utilisation non autorisée de son Compte.</p>
          </Section>

          <Section title="5. Rôle d'OmniCart">
            <p>OmniCart fournit une plateforme technique permettant la mise en relation entre Vendeurs et Acheteurs. À ce titre :</p>
            <ul className="list-disc pl-5 space-y-1">
              <li>OmniCart n'intervient pas dans la fabrication, la conception ou la qualité des Produits proposés par les Vendeurs ;</li>
              <li>OmniCart n'intervient pas dans l'exécution des Services Artisanaux proposés par les Artisans ;</li>
              <li>OmniCart n'est pas partie au contrat de vente ou de prestation de service conclu entre le Vendeur et l'Acheteur ;</li>
              <li>OmniCart peut néanmoins intervenir à titre de facilitateur en cas de litige entre un Vendeur et un Acheteur, conformément à l'article 16.</li>
            </ul>
          </Section>

          <Section title="6. Boutiques et vendeurs">
            <p>Tout Utilisateur souhaitant vendre des Produits ou proposer des Services Artisanaux sur OmniCart doit créer une Boutique et accepter le Contrat Vendeur/Artisan, régissant les droits et obligations liés à l'activité de vente sur la plateforme, incluant notamment les commissions applicables et les modalités de paiement.</p>
            <p>En cas de contradiction entre les présentes CGU et le Contrat Vendeur/Artisan, ce dernier prévaut pour toute question relative à l'activité de vente.</p>
          </Section>

          <Section title="7. Produits et Services Artisanaux">
            <p>OmniCart distingue deux catégories d'offres :</p>
            <ul className="list-disc pl-5 space-y-1">
              <li><strong>Produits</strong> : biens matériels existants ou fabriqués en série, proposés à la vente et livrables en l'état à l'Acheteur.</li>
              <li><strong>Services Artisanaux</strong> : prestations personnalisées, réalisées sur mesure par un Artisan à la suite d'une commande spécifique de l'Acheteur.</li>
            </ul>
            <p>Tout Produit ou Service proposé sur OmniCart doit être conforme à la Politique des Produits et Services Interdits d'OmniCart, disponible dans l'espace Vendeur.</p>
          </Section>

          <Section title="8. Commandes et paiement">
            <p>Toute commande passée sur OmniCart fait l'objet d'une confirmation adressée à l'Acheteur par voie électronique. Les paiements sont effectués via <strong>MonCash</strong> et <strong>carte bancaire internationale</strong>. OmniCart ne stocke pas les données bancaires des Utilisateurs.</p>
            <p>Les prix affichés sur la plateforme sont indiqués en <strong>gourdes haïtiennes (HTG)</strong>.</p>
            <p>Les sommes versées par l'Acheteur sont conservées par OmniCart jusqu'à l'expiration du délai de rétractation prévu à l'article 10, ou la résolution d'un litige éventuel, avant d'être créditées au Vendeur.</p>
          </Section>

          <Section title="9. Livraison et exécution du Service Artisanal">
            <p><strong>Pour les Produits</strong> : les délais et modalités de livraison sont définis par chaque Vendeur au niveau de sa Boutique. Le risque de perte ou de détérioration du Produit est transféré à l'Acheteur au moment de la livraison.</p>
            <p><strong>Pour les Services Artisanaux</strong> : le délai d'exécution est convenu entre l'Artisan et l'Acheteur au moment de la commande.</p>
            <p><strong>Cas de la revente sans achat préalable</strong> : l'expédition est assurée directement par le Fournisseur à l'Acheteur, même lorsque la commande a été passée depuis la Boutique d'un Vendeur Revendeur.</p>
          </Section>

          <Section title="10. Rétractation et annulation">
            <p><strong>Pour les Produits</strong> : l'Acheteur dispose d'un délai de <strong>7 jours</strong> à compter de la réception du Produit pour exercer son droit de rétractation, sous réserve que le Produit soit retourné dans son état d'origine.</p>
            <p><strong>Pour les Services Artisanaux</strong> : en raison de leur caractère personnalisé, les Services Artisanaux ne peuvent faire l'objet d'une annulation gratuite une fois leur exécution commencée. Une annulation avant le début de l'exécution peut donner lieu à un remboursement partiel ou total, selon les conditions propres à chaque Artisan.</p>
          </Section>

          <Section title="11. Garanties et réclamations">
            <p>En cas de non-conformité d'un Produit reçu, ou d'inexécution d'un Service Artisanal, l'Acheteur peut adresser une réclamation directement au Vendeur concerné via la messagerie de la plateforme.</p>
            <p>À défaut de résolution amiable, l'Acheteur peut solliciter l'intervention d'OmniCart en qualité de facilitateur, conformément à la procédure de médiation prévue à l'article 16.</p>
          </Section>

          <Section title="12. Limitation de responsabilité">
            <p>Dans la limite permise par le droit applicable, la responsabilité d'OmniCart ne saurait être engagée pour la qualité des Produits, l'exécution des Services Artisanaux, les interruptions temporaires de la plateforme, ni pour tout contenu publié par un Utilisateur.</p>
            <p>Rien dans la présente clause ne saurait exclure la responsabilité d'OmniCart en cas de faute prouvée de sa part dans l'exercice de son propre rôle d'intermédiaire technique.</p>
          </Section>

          <Section title="13. Propriété intellectuelle">
            <p>La marque OmniCart, son logo, l'architecture de la plateforme, son code source et son design demeurent la propriété exclusive d'OmniCart. Toute reproduction non autorisée est interdite.</p>
            <p>Chaque Vendeur demeure titulaire des droits sur les contenus qu'il publie sur sa Boutique. En publiant ce contenu, le Vendeur concède à OmniCart une licence non exclusive, gratuite, limitée à l'affichage et la promotion sur la plateforme, pour la durée de son inscription.</p>
          </Section>

          <Section title="14. Données personnelles">
            <p>OmniCart collecte et traite les données personnelles des Utilisateurs conformément à sa <a href="/legal/confidentialite" className="text-orange-500 hover:underline">Politique de confidentialité</a>, document distinct des présentes CGU.</p>
          </Section>

          <Section title="15. Suspension et résiliation de compte">
            <p>OmniCart peut suspendre ou résilier, de plein droit et sans préavis, le Compte d'un Utilisateur en cas de manquement aux CGU, de fourniture d'informations fausses, d'activité frauduleuse ou de réclamations répétées et fondées à l'encontre d'un Vendeur.</p>
            <p>L'Utilisateur peut, à tout moment, demander la clôture de son propre Compte, sous réserve du règlement de toute commande ou transaction en cours.</p>
          </Section>

          <Section title="16. Droit applicable et résolution des litiges">
            <p>Les présentes CGU sont soumises au droit haïtien. En cas de différend, les parties s'engagent à rechercher en priorité une résolution amiable via la messagerie de la plateforme ou l'équipe support d'OmniCart. À défaut de résolution amiable, tout litige relève de la compétence exclusive des tribunaux haïtiens.</p>
          </Section>

          <Section title="17. Modification des CGU">
            <p>OmniCart se réserve le droit de modifier les présentes CGU à tout moment. Toute modification substantielle est portée à la connaissance des Utilisateurs par voie électronique avant son entrée en vigueur. La poursuite de l'utilisation de la plateforme vaut acceptation des CGU modifiées.</p>
          </Section>

          <Section title="18. Mentions de contact">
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

function Li({ term, children }) {
  return (
    <li className="flex gap-1">
      <strong className="shrink-0">{term} :</strong>
      <span>{children}</span>
    </li>
  );
}
