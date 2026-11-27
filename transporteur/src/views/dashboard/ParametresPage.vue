<template>
  <div class="space-y-6">

    <!-- ── Tarification Standard ────────────────────────────────────────── -->
    <div class="card">
      <div class="px-6 py-4 border-b border-gray-100">
        <h3 class="text-base font-semibold text-gray-900">Tarification Standard</h3>
        <p class="text-xs text-gray-500 mt-0.5">Définissez vos tarifs de base pour les missions normales.</p>
      </div>
      <div class="p-6">
        <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div class="space-y-1.5">
            <label class="block text-sm font-medium text-gray-700">Tarif de base (HTG)</label>
            <input v-model.number="form.delivery_criteria.base_rate" type="number" min="0" class="input-field" placeholder="200" />
          </div>
          <div class="space-y-1.5">
            <label class="block text-sm font-medium text-gray-700">Prix par km (HTG)</label>
            <input v-model.number="form.delivery_criteria.per_km_rate" type="number" min="0" class="input-field" placeholder="50" />
          </div>
          <div class="space-y-1.5">
            <label class="block text-sm font-medium text-gray-700">Frais de retour (HTG)</label>
            <input v-model.number="form.delivery_criteria.return_fee" type="number" min="0" class="input-field" placeholder="150" />
          </div>
          <div class="space-y-1.5">
            <label class="block text-sm font-medium text-gray-700">Distance max (km)</label>
            <input v-model.number="form.delivery_criteria.max_distance_km" type="number" min="0" class="input-field" placeholder="0 = illimité" />
            <p class="text-xs text-gray-400">Laissez 0 pour illimité</p>
          </div>
          <div class="space-y-1.5">
            <label class="block text-sm font-medium text-gray-700">Délai standard</label>
            <input v-model="form.delivery_criteria.std_delivery_time" type="text" class="input-field" placeholder="Ex: 2 à 4h" />
          </div>
          <div class="space-y-1.5">
            <label class="block text-sm font-medium text-gray-700">Montant min de mission (HTG)</label>
            <input v-model.number="form.delivery_criteria.min_fee" type="number" min="0" class="input-field" placeholder="300" />
          </div>
        </div>
      </div>
    </div>

    <!-- ── Tarification Express ─────────────────────────────────────────── -->
    <div class="card border border-orange-100 bg-orange-50/20">
      <div class="px-6 py-4 border-b border-orange-100 flex items-center justify-between">
        <div class="flex items-center gap-3">
          <div class="bg-orange-100 p-2 rounded-lg">
            <svg class="w-5 h-5 text-orange-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"/></svg>
          </div>
          <div>
            <h3 class="text-base font-semibold text-gray-900">Tarification Express (24h)</h3>
            <p class="text-xs text-gray-500">Activez et configurez vos tarifs pour les missions urgentes.</p>
          </div>
        </div>
        <!-- Toggle express -->
        <div class="flex items-center gap-3 bg-white px-4 py-2 rounded-full border shadow-sm">
          <span :class="['text-sm font-semibold', standardConfigured ? 'text-gray-700' : 'text-gray-400']">Activer Express</span>
          <button type="button"
            :disabled="!standardConfigured"
            @click="standardConfigured && (form.delivery_criteria.allow_express = !form.delivery_criteria.allow_express)"
            :class="['relative inline-flex h-6 w-11 shrink-0 rounded-full border-2 border-transparent transition-colors',
              !standardConfigured ? 'opacity-40 cursor-not-allowed bg-gray-200' :
              form.delivery_criteria.allow_express ? 'cursor-pointer bg-orange-500' : 'cursor-pointer bg-gray-200']">
            <span :class="['pointer-events-none inline-block h-5 w-5 rounded-full bg-white shadow transform transition',
              form.delivery_criteria.allow_express && standardConfigured ? 'translate-x-5' : 'translate-x-0']"></span>
          </button>
        </div>
      </div>

      <div class="p-6">
        <!-- Warning si standard pas configuré -->
        <div v-if="!standardConfigured" class="flex items-start gap-3 bg-amber-50 border border-amber-200 rounded-lg p-3 mb-4">
          <svg class="w-4 h-4 text-amber-600 mt-0.5 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z"/></svg>
          <div>
            <p class="text-sm font-semibold text-amber-800">Tarification standard requise</p>
            <p class="text-xs text-amber-700 mt-0.5">
              Configurez d'abord la tarification standard pour activer l'Express.
              <span v-if="!(form.delivery_criteria.base_rate > 0)" class="font-bold"> Tarif de base &gt; 0</span>
              <span v-if="form.delivery_criteria.per_km_rate == null" class="font-bold">, Prix par km défini</span>
            </p>
          </div>
        </div>

        <!-- Champs Express (visible seulement si activé ET standard configuré) -->
        <div v-if="form.delivery_criteria.allow_express && standardConfigured" class="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div class="space-y-1.5">
            <label class="block text-sm font-medium text-gray-700">Tarif Express de base (HTG)</label>
            <input v-model.number="form.delivery_criteria.express_base_rate" type="number" min="0" class="input-field border-orange-200 focus:ring-orange-500" placeholder="400" />
          </div>
          <div class="space-y-1.5">
            <label class="block text-sm font-medium text-gray-700">Prix par km express (HTG)</label>
            <input v-model.number="form.delivery_criteria.express_per_km_rate" type="number" min="0" class="input-field border-orange-200 focus:ring-orange-500" placeholder="80" />
          </div>
          <div class="space-y-1.5">
            <label class="block text-sm font-medium text-gray-700">Surcharge express (HTG)</label>
            <input v-model.number="form.delivery_criteria.express_surcharge" type="number" min="0" class="input-field border-orange-200 focus:ring-orange-500" placeholder="200" />
          </div>
          <div class="space-y-1.5">
            <label class="block text-sm font-medium text-gray-700">Distance max express (km)</label>
            <input v-model.number="form.delivery_criteria.express_max_distance_km" type="number" min="0" class="input-field border-orange-200 focus:ring-orange-500" placeholder="30" />
          </div>
          <div class="space-y-1.5">
            <label class="block text-sm font-medium text-gray-700">Délai express</label>
            <input v-model="form.delivery_criteria.express_delivery_time" type="text" class="input-field border-orange-200 focus:ring-orange-500" placeholder="Ex: 1 à 4h" />
          </div>
          <div class="space-y-1.5">
            <label class="block text-sm font-medium text-gray-700">Montant min express (HTG)</label>
            <input v-model.number="form.delivery_criteria.express_min_fee" type="number" min="0" class="input-field border-orange-200 focus:ring-orange-500" placeholder="500" />
          </div>
        </div>

        <!-- Placeholder si non activé et standard OK -->
        <div v-else-if="standardConfigured && !form.delivery_criteria.allow_express" class="text-center py-6 text-gray-400 text-sm">
          Activez le mode Express ci-dessus pour configurer les tarifs spécifiques.
        </div>
      </div>
    </div>

    <!-- ── Compte de paiement ───────────────────────────────────────────── -->
    <div class="card">
      <div class="px-6 py-4 border-b border-gray-100">
        <h3 class="text-base font-semibold text-gray-900">Compte de paiement</h3>
        <p class="text-xs text-gray-500 mt-0.5">Comment souhaitez-vous recevoir vos paiements ?</p>
      </div>
      <div class="p-6 space-y-4">
        <div class="grid grid-cols-2 md:grid-cols-4 xl:grid-cols-4 gap-3">
          <label
            v-for="m in paymentMethods" :key="m.id"
            :class="['border-2 rounded-xl p-4 cursor-pointer transition text-center', form.payment_info.method === m.id ? 'border-primary-500 bg-primary-50' : 'border-gray-200 hover:border-gray-300 bg-white']"
          >
            <input type="radio" v-model="form.payment_info.method" :value="m.id" class="sr-only" />
            <div class="text-2xl mb-1">{{ m.icon }}</div>
            <p class="font-medium text-xs text-gray-800">{{ m.label }}</p>
          </label>
        </div>
        <div class="space-y-1.5">
          <label class="block text-sm font-medium text-gray-700">Numéro de compte / téléphone</label>
          <input v-model="form.payment_info.account" type="text" class="input-field" placeholder="Ex: +509 4000 0000" />
        </div>
      </div>
    </div>

    <!-- ── Notifications ────────────────────────────────────────────────── -->
    <div class="card">
      <div class="px-6 py-4 border-b border-gray-100">
        <h3 class="text-base font-semibold text-gray-900">Notifications</h3>
      </div>
      <div class="p-6 divide-y divide-gray-100">
        <NotifRow v-model="form.notification_email" label="Notifications par e-mail" desc="Nouvelles missions, paiements, avis et alertes système par e-mail" />
        <NotifRow v-model="form.notification_sms"   label="Notifications par SMS"   desc="Alertes importantes envoyées par SMS sur votre numéro de téléphone" />
      </div>
    </div>

    <!-- ── Zone de danger ──────────────────────────────────────────────── -->
    <div class="card border-red-200 bg-red-50/10">
      <div class="px-6 py-4 border-b border-red-100">
        <h3 class="text-base font-semibold text-red-600">Zone de Danger</h3>
      </div>
      <div class="p-6 space-y-3">
        <div class="flex items-center justify-between p-4 border border-red-200 rounded-lg bg-white">
          <div>
            <p class="font-bold text-red-800 text-sm">Mode hors ligne forcé</p>
            <p class="text-xs text-red-600 mt-0.5">Désactivez temporairement votre compte. Aucune mission ne vous sera assignée.</p>
          </div>
          <button
            @click="toggleOnlineStatus"
            :class="['text-xs font-semibold px-4 py-2 rounded-lg transition', auth.user?.is_online ? 'bg-red-600 text-white hover:bg-red-700' : 'border border-gray-300 text-gray-700 hover:bg-gray-50']"
          >
            {{ auth.user?.is_online ? 'Passer hors ligne' : 'Repasser en ligne' }}
          </button>
        </div>
        <div class="flex items-center justify-between p-4 border border-red-200 rounded-lg bg-white">
          <div>
            <p class="font-bold text-red-800 text-sm">Supprimer le compte</p>
            <p class="text-xs text-red-600 mt-0.5">Action irréversible. Toutes vos données seront effacées.</p>
          </div>
          <button class="text-xs font-semibold px-4 py-2 rounded-lg bg-red-600 text-white hover:bg-red-700 transition" @click="confirmDelete">
            Supprimer définitivement
          </button>
        </div>
      </div>
    </div>

    <!-- ── Bouton Save (sticky bas de page) ───────────────────────────── -->
    <div class="fixed bottom-0 left-0 right-0 p-4 bg-white border-t border-gray-200 shadow-lg md:static md:bg-transparent md:border-0 md:shadow-none md:p-0 z-50">
      <div class="flex items-center justify-between gap-3 max-w-3xl mx-auto md:justify-end">
        <span v-if="saveError" class="text-sm text-red-600">{{ saveError }}</span>
        <button @click="saveAll" :disabled="saving" class="btn-primary md:w-auto w-full flex items-center justify-center gap-2">
          <svg v-if="saving" class="animate-spin w-4 h-4" fill="none" viewBox="0 0 24 24"><circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"/><path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z"/></svg>
          <svg v-else class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"/></svg>
          {{ saving ? 'Sauvegarde...' : 'Sauvegarder les paramètres' }}
        </button>
      </div>
    </div>

    <!-- Toast succès -->
    <div v-if="saved" class="fixed bottom-20 right-6 bg-green-600 text-white px-5 py-3 rounded-xl shadow-lg text-sm font-medium z-50 md:bottom-6">
      ✅ Paramètres enregistrés
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import axios from 'axios'
import { useAuthStore } from '@/stores/auth'

