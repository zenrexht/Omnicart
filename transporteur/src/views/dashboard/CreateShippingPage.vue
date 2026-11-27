<template>
  <div class="max-w-3xl mx-auto space-y-6">

    <!-- Success card -->
    <div v-if="result" class="card p-6 border-l-4 border-green-500">
      <div class="space-y-4">
        <div class="flex items-center gap-2">
          <div class="w-8 h-8 bg-green-100 rounded-full flex items-center justify-center shrink-0">
            <CheckCircle class="w-5 h-5 text-green-600" />
          </div>
          <h2 class="font-semibold text-gray-900">Mission créée avec succès</h2>
        </div>
        <div class="grid grid-cols-2 md:grid-cols-4 gap-3 text-sm">
          <div>
            <p class="text-xs text-gray-500 mb-0.5">Référence</p>
            <p class="font-mono font-medium text-gray-900">{{ result.id.slice(0,8).toUpperCase() }}</p>
          </div>
          <div>
            <p class="text-xs text-gray-500 mb-0.5">Tarif</p>
            <p class="font-semibold text-gray-900">{{ result.fee.toLocaleString() }} <span class="text-xs font-normal text-gray-400">HTG</span></p>
          </div>
          <div>
            <p class="text-xs text-gray-500 mb-0.5">Urgence</p>
            <span :class="['text-xs font-semibold px-2 py-0.5 rounded-full',
              result.urgency === 'express' ? 'bg-orange-100 text-orange-700' : 'bg-gray-100 text-gray-600']">
              {{ result.urgency === 'express' ? '⚡ Express' : 'Normal' }}
            </span>
          </div>
          <div>
            <p class="text-xs text-gray-500 mb-0.5">Statut</p>
            <span class="text-xs font-semibold px-2 py-0.5 rounded-full bg-amber-100 text-amber-700">Acceptée</span>
          </div>
          <div class="col-span-2">
            <p class="text-xs text-gray-500 mb-0.5">Départ</p>
            <p class="text-gray-700 text-xs">{{ result.from }}</p>
          </div>
          <div class="col-span-2">
            <p class="text-xs text-gray-500 mb-0.5">Destination</p>
            <p class="text-gray-700 text-xs">{{ result.to }}</p>
          </div>
        </div>
      </div>
      <button @click="reset" class="mt-4 text-sm text-primary-600 hover:underline font-medium">
        + Créer une nouvelle expédition
      </button>
    </div>

    <!-- Form -->
    <form v-else @submit.prevent="submit" class="space-y-5">

      <!-- Expéditeur & Destinataire -->
      <div class="grid grid-cols-1 md:grid-cols-2 gap-5">

        <!-- Expéditeur -->
        <div class="card p-5 space-y-3">
          <h3 class="font-semibold text-gray-900 flex items-center gap-2 text-sm">
            <ArrowUpFromLine class="w-4 h-4 text-primary-600" /> Expéditeur
          </h3>
          <div class="space-y-1">
            <label class="text-xs font-medium text-gray-600">Nom *</label>
            <input v-model="form.sender_name" type="text" class="input-field" required placeholder="Jean Martin" />
          </div>
          <div class="space-y-1">
            <label class="text-xs font-medium text-gray-600">Téléphone</label>
            <input v-model="form.sender_phone" type="tel" class="input-field" placeholder="+509 3700-0000" />
          </div>
          <div class="space-y-1">
            <label class="text-xs font-medium text-gray-600">
              Adresse de départ *
              <span v-if="!fromCoords" class="text-amber-500 ml-1">— sélectionnez dans la liste</span>
              <span v-else class="text-green-600 ml-1">✓ coordonnées confirmées</span>
            </label>
            <AddressAutocomplete
              v-model="form.from_address"
              placeholder="Rue Pavée, Port-au-Prince"
              :required="true"
              @place-selected="onFromSelected"
            />
          </div>
        </div>

        <!-- Destinataire -->
        <div class="card p-5 space-y-3">
          <h3 class="font-semibold text-gray-900 flex items-center gap-2 text-sm">
            <ArrowDownToLine class="w-4 h-4 text-green-600" /> Destinataire
          </h3>
          <div class="space-y-1">
            <label class="text-xs font-medium text-gray-600">Nom *</label>
            <input v-model="form.recipient_name" type="text" class="input-field" required placeholder="Marie Dupont" />
          </div>
          <div class="space-y-1">
            <label class="text-xs font-medium text-gray-600">Téléphone</label>
            <input v-model="form.recipient_phone" type="tel" class="input-field" placeholder="+509 3700-0001" />
          </div>
          <div class="space-y-1">
            <label class="text-xs font-medium text-gray-600">
              Adresse de livraison *
              <span v-if="!toCoords" class="text-amber-500 ml-1">— sélectionnez dans la liste</span>
              <span v-else class="text-green-600 ml-1">✓ coordonnées confirmées</span>
            </label>
            <AddressAutocomplete
              v-model="form.to_address"
              placeholder="Route de Frères, Pétionville"
              :required="true"
              @place-selected="onToSelected"
            />
          </div>
        </div>
      </div>

      <!-- Distance calculée automatiquement -->
      <div v-if="computedDistance || distanceLoading"
        class="card p-4 flex items-center gap-3 bg-blue-50 border border-blue-100">
        <svg v-if="distanceLoading" class="w-5 h-5 text-blue-500 shrink-0 animate-spin" fill="none" viewBox="0 0 24 24">
          <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"/>
          <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z"/>
        </svg>
        <MapPin v-else class="w-5 h-5 text-blue-600 shrink-0" />
        <div>
          <p v-if="distanceLoading" class="text-sm font-medium text-blue-900">Calcul de la distance par route…</p>
          <template v-else>
            <p class="text-sm font-medium text-blue-900">
              Distance par route : <strong>{{ computedDistance }} km</strong>
              <span v-if="distanceDuration" class="font-normal text-blue-700 ml-2">(≈ {{ distanceDuration }})</span>
            </p>
            <p class="text-xs text-blue-600">{{ distanceMethod }}</p>
          </template>
        </div>
      </div>

      <!-- Détails du colis -->
      <div class="card p-5 space-y-4">
        <h3 class="font-semibold text-gray-900 flex items-center gap-2 text-sm">
          <Package class="w-4 h-4 text-gray-600" /> Détails du colis
        </h3>
        <div class="grid grid-cols-1 md:grid-cols-3 gap-3">
          <div class="space-y-1 md:col-span-2">
            <label class="text-xs font-medium text-gray-600">Description du colis</label>
            <input v-model="form.package_desc" type="text" class="input-field" placeholder="Vêtements, électronique…" />
          </div>
          <div class="space-y-1">
            <label class="text-xs font-medium text-gray-600">Poids (kg)</label>
            <input v-model.number="form.weight_kg" type="number" min="0" step="0.1" class="input-field" placeholder="1.5" />
          </div>
        </div>
        <div class="grid grid-cols-1 md:grid-cols-3 gap-3">
          <div class="space-y-1">
            <label class="text-xs font-medium text-gray-600">
              Distance (km)
              <span v-if="computedDistance" class="text-blue-500 ml-1">auto</span>
            </label>
            <input
              v-model.number="form.distance_km"
              type="number" min="0" step="0.1"
              class="input-field"
              placeholder="auto"
              @input="debouncedQuote"
            />
          </div>
          <div class="space-y-1">
            <label class="text-xs font-medium text-gray-600">Urgence</label>

            <!-- Radios Normal / Express — visibles seulement si allow_express=true -->
            <div v-if="quote?.allow_express" class="flex gap-2 mt-1">
              <button
                v-for="opt in urgencyOptions"
                :key="opt.value"
                type="button"
                @click="form.urgency = opt.value; fetchQuote()"
                :class="[
                  'flex items-center gap-1.5 flex-1 justify-center py-2 px-3 rounded-lg border text-sm font-medium transition-all',
                  form.urgency === opt.value
                    ? 'bg-primary-600 text-white border-primary-600 shadow-sm'
                    : 'bg-white text-gray-600 border-gray-200 hover:border-primary-300 hover:text-primary-600'
                ]"
              >
                <span>{{ opt.icon }}</span>
                <span>{{ opt.label }}</span>
              </button>
            </div>

            <!-- Sinon champ simple lecture seule -->
            <div v-else class="input-field bg-gray-50 text-gray-500 flex items-center gap-1.5 cursor-not-allowed select-none">
              🚚
              <span>Normal</span>
              <span v-if="quote && !quote.allow_express" class="ml-auto text-[10px] text-gray-400">(Express non disponible)</span>
            </div>
          </div>
          <div class="space-y-1">
            <label class="text-xs font-medium text-gray-600">Notes</label>
            <input v-model="form.notes" type="text" class="input-field" placeholder="Instructions particulières" />
          </div>
        </div>
      </div>

      <!-- Estimation de prix -->
      <div v-if="quote" class="card p-5">
        <h3 class="font-semibold text-gray-900 text-sm mb-3 flex items-center gap-2">
          <Receipt class="w-4 h-4 text-gray-600" /> Estimation de prix
        </h3>
        <div class="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div>
            <p class="text-xs text-gray-500">Tarif de base</p>
            <p class="font-medium text-gray-900">{{ quote.base.toLocaleString() }} HTG</p>
          </div>
          <div>
            <p class="text-xs text-gray-500">Distance</p>
            <p class="font-medium text-gray-900">{{ quote.distance_km }} km</p>
          </div>
          <div>
            <p class="text-xs text-gray-500">Délai estimé</p>
            <p class="font-medium text-gray-900">{{ quote.delivery_time || '—' }}</p>
          </div>
          <div>
            <p class="text-xs text-gray-500">Total estimé</p>
            <p class="text-xl font-bold text-primary-600">
              {{ quote.fee.toLocaleString() }}
              <span class="text-sm font-normal text-gray-400">HTG</span>
            </p>
          </div>
        </div>
        <div v-if="quote.out_of_range" class="mt-3 text-xs text-red-600 font-medium flex items-center gap-1">
          <AlertTriangle class="w-3.5 h-3.5" /> Distance hors de votre zone de livraison
        </div>
      </div>

      <p v-if="error" class="text-sm text-red-600 font-medium">{{ error }}</p>

      <div class="flex justify-end">
        <button
          type="submit"
          :disabled="submitting || (quote && quote.out_of_range)"
          class="btn-primary flex items-center gap-2 px-6 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          <svg v-if="submitting" class="animate-spin w-4 h-4" fill="none" viewBox="0 0 24 24">
            <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"/>
            <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z"/>
          </svg>
          <Package v-else class="w-4 h-4" />
          Créer l'expédition
        </button>
      </div>

    </form>
  </div>
