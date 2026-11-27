<template>
  <div class="space-y-5">

    <!-- Filtres + recherche -->
    <div class="card p-4 flex flex-wrap gap-3 items-center">
      <input v-model="search" type="text" placeholder="Rechercher nom, email…"
        class="input-field flex-1 min-w-[200px]" @input="loadLivreurs" />
      <div class="flex gap-2 flex-wrap">
        <button v-for="s in statuses" :key="s.value"
          @click="filterStatus = s.value; loadLivreurs()"
          :class="['text-xs font-semibold px-3 py-1.5 rounded-lg border transition',
            filterStatus === s.value ? s.activeClass : 'border-gray-200 text-gray-600 hover:bg-gray-50']">
          {{ s.label }}
          <span v-if="counts[s.value] != null" class="ml-1 opacity-70">({{ counts[s.value] }})</span>
        </button>
      </div>
    </div>

    <!-- Table -->
    <div class="card overflow-hidden">
      <div v-if="loading" class="p-10 text-center text-gray-400 text-sm">Chargement…</div>
      <div v-else-if="livreurs.length === 0" class="p-10 text-center text-gray-400 text-sm">Aucun livreur trouvé</div>
      <div v-else class="overflow-x-auto">
        <table class="w-full text-sm">
          <thead class="bg-gray-50 text-xs font-semibold text-gray-500 uppercase tracking-wide border-b border-gray-100">
            <tr>
              <th class="text-left px-5 py-3">Livreur</th>
              <th class="text-left px-4 py-3">Zone</th>
              <th class="text-left px-4 py-3">Statut</th>
              <th class="text-left px-4 py-3">Livraisons</th>
              <th class="text-left px-4 py-3">Note</th>
              <th class="text-left px-4 py-3">Inscrit le</th>
              <th class="px-4 py-3"></th>
            </tr>
          </thead>
          <tbody class="divide-y divide-gray-100">
            <tr v-for="u in livreurs" :key="u.id" class="hover:bg-gray-50 transition">
              <td class="px-5 py-3">
                <div class="flex items-center gap-3">
                  <div class="w-9 h-9 rounded-full bg-primary-100 flex items-center justify-center font-bold text-primary-700 text-sm shrink-0">
                    {{ (u.first_name?.[0] || '') + (u.last_name?.[0] || '') }}
                  </div>
                  <div class="min-w-0">
                    <p class="font-medium text-gray-900 truncate">{{ u.first_name }} {{ u.last_name }}</p>
                    <p class="text-xs text-gray-500 truncate">{{ u.email }}</p>
                  </div>
                </div>
              </td>
              <td class="px-4 py-3 text-gray-600 text-xs">{{ u.coverage_zone || '—' }}</td>
              <td class="px-4 py-3">
                <div class="flex items-center gap-1.5">
                  <span :class="['text-xs font-semibold px-2 py-0.5 rounded-full', statusColor(u.status)]">
                    {{ statusLabel(u.status) }}
                  </span>
                  <span v-if="u.is_online" class="w-2 h-2 bg-green-500 rounded-full" title="En ligne"></span>
                </div>
              </td>
              <td class="px-4 py-3 text-gray-700 font-medium">{{ u.total_deliveries }}</td>
              <td class="px-4 py-3">
                <span class="text-gray-700 font-medium">{{ u.rating_avg > 0 ? u.rating_avg.toFixed(1) : '—' }}</span>
                <span class="text-xs text-gray-400 ml-0.5">/ 5</span>
              </td>
              <td class="px-4 py-3 text-xs text-gray-500">{{ fmtDate(u.created_at) }}</td>
              <td class="px-4 py-3">
                <div class="flex gap-2 justify-end">
                  <button v-if="u.status === 'pending' || u.status === 'suspended'"
                    @click="activate(u.id)"
                    class="text-xs bg-green-600 text-white px-3 py-1.5 rounded-lg hover:bg-green-700 transition">
                    Activer
                  </button>
                  <button v-if="u.status === 'active' || u.status === 'pending'"
                    @click="suspend(u.id)"
                    class="text-xs border border-amber-300 text-amber-700 px-3 py-1.5 rounded-lg hover:bg-amber-50 transition">
                    Suspendre
                  </button>
                  <button @click="confirmDelete(u)"
                    class="text-xs border border-red-200 text-red-500 px-3 py-1.5 rounded-lg hover:bg-red-50 transition">
                    Supprimer
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- Modal confirmation suppression -->
    <Teleport to="body">
      <div v-if="deleteTarget" class="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
        <div class="bg-white rounded-2xl shadow-xl w-full max-w-sm p-6">
          <h3 class="font-semibold text-gray-900 mb-2">Supprimer ce livreur ?</h3>
          <p class="text-sm text-gray-600 mb-5">
            <strong>{{ deleteTarget.first_name }} {{ deleteTarget.last_name }}</strong> ({{ deleteTarget.email }}) sera définitivement supprimé.
          </p>
          <div class="flex gap-3">
            <button @click="deleteTarget = null" class="flex-1 border border-gray-300 text-gray-700 text-sm font-medium py-2 rounded-lg hover:bg-gray-50">
              Annuler
            </button>
            <button @click="deleteLivreur" class="flex-1 bg-red-600 text-white text-sm font-medium py-2 rounded-lg hover:bg-red-700">
              Supprimer
            </button>
          </div>
        </div>
      </div>
    </Teleport>

  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useAdminStore } from '@/stores/admin'

