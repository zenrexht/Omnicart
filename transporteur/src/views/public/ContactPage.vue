<template>
  <div class="max-w-5xl mx-auto px-6 py-16">
    <!-- Header -->
    <div class="text-center mb-14">
      <h1 class="text-3xl font-bold text-gray-900 mb-3">Contactez-nous</h1>
      <p class="text-gray-500 max-w-xl mx-auto">Une question, un problème ou une suggestion ? Notre équipe est disponible du lundi au samedi de 8h à 18h.</p>
    </div>

    <div class="grid md:grid-cols-3 gap-8">
      <!-- Info -->
      <div class="space-y-6">
        <InfoCard icon="📧" title="Email" value="support@buymoreeasy.com" />
        <InfoCard icon="📞" title="Téléphone" value="+509 4000 0000" />
        <InfoCard icon="📍" title="Adresse" value="Port-au-Prince, Haïti" />
        <InfoCard icon="🕐" title="Heures d'ouverture" value="Lun–Sam : 8h–18h" />
      </div>

      <!-- Form -->
      <div class="md:col-span-2 card">
        <h2 class="font-semibold text-gray-900 text-lg mb-6">Envoyer un message</h2>

        <form @submit.prevent="handleSubmit" class="space-y-5">
          <div class="grid grid-cols-2 gap-4">
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1.5">Prénom</label>
              <input v-model="form.first_name" type="text" class="input-field" placeholder="Jean" required />
            </div>
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1.5">Nom</label>
              <input v-model="form.last_name" type="text" class="input-field" placeholder="Dupont" required />
            </div>
          </div>

          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1.5">Email</label>
            <input v-model="form.email" type="email" class="input-field" placeholder="votre@email.com" required />
          </div>

          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1.5">Sujet</label>
            <select v-model="form.subject" class="input-field">
              <option value="">Choisir un sujet...</option>
              <option value="inscription">Inscription transporteur</option>
              <option value="paiement">Problème de paiement</option>
              <option value="livraison">Problème de livraison</option>
              <option value="technique">Support technique</option>
              <option value="autre">Autre</option>
            </select>
          </div>

          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1.5">Message</label>
            <textarea
              v-model="form.message"
              rows="5"
              class="input-field resize-none"
              placeholder="Décrivez votre demande..."
              required
            ></textarea>
          </div>

          <div v-if="success" class="bg-green-50 border border-green-200 text-green-700 text-sm px-4 py-3 rounded-lg">
            ✅ Votre message a été envoyé. Nous vous répondrons dans les 24 heures.
          </div>
          <div v-if="error" class="bg-red-50 border border-red-200 text-red-700 text-sm px-4 py-3 rounded-lg">
            {{ error }}
          </div>

          <button type="submit" :disabled="sending" class="btn-primary w-full">
            {{ sending ? 'Envoi...' : 'Envoyer le message' }}
          </button>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'

const form = ref({ first_name: '', last_name: '', email: '', subject: '', message: '' })
const sending = ref(false)
const success  = ref(false)
const error    = ref('')

async function handleSubmit() {
  sending.value = true
  error.value   = ''
  // Simulate send (replace with real API call)
  await new Promise(r => setTimeout(r, 1000))
  success.value  = true
  form.value = { first_name: '', last_name: '', email: '', subject: '', message: '' }
  sending.value  = false
}
</script>

<script>
export default {
  components: {
    InfoCard: {
      props: ['icon', 'title', 'value'],
      template: `<div class="flex items-start gap-3">
        <div class="text-2xl">{{ icon }}</div>
        <div>
          <p class="text-xs text-gray-500 font-medium uppercase tracking-wide">{{ title }}</p>
          <p class="text-gray-800 font-medium mt-0.5">{{ value }}</p>
        </div>
      </div>`
    }
  }
}
</script>