</template>

<script setup>
import { ref, reactive, watch } from 'vue'
import {
  ArrowUpFromLine, ArrowDownToLine, Package, Receipt,
  CheckCircle, AlertTriangle, MapPin,
} from 'lucide-vue-next'
import axios from 'axios'
import AddressAutocomplete from '@/components/AddressAutocomplete.vue'

// ── State ──────────────────────────────────────────────────────────────────────

const defaultForm = () => ({
  sender_name:     '',
  sender_phone:    '',
  from_address:    '',
  recipient_name:  '',
  recipient_phone: '',
  to_address:      '',
  package_desc:    '',
  weight_kg:       null,
  distance_km:     null,
  urgency:         'normal',
  notes:           '',
})

const form      = reactive(defaultForm())
const fromCoords = ref(null)   // { lat, lng }
const toCoords   = ref(null)   // { lat, lng }
const computedDistance  = ref(null)
const distanceDuration  = ref(null)   // ex: "12 min"
const distanceMethod    = ref('')
const distanceLoading   = ref(false)

const quote      = ref(null)
const result     = ref(null)
const submitting = ref(false)
const error      = ref('')

// ── Address selection ──────────────────────────────────────────────────────────

function onFromSelected({ address, lat, lng }) {
  form.from_address = address
  fromCoords.value  = { lat, lng }
  recalcDistance()
}

