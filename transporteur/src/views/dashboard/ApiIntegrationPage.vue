<template>
  <div class="space-y-6">

    <!-- ── Clé API Plateforme ────────────────────────────────────────────────── -->
    <div class="card overflow-hidden">
      <!-- En-tête -->
      <div class="px-6 py-4 border-b border-gray-100 flex items-center justify-between">
        <div>
          <div class="flex items-center gap-2 mb-0.5">
            <h3 class="text-base font-semibold text-gray-900">Clé API Plateforme</h3>
            <span class="text-xs font-bold bg-red-100 text-red-700 px-2 py-0.5 rounded-full">Admin uniquement</span>
          </div>
          <p class="text-xs text-gray-500">
            Clé partagée entre tous les comptes admins. Identique pour toute la plateforme.
          </p>
        </div>
        <button
          @click="openGenerateModal"
          class="flex items-center gap-2 px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-semibold transition">
          <span>🔑</span>
          {{ platformKeys.length > 0 ? 'Régénérer' : 'Générer' }}
        </button>
      </div>

      <div class="p-6">
        <!-- Chargement -->
        <div v-if="loading" class="flex justify-center py-10">
          <div class="w-6 h-6 border-2 border-indigo-500 border-t-transparent rounded-full animate-spin"></div>
        </div>

        <!-- Aucune clé -->
        <div v-else-if="platformKeys.length === 0"
          class="text-center py-12 bg-gray-50 rounded-xl border border-dashed border-gray-200">
          <div class="text-4xl mb-3">🔐</div>
          <p class="text-gray-600 text-sm font-medium">Aucune clé API plateforme</p>
          <p class="text-gray-400 text-xs mt-1">Cliquez sur « Générer » pour créer la clé partagée.</p>
        </div>

        <!-- Tableau des clés -->
        <div v-else class="space-y-3">
          <!-- Bandeau info -->
          <div class="flex items-start gap-3 bg-blue-50 border border-blue-100 rounded-xl px-4 py-3">
            <span class="text-blue-500 text-lg flex-shrink-0">ℹ️</span>
            <p class="text-xs text-blue-700">
              Cette clé est <strong>identique pour tous les comptes admins</strong>.
              Pour la modifier, vous devez fournir la <strong>clé admin</strong>.
            </p>
          </div>

          <div class="overflow-x-auto rounded-xl border border-gray-200">
            <table class="w-full text-sm">
              <thead class="bg-gray-50 text-xs font-semibold text-gray-500 uppercase tracking-wide">
                <tr>
                  <th class="text-left px-4 py-3">Nom</th>
                  <th class="text-left px-4 py-3">Clé publique</th>
                  <th class="text-left px-4 py-3">Statut</th>
                  <th class="text-left px-4 py-3">Créée le</th>
                  <th class="text-left px-4 py-3">Dernière utilisation</th>
                  <th class="px-4 py-3"></th>
                </tr>
              </thead>
              <tbody class="divide-y divide-gray-100">
                <tr v-for="k in platformKeys" :key="k.id"
                  :class="['hover:bg-gray-50 transition', !k.is_active && 'opacity-50']">
                  <td class="px-4 py-3 font-medium text-gray-900">{{ k.name }}</td>
                  <td class="px-4 py-3">
                    <code class="text-xs bg-gray-100 text-gray-700 px-2 py-1 rounded font-mono">{{ k.public_key }}</code>
                  </td>
                  <td class="px-4 py-3">
                    <span :class="['text-xs font-semibold px-2 py-0.5 rounded-full',
                      k.is_active ? 'bg-green-100 text-green-700' : 'bg-gray-200 text-gray-500']">
                      {{ k.is_active ? '✓ Active' : 'Révoquée' }}
                    </span>
                  </td>
                  <td class="px-4 py-3 text-gray-500 text-xs">{{ formatDate(k.created_at) }}</td>
                  <td class="px-4 py-3 text-gray-500 text-xs">{{ k.last_used ? formatDate(k.last_used) : '—' }}</td>
                  <td class="px-4 py-3 text-right">
                    <button v-if="k.is_active"
                      @click="openRevokeConfirm(k)"
                      class="text-xs text-red-500 hover:text-red-700 border border-red-200 hover:bg-red-50 px-3 py-1.5 rounded-lg transition">
                      Révoquer
                    </button>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>

    <!-- ── Modal : Générer / Régénérer ─────────────────────────────────────── -->
    <Teleport to="body">
      <div v-if="showGenerateModal" class="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
        <div class="bg-white rounded-2xl shadow-xl w-full max-w-md">

          <!-- Header modal -->
          <div class="flex items-center justify-between px-6 py-4 border-b border-gray-100">
            <h3 class="font-bold text-gray-900">
              {{ newKeyResult ? 'Clé générée' : 'Régénérer la clé API plateforme' }}
            </h3>
            <button @click="closeModal" class="text-gray-400 hover:text-gray-700 p-1">✕</button>
          </div>

          <div class="px-6 py-5 space-y-4">

            <!-- Étape 1 : formulaire + clé admin -->
            <template v-if="!newKeyResult">
              <!-- Avertissement -->
              <div class="flex gap-3 bg-amber-50 border border-amber-200 rounded-xl p-3">
                <span class="text-amber-500 text-lg flex-shrink-0">⚠️</span>
                <div>
                  <p class="text-sm font-bold text-amber-800">Action sensible</p>
                  <p class="text-xs text-amber-700 mt-0.5">
                    Cette action révoque la clé actuelle et en crée une nouvelle.
                    Tous les systèmes utilisant l'ancienne clé devront être mis à jour.
                  </p>
                </div>
              </div>

              <div class="space-y-3">
                <!-- Nom de la clé -->
                <div>
                  <label class="block text-sm font-medium text-gray-700 mb-1">Nom de la clé</label>
                  <input v-model="generateForm.name" type="text"
                    class="w-full border border-gray-300 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400"
                    placeholder="Production" />
                </div>

                <!-- Clé admin (requis) -->
                <div>
                  <label class="block text-sm font-medium text-gray-700 mb-1">
                    Clé admin <span class="text-red-500">*</span>
                  </label>
                  <input
                    v-model="generateForm.admin_key"
                    type="password"
                    class="w-full border border-gray-300 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400"
                    placeholder="Entrez la clé admin pour confirmer"
                  />
                  <p class="text-xs text-gray-400 mt-1">Requise pour toute modification de la clé plateforme.</p>
                </div>

                <p v-if="generateError" class="text-sm text-red-600 bg-red-50 rounded-lg px-3 py-2">
                  {{ generateError }}
                </p>
              </div>

              <div class="flex gap-3 pt-2">
                <button @click="closeModal"
                  class="flex-1 border border-gray-300 text-gray-700 text-sm font-medium py-2.5 rounded-xl hover:bg-gray-50 transition">
                  Annuler
                </button>
                <button @click="generateKey" :disabled="generating || !generateForm.admin_key"
                  class="flex-1 flex items-center justify-center gap-2 bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white text-sm font-semibold py-2.5 rounded-xl transition">
                  <div v-if="generating" class="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                  <span>{{ generating ? 'Génération...' : 'Confirmer' }}</span>
                </button>
              </div>
            </template>

            <!-- Étape 2 : afficher les clés -->
            <template v-else>
              <div class="flex gap-3 bg-amber-50 border border-amber-200 rounded-xl p-3">
                <span class="text-amber-500 text-lg flex-shrink-0">🔒</span>
                <div>
                  <p class="text-sm font-bold text-amber-800">Sauvegardez la clé secrète maintenant</p>
                  <p class="text-xs text-amber-700 mt-0.5">Elle ne sera plus jamais affichée après fermeture.</p>
                </div>
              </div>

              <div class="space-y-3">
                <!-- Clé publique -->
                <div>
                  <label class="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">Clé publique</label>
                  <div class="flex items-center gap-2">
                    <code class="flex-1 bg-gray-100 text-xs text-gray-800 px-3 py-2.5 rounded-lg font-mono break-all">{{ newKeyResult.public_key }}</code>
                    <button @click="copy(newKeyResult.public_key, 'pub')"
                      class="shrink-0 text-xs border border-gray-300 rounded-lg px-3 py-2 hover:bg-gray-50 transition">
                      {{ copied === 'pub' ? '✓' : 'Copier' }}
                    </button>
                  </div>
                </div>

                <!-- Clé secrète -->
                <div>
                  <label class="block text-xs font-semibold text-red-600 uppercase tracking-wide mb-1">Clé secrète ⚠️ — une seule fois</label>
                  <div class="flex items-center gap-2">
                    <code class="flex-1 bg-red-50 border border-red-200 text-xs text-red-800 px-3 py-2.5 rounded-lg font-mono break-all">{{ newKeyResult.secret_key }}</code>
                    <button @click="copy(newKeyResult.secret_key, 'sk')"
                      class="shrink-0 text-xs border border-red-200 text-red-600 rounded-lg px-3 py-2 hover:bg-red-50 transition">
                      {{ copied === 'sk' ? '✓' : 'Copier' }}
                    </button>
                  </div>
                  <p class="text-xs text-red-500 font-medium mt-1">Gardez-la secrète. Utilisez-la comme Bearer token côté serveur.</p>
                </div>

                <!-- Exemple -->
                <div class="bg-gray-900 rounded-lg px-4 py-3 font-mono text-xs text-gray-300">
                  <p class="text-gray-500 mb-1"># Authorization header</p>
                  <p>Bearer <span class="text-yellow-300">{{ newKeyResult.secret_key }}</span></p>
                </div>
              </div>

              <button @click="closeModal" class="w-full bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-semibold py-2.5 rounded-xl transition mt-2">
                J'ai sauvegardé ma clé secrète
              </button>
            </template>

          </div>
        </div>
      </div>
    </Teleport>

    <!-- ── Modal : Confirmer révocation ─────────────────────────────────────── -->
    <Teleport to="body">
      <div v-if="revokeTarget" class="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
        <div class="bg-white rounded-2xl shadow-xl w-full max-w-sm px-6 py-5">
          <div class="text-center mb-4">
            <div class="text-4xl mb-2">🗑️</div>
            <h3 class="font-bold text-gray-900">Révoquer la clé</h3>
            <p class="text-sm text-gray-500 mt-1">
              La clé <code class="text-xs bg-gray-100 px-1.5 rounded">{{ revokeTarget.public_key }}</code> sera désactivée.
            </p>
          </div>
          <div class="mb-4">
            <label class="block text-sm font-medium text-gray-700 mb-1">Clé admin <span class="text-red-500">*</span></label>
            <input v-model="revokeAdminKey" type="password"
              class="w-full border border-gray-300 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-red-400"
              placeholder="Entrez la clé admin" />
          </div>
          <p v-if="revokeError" class="text-sm text-red-600 mb-3 bg-red-50 rounded-lg px-3 py-2">{{ revokeError }}</p>
          <div class="flex gap-3">
            <button @click="revokeTarget = null; revokeAdminKey = ''; revokeError = ''"
              class="flex-1 border border-gray-300 text-gray-700 text-sm font-medium py-2.5 rounded-xl hover:bg-gray-50 transition">
              Annuler
            </button>
            <button @click="confirmRevoke" :disabled="revoking || !revokeAdminKey"
              class="flex-1 flex items-center justify-center gap-2 bg-red-600 hover:bg-red-700 disabled:opacity-50 text-white text-sm font-semibold py-2.5 rounded-xl transition">
              <div v-if="revoking" class="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
              <span>{{ revoking ? '...' : 'Révoquer' }}</span>
            </button>
          </div>
        </div>
      </div>
    </Teleport>

    <!-- ── Documentation API ──────────────────────────────────────────────────── -->
    <div class="card">
      <div class="px-6 py-4 border-b border-gray-100">
        <h3 class="text-base font-semibold text-gray-900">Documentation — Routes exposées</h3>
        <p class="text-xs text-gray-500 mt-0.5">Référence complète de toutes les routes disponibles.</p>
      </div>
      <div class="p-6 space-y-7">

        <div class="flex items-center gap-3 bg-gray-900 text-green-400 rounded-xl px-5 py-3 font-mono text-sm">
          <span class="text-gray-500 text-xs uppercase tracking-wide shrink-0">Base URL</span>
          <span>https://api.transporteurpro.com</span>
        </div>

        <section>
          <h4 class="font-semibold text-gray-800 text-sm mb-3 flex items-center gap-2">
            <span class="bg-violet-100 text-violet-700 text-xs px-2 py-0.5 rounded-full font-semibold">Bearer Token</span>
            Authentification API
          </h4>
          <div class="grid grid-cols-1 lg:grid-cols-3 gap-3">
            <div class="bg-gray-900 rounded-xl p-4 font-mono text-xs text-gray-300 space-y-1">
              <p class="text-gray-500 mb-1">cURL</p>
              <p>curl -X POST \</p>
              <p class="pl-3">-H <span class="text-yellow-300">"Authorization: Bearer ic_sk_..."</span> \</p>
              <p class="pl-3">-H <span class="text-green-400">"Content-Type: application/json"</span> \</p>
              <p class="pl-3">/api/deliveries</p>
            </div>
            <div class="bg-gray-900 rounded-xl p-4 font-mono text-xs text-gray-300 space-y-1">
              <p class="text-gray-500 mb-1">Python</p>
              <p>import requests</p>
              <p>h = {<span class="text-yellow-300">"Authorization"</span>:</p>
              <p class="pl-3"><span class="text-yellow-300">"Bearer ic_sk_..."</span>}</p>
              <p>r = requests.post(url, headers=h)</p>
            </div>
            <div class="bg-gray-900 rounded-xl p-4 font-mono text-xs text-gray-300 space-y-1">
              <p class="text-gray-500 mb-1">JavaScript</p>
              <p>fetch(url, {'{'}</p>
              <p class="pl-3">headers: {'{'}</p>
              <p class="pl-5"><span class="text-yellow-300">"Authorization"</span>:</p>
              <p class="pl-5"><span class="text-yellow-300">"Bearer ic_sk_..."</span></p>
              <p class="pl-3">{'}'}</p>
              <p>{'}'});</p>
            </div>
          </div>
        </section>

        <RouteGroup title="Auth Livreur" color="blue" :routes="[
          { method: 'POST', path: '/api/auth/register', auth: 'Public', desc: 'Inscription livreur' },
          { method: 'POST', path: '/api/auth/login',    auth: 'Public', desc: 'Connexion livreur → JWT' },
          { method: 'GET',  path: '/api/auth/me',       auth: 'JWT',    desc: 'Profil du livreur connecté' },
        ]" />

        <RouteGroup title="Missions" color="blue" :routes="[
          { method: 'GET',   path: '/api/missions',                auth: 'JWT', desc: 'Missions disponibles' },
          { method: 'GET',   path: '/api/missions/mes',            auth: 'JWT', desc: 'Historique personnel' },
          { method: 'GET',   path: '/api/missions/overview',       auth: 'JWT', desc: 'Tableau de bord opérateur' },
          { method: 'GET',   path: '/api/missions/{id}',           auth: 'JWT', desc: 'Détail d\'une mission' },
          { method: 'POST',  path: '/api/missions/{id}/accept',    auth: 'JWT', desc: 'Accepter' },
          { method: 'POST',  path: '/api/missions/{id}/pickup',    auth: 'JWT', desc: 'En route' },
          { method: 'POST',  path: '/api/missions/{id}/deliver',   auth: 'JWT', desc: 'Livré' },
          { method: 'POST',  path: '/api/missions/{id}/assign',    auth: 'JWT', desc: 'Assigner un livreur (admin)' },
          { method: 'POST',  path: '/api/missions/{id}/location',  auth: 'JWT', desc: 'Mise à jour GPS' },
          { method: 'PATCH', path: '/api/missions/{id}/weight',    auth: 'JWT', desc: 'Modifier le poids' },
          { method: 'GET',   path: '/api/missions/track/{code}',   auth: 'Public', desc: 'Suivi public par tracking code' },
        ]" />

        <RouteGroup title="Livreurs" color="blue" :routes="[
          { method: 'GET',   path: '/api/livreurs/active',           auth: 'JWT', desc: 'Livreurs actifs (pour assignation)' },
          { method: 'GET',   path: '/api/profile',                   auth: 'JWT', desc: 'Profil complet' },
          { method: 'PATCH', path: '/api/profile',                   auth: 'JWT', desc: 'Mise à jour profil' },
          { method: 'PATCH', path: '/api/profile/availability',      auth: 'JWT', desc: 'Basculer en ligne / hors ligne' },
        ]" />

        <RouteGroup title="Gains" color="blue" :routes="[
          { method: 'GET', path: '/api/earnings',         auth: 'JWT', desc: 'Liste des gains' },
          { method: 'GET', path: '/api/earnings/summary', auth: 'JWT', desc: 'Résumé jour / semaine / mois / total' },
        ]" />

        <RouteGroup title="Clé API Plateforme" color="violet" :routes="[
          { method: 'GET',  path: '/api/keys/platform',          auth: 'JWT',   desc: 'Voir la clé plateforme active' },
          { method: 'POST', path: '/api/keys/platform/generate', auth: 'Admin', desc: 'Générer / régénérer (clé admin requise)' },
          { method: 'POST', path: '/api/keys/platform/revoke',   auth: 'Admin', desc: 'Révoquer (clé admin requise)' },
        ]" />

        <RouteGroup title="Admin (X-Admin-Key)" color="red" :routes="[
          { method: 'GET',    path: '/api/admin/livreurs',               auth: 'Admin', desc: 'Tous les livreurs' },
          { method: 'POST',   path: '/api/admin/livreurs/{id}/activate', auth: 'Admin', desc: 'Activer un livreur' },
          { method: 'POST',   path: '/api/admin/livreurs/{id}/suspend',  auth: 'Admin', desc: 'Suspendre un livreur' },
          { method: 'GET',    path: '/api/admin/stats',                  auth: 'Admin', desc: 'Statistiques globales' },
          { method: 'GET',    path: '/api/admin/missions',               auth: 'Admin', desc: 'Toutes les missions' },
        ]" />

        <RouteGroup title="Webhooks (inter-services)" color="gray" :routes="[
          { method: 'POST', path: '/api/missions/internal/create',          auth: 'Admin', desc: 'Créer une mission depuis le backend principal' },
          { method: 'POST', path: '/api/missions/internal/{id}/make-available', auth: 'Admin', desc: 'Rendre une mission disponible' },
        ]" />

      </div>
    </div>

  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import axios from 'axios'

