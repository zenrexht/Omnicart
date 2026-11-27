<template>
  <div class="space-y-6">
    <!-- Snackbar -->
    <Teleport to="body">
      <div v-if="notif" :class="['fixed bottom-6 left-1/2 -translate-x-1/2 z-50 px-5 py-3 rounded-xl text-sm font-semibold shadow-xl text-white transition',
        notif.type === 'success' ? 'bg-green-600' : 'bg-red-600']">
        {{ notif.msg }}
      </div>
    </Teleport>

    <!-- ══ EN-TÊTE ═══════════════════════════════════════════════════════════ -->
    <div class="relative rounded-2xl overflow-hidden">
      <div class="absolute inset-0 bg-gradient-to-br from-[#0f0c29] via-[#1a1560] to-emerald-900"></div>
      <div class="relative px-6 py-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <p class="text-xs font-bold text-emerald-300 uppercase tracking-widest mb-1">Sure More</p>
          <h1 class="text-white font-bold text-xl">Facturation & Revenus</h1>
          <p class="text-white/50 text-xs mt-0.5">Frais de livraison dus par la plateforme BuyMoreEasy</p>
        </div>
        <div class="flex items-center gap-3">
          <div class="text-center px-4 py-2 bg-white/10 rounded-xl">
            <p class="text-white font-bold text-lg">{{ summary.pending_amount?.toLocaleString('fr') ?? 0 }}</p>
            <p class="text-white/50 text-xs">HTG en attente</p>
          </div>
          <div class="text-center px-4 py-2 bg-emerald-500/80 rounded-xl">
            <p class="text-white font-bold text-lg">{{ summary.paid_amount?.toLocaleString('fr') ?? 0 }}</p>
            <p class="text-white/80 text-xs">HTG reçus</p>
          </div>
        </div>
      </div>
    </div>

    <!-- ══ TABS STATUTS ═══════════════════════════════════════════════════════ -->
    <div class="flex gap-2 flex-wrap">
      <button v-for="tab in TABS" :key="tab.key"
        @click="activeTab = tab.key; loadPayables()"
        :class="['px-4 py-2 rounded-xl text-sm font-semibold transition border',
          activeTab === tab.key
            ? 'bg-indigo-600 text-white border-indigo-600'
            : 'bg-white text-gray-600 border-gray-200 hover:border-indigo-300']">
        {{ tab.label }}
        <span v-if="tab.key === 'PENDING' && pendingCount > 0"
          class="ml-1.5 bg-orange-500 text-white text-xs px-1.5 py-0.5 rounded-full">
          {{ pendingCount }}
        </span>
      </button>
    </div>

    <!-- ══ ACTIONS SUR SÉLECTION ══════════════════════════════════════════════ -->
    <div v-if="selected.size > 0 && activeTab !== 'PAID'"
      class="flex items-center gap-4 bg-indigo-50 border border-indigo-200 rounded-xl px-5 py-3">
      <span class="text-sm font-semibold text-indigo-700">
        {{ selected.size }} item(s) sélectionné(s) —
        <strong>{{ selectedTotal.toLocaleString('fr') }} HTG</strong>
      </span>
      <button
        @click="submitInvoice"
        :disabled="submitting"
        class="flex items-center gap-2 px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white text-sm font-semibold transition ml-auto">
        <div v-if="submitting" class="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
        <span>{{ submitting ? 'Envoi...' : '📄 Demander paiement' }}</span>
      </button>
    </div>

    <!-- ══ TABLE DES PAYABLES ══════════════════════════════════════════════════ -->
    <div class="bg-white rounded-2xl border border-gray-100 overflow-hidden">

      <div v-if="loading" class="flex justify-center py-12">
        <div class="w-8 h-8 border-2 border-indigo-500 border-t-transparent rounded-full animate-spin"></div>
      </div>

      <div v-else-if="payables.length === 0" class="text-center py-16">
        <div class="text-4xl mb-3">💸</div>
        <p class="font-medium text-gray-500">Aucun élément dans cette catégorie</p>
      </div>

      <table v-else class="w-full text-sm">
        <thead class="bg-gray-50 border-b border-gray-100">
          <tr>
            <th v-if="activeTab !== 'PAID'" class="px-4 py-3 w-8">
              <input type="checkbox" :checked="allSelected"
                @change="toggleAll" class="accent-indigo-600" />
            </th>
            <th class="text-left px-4 py-3 text-xs font-semibold text-gray-400 uppercase">Commande</th>
            <th class="text-left px-4 py-3 text-xs font-semibold text-gray-400 uppercase hidden md:table-cell">Mission</th>
            <th class="text-left px-4 py-3 text-xs font-semibold text-gray-400 uppercase">Montant</th>
            <th class="text-left px-4 py-3 text-xs font-semibold text-gray-400 uppercase">Statut</th>
            <th class="text-left px-4 py-3 text-xs font-semibold text-gray-400 uppercase hidden sm:table-cell">Date</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-gray-50">
          <tr v-for="p in payables" :key="p.id"
            :class="['hover:bg-gray-50/60 transition', selected.has(p.id) ? 'bg-indigo-50/40' : '']">

            <!-- Checkbox -->
            <td v-if="activeTab !== 'PAID'" class="px-4 py-3">
              <input type="checkbox"
                :checked="selected.has(p.id)"
                :disabled="p.status !== 'PENDING'"
                @change="toggleOne(p.id)"
                class="accent-indigo-600" />
            </td>

            <!-- Commande -->
            <td class="px-4 py-3">
              <p class="font-mono text-xs text-gray-600">#{{ p.order_number || p.order_id?.substring(0,8) }}</p>
            </td>

            <!-- Mission -->
            <td class="px-4 py-3 hidden md:table-cell">
              <span class="font-mono text-xs text-gray-400 truncate max-w-[120px] block">
                {{ p.mission_id?.substring(0, 12) || '—' }}
              </span>
            </td>

            <!-- Montant -->
            <td class="px-4 py-3">
              <span class="font-bold text-gray-900">{{ p.amount.toLocaleString('fr') }}</span>
              <span class="text-xs text-gray-400 ml-1">HTG</span>
            </td>

            <!-- Statut -->
            <td class="px-4 py-3">
              <StatusBadgePay :status="p.status" />
            </td>

            <!-- Date -->
            <td class="px-4 py-3 text-xs text-gray-400 hidden sm:table-cell">
              {{ fmtDate(p.invoice_requested_at || p.created_at) }}
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- ══ NOTE FACTURE ════════════════════════════════════════════════════════ -->
    <div v-if="selected.size > 0 && activeTab !== 'PAID'" class="bg-white rounded-2xl border border-gray-100 p-5">
      <label class="text-sm font-semibold text-gray-700 block mb-2">Note de facture (optionnel)</label>
      <textarea v-model="invoiceNote" rows="2" placeholder="Ex: Paiement pour missions du 1er au 15 mai 2026"
        class="w-full border border-gray-200 rounded-xl px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400 resize-none"></textarea>
    </div>

    <!-- ══ HISTORIQUE PAIEMENTS ════════════════════════════════════════════════ -->
    <div v-if="activeTab === 'PAID' && payables.length > 0" class="bg-emerald-50 border border-emerald-100 rounded-2xl px-5 py-4">
      <p class="text-sm font-bold text-emerald-700 mb-1">💚 Total reçu</p>
      <p class="text-2xl font-black text-emerald-800">
        {{ payables.reduce((s, p) => s + p.amount, 0).toLocaleString('fr') }} HTG
      </p>
    </div>

  </div>