function onToSelected({ address, lat, lng }) {
  form.to_address = address
  toCoords.value  = { lat, lng }
  recalcDistance()
}

async function recalcDistance() {
  if (!fromCoords.value || !toCoords.value) return

  distanceLoading.value   = true
  computedDistance.value  = null
  distanceDuration.value  = null
  distanceMethod.value    = ''

  try {
    // 1. Tenter Distance Matrix (route par voiture)
    const result = await getDrivingDistance(fromCoords.value, toCoords.value)
    computedDistance.value = result.distance_km
    distanceDuration.value = result.duration_text
    distanceMethod.value   = 'Trajet routier calculé par Google Maps'
  } catch {
    // 2. Fallback Haversine × 1.3 si le service échoue
    const { lat: lat1, lng: lng1 } = fromCoords.value
    const { lat: lat2, lng: lng2 } = toCoords.value
    const R = 6371
    const phi1 = lat1 * Math.PI / 180, phi2 = lat2 * Math.PI / 180
    const dphi = (lat2 - lat1) * Math.PI / 180
    const dl   = (lng2 - lng1) * Math.PI / 180
    const a = Math.sin(dphi/2)**2 + Math.cos(phi1)*Math.cos(phi2)*Math.sin(dl/2)**2
    const dist = Math.round(2*R*Math.atan2(Math.sqrt(a), Math.sqrt(1-a)) * 1.3 * 10) / 10
    computedDistance.value = dist
    distanceMethod.value   = 'Distance estimée à vol d\'oiseau × 1.3 (service route indisponible)'
  } finally {
    distanceLoading.value = false
  }

  form.distance_km = computedDistance.value
  fetchQuote()
}

