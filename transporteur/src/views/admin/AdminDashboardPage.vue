<template>
  <div class="space-y-6">

    <!-- KPI cards -->
    <div class="grid grid-cols-2 md:grid-cols-4 gap-4">
      <KpiCard label="Livreurs actifs"   :value="stats.active_livreurs"  icon="👤" color="blue" />
      <KpiCard label="En attente"        :value="stats.pending_livreurs" icon="⏳" color="amber" :alert="stats.pending_livreurs > 0" />
      <KpiCard label="En ligne maintenant" :value="stats.online_now"     icon="🟢" color="green" />
      <KpiCard label="Gains ce mois"     :value="fmtMoney(stats.month_earnings)" icon="💰" color="violet" />
    </div>

    <div class="grid grid-cols-2 md:grid-cols-4 gap-4">
      <KpiCard label="Total livreurs"   :value="stats.total_livreurs"     icon="👥" color="gray" />
      <KpiCard label="Total missions"   :value="stats.total_missions"     icon="📦" color="gray" />
      <KpiCard label="Livrées"          :value="stats.delivered"          icon="✅" color="gray" />
      <KpiCard label="Missions dispo."  :value="stats.available_missions" icon="🔔" color="gray" />
    </div>

    <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <!-- Comptes en attente -->
      <div class="card">
        <div class="px-6 py-4 border-b border-gray-100 flex items-center justify-between">
          <h3 class="font-semibold text-gray-900 text-sm">Comptes en attente de validation</h3>
          <span v-if="pendingLivreurs.length" class="bg-amber-100 text-amber-700 text-xs font-bold px-2 py-0.5 rounded-full">
            {{ pendingLivreurs.length }}
          </span>
        </div>
        <div class="p-4">
          <div v-if="loadingPending" class="text-center py-6 text-gray-400 text-sm">Chargement...</div>
          <div v-else-if="pendingLivreurs.length === 0" class="text-center py-6 text-gray-400 text-sm">
            ✅ Aucun compte en attente
          </div>
          <div v-else class="space-y-2">
            <div v-for="u in pendingLivreurs" :key="u.id"
              class="flex items-center justify-between p-3 bg-amber-50 border border-amber-100 rounded-xl">
              <div class="min-w-0">
                <p class="font-medium text-gray-900 text-sm truncate">{{ u.first_name }} {{ u.last_name }}</p>
                <p class="text-xs text-gray-500 truncate">{{ u.email }}</p>
              </div>
              <div class="flex gap-2 shrink-0 ml-2">
                <button @click="activate(u.id)" class="text-xs bg-green-600 text-white px-3 py-1.5 rounded-lg hover:bg-green-700 transition">
                  Activer
                </button>
                <button @click="suspend(u.id)" class="text-xs border border-red-300 text-red-600 px-3 py-1.5 rounded-lg hover:bg-red-50 transition">
                  Refuser
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Dernières missions -->
      <div class="card">
        <div class="px-6 py-4 border-b border-gray-100">
          <h3 class="font-semibold text-gray-900 text-sm">Dernières missions</h3>
        </div>
        <div class="p-4">
          <div v-if="loadingMissions" class="text-center py-6 text-gray-400 text-sm">Chargement...</div>
          <div v-else-if="recentMissions.length === 0" class="text-center py-6 text-gray-400 text-sm">Aucune mission</div>
          <div v-else class="space-y-2">
            <div v-for="m in recentMissions" :key="m.id"
              class="flex items-center justify-between p-3 border border-gray-100 rounded-xl hover:bg-gray-50">
              <div class="min-w-0">
                <p class="text-sm font-medium text-gray-900 truncate">{{ m.from_address }} → {{ m.to_address }}</p>
                <p class="text-xs text-gray-500">{{ m.store_name || '—' }} · {{ fmtDate(m.created_at) }}</p>
              </div>
              <span :class="['text-xs font-semibold px-2 py-0.5 rounded-full shrink-0 ml-2', statusColor(m.status)]">
                {{ statusLabel(m.status) }}
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>

  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useAdminStore } from '@/stores/admin'

const admin = useAdminStore()

const stats          = ref({ active_livreurs:0, pending_livreurs:0, online_now:0, month_earnings:0, total_livreurs:0, total_missions:0, delivered:0, available_missions:0 })
const pendingLivreurs = ref([])
const recentMissions  = ref([])
const loadingPending  = ref(true)
const loadingMissions = ref(true)

function fmtMoney(v) { return (v || 0).toLocaleString('fr-FR') + ' HTG' }
function fmtDate(iso) { return iso ? new Date(iso).toLocaleDateString('fr-FR', { day:'2-digit', month:'short' }) : '—' }

const statusLabel = s => ({ available:'Disponible', accepted:'Acceptée', in_transit:'En route', delivered:'Livrée', cancelled:'Annulée' }[s] || s)
const statusColor = s => ({ available:'bg-blue-100 text-blue-700', accepted:'bg-amber-100 text-amber-700', in_transit:'bg-violet-100 text-violet-700', delivered:'bg-green-100 text-green-700', cancelled:'bg-red-100 text-red-700' }[s] || 'bg-gray-100 text-gray-600')

async function activate(id) {
  await admin.api().post(`/api/admin/livreurs/${id}/activate`)
  await loadData()
}
async function suspend(id) {
  await admin.api().post(`/api/admin/livreurs/${id}/suspend`)
  await loadData()
}

async function loadData() {
  const [statsRes, livreursRes, missionsRes] = await Promise.all([
    admin.api().get('/api/admin/stats'),
    admin.api().get('/api/admin/livreurs?status=pending'),
    admin.api().get('/api/admin/missions?limit=8'),
  ])
  stats.value          = statsRes.data
  pendingLivreurs.value = livreursRes.data
  recentMissions.value  = missionsRes.data
  loadingPending.value  = false
  loadingMissions.value = false
}

onMounted(loadData)
</script>

<script>
const colorMap = {
  blue:   'bg-blue-50 border-blue-100 text-blue-700',
  amber:  'bg-amber-50 border-amber-100 text-amber-700',
  green:  'bg-green-50 border-green-100 text-green-700',
  violet: 'bg-violet-50 border-violet-100 text-violet-700',
  gray:   'bg-gray-50 border-gray-100 text-gray-600',
}
export default {
  components: {
    KpiCard: {
      props: ['label', 'value', 'icon', 'color', 'alert'],
      data: () => ({ colorMap }),
      template: `
        <div :class="['card border p-5 relative', alert ? 'border-amber-300 bg-amber-50' : 'border-gray-100']">
          <div class="flex items-start justify-between">
            <div>
              <p class="text-xs text-gray-500 mb-1">{{ label }}</p>
              <p class="text-2xl font-bold text-gray-900">{{ value ?? '—' }}</p>
            </div>
            <span class="text-2xl">{{ icon }}</span>
          </div>
          <div v-if="alert" class="absolute top-2 right-2 w-2 h-2 bg-amber-500 rounded-full animate-pulse"></div>
        </div>`
    }
  }
}
</script>