</template>

<script setup>
import { ref, computed, onMounted, reactive } from 'vue'
import axios from 'axios'

// Les appels vont vers le backend TransporteurPro (8004) via le proxy Vite
// Le backend TransporteurPro appelle ensuite le backend principal (8002) côté serveur
// → pas de cross-origin, la clé admin reste côté serveur
const API = '/api/billing'

function toast(type, msg) {
  // Simple notification via snackbar réactif
  notif.value = { type, msg }
  setTimeout(() => { notif.value = null }, 4000)
}

const notif = ref(null)

// Plus de MAIN_BACKEND direct — on passe par le backend TransporteurPro

const TABS = [
  { key: 'PENDING',           label: 'En attente' },
  { key: 'INVOICE_REQUESTED', label: 'Demandes envoyées' },
  { key: 'PAID',              label: 'Payés' },
]

const loading      = ref(true)
const submitting   = ref(false)
const activeTab    = ref('PENDING')
const payables     = ref([])
const summary      = ref({})
const invoiceNote  = ref('')
const selected     = reactive(new Set())
const pendingCount = ref(0)

function fmtDate(iso) {
  if (!iso) return '—'
  return new Date(iso).toLocaleDateString('fr-FR', {
    day: '2-digit', month: 'short', year: 'numeric'
  })
}