const auth      = useAuthStore()
const saving    = ref(false)
const saved     = ref(false)
const saveError = ref('')

// ── Même structure que settingsForm dans SellerDashboardPage ─────────────────
// delivery_criteria = objet JSON imbriqué (miroir exact du backend)
const form = ref({
  delivery_criteria: {
    base_rate:         200,
    per_km_rate:       50,
    return_fee:        150,
    max_distance_km:   0,
    min_fee:           300,
    std_delivery_time: '',
    // Express
    allow_express:           false,
    express_base_rate:       400,
    express_per_km_rate:     80,
    express_surcharge:       200,
    express_max_distance_km: 30,
    express_min_fee:         500,
    express_delivery_time:   '',
  },
  payment_info: {
    method:  'moncash',
    account: '',
  },
  notification_email: true,
  notification_sms:   false,
})

const paymentMethods = [
  { id: 'moncash', icon: '📱', label: 'MonCash' },
  { id: 'natcash', icon: '💳', label: 'NatCash' },
  { id: 'bank',    icon: '🏦', label: 'Virement' },
  { id: 'cash',    icon: '💵', label: 'Espèces' },
]

// Express disponible seulement si tarification standard configurée
// Même logique que le seller dashboard (price_per_lb > 0 && price_per_km défini)
const standardConfigured = computed(() =>
  (form.value.delivery_criteria?.base_rate ?? 0) > 0 &&
  form.value.delivery_criteria?.per_km_rate != null
)

