<template>
  <div class="space-y-5">

    <!-- Filtre -->
    <div class="card p-4 flex gap-2 flex-wrap">
      <button v-for="s in statuses" :key="s.value"
        @click="filterStatus = s.value; load()"
        :class="['text-xs font-semibold px-3 py-1.5 rounded-lg border transition',
          filterStatus === s.value ? s.activeClass : 'border-gray-200 text-gray-600 hover:bg-gray-50']">
        {{ s.label }}
      </button>
    </div>

    <!-- Table -->
    <div class="card overflow-hidden">
      <div v-if="loading" class="p-10 text-center text-gray-400 text-sm">Chargement…</div>
      <div v-else-if="companies.length === 0" class="p-10 text-center text-gray-400 text-sm">Aucun partenaire</div>
      <div v-else class="overflow-x-auto">
        <table class="w-full text-sm">
          <thead class="bg-gray-50 text-xs font-semibold text-gray-500 uppercase tracking-wide border-b border-gray-100">
            <tr>
              <th class="text-left px-5 py-3">Entreprise</th>
              <th class="text-left px-4 py-3">Statut</th>
              <th class="text-left px-4 py-3">Quota mensuel</th>
              <th class="text-left px-4 py-3">Requêtes</th>
              <th class="text-left px-4 py-3">Inscrit le</th>
              <th class="px-4 py-3"></th>
            </tr>
          </thead>
          <tbody class="divide-y divide-gray-100">
            <tr v-for="c in companies" :key="c.id" class="hover:bg-gray-50 transition">
              <td class="px-5 py-3">
                <p class="font-medium text-gray-900">{{ c.name }}</p>
                <p class="text-xs text-gray-500">{{ c.email }}</p>
              </td>
              <td class="px-4 py-3">
                <span :class="['text-xs font-semibold px-2 py-0.5 rounded-full', statusColor(c.status)]">
                  {{ statusLabel(c.status) }}
                </span>
              </td>
              <td class="px-4 py-3 text-gray-700">{{ c.monthly_request_limit.toLocaleString() }}</td>
              <td class="px-4 py-3">
                <div class="flex items-center gap-2">
                  <span class="text-gray-700 font-medium">{{ c.requests_this_month.toLocaleString() }}</span>
                  <div class="w-20 bg-gray-100 rounded-full h-1.5">
                    <div class="bg-primary-600 h-1.5 rounded-full"
                      :style="{ width: Math.min(100, c.requests_this_month / c.monthly_request_limit * 100) + '%' }"></div>
                  </div>
                </div>
              </td>
              <td class="px-4 py-3 text-xs text-gray-500">{{ fmtDate(c.created_at) }}</td>
              <td class="px-4 py-3">
                <div class="flex gap-2 justify-end">
                  <button v-if="c.status !== 'active'"
                    @click="activate(c.id)"
                    class="text-xs bg-green-600 text-white px-3 py-1.5 rounded-lg hover:bg-green-700 transition">
                    Activer
                  </button>
                  <button v-if="c.status === 'active'"
                    @click="suspend(c.id)"
                    class="text-xs border border-red-200 text-red-600 px-3 py-1.5 rounded-lg hover:bg-red-50 transition">
                    Suspendre
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useAdminStore } from '@/stores/admin'

const admin     = useAdminStore()
const companies = ref([])
const loading   = ref(true)
const filterStatus = ref('')

const statuses = [
  { value: '',          label: 'Tous',       activeClass: 'bg-gray-900 text-white border-gray-900' },
  { value: 'pending',   label: 'En attente', activeClass: 'bg-amber-500 text-white border-amber-500' },
  { value: 'active',    label: 'Actifs',     activeClass: 'bg-green-600 text-white border-green-600' },
  { value: 'suspended', label: 'Suspendus',  activeClass: 'bg-red-600 text-white border-red-600' },
]

const statusLabel = s => ({ pending:'En attente', active:'Actif', suspended:'Suspendu' }[s] || s)
const statusColor = s => ({ pending:'bg-amber-100 text-amber-700', active:'bg-green-100 text-green-700', suspended:'bg-red-100 text-red-700' }[s] || 'bg-gray-100 text-gray-600')
const fmtDate = iso => iso ? new Date(iso).toLocaleDateString('fr-FR', { day:'2-digit', month:'short', year:'numeric' }) : '—'

async function load() {
  loading.value = true
  const params = filterStatus.value ? `?status=${filterStatus.value}` : ''
  const res = await admin.api().get(`/api/admin/companies${params}`)
  companies.value = res.data
  loading.value   = false
}

async function activate(id) {
  await admin.api().post(`/api/admin/companies/${id}/activate`)
  await load()
}

async function suspend(id) {
  await admin.api().post(`/api/admin/companies/${id}/suspend`)
  await load()
}

onMounted(load)
</script>