const loading       = ref(true)
const platformKeys  = ref([])
const copied        = ref('')

const showGenerateModal = ref(false)
const generateForm      = ref({ name: 'Production', admin_key: '' })
const generating        = ref(false)
const generateError     = ref('')
const newKeyResult      = ref(null)

const revokeTarget   = ref(null)
const revokeAdminKey = ref('')
const revokeError    = ref('')
const revoking       = ref(false)

function formatDate(iso) {
  if (!iso) return '—'
  return new Date(iso).toLocaleDateString('fr-FR', { day: '2-digit', month: 'short', year: 'numeric' })
}

function copy(text, id) {
  navigator.clipboard.writeText(text).catch(() => {})
  copied.value = id
  setTimeout(() => { copied.value = '' }, 2000)
}

async function loadKeys() {
  loading.value = true
  try {
    const res = await axios.get('/api/keys/platform')
    platformKeys.value = res.data
  } catch (e) {
    console.error('loadKeys', e)
  } finally {
    loading.value = false
  }
}

function openGenerateModal() {
  generateForm.value  = { name: 'Production', admin_key: '' }
  generateError.value = ''
  newKeyResult.value  = null
  showGenerateModal.value = true
}

async function generateKey() {
  if (!generateForm.value.admin_key) return
  generating.value    = true
  generateError.value = ''
  try {
    const res = await axios.post('/api/keys/platform/generate', {
      admin_key: generateForm.value.admin_key,
      name:      generateForm.value.name,
    })
    newKeyResult.value = res.data
    await loadKeys()
  } catch (e) {
    generateError.value = e.response?.data?.detail || 'Erreur lors de la génération'
  } finally {
    generating.value = false
  }
}

