<template>
  <div class="min-h-screen bg-gradient-to-br from-[#0f0c29] via-[#1a1560] to-[#2d2296] flex flex-col">

    <!-- Header -->
    <header class="px-6 py-5 flex items-center justify-between">
      <div class="flex items-center gap-3">
        <div class="w-9 h-9 rounded-xl bg-white/10 flex items-center justify-center font-bold text-white text-sm">T</div>
        <span class="text-white font-bold text-lg">Sure More</span>
      </div>
      <span class="text-white/40 text-xs">Suivi de colis</span>
    </header>

    <!-- Contenu -->
    <main class="flex-1 flex items-start justify-center px-4 pt-6 pb-12">
      <div class="w-full max-w-lg">

        <!-- Chargement -->
        <div v-if="loading" class="text-center py-20">
          <div class="w-10 h-10 border-2 border-white border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
          <p class="text-white/60 text-sm">Recherche du colis…</p>
        </div>

        <!-- Introuvable -->
        <div v-else-if="error" class="bg-white/10 backdrop-blur-sm rounded-2xl p-8 text-center">
          <div class="text-5xl mb-4">🔍</div>
          <h2 class="text-white font-bold text-xl mb-2">Colis introuvable</h2>
          <p class="text-white/60 text-sm">Le code de suivi <code class="font-mono bg-white/10 px-2 py-0.5 rounded">{{ code }}</code> est invalide ou expiré.</p>
        </div>

        <!-- Résultat -->
        <div v-else-if="data" class="space-y-4">

          <!-- Code + statut principal -->
          <div class="bg-white rounded-2xl overflow-hidden shadow-2xl">
            <!-- Bande de couleur selon statut -->
            <div :class="['h-2', statusConfig.bar]"></div>
            <div class="px-6 py-5">
              <div class="flex items-start justify-between gap-4">
                <div>
                  <p class="text-xs text-gray-400 font-mono mb-1">Code de suivi</p>
                  <p class="font-black text-2xl text-gray-900 tracking-wider">{{ data.tracking_code }}</p>
                  <p v-if="data.order_ref" class="text-xs text-gray-400 mt-0.5 font-mono">Commande #{{ data.order_ref }}</p>
                </div>
                <div class="text-right flex-shrink-0">
                  <span :class="['inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-sm font-bold', statusConfig.badge]">
                    {{ statusConfig.icon }} {{ statusConfig.label }}
                  </span>
                </div>
              </div>
            </div>
          </div>

          <!-- Progression visuelle -->
          <div class="bg-white rounded-2xl px-6 py-5">
            <div class="flex items-center justify-between mb-4">
              <div
                v-for="(step, i) in STEPS"
                :key="step.key"
                class="flex items-center flex-1"
              >
                <div class="flex flex-col items-center">
                  <div :class="[
                    'w-10 h-10 rounded-full flex items-center justify-center text-lg border-2 transition-all',
                    stepDone(step.key)
                      ? step.key === currentStep ? 'border-indigo-500 bg-indigo-50 scale-110 shadow-md' : 'border-green-400 bg-green-50'
                      : 'border-gray-200 bg-gray-50'
                  ]">
                    <span :class="stepDone(step.key) ? '' : 'opacity-30'">{{ step.icon }}</span>
                  </div>
                  <p :class="['text-xs mt-1.5 font-medium text-center leading-tight', stepDone(step.key) ? 'text-gray-700' : 'text-gray-300']">
                    {{ step.label }}
                  </p>
                </div>
                <!-- Ligne entre étapes -->
                <div v-if="i < STEPS.length - 1" :class="['flex-1 h-0.5 mx-1', stepDone(STEPS[i+1].key) ? 'bg-indigo-300' : 'bg-gray-200']"></div>
              </div>
            </div>
          </div>

          <!-- Trajet -->
          <div class="bg-white rounded-2xl px-6 py-5">
            <h3 class="text-xs font-bold text-gray-400 uppercase tracking-wider mb-4">Trajet</h3>
            <div class="flex gap-3">
              <div class="flex flex-col items-center pt-1.5">
                <div class="w-3 h-3 rounded-full bg-green-500 ring-2 ring-green-200"></div>
                <div class="w-0.5 flex-1 bg-gray-200 my-1.5"></div>
                <div class="w-3 h-3 rounded-full bg-red-500 ring-2 ring-red-200"></div>
              </div>
              <div class="flex-1 space-y-3">
                <div>
                  <p class="text-xs text-gray-400">Expéditeur</p>
                  <p class="text-sm font-semibold text-gray-800">{{ data.from_address }}</p>
                </div>
                <div>
                  <p class="text-xs text-gray-400">Destination</p>
                  <p class="text-sm font-semibold text-gray-800">{{ data.to_address }}</p>
                </div>
              </div>
            </div>
            <div v-if="data.distance_km" class="mt-3 pt-3 border-t border-gray-50 flex items-center gap-1.5 text-xs text-gray-400">
              <span>📏</span>
              <span>{{ Number(data.distance_km).toFixed(1) }} km</span>
            </div>
          </div>

          <!-- Timeline dates -->
          <div class="bg-white rounded-2xl px-6 py-5">
            <h3 class="text-xs font-bold text-gray-400 uppercase tracking-wider mb-4">Historique</h3>
            <ol class="relative border-l-2 border-gray-100 space-y-4 ml-2">
              <li v-if="data.accepted_at" class="pl-5 relative">
                <span class="absolute -left-1.5 top-1 w-3 h-3 rounded-full border-2 border-white bg-purple-400"></span>
                <p class="text-xs font-semibold text-gray-700">🚴 Livreur assigné</p>
                <p class="text-xs text-gray-400 mt-0.5">{{ fmtDate(data.accepted_at) }}</p>
              </li>
              <li v-if="data.pickup_at" class="pl-5 relative">
                <span class="absolute -left-1.5 top-1 w-3 h-3 rounded-full border-2 border-white bg-orange-400"></span>
                <p class="text-xs font-semibold text-gray-700">🚚 Colis récupéré — en route</p>
                <p class="text-xs text-gray-400 mt-0.5">{{ fmtDate(data.pickup_at) }}</p>
              </li>
              <li v-if="data.delivered_at" class="pl-5 relative">
                <span class="absolute -left-1.5 top-1 w-3 h-3 rounded-full border-2 border-white bg-green-500"></span>
                <p class="text-xs font-semibold text-green-700">✅ Livré au destinataire</p>
                <p class="text-xs text-gray-400 mt-0.5">{{ fmtDate(data.delivered_at) }}</p>
              </li>
              <li v-if="!data.accepted_at && !data.pickup_at && !data.delivered_at" class="pl-5 relative">
                <span class="absolute -left-1.5 top-1 w-3 h-3 rounded-full border-2 border-white bg-gray-300"></span>
                <p class="text-xs font-semibold text-gray-500">📡 En attente de livreur</p>
              </li>
            </ol>
          </div>

          <!-- Carte GPS Leaflet si position disponible -->
          <div v-if="data.current_lat && data.current_lng" class="bg-white rounded-2xl overflow-hidden shadow">
            <div class="px-5 pt-4 pb-2 flex items-center justify-between">
              <div class="flex items-center gap-2">
                <span class="text-lg">📡</span>
                <p class="text-xs font-bold text-green-700">Position GPS du livreur</p>
              </div>
              <p v-if="data.location_updated_at" class="text-[10px] text-gray-400">
                mis à jour {{ fmtRelative(data.location_updated_at) }}
              </p>
            </div>
            <div ref="mapEl" style="height: 220px; width: 100%;"></div>
          </div>

          <!-- Urgence -->
          <div v-if="data.urgency === 'express'" class="bg-orange-50 border border-orange-200 rounded-2xl px-5 py-3 flex items-center gap-3">
            <span class="text-2xl">⚡</span>
            <p class="text-sm font-bold text-orange-700">Livraison Express</p>
          </div>

          <!-- Rafraîchir -->
          <button
            @click="load"
            class="w-full py-3 rounded-2xl bg-white/10 hover:bg-white/20 text-white text-sm font-semibold transition flex items-center justify-center gap-2"
          >
            <span :class="refreshing ? 'animate-spin' : ''">🔄</span>
            Actualiser
          </button>

          <!-- Dernière mise à jour -->
          <p class="text-center text-white/30 text-xs">Dernière mise à jour : {{ lastUpdate }}</p>
        </div>

      </div>
    </main>

  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import axios from 'axios'

