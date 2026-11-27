<template>
  <div class="space-y-5">

    <!-- Actions -->
    <div class="card p-4 flex flex-wrap gap-3 items-center">
      <div class="flex gap-2 flex-wrap flex-1">
        <button v-for="s in statuses" :key="s.value"
          @click="filterStatus = s.value; load()"
          :class="['text-xs font-semibold px-3 py-1.5 rounded-lg border transition',
            filterStatus === s.value ? s.activeClass : 'border-gray-200 text-gray-600 hover:bg-gray-50']">
          {{ s.label }}
        </button>
      </div>
      <button @click="showModal = true" class="btn-primary flex items-center gap-2 text-sm">
        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4"/></svg>
        Créer une mission
      </button>
    </div>

    <!-- Table -->
    <div class="card overflow-hidden">
      <div v-if="loading" class="p-10 text-center text-gray-400 text-sm">Chargement…</div>
      <div v-else-if="missions.length === 0" class="p-10 text-center text-gray-400 text-sm">Aucune mission</div>
      <div v-else class="overflow-x-auto">
        <table class="w-full text-sm">
          <thead class="bg-gray-50 text-xs font-semibold text-gray-500 uppercase tracking-wide border-b border-gray-100">
            <tr>
              <th class="text-left px-5 py-3">Mission</th>
              <th class="text-left px-4 py-3">Adresses</th>
              <th class="text-left px-4 py-3">Tarif</th>
              <th class="text-left px-4 py-3">Urgence</th>
              <th class="text-left px-4 py-3">Statut</th>
              <th class="text-left px-4 py-3">Date</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-gray-100">
            <tr v-for="m in missions" :key="m.id" class="hover:bg-gray-50 transition">
              <td class="px-5 py-3">
                <p class="font-medium text-gray-900 text-xs">{{ m.order_ref || m.id.slice(0,8) }}</p>
                <p class="text-xs text-gray-500">{{ m.store_name || '—' }}</p>
              </td>
              <td class="px-4 py-3 max-w-[200px]">
                <p class="text-xs text-gray-700 truncate">📤 {{ m.from_address }}</p>
                <p class="text-xs text-gray-700 truncate">📥 {{ m.to_address }}</p>
              </td>
              <td class="px-4 py-3 font-semibold text-gray-900">{{ m.fee.toLocaleString() }} <span class="text-xs text-gray-400 font-normal">HTG</span></td>
              <td class="px-4 py-3">
                <span :class="['text-xs font-semibold px-2 py-0.5 rounded-full', m.urgency === 'express' ? 'bg-orange-100 text-orange-700' : 'bg-gray-100 text-gray-600']">
                  {{ m.urgency === 'express' ? '⚡ Express' : 'Normal' }}
                </span>
              </td>
              <td class="px-4 py-3">
                <span :class="['text-xs font-semibold px-2 py-0.5 rounded-full', statusColor(m.status)]">
                  {{ statusLabel(m.status) }}
                </span>
              </td>
              <td class="px-4 py-3 text-xs text-gray-500">{{ fmtDate(m.created_at) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- Modal créer mission -->
    <Teleport to="body">
      <div v-if="showModal" class="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
        <div class="bg-white rounded-2xl shadow-xl w-full max-w-lg p-6 max-h-[90vh] overflow-y-auto">
          <h3 class="font-semibold text-gray-900 mb-4">Créer une mission</h3>
          <form @submit.prevent="createMission" class="space-y-3">
            <div class="grid grid-cols-2 gap-3">
              <div class="space-y-1">
                <label class="text-xs font-medium text-gray-700">Réf. commande</label>
                <input v-model="form.order_ref" type="text" class="input-field" placeholder="CMD-001" />
              </div>
              <div class="space-y-1">
                <label class="text-xs font-medium text-gray-700">Boutique</label>
                <input v-model="form.store_name" type="text" class="input-field" placeholder="Ma Boutique" />
              </div>
            </div>
            <div class="space-y-1">
              <label class="text-xs font-medium text-gray-700">Nom expéditeur *</label>
              <input v-model="form.from_name" type="text" class="input-field" required placeholder="Jean Martin" />
            </div>
            <div class="space-y-1">
              <label class="text-xs font-medium text-gray-700">Adresse de départ *</label>
              <input v-model="form.from_address" type="text" class="input-field" required placeholder="Rue Pavée, Port-au-Prince" />
            </div>
            <div class="space-y-1">
              <label class="text-xs font-medium text-gray-700">Nom destinataire</label>
              <input v-model="form.to_name" type="text" class="input-field" placeholder="Marie Dupont" />
            </div>
            <div class="space-y-1">
              <label class="text-xs font-medium text-gray-700">Adresse de livraison *</label>
              <input v-model="form.to_address" type="text" class="input-field" required placeholder="Route de Frères, Pétionville" />
            </div>
            <div class="grid grid-cols-2 gap-3">
              <div class="space-y-1">
                <label class="text-xs font-medium text-gray-700">Tarif (HTG) *</label>
                <input v-model.number="form.fee" type="number" min="0" class="input-field" required placeholder="500" />
              </div>
              <div class="space-y-1">
                <label class="text-xs font-medium text-gray-700">Distance (km)</label>
                <input v-model.number="form.distance_km" type="number" min="0" step="0.1" class="input-field" placeholder="5.0" />
              </div>
            </div>
            <div class="space-y-1">
              <label class="text-xs font-medium text-gray-700">Urgence</label>
              <select v-model="form.urgency" class="input-field">
                <option value="normal">Normal</option>
                <option value="express">Express</option>
              </select>
            </div>
            <div class="space-y-1">
              <label class="text-xs font-medium text-gray-700">Notes</label>
              <textarea v-model="form.notes" rows="2" class="input-field resize-none" placeholder="Instructions particulières…"></textarea>
            </div>
            <p v-if="formError" class="text-sm text-red-600">{{ formError }}</p>
            <div class="flex gap-3 pt-2">
              <button type="button" @click="closeModal" class="flex-1 border border-gray-300 text-gray-700 text-sm font-medium py-2.5 rounded-lg hover:bg-gray-50">
                Annuler
              </button>
              <button type="submit" :disabled="creating" class="flex-1 btn-primary flex items-center justify-center gap-2">
                <svg v-if="creating" class="animate-spin w-4 h-4" fill="none" viewBox="0 0 24 24"><circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"/><path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z"/></svg>
                Créer
              </button>
            </div>
          </form>
        </div>
      </div>
    </Teleport>

  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useAdminStore } from '@/stores/admin'

const admin    = useAdminStore()
const missions = ref([])
const loading  = ref(true)
const showModal = ref(false)
const creating  = ref(false)
const formError = ref('')
const filterStatus = ref('')

const defaultForm = () => ({ order_ref:'', store_name:'', from_name:'', from_address:'', to_name:'', to_address:'', distance_km: null, fee: null, urgency:'normal', notes:'' })
const form = ref(defaultForm())

const statuses = [
  { value: '',           label: 'Toutes',      activeClass: 'bg-gray-900 text-white border-gray-900' },
  { value: 'available',  label: 'Disponibles', activeClass: 'bg-blue-600 text-white border-blue-600' },
  { value: 'accepted',   label: 'Acceptées',   activeClass: 'bg-amber-500 text-white border-amber-500' },
  { value: 'in_transit', label: 'En route',    activeClass: 'bg-violet-600 text-white border-violet-600' },
  { value: 'delivered',  label: 'Livrées',     activeClass: 'bg-green-600 text-white border-green-600' },
  { value: 'cancelled',  label: 'Annulées',    activeClass: 'bg-red-600 text-white border-red-600' },
]

const statusLabel = s => ({ available:'Disponible', accepted:'Acceptée', in_transit:'En route', delivered:'Livrée', cancelled:'Annulée' }[s] || s)
const statusColor = s => ({ available:'bg-blue-100 text-blue-700', accepted:'bg-amber-100 text-amber-700', in_transit:'bg-violet-100 text-violet-700', delivered:'bg-green-100 text-green-700', cancelled:'bg-red-100 text-red-700' }[s] || 'bg-gray-100 text-gray-600')
const fmtDate = iso => iso ? new Date(iso).toLocaleDateString('fr-FR', { day:'2-digit', month:'short', year:'numeric' }) : '—'

async function load() {
  loading.value = true
  const params = filterStatus.value ? `?status=${filterStatus.value}` : ''
  const res = await admin.api().get(`/api/admin/missions${params}`)
  missions.value = res.data
  loading.value  = false
}

async function createMission() {
  creating.value = true
  formError.value = ''
  try {
    const payload = { ...form.value }
    if (!payload.distance_km) delete payload.distance_km
    if (!payload.notes)       delete payload.notes
    if (!payload.order_ref)   delete payload.order_ref
    if (!payload.store_name)  delete payload.store_name
    if (!payload.to_name)     delete payload.to_name
    await admin.api().post('/api/admin/missions', payload)
    closeModal()
    await load()
  } catch (e) {
    formError.value = e.response?.data?.detail || 'Erreur lors de la création'
  } finally {
    creating.value = false
  }
}

function closeModal() {
  showModal.value = false
  form.value = defaultForm()
  formError.value = ''
}

onMounted(load)
</script>