function openRevokeConfirm(key) {
  revokeTarget.value   = key
  revokeAdminKey.value = ''
  revokeError.value    = ''
}

async function confirmRevoke() {
  if (!revokeAdminKey.value) return
  revoking.value    = true
  revokeError.value = ''
  try {
    await axios.post('/api/keys/platform/revoke', {
      admin_key: revokeAdminKey.value,
      name:      revokeTarget.value.name,
    })
    revokeTarget.value = null
    await loadKeys()
  } catch (e) {
    revokeError.value = e.response?.data?.detail || 'Erreur lors de la révocation'
  } finally {
    revoking.value = false
  }
}

function closeModal() {
  showGenerateModal.value = false
  newKeyResult.value      = null
  generateForm.value      = { name: 'Production', admin_key: '' }
  generateError.value     = ''
}

onMounted(loadKeys)
</script>

<script>
const methodColors = {
  GET:    'bg-green-100 text-green-700',
  POST:   'bg-blue-100 text-blue-700',
  PATCH:  'bg-amber-100 text-amber-700',
  PUT:    'bg-amber-100 text-amber-700',
  DELETE: 'bg-red-100 text-red-700',
}
const authColors = {
  Public: 'bg-gray-100 text-gray-600',
  JWT:    'bg-indigo-100 text-indigo-700',
  Admin:  'bg-red-100 text-red-700',
}
const groupColors = {
  blue:   { header: 'text-blue-700 bg-blue-50 border-blue-100',       border: 'border-blue-100' },
  violet: { header: 'text-violet-700 bg-violet-50 border-violet-100', border: 'border-violet-100' },
  red:    { header: 'text-red-700 bg-red-50 border-red-100',           border: 'border-red-100' },
  gray:   { header: 'text-gray-600 bg-gray-50 border-gray-200',        border: 'border-gray-200' },
}