const route     = useRoute()
const code      = route.params.code
const loading   = ref(true)
const refreshing = ref(false)
const error     = ref(false)
const data      = ref(null)
const lastUpdate = ref('—')
const mapEl     = ref(null)

let leafletMap  = null
let leafletMarker = null

// Charge Leaflet depuis CDN puis initialise la carte
function loadLeaflet() {
  return new Promise((resolve) => {
    if (window.L) { resolve(window.L); return }
    const link = document.createElement('link')
    link.rel = 'stylesheet'
    link.href = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.css'
    document.head.appendChild(link)
    const script = document.createElement('script')
    script.src = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.js'
    script.onload = () => resolve(window.L)
    document.head.appendChild(script)
  })
}

async function initMap(lat, lng) {
  if (!mapEl.value) return
  const L = await loadLeaflet()
  if (leafletMap) {
    // Mettre à jour le marqueur seulement
    leafletMarker.setLatLng([lat, lng])
    leafletMap.setView([lat, lng], leafletMap.getZoom())
    return
  }
  leafletMap = L.map(mapEl.value, { zoomControl: true, scrollWheelZoom: false }).setView([lat, lng], 15)
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '© OpenStreetMap',
    maxZoom: 19,
  }).addTo(leafletMap)
  const icon = L.divIcon({
    html: '<div style="background:#f97316;width:36px;height:36px;border-radius:50%;border:3px solid white;display:flex;align-items:center;justify-content:center;font-size:18px;box-shadow:0 2px 8px rgba(0,0,0,.3)">🚚</div>',
    iconSize: [36, 36],
    iconAnchor: [18, 18],
    className: '',
  })
  leafletMarker = L.marker([lat, lng], { icon }).addTo(leafletMap)
  leafletMarker.bindPopup('Livreur en route').openPopup()
}

