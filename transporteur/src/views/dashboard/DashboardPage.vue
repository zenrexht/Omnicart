<template>
  <div class="space-y-6 pb-8">

    <!-- ══ HERO ══════════════════════════════════════════════════════════════ -->
    <div class="relative rounded-2xl overflow-hidden">
      <div class="absolute inset-0 bg-gradient-to-br from-[#0f0c29] via-[#1a1560] to-[#2d2296]"></div>
      <div class="absolute -top-8 -right-8 w-56 h-56 rounded-full bg-white/5"></div>
      <div class="absolute bottom-0 left-1/3 w-40 h-40 rounded-full bg-indigo-400/10"></div>

      <div class="relative px-6 py-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div class="flex items-center gap-2 mb-1">
            <span class="text-xs font-bold text-indigo-300 uppercase tracking-widest">Sure More</span>
            <span class="w-1 h-1 rounded-full bg-indigo-400"></span>
            <span class="text-xs text-white/40 capitalize">{{ todayDate }}</span>
          </div>
          <h1 class="text-white font-bold text-xl">Tableau de bord opérations</h1>
          <p class="text-white/50 text-xs mt-0.5">
            Connecté : <span class="text-white/80">{{ auth.user?.first_name }} {{ auth.user?.last_name }}</span>
            <span class="ml-2 px-1.5 py-0.5 rounded bg-indigo-700 text-indigo-200 text-xs font-medium">
              {{ isAdmin ? 'Admin' : 'Opérateur' }}
            </span>
          </p>
        </div>

        <!-- KPIs hero -->
        <div class="flex items-center gap-3 flex-wrap">
          <div class="text-center px-4 py-2 bg-white/10 rounded-xl backdrop-blur-sm">
            <p class="text-white font-bold text-lg leading-tight">{{ overview.today_count ?? '—' }}</p>
            <p class="text-white/50 text-xs">Aujourd'hui</p>
          </div>
          <div class="text-center px-4 py-2 bg-white/10 rounded-xl backdrop-blur-sm">
            <p class="text-white font-bold text-lg leading-tight">{{ overview.online_drivers ?? '—' }}</p>
            <p class="text-white/50 text-xs">En ligne</p>
          </div>
          <div class="text-center px-4 py-2 bg-orange-500/80 rounded-xl backdrop-blur-sm">
            <p class="text-white font-bold text-lg leading-tight">
              {{ (overview.pipeline?.available ?? 0) + (overview.pipeline?.accepted ?? 0) + (overview.pipeline?.in_transit ?? 0) }}
            </p>
            <p class="text-white/80 text-xs">Actives</p>
          </div>
        </div>
      </div>
    </div>

    <!-- ══ PIPELINE PAR STATUT ════════════════════════════════════════════════ -->
    <div>
      <h2 class="text-xs font-bold text-gray-400 uppercase tracking-wider mb-3">Pipeline des missions</h2>
      <div v-if="loading" class="grid grid-cols-4 lg:grid-cols-7 gap-3">
        <div v-for="i in 7" :key="i" class="h-20 bg-gray-100 rounded-2xl animate-pulse"></div>
      </div>
      <div v-else class="grid grid-cols-4 lg:grid-cols-7 gap-3">
        <router-link
          v-for="s in PIPELINE"
          :key="s.key"
          to="/dashboard/livraisons"
          :class="['rounded-2xl p-3 text-center transition hover:scale-105 border', s.card]"
        >
          <p class="text-2xl font-black leading-tight">{{ overview.pipeline?.[s.key] ?? 0 }}</p>
          <p class="text-xs font-medium mt-0.5 opacity-80">{{ s.label }}</p>
        </router-link>
      </div>
    </div>

    <!-- ══ CARTES KPI ════════════════════════════════════════════════════════ -->
    <div class="grid grid-cols-2 lg:grid-cols-4 gap-4">

      <div class="rounded-2xl bg-gradient-to-br from-emerald-500 to-teal-600 p-5 text-white relative overflow-hidden">
        <div class="absolute -right-4 -top-4 w-20 h-20 rounded-full bg-white/10"></div>
        <p class="text-xs font-semibold text-white/70 mb-1">Gains ce mois</p>
        <p class="text-2xl font-black leading-tight">{{ (overview.month_earnings || 0).toLocaleString('fr') }}</p>
        <p class="text-xs text-white/60 mt-0.5">HTG versés aux livreurs</p>
      </div>

      <div class="rounded-2xl bg-gradient-to-br from-blue-500 to-indigo-600 p-5 text-white relative overflow-hidden">
        <div class="absolute -right-4 -top-4 w-20 h-20 rounded-full bg-white/10"></div>
        <p class="text-xs font-semibold text-white/70 mb-1">Missions totales</p>
        <p class="text-2xl font-black leading-tight">{{ overview.total_missions ?? 0 }}</p>
        <p class="text-xs text-white/60 mt-0.5">Ce mois : {{ overview.month_count ?? 0 }}</p>
      </div>

      <div class="rounded-2xl bg-gradient-to-br from-violet-500 to-purple-600 p-5 text-white relative overflow-hidden">
        <div class="absolute -right-4 -top-4 w-20 h-20 rounded-full bg-white/10"></div>
        <p class="text-xs font-semibold text-white/70 mb-1">Taux de livraison</p>
        <p class="text-2xl font-black leading-tight">{{ overview.delivery_rate ?? 0 }}<span class="text-sm font-normal opacity-70">%</span></p>
        <p class="text-xs text-white/60 mt-0.5">{{ overview.pipeline?.delivered ?? 0 }} / {{ overview.total_missions ?? 0 }} livrées</p>
      </div>

      <div class="rounded-2xl bg-gradient-to-br from-amber-400 to-orange-500 p-5 text-white relative overflow-hidden">
        <div class="absolute -right-4 -top-4 w-20 h-20 rounded-full bg-white/10"></div>
        <p class="text-xs font-semibold text-white/70 mb-1">Livreurs actifs</p>
        <p class="text-2xl font-black leading-tight">
          {{ overview.online_drivers ?? 0 }}<span class="text-sm font-normal opacity-70"> / {{ overview.active_drivers ?? 0 }}</span>
        </p>
        <p class="text-xs text-white/60 mt-0.5">{{ overview.online_drivers ?? 0 }} en ligne maintenant</p>
      </div>
    </div>

    <!-- ══ GRID PRINCIPAL ═════════════════════════════════════════════════════ -->
    <div class="grid lg:grid-cols-3 gap-6">

      <!-- ── Missions récentes (2/3) ─────────────────────────────────────── -->
      <div class="lg:col-span-2">
        <div class="flex items-center justify-between mb-3">
          <h2 class="font-bold text-gray-900 text-sm">Missions récentes</h2>
          <router-link to="/dashboard/livraisons" class="text-xs text-indigo-600 hover:text-indigo-700 font-semibold">
            Voir toutes →
          </router-link>
        </div>

        <div v-if="loading" class="space-y-2">
          <div v-for="i in 5" :key="i" class="h-16 bg-gray-100 rounded-xl animate-pulse"></div>
        </div>

        <div v-else class="bg-white rounded-2xl border border-gray-100 divide-y divide-gray-50 overflow-hidden">
          <div
            v-for="m in overview.recent_missions"
            :key="m.id"
            class="flex items-center gap-3 px-4 py-3 hover:bg-gray-50/60 transition"
          >
            <!-- Statut dot -->
            <div :class="['w-2.5 h-2.5 rounded-full flex-shrink-0', statusDot(m.status)]"></div>

            <!-- Infos mission -->
            <div class="flex-1 min-w-0">
              <div class="flex items-center gap-2 min-w-0">
                <span class="font-mono text-xs text-gray-500 flex-shrink-0">#{{ (m.order_ref || m.id.substring(0,8)).toUpperCase() }}</span>
                <span v-if="m.urgency === 'express'" class="text-xs bg-orange-100 text-orange-600 font-bold px-1.5 py-0.5 rounded flex-shrink-0">⚡</span>
                <span class="text-xs text-gray-700 font-medium truncate">{{ m.store_name || m.from_name }}</span>
              </div>
              <p class="text-xs text-gray-400 truncate mt-0.5">
                {{ m.to_address }}
              </p>
            </div>

            <!-- Livreur -->
            <div class="text-right flex-shrink-0">
              <p v-if="m.livreur_name" class="text-xs font-medium text-gray-700">{{ m.livreur_name.split(' ')[0] }}</p>
              <p v-else class="text-xs text-gray-300 italic">Non assigné</p>
              <p class="text-xs font-bold text-gray-900">{{ m.fee }} HTG</p>
            </div>

            <!-- Badge statut -->
            <span :class="['text-xs font-semibold px-2 py-0.5 rounded-full flex-shrink-0', statusBadge(m.status).cls]">
              {{ statusBadge(m.status).label }}
            </span>
          </div>

          <div v-if="!overview.recent_missions?.length" class="py-10 text-center text-gray-400">
            <p class="text-3xl mb-2">📭</p>
            <p class="text-sm font-medium">Aucune mission</p>
          </div>
        </div>
      </div>

      <!-- ── Sidebar droite (1/3) ─────────────────────────────────────────── -->
      <div class="space-y-5">

        <!-- Actions rapides -->
        <div class="bg-white rounded-2xl border border-gray-100 p-5">
          <h3 class="font-bold text-gray-900 text-sm mb-3">Actions rapides</h3>
          <div class="space-y-2">
            <router-link
              to="/dashboard/livraisons"
              class="flex items-center gap-3 p-3 rounded-xl hover:bg-indigo-50 hover:border-indigo-200 border border-gray-100 transition group"
            >
              <div class="w-8 h-8 rounded-lg bg-indigo-100 flex items-center justify-center text-base flex-shrink-0">📋</div>
              <div>
                <p class="text-sm font-semibold text-gray-800 group-hover:text-indigo-700">Gérer les livraisons</p>
                <p class="text-xs text-gray-400">Assigner, suivre, valider</p>
              </div>
            </router-link>
            <router-link
              to="/dashboard/shipping"
              class="flex items-center gap-3 p-3 rounded-xl hover:bg-green-50 hover:border-green-200 border border-gray-100 transition group"
            >
              <div class="w-8 h-8 rounded-lg bg-green-100 flex items-center justify-center text-base flex-shrink-0">➕</div>
              <div>
                <p class="text-sm font-semibold text-gray-800 group-hover:text-green-700">Créer une mission</p>
                <p class="text-xs text-gray-400">Nouvelle livraison manuelle</p>
              </div>
            </router-link>
            <router-link
              to="/dashboard/profil"
              class="flex items-center gap-3 p-3 rounded-xl hover:bg-purple-50 hover:border-purple-200 border border-gray-100 transition group"
            >
              <div class="w-8 h-8 rounded-lg bg-purple-100 flex items-center justify-center text-base flex-shrink-0">🚴</div>
              <div>
                <p class="text-sm font-semibold text-gray-800 group-hover:text-purple-700">Gérer les livreurs</p>
                <p class="text-xs text-gray-400">Activer, suspendre, voir profils</p>
              </div>
            </router-link>
          </div>
        </div>

        <!-- Top livreurs -->
        <div class="bg-white rounded-2xl border border-gray-100 p-5">
          <div class="flex items-center justify-between mb-4">
            <h3 class="font-bold text-gray-900 text-sm">Top livreurs</h3>
            <span class="text-xs text-gray-400">{{ overview.active_drivers ?? 0 }} actifs</span>
          </div>

          <div v-if="loading" class="space-y-3">
            <div v-for="i in 4" :key="i" class="h-10 bg-gray-100 rounded-lg animate-pulse"></div>
          </div>

          <div v-else class="space-y-2.5">
            <div
              v-for="(lv, i) in overview.top_livreurs"
              :key="lv.id"
              class="flex items-center gap-3"
            >
              <!-- Rang -->
              <span :class="[
                'w-5 h-5 rounded-full flex items-center justify-center text-xs font-black flex-shrink-0',
                i === 0 ? 'bg-amber-400 text-white' :
                i === 1 ? 'bg-gray-300 text-white' :
                i === 2 ? 'bg-orange-400 text-white' : 'bg-gray-100 text-gray-500'
              ]">{{ i + 1 }}</span>

              <!-- Nom + statut -->
              <div class="flex-1 min-w-0">
                <div class="flex items-center gap-1.5">
                  <p class="text-xs font-semibold text-gray-800 truncate">{{ lv.name }}</p>
                  <span :class="['w-1.5 h-1.5 rounded-full flex-shrink-0', lv.is_online ? 'bg-green-400' : 'bg-gray-300']"></span>
                </div>
                <p class="text-xs text-gray-400">{{ lv.total_deliveries }} livraisons</p>
              </div>

              <!-- Note -->
              <div class="text-right flex-shrink-0">
                <p class="text-xs font-bold text-amber-600">
                  {{ lv.rating_avg ? lv.rating_avg.toFixed(1) + '★' : '—' }}
                </p>
                <p class="text-xs text-gray-400">{{ (lv.total_earnings || 0).toLocaleString('fr') }} G</p>
              </div>
            </div>

            <div v-if="!overview.top_livreurs?.length" class="text-center py-4 text-xs text-gray-400">
              Aucun livreur actif
            </div>
          </div>
        </div>

        <!-- Barre de répartition des statuts -->
        <div class="bg-white rounded-2xl border border-gray-100 p-5">
          <h3 class="font-bold text-gray-900 text-sm mb-3">Répartition globale</h3>
          <div class="space-y-2">
            <div v-for="s in PIPELINE.filter(x => x.key !== 'waiting')" :key="s.key">
              <div class="flex justify-between text-xs mb-1">
                <span class="text-gray-500">{{ s.label }}</span>
                <span class="font-bold text-gray-700">{{ overview.pipeline?.[s.key] ?? 0 }}</span>
              </div>
              <div class="w-full bg-gray-100 rounded-full h-1.5">
                <div
                  :class="['h-1.5 rounded-full transition-all duration-700', s.bar]"
                  :style="`width: ${barWidth(s.key)}%`"
                ></div>
              </div>
            </div>
          </div>
        </div>

      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import axios from 'axios'