export default {
  components: {
    RouteGroup: {
      props: ['title', 'color', 'routes'],
      data: () => ({ methodColors, authColors, groupColors }),
      template: `
        <div class="rounded-xl border overflow-hidden" :class="groupColors[color]?.border">
          <div class="px-4 py-2.5 border-b text-xs font-bold uppercase tracking-wide" :class="groupColors[color]?.header">
            {{ title }}
          </div>
          <table class="w-full text-xs bg-white">
            <tbody class="divide-y divide-gray-100">
              <tr v-for="r in routes" :key="r.path + r.method" class="hover:bg-gray-50">
                <td class="px-4 py-2.5 w-16">
                  <span :class="['font-bold text-xs px-2 py-0.5 rounded', methodColors[r.method]]">{{ r.method }}</span>
                </td>
                <td class="px-4 py-2.5 font-mono text-gray-800">{{ r.path }}</td>
                <td class="px-4 py-2.5 w-20">
                  <span :class="['text-xs px-2 py-0.5 rounded-full font-medium', authColors[r.auth]]">{{ r.auth }}</span>
                </td>
                <td class="px-4 py-2.5 text-gray-500 hidden md:table-cell">{{ r.desc }}</td>
              </tr>
            </tbody>
          </table>
        </div>`
    }
  }
}
</script>