const admin  = useAdminStore()
const livreurs     = ref([])
const loading      = ref(true)
const search       = ref('')
const filterStatus = ref('')
const deleteTarget = ref(null)

const statuses = [
  { value: '',          label: 'Tous',      activeClass: 'bg-gray-900 text-white border-gray-900' },
  { value: 'pending',   label: 'En attente',activeClass: 'bg-amber-500 text-white border-amber-500' },
  { value: 'active',    label: 'Actifs',    activeClass: 'bg-green-600 text-white border-green-600' },
  { value: 'suspended', label: 'Suspendus', activeClass: 'bg-red-600 text-white border-red-600' },
]

const counts = computed(() => ({
  '':          livreurs.value.length,
  pending:     livreurs.value.filter(u => u.status === 'pending').length,
  active:      livreurs.value.filter(u => u.status === 'active').length,
  suspended:   livreurs.value.filter(u => u.status === 'suspended').length,
}))

const statusLabel = s => ({ pending:'En attente', active:'Actif', suspended:'Suspendu' }[s] || s)
const statusColor = s => ({ pending:'bg-amber-100 text-amber-700', active:'bg-green-100 text-green-700', suspended:'bg-red-100 text-red-700' }[s] || 'bg-gray-100 text-gray-600')
const fmtDate = iso => iso ? new Date(iso).toLocaleDateString('fr-FR', { day:'2-digit', month:'short', year:'numeric' }) : '—'

async function loadLivreurs() {
  loading.value = true
  const params = new URLSearchParams()
  if (filterStatus.value) params.set('status', filterStatus.value)
  if (search.value)       params.set('search', search.value)
  const res = await admin.api().get(`/api/admin/livreurs?${params}`)
  livreurs.value = res.data
  loading.value  = false
}

async function activate(id) {
  await admin.api().post(`/api/admin/livreurs/${id}/activate`)
  await loadLivreurs()
}

async function suspend(id) {
  await admin.api().post(`/api/admin/livreurs/${id}/suspend`)
  await loadLivreurs()
}

function confirmDelete(u) { deleteTarget.value = u }

async function deleteLivreur() {
  await admin.api().delete(`/api/admin/livreurs/${deleteTarget.value.id}`)
  deleteTarget.value = null
  await loadLivreurs()
}

onMounted(loadLivreurs)
</script>