import { useAuthStore } from '@/stores/auth'

const auth    = useAuthStore()
const loading = ref(true)
const overview = ref({})

const isAdmin = computed(() => {
  const roles = auth.user?.roles || []
  return roles.includes('admin')
})

const todayDate = computed(() =>
  new Date().toLocaleDateString('fr-FR', { weekday: 'long', day: 'numeric', month: 'long' })
)

const PIPELINE = [
  { key: 'waiting',    label: 'En attente', card: 'bg-yellow-50  border-yellow-200  text-yellow-800', bar: 'bg-yellow-400' },
  { key: 'ready',      label: 'Prêt',       card: 'bg-blue-50    border-blue-200    text-blue-800',   bar: 'bg-blue-400'   },
  { key: 'available',  label: 'Disponible', card: 'bg-indigo-50  border-indigo-200  text-indigo-800', bar: 'bg-indigo-400' },
  { key: 'accepted',   label: 'Accepté',    card: 'bg-purple-50  border-purple-200  text-purple-800', bar: 'bg-purple-400' },
  { key: 'in_transit', label: 'En route',   card: 'bg-orange-50  border-orange-200  text-orange-800', bar: 'bg-orange-400' },
  { key: 'delivered',  label: 'Livré',      card: 'bg-green-50   border-green-200   text-green-800',  bar: 'bg-green-500'  },
  { key: 'cancelled',  label: 'Annulé',     card: 'bg-red-50     border-red-200     text-red-800',    bar: 'bg-red-400'    },
]