// Relancer la carte quand les coords changent
watch(() => data.value, async (d) => {
  if (d?.current_lat && d?.current_lng) {
    await nextTick()
    initMap(Number(d.current_lat), Number(d.current_lng))
  }
})

const STEPS = [
  { key: 'available',  icon: '📡', label: 'En attente' },
  { key: 'accepted',   icon: '🚴', label: 'Assigné'    },
  { key: 'in_transit', icon: '🚚', label: 'En route'   },
  { key: 'delivered',  icon: '✅', label: 'Livré'      },
]

const STATUS_CFG = {
  available:  { label: 'En attente de livreur', icon: '📡', badge: 'bg-blue-100 text-blue-700',    bar: 'bg-blue-400' },
  accepted:   { label: 'Livreur assigné',        icon: '🚴', badge: 'bg-purple-100 text-purple-700', bar: 'bg-purple-400' },
  in_transit: { label: 'En route',               icon: '🚚', badge: 'bg-orange-100 text-orange-700', bar: 'bg-orange-400' },
  delivered:  { label: 'Livré',                  icon: '✅', badge: 'bg-green-100 text-green-700',   bar: 'bg-green-500' },
  cancelled:  { label: 'Annulé',                 icon: '❌', badge: 'bg-red-100 text-red-600',       bar: 'bg-red-400' },
}

const statusConfig = computed(() =>
  STATUS_CFG[data.value?.status] || STATUS_CFG.available
)

const currentStep = computed(() => data.value?.status)

function stepDone(key) {
  const order = ['available', 'accepted', 'in_transit', 'delivered']
  const cur = order.indexOf(data.value?.status)
  return cur >= order.indexOf(key)
}

function fmtDate(iso) {
  if (!iso) return ''
  return new Date(iso).toLocaleString('fr-FR', {
    day: '2-digit', month: 'short', year: 'numeric',
    hour: '2-digit', minute: '2-digit'
  })
}

function fmtRelative(iso) {
  if (!iso) return ''
  const diff = Math.floor((Date.now() - new Date(iso)) / 1000)
  if (diff < 60)  return `il y a ${diff}s`
  if (diff < 3600) return `il y a ${Math.floor(diff/60)}min`
  return fmtDate(iso)
}

async function load(isRefresh = false) {
  if (isRefresh) refreshing.value = true
  else loading.value = true
  error.value = false
  try {
    const res = await axios.get(`/api/missions/track/${code}`)
    data.value = res.data
    lastUpdate.value = new Date().toLocaleTimeString('fr-FR')
  } catch {
    error.value = true
  } finally {
    loading.value   = false
    refreshing.value = false
  }
}

// Auto-refresh toutes les 30s si en transit
let timer = null
function startAutoRefresh() {
  timer = setInterval(() => {
    if (data.value?.status === 'in_transit') load(true)
  }, 30_000)
}

onMounted(() => { load(); startAutoRefresh() })
onUnmounted(() => {
  clearInterval(timer)
  if (leafletMap) { leafletMap.remove(); leafletMap = null }
})
</script>