// ── Chargement — même logique que useEffect([store]) dans seller dashboard ───
async function loadSettings() {
  try {
    const res = await axios.get('/api/profile')
    const p   = res.data
    // Merge delivery_criteria depuis l'API (comme seller : setDeliverySettings)
    if (p.delivery_criteria) {
      form.value.delivery_criteria = { ...form.value.delivery_criteria, ...p.delivery_criteria }
    }
    if (p.payment_info) {
      form.value.payment_info = { ...form.value.payment_info, ...p.payment_info }
    }
    form.value.notification_email = p.notification_email ?? true
    form.value.notification_sms   = p.notification_sms   ?? false
  } catch (e) {
    console.error('loadSettings error', e)
  }
}

// ── Sauvegarde — même logique que handleSaveSettings (PATCH avec le form complet)
async function saveAll() {
  saving.value    = true
  saveError.value = ''
  try {
    // Même appel que PATCH /stores/{storeId} dans le seller dashboard
    await axios.patch('/api/profile', {
      delivery_criteria:  form.value.delivery_criteria,
      payment_info:       form.value.payment_info,
      notification_email: form.value.notification_email,
      notification_sms:   form.value.notification_sms,
    })
    saved.value = true
    setTimeout(() => { saved.value = false }, 2500)
  } catch (e) {
    saveError.value = e.response?.data?.detail || 'Erreur lors de la sauvegarde'
  } finally {
    saving.value = false
  }
}