const STATUS_BADGE = {
  waiting:    { cls: 'bg-yellow-100 text-yellow-700', label: 'Attente'    },
  ready:      { cls: 'bg-blue-100 text-blue-700',     label: 'Prêt'       },
  available:  { cls: 'bg-indigo-100 text-indigo-700', label: 'Disponible' },
  accepted:   { cls: 'bg-purple-100 text-purple-700', label: 'Accepté'    },
  in_transit: { cls: 'bg-orange-100 text-orange-700', label: 'En route'   },
  delivered:  { cls: 'bg-green-100 text-green-700',   label: 'Livré'      },
  cancelled:  { cls: 'bg-red-100 text-red-600',       label: 'Annulé'     },
}

const DOT = {
  waiting:    'bg-yellow-400',
  ready:      'bg-blue-400',
  available:  'bg-indigo-400',
  accepted:   'bg-purple-500',
  in_transit: 'bg-orange-500 animate-pulse',
  delivered:  'bg-green-500',
  cancelled:  'bg-red-400',
}

function statusBadge(s) {
  return STATUS_BADGE[s] || { cls: 'bg-gray-100 text-gray-600', label: s }
}

function statusDot(s) {
  return DOT[s] || 'bg-gray-300'
}

function barWidth(key) {
  const total = overview.value.total_missions || 1
  return Math.min(((overview.value.pipeline?.[key] ?? 0) / total) * 100, 100).toFixed(1)
}

async function load() {
  loading.value = true
  try {
    const res = await axios.get('/api/missions/overview')
    overview.value = res.data
  } catch (e) {
    console.error('overview error', e)
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>
