<template>
  <!-- Hero -->
  <section class="bg-gradient-to-br from-primary-900 via-primary-700 to-primary-600 text-white">
    <div class="max-w-6xl mx-auto px-6 py-24 flex flex-col md:flex-row items-center gap-12">
      <div class="flex-1">
        <span class="inline-block bg-white/20 text-white text-xs font-semibold px-3 py-1 rounded-full mb-4 uppercase tracking-wide">
          Plateforme de livraison
        </span>
        <h1 class="text-4xl md:text-5xl font-bold leading-tight mb-5">
          Gérez vos livraisons <br class="hidden md:block" />en toute simplicité
        </h1>
        <p class="text-primary-100 text-lg mb-8 max-w-lg">
          Sure More vous connecte aux boutiques BuyMoreEasy. Recevez des missions,
          suivez vos livraisons et gérez votre activité depuis un seul tableau de bord.
        </p>
        <div class="flex gap-4 flex-wrap">
          <RouterLink to="/register" class="bg-white text-primary-700 font-semibold px-6 py-3 rounded-lg hover:bg-gray-100 transition">
            Devenir transporteur
          </RouterLink>
          <RouterLink to="/contact" class="border border-white/40 text-white px-6 py-3 rounded-lg hover:bg-white/10 transition">
            En savoir plus
          </RouterLink>
        </div>
      </div>
      <div class="flex-1 flex justify-center">
        <div class="bg-white/10 rounded-2xl p-8 grid grid-cols-2 gap-4 max-w-sm w-full">
          <StatCard icon="🚚" value="2 400+" label="Livraisons/mois" />
          <StatCard icon="⭐" value="4.8/5" label="Note moyenne" />
          <StatCard icon="🏪" value="150+" label="Boutiques partenaires" />
          <StatCard icon="💰" value="HTG" label="Paiements rapides" />
        </div>
      </div>
    </div>
  </section>

  <!-- Features -->
  <section class="py-20 bg-white">
    <div class="max-w-6xl mx-auto px-6">
      <div class="text-center mb-14">
        <h2 class="text-3xl font-bold text-gray-900 mb-3">Pourquoi rejoindre Sure More ?</h2>
        <p class="text-gray-500 max-w-xl mx-auto">Une solution complète pour les transporteurs indépendants et les entreprises de livraison en Haïti.</p>
      </div>
      <div class="grid md:grid-cols-3 gap-8">
        <FeatureCard
          icon="📦"
          title="Missions en temps réel"
          description="Recevez instantanément les nouvelles demandes de livraison des boutiques partenaires."
        />
        <FeatureCard
          icon="📍"
          title="Suivi GPS intégré"
          description="Partagez votre position en direct avec les acheteurs et les vendeurs pour plus de transparence."
        />
        <FeatureCard
          icon="💳"
          title="Paiements sécurisés"
          description="Vos revenus sont calculés automatiquement et versés via MonCash ou NatCash."
        />
        <FeatureCard
          icon="📊"
          title="Tableau de bord complet"
          description="Visualisez vos statistiques, revenus et historique de livraisons en un coup d'œil."
        />
        <FeatureCard
          icon="⭐"
          title="Système de notation"
          description="Bâtissez votre réputation grâce aux avis des clients et augmentez vos revenus."
        />
        <FeatureCard
          icon="🤝"
          title="Support dédié"
          description="Une équipe disponible 7j/7 pour vous accompagner dans votre activité."
        />
      </div>
    </div>
  </section>

  <!-- How it works -->
  <section class="py-20 bg-gray-50">
    <div class="max-w-4xl mx-auto px-6">
      <div class="text-center mb-14">
        <h2 class="text-3xl font-bold text-gray-900 mb-3">Comment ça marche ?</h2>
        <p class="text-gray-500">Trois étapes simples pour commencer à livrer.</p>
      </div>
      <div class="grid md:grid-cols-3 gap-8">
        <StepCard step="1" title="Créez votre compte" description="Inscrivez-vous gratuitement et complétez votre profil transporteur en quelques minutes." />
        <StepCard step="2" title="Acceptez des missions" description="Parcourez les demandes de livraison disponibles et acceptez celles qui vous conviennent." />
        <StepCard step="3" title="Livrez et encaissez" description="Effectuez les livraisons et recevez votre rémunération directement sur votre compte." />
      </div>
    </div>
  </section>

  <!-- CTA -->
  <section class="bg-primary-600 py-16">
    <div class="max-w-3xl mx-auto px-6 text-center">
      <h2 class="text-3xl font-bold text-white mb-4">Prêt à rejoindre le réseau ?</h2>
      <p class="text-primary-100 text-lg mb-8">Rejoignez des centaines de transporteurs qui font confiance à Sure More.</p>
      <RouterLink to="/register" class="bg-white text-primary-700 font-semibold px-8 py-3.5 rounded-lg hover:bg-gray-100 transition text-base inline-block">
        Créer mon compte gratuitement
      </RouterLink>
    </div>
  </section>
</template>

<script setup>
import { RouterLink } from 'vue-router'

// Sub-components defined inline for simplicity
import { defineComponent, h } from 'vue'
</script>

<script>
// Inline sub-components
export default {
  components: {
    StatCard: {
      props: ['icon', 'value', 'label'],
      template: `<div class="bg-white/10 rounded-xl p-4 text-center">
        <div class="text-2xl mb-1">{{ icon }}</div>
        <div class="text-xl font-bold">{{ value }}</div>
        <div class="text-xs text-primary-200">{{ label }}</div>
      </div>`
    },
    FeatureCard: {
      props: ['icon', 'title', 'description'],
      template: `<div class="p-6 rounded-xl border border-gray-100 hover:shadow-md transition">
        <div class="text-3xl mb-4">{{ icon }}</div>
        <h3 class="font-semibold text-gray-900 mb-2">{{ title }}</h3>
        <p class="text-gray-500 text-sm leading-relaxed">{{ description }}</p>
      </div>`
    },
    StepCard: {
      props: ['step', 'title', 'description'],
      template: `<div class="text-center">
        <div class="w-12 h-12 bg-primary-600 text-white rounded-full flex items-center justify-center text-xl font-bold mx-auto mb-4">{{ step }}</div>
        <h3 class="font-semibold text-gray-900 mb-2">{{ title }}</h3>
        <p class="text-gray-500 text-sm">{{ description }}</p>
      </div>`
    }
  }
}
</script>