const allSelected = computed(() =>
  payables.value.filter(p => p.status === 'PENDING').length > 0 &&
  payables.value.filter(p => p.status === 'PENDING').every(p => selected.has(p.id))
)

const selectedTotal = computed(() =>
  payables.value.filter(p => selected.has(p.id)).reduce((s, p) => s + p.amount, 0)
)

function toggleAll() {
  if (allSelected.value) {
    payables.value.forEach(p => selected.delete(p.id))
  } else {
    payables.value.filter(p => p.status === 'PENDING').forEach(p => selected.add(p.id))
  }
}

function toggleOne(id) {
  selected.has(id) ? selected.delete(id) : selected.add(id)
}

async function loadPayables() {
  loading.value = true
  selected.clear()
  try {
    const res = await axios.get(`${API}/payables`, {
      params: { status: activeTab.value },
    })
    payables.value = res.data.payables || []
    summary.value  = res.data.summary  || {}
    // Count pending for badge
    if (activeTab.value === 'PENDING') {
      pendingCount.value = payables.value.length
    }
  } catch (e) {
    console.error('loadPayables', e)
    toast('error','Impossible de charger les payables')
  } finally {
    loading.value = false
  }
}

async function submitInvoice() {
  if (selected.size === 0) return
  submitting.value = true
  try {
    const res = await axios.post(
      `${API}/payables/request`,
      { payable_ids: [...selected], note: invoiceNote.value || undefined }
    )
    toast('success',`Demande envoyée — ${res.data.total_requested.toLocaleString('fr')} HTG`)
    invoiceNote.value = ''
    await loadPayables()
  } catch (e) {
    toast('error',e.response?.data?.detail || 'Erreur lors de la soumission')
  } finally {
    submitting.value = false
  }
}

onMounted(async () => {
  await loadPayables()
  // Load pending count separately
  try {
    const r = await axios.get(`${API}/payables`, {
      params: { status: 'PENDING' },
    })
    pendingCount.value = (r.data.payables || []).length
  } catch {}
})
</script>

<script>
const STATUS_MAP = {
  PENDING:           { cls: 'bg-amber-100 text-amber-700',  label: 'En attente' },
  INVOICE_REQUESTED: { cls: 'bg-blue-100 text-blue-700',    label: 'Demande envoyée' },
  PROCESSING:        { cls: 'bg-purple-100 text-purple-700', label: 'En traitement' },
  PAID:              { cls: 'bg-green-100 text-green-700',   label: '✓ Payé' },
}

export default {
  components: {
    StatusBadgePay: {
      props: ['status'],
      computed: {
        cfg() {
          const M = {
            PENDING:           { cls: 'bg-amber-100 text-amber-700',  label: 'En attente' },
            INVOICE_REQUESTED: { cls: 'bg-blue-100 text-blue-700',    label: 'Demande envoyée' },
            PROCESSING:        { cls: 'bg-purple-100 text-purple-700', label: 'En traitement' },
            PAID:              { cls: 'bg-green-100 text-green-700',   label: '✓ Payé' },
          }
          return M[this.status] || { cls: 'bg-gray-100 text-gray-600', label: this.status }
        }
      },
      template: `<span :class="['inline-flex items-center text-xs font-semibold px-2.5 py-0.5 rounded-full', cfg.cls]">{{ cfg.label }}</span>`
    }
  }
}
</script>