async function toggleOnlineStatus() {
  try {
    const res = await axios.patch('/api/profile/availability')
    if (auth.user) auth.user.is_online = res.data.is_online
  } catch (e) {
    console.error(e)
  }
}

function confirmDelete() {
  if (confirm('Voulez-vous vraiment supprimer votre compte ? Cette action est irréversible.')) {
    alert('Fonctionnalité en cours de développement. Contactez le support.')
  }
}

onMounted(loadSettings)
</script>

<script>
export default {
  components: {
    NotifRow: {
      props: ['modelValue', 'label', 'desc'],
      emits: ['update:modelValue'],
      template: `
        <div class="flex items-center justify-between py-3.5 first:pt-0 last:pb-0">
          <div>
            <p class="text-sm font-medium text-gray-800">{{ label }}</p>
            <p class="text-xs text-gray-500 mt-0.5">{{ desc }}</p>
          </div>
          <button type="button" @click="$emit('update:modelValue', !modelValue)"
            :class="['relative inline-flex h-6 w-11 shrink-0 rounded-full border-2 border-transparent transition-colors cursor-pointer ml-4',
              modelValue ? 'bg-primary-600' : 'bg-gray-200']">
            <span :class="['pointer-events-none inline-block h-5 w-5 rounded-full bg-white shadow transform transition',
              modelValue ? 'translate-x-5' : 'translate-x-0']"></span>
          </button>
        </div>`
    }
  }
}
</script>