function getDrivingDistance(origin, dest) {
  return new Promise((resolve, reject) => {
    if (!window.google?.maps?.DistanceMatrixService) {
      reject(new Error('DistanceMatrixService not available'))
      return
    }
    const svc = new google.maps.DistanceMatrixService()
    svc.getDistanceMatrix({
      origins:      [new google.maps.LatLng(origin.lat, origin.lng)],
      destinations: [new google.maps.LatLng(dest.lat, dest.lng)],
      travelMode:   google.maps.TravelMode.DRIVING,
      unitSystem:   google.maps.UnitSystem.METRIC,
    }, (response, status) => {
      if (status !== 'OK') { reject(new Error(status)); return }
      const el = response.rows[0]?.elements[0]
      if (!el || el.status !== 'OK') { reject(new Error(el?.status || 'NO_RESULT')); return }
      resolve({
        distance_km:   Math.round(el.distance.value / 100) / 10,   // m → km, 1 décimale
        duration_text: el.duration.text,
      })
    })
  })
}

// ── Urgency options ────────────────────────────────────────────────────────────

const urgencyOptions = [
  { value: 'normal',  label: 'Standard', icon: '🚚' },
  { value: 'express', label: 'Express',  icon: '⚡' },
]

// ── Price quote ────────────────────────────────────────────────────────────────

let quoteTimer = null
function debouncedQuote() {
  clearTimeout(quoteTimer)
  quoteTimer = setTimeout(fetchQuote, 600)
}

async function fetchQuote() {
  try {
    const { data } = await axios.post('/api/shipping/quote', {
      distance_km: form.distance_km || null,
      urgency:     form.urgency,
    })
    quote.value = data
    // Si le transporteur ne supporte pas l'express, forcer normal
    if (!data.allow_express && form.urgency === 'express') {
      form.urgency = 'normal'
    }
  } catch {
    // silently ignore
  }
}

// ── Submit ─────────────────────────────────────────────────────────────────────

async function submit() {
  submitting.value = true
  error.value = ''
  try {
    const payload = {
      ...form,
      from_lat: fromCoords.value?.lat ?? null,
      from_lng: fromCoords.value?.lng ?? null,
      to_lat:   toCoords.value?.lat   ?? null,
      to_lng:   toCoords.value?.lng   ?? null,
    }
    // Clean empty optional fields
    if (!payload.sender_phone)    delete payload.sender_phone
    if (!payload.recipient_phone) delete payload.recipient_phone
    if (!payload.package_desc)    delete payload.package_desc
    if (!payload.weight_kg)       delete payload.weight_kg
    if (!payload.distance_km)     delete payload.distance_km
    if (!payload.notes)           delete payload.notes

    const { data } = await axios.post('/api/shipping', payload)
    result.value = data
  } catch (e) {
    error.value = e.response?.data?.detail || "Erreur lors de la création de l'expédition"
  } finally {
    submitting.value = false
  }
}

function reset() {
  Object.assign(form, defaultForm())
  fromCoords.value      = null
  toCoords.value        = null
  computedDistance.value  = null
  distanceDuration.value  = null
  distanceMethod.value    = ''
  distanceLoading.value   = false
  quote.value  = null
  result.value = null
  error.value  = ''
}
</script>
