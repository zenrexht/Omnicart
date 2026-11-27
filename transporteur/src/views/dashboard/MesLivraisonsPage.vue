<template>
  <div class="space-y-5">

    <!-- ── Filtres ────────────────────────────────────────────────────── -->
    <div class="flex flex-col sm:flex-row gap-3 items-start sm:items-center">
      <input
        v-model="search"
        type="text"
        placeholder="Référence, boutique, destination…"
        class="input-field max-w-xs"
      />
      <select v-model="filterStatus" class="input-field max-w-[170px]">
        <option value="">Tous les statuts</option>
        <option v-for="s in STATUSES" :key="s.key" :value="s.key">{{ s.label }}</option>
      </select>
      <select v-model="filterPeriod" class="input-field max-w-[150px]" @change="load">
        <option value="7">7 derniers jours</option>
        <option value="30">30 derniers jours</option>
        <option value="90">3 derniers mois</option>
        <option value="365">Cette année</option>
      </select>
      <button @click="load" class="flex items-center gap-1.5 text-sm px-3 py-2 rounded-lg border border-gray-200 text-gray-600 hover:bg-gray-50 transition">
        <RefreshCw class="h-3.5 w-3.5" :class="loading && 'animate-spin'" />
        Actualiser
      </button>
    </div>

    <!-- ── Table ─────────────────────────────────────────────────────── -->
    <div class="card p-0 overflow-hidden">
      <div v-if="loading" class="flex justify-center items-center py-16">
        <div class="w-8 h-8 border-2 border-primary-500 border-t-transparent rounded-full animate-spin"></div>
      </div>

      <table v-else class="w-full text-sm">
        <thead class="bg-gray-50 border-b border-gray-100">
          <tr>
            <th class="text-left px-4 py-3 text-xs font-semibold text-gray-400 uppercase tracking-wider">Référence</th>
            <th class="text-left px-4 py-3 text-xs font-semibold text-gray-400 uppercase tracking-wider">Boutique</th>
            <th class="text-left px-4 py-3 text-xs font-semibold text-gray-400 uppercase tracking-wider hidden md:table-cell">Destination</th>
            <th class="text-left px-4 py-3 text-xs font-semibold text-gray-400 uppercase tracking-wider hidden md:table-cell">Produits</th>
            <th class="text-left px-4 py-3 text-xs font-semibold text-gray-400 uppercase tracking-wider">Montant</th>
            <th class="text-left px-4 py-3 text-xs font-semibold text-gray-400 uppercase tracking-wider hidden sm:table-cell">Date</th>
            <th class="text-left px-4 py-3 text-xs font-semibold text-gray-400 uppercase tracking-wider">Statut</th>
            <th class="text-right px-4 py-3 text-xs font-semibold text-gray-400 uppercase tracking-wider">Actions</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-gray-50">
          <tr
            v-for="m in filtered"
            :key="m.id"
            class="hover:bg-gray-50/60 transition group"
          >
            <!-- Référence -->
            <td class="px-4 py-3 font-mono text-xs text-gray-600 whitespace-nowrap">
              #{{ m.order_ref || m.id.substring(0, 8).toUpperCase() }}
            </td>

            <!-- Boutique -->
            <td class="px-4 py-3 font-medium text-gray-800 max-w-[130px] truncate">
              <span class="flex items-center gap-1.5">
                {{ m.store_name || m.from_name || '—' }}
                <span v-if="m.mission_type === 'return'"
                  class="inline-flex items-center text-xs font-bold px-1.5 py-0.5 rounded bg-purple-100 text-purple-700 flex-shrink-0">
                  ↩ RETOUR
                </span>
              </span>
            </td>

            <!-- Destination -->
            <td class="px-4 py-3 hidden md:table-cell text-gray-600 max-w-[160px] truncate" :title="m.to_address">
              {{ m.to_address }}
            </td>

            <!-- Produits -->
            <td class="px-4 py-3 hidden md:table-cell text-gray-500 text-xs">
              <span v-if="Array.isArray(m.product_info?.items) && m.product_info.items.length">
                {{ m.product_info.items.length }} article{{ m.product_info.items.length > 1 ? 's' : '' }}
              </span>
              <span v-else class="text-gray-300">—</span>
            </td>

            <!-- Montant -->
            <td class="px-4 py-3 font-semibold text-gray-900 whitespace-nowrap">
              {{ m.fee }} HTG
            </td>

            <!-- Date -->
            <td class="px-4 py-3 text-gray-400 text-xs hidden sm:table-cell whitespace-nowrap">
              {{ fmtDate(m.created_at) }}
            </td>

            <!-- Statut -->
            <td class="px-4 py-3">
              <span :class="['inline-flex items-center text-xs font-semibold px-2.5 py-0.5 rounded-full', statusCls(m.status)]">{{ statusLabel(m.status) }}</span>
            </td>

            <!-- Actions -->
            <td class="px-4 py-3">
              <div class="flex items-center justify-end gap-2">
                <button
                  v-if="m.status === 'waiting'"
                  @click="markReady(m)"
                  :disabled="busy[m.id]"
                  class="inline-flex items-center gap-1 px-2.5 py-1.5 text-xs font-medium rounded-lg border transition disabled:opacity-40 bg-yellow-50 text-yellow-700 hover:bg-yellow-100 border-yellow-200"
                >
                  <PackageCheck class="h-3.5 w-3.5" />
                  <span class="hidden lg:inline">Prêt</span>
                </button>
                <button
                  v-if="m.status === 'ready'"
                  @click="setAvailable(m)"
                  :disabled="busy[m.id]"
                  class="inline-flex items-center gap-1 px-2.5 py-1.5 text-xs font-medium rounded-lg border transition disabled:opacity-40 bg-green-50 text-green-700 hover:bg-green-100 border-green-200"
                >
                  <SendHorizonal class="h-3.5 w-3.5" />
                  <span class="hidden lg:inline">Envoyer</span>
                </button>
                <!-- Assigner un livreur -->
                <button
                  v-if="['waiting','ready','available'].includes(m.status)"
                  @click="openAssign(m)"
                  :disabled="busy[m.id]"
                  class="inline-flex items-center gap-1 px-2.5 py-1.5 text-xs font-medium rounded-lg border transition disabled:opacity-40 bg-indigo-50 text-indigo-700 hover:bg-indigo-100 border-indigo-200"
                >
                  <UserPlus class="h-3.5 w-3.5" />
                  <span class="hidden lg:inline">Assigner</span>
                </button>
                <button
                  @click="selected = m"
                  class="inline-flex items-center gap-1 px-2.5 py-1.5 text-xs font-medium rounded-lg border transition bg-gray-50 text-gray-600 hover:bg-gray-100 border-gray-200"
                >
                  <Eye class="h-3.5 w-3.5" />
                  <span class="hidden lg:inline">Détails</span>
                </button>
              </div>
            </td>
          </tr>

          <tr v-if="filtered.length === 0 && !loading">
            <td colspan="8" class="text-center py-16 text-gray-400">
              <div class="text-4xl mb-3">📭</div>
              <p class="font-medium">Aucune livraison trouvée</p>
              <p class="text-sm mt-1">Essayez de modifier les filtres ou la période</p>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- ── Modal détail ───────────────────────────────────────────────── -->
    <Teleport to="body">
      <div
        v-if="selected"
        class="fixed inset-0 z-50 flex justify-end"
        @click.self="selected = null"
      >
        <div class="absolute inset-0 bg-black/40" @click="selected = null" />

        <div class="relative w-full max-w-lg bg-white shadow-xl flex flex-col h-full">
          <!-- Header -->
          <div class="flex items-start justify-between p-5 border-b border-gray-100 bg-gray-50">
            <div>
              <p class="text-xs text-gray-400 font-mono mb-0.5">
                #{{ selected.order_ref || selected.id.substring(0, 8).toUpperCase() }}
              </p>
              <h2 class="font-bold text-gray-900 text-lg flex items-center gap-2">
                {{ selected.store_name || selected.from_name || 'Livraison' }}
                <span v-if="selected.mission_type === 'return'"
                  class="text-sm font-bold px-2 py-0.5 rounded-full bg-purple-100 text-purple-700">
                  ↩ RETOUR
                </span>
              </h2>
              <div class="flex items-center gap-2 mt-1">
                <span :class="['inline-flex items-center text-xs font-semibold px-2.5 py-0.5 rounded-full', statusCls(selected.status)]">{{ statusLabel(selected.status) }}</span>
                <span
                  v-if="selected.tracking_code"
                  class="font-mono text-xs bg-orange-50 text-orange-600 border border-orange-200 px-2 py-0.5 rounded"
                >
                  {{ selected.tracking_code }}
                </span>
              </div>
            </div>
            <button @click="selected = null" class="text-gray-400 hover:text-gray-700 p-1">
              <X class="h-5 w-5" />
            </button>
          </div>

          <div class="flex-1 overflow-y-auto p-5 space-y-5">

            <!-- Montant + urgence -->
            <div class="grid grid-cols-2 gap-3">
              <div class="bg-orange-50 rounded-xl p-4 text-center">
                <p class="text-2xl font-bold text-orange-600 leading-tight">{{ selected.fee }}</p>
                <p class="text-xs text-orange-400 font-medium">HTG</p>
                <p class="text-xs text-gray-400 mt-0.5">Frais livraison</p>
              </div>
              <div class="bg-gray-50 rounded-xl p-4 text-center">
                <p class="text-xl font-bold text-gray-700">
                  {{ selected.urgency === 'express' ? '⚡' : '📦' }}
                </p>
                <p class="text-xs font-semibold text-gray-600">
                  {{ selected.urgency === 'express' ? 'Express' : 'Standard' }}
                </p>
                <p class="text-xs text-gray-400 mt-0.5">Type</p>
              </div>
            </div>

            <!-- Poids du colis -->
            <div class="bg-blue-50 border border-blue-100 rounded-xl px-4 py-3">
              <div class="flex items-center justify-between">
                <div class="flex items-center gap-2">
                  <span class="text-base">⚖️</span>
                  <span class="text-xs font-semibold text-blue-700 uppercase tracking-wide">Poids du colis</span>
                </div>

                <!-- Affichage normal -->
                <template v-if="!editingWeight">
                  <div class="flex items-center gap-3">
                    <div v-if="displayWeight" class="text-right">
                      <span class="font-bold text-blue-800">{{ displayWeight.toFixed(2) }} lb</span>
                      <span class="text-xs text-blue-500 ml-1">({{ (displayWeight * 0.453592).toFixed(2) }} kg)</span>
                    </div>
                    <span v-else class="text-sm text-gray-400 italic">Non renseigné</span>
                    <button
                      @click="startEditWeight"
                      class="flex items-center gap-1 px-2.5 py-1 rounded-lg text-xs font-medium bg-white border border-blue-200 text-blue-600 hover:bg-blue-50 transition"
                    >
                      <Pencil class="h-3 w-3" />
                      {{ displayWeight ? 'Modifier' : 'Ajouter' }}
                    </button>
                  </div>
                </template>

                <!-- Mode édition -->
                <template v-else>
                  <div class="flex items-center gap-2">
                    <input
                      v-model="weightInput"
                      type="number" step="0.01" min="0"
                      class="w-24 text-center text-sm font-bold border border-blue-300 rounded-lg px-2 py-1 bg-white focus:outline-none focus:ring-2 focus:ring-blue-400"
                      placeholder="0.00"
                      @keyup.enter="saveWeight"
                      @keyup.escape="editingWeight = false"
                      autofocus
                    />
                    <span class="text-xs text-gray-500">lb</span>
                    <button @click="saveWeight" class="p-1.5 rounded-lg bg-green-100 text-green-600 hover:bg-green-200 transition">
                      <Check class="h-4 w-4" />
                    </button>
                    <button @click="editingWeight = false" class="p-1.5 rounded-lg bg-gray-100 text-gray-500 hover:bg-gray-200 transition">
                      <X class="h-4 w-4" />
                    </button>
                  </div>
                </template>
              </div>
            </div>

            <!-- Trajet -->
            <div class="bg-white border border-gray-100 rounded-xl p-4 space-y-3">
              <h3 class="text-xs font-semibold text-gray-400 uppercase tracking-wider">Trajet</h3>
              <div class="flex gap-3">
                <div class="flex flex-col items-center pt-1">
                  <div class="w-3 h-3 rounded-full bg-green-500 border-2 border-white ring-1 ring-green-400"></div>
                  <div class="w-0.5 h-8 bg-gray-200 my-1"></div>
                  <div class="w-3 h-3 rounded-full bg-red-500 border-2 border-white ring-1 ring-red-400"></div>
                </div>
                <div class="flex-1 space-y-2">
                  <div>
                    <p class="text-xs text-gray-400">Ramassage</p>
                    <p class="text-sm font-semibold text-gray-800">{{ selected.from_name }}</p>
                    <p class="text-xs text-gray-500">{{ selected.from_address }}</p>
                  </div>
                  <div>
                    <p class="text-xs text-gray-400">Livraison</p>
                    <p class="text-sm font-semibold text-gray-800">{{ selected.to_name || 'Client' }}</p>
                    <p class="text-xs text-gray-500">{{ selected.to_address }}</p>
                  </div>
                </div>
              </div>
              <div v-if="selected.distance_km" class="flex items-center gap-1.5 text-xs text-gray-400 pt-1 border-t border-gray-50">
                <span>📏</span>
                <span>{{ selected.distance_km.toFixed(1) }} km</span>
              </div>
            </div>

            <!-- Produits -->
            <div v-if="selected.product_info" class="bg-white border border-gray-100 rounded-xl p-4">
              <h3 class="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">Produits commandés</h3>

              <!-- Total commande -->
              <div class="flex justify-between mb-3 text-sm" v-if="selected.product_info.order_total">
                <span class="text-gray-500">Total commande</span>
                <span class="font-bold text-gray-800">
                  {{ Number(selected.product_info.order_total).toLocaleString('fr') }}
                  {{ selected.product_info.currency || 'HTG' }}
                </span>
              </div>

              <!-- Liste des articles -->
              <div class="space-y-2">
                <template v-if="Array.isArray(selected.product_info.items)">
                  <div
                    v-for="(item, i) in selected.product_info.items"
                    :key="i"
                    class="flex items-start justify-between py-2 border-b border-gray-50 last:border-0"
                  >
                    <div class="flex items-start gap-2 flex-1 min-w-0">
                      <span class="text-gray-300 mt-0.5 flex-shrink-0">📦</span>
                      <div class="min-w-0">
                        <p class="text-sm text-gray-800 leading-snug">{{ item.name || item }}</p>
                        <p v-if="item.sku" class="text-xs text-gray-400 mt-0.5">SKU: {{ item.sku }}</p>
                        <!-- Poids individuel -->
                        <p v-if="item.weight_lb" class="text-xs text-blue-500 mt-0.5">
                          ⚖️ {{ Number(item.weight_lb).toFixed(2) }} lb
                          ({{ (Number(item.weight_lb) * 0.453592).toFixed(2) }} kg)
                        </p>
                      </div>
                    </div>
                    <div class="text-right flex-shrink-0 ml-3">
                      <p v-if="item.quantity" class="text-sm font-semibold text-gray-700">× {{ item.quantity }}</p>
                      <p v-if="item.unit_price" class="text-xs text-gray-400">{{ item.unit_price }} HTG</p>
                    </div>
                  </div>
                </template>
                <p v-else-if="selected.product_info.items" class="text-sm text-gray-700 flex items-center gap-2">
                  <span class="text-gray-300">📦</span>{{ selected.product_info.items }}
                </p>
              </div>
            </div>

            <!-- Notes -->
            <div v-if="selected.notes" class="bg-yellow-50 border border-yellow-100 rounded-xl p-4">
              <h3 class="text-xs font-semibold text-yellow-600 uppercase tracking-wider mb-2">Notes</h3>
              <p class="text-sm text-gray-700 whitespace-pre-line">{{ selected.notes }}</p>
            </div>

            <!-- Livreur attribué -->
            <div v-if="selected.livreur_name" class="bg-indigo-50 border border-indigo-100 rounded-xl p-4">
              <h3 class="text-xs font-semibold text-indigo-500 uppercase tracking-wider mb-3">Livreur assigné</h3>
              <div class="flex items-center gap-3">
                <div class="w-10 h-10 rounded-full bg-indigo-600 flex items-center justify-center text-white font-bold text-sm flex-shrink-0">
                  {{ selected.livreur_name.split(' ').map(n => n[0]).join('').toUpperCase().slice(0,2) }}
                </div>
                <div>
                  <p class="text-sm font-semibold text-gray-800">{{ selected.livreur_name }}</p>
                  <p v-if="selected.livreur_phone" class="text-xs text-gray-500 mt-0.5">📞 {{ selected.livreur_phone }}</p>
                </div>
              </div>
            </div>

            <!-- Historique des transitions -->
            <div class="bg-white border border-gray-100 rounded-xl p-4">
              <h3 class="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-4">Historique</h3>
              <ol class="relative border-l-2 border-gray-100 space-y-4 ml-2">

                <template v-for="step in timelineSteps(selected)" :key="step.label">
                  <li class="pl-5 relative">
                    <span :class="['absolute -left-1.5 top-1 w-3 h-3 rounded-full border-2 border-white', dotCls(step.color)]"></span>
                    <p class="text-xs font-semibold text-gray-700">{{ step.icon }} {{ step.label }}</p>
                    <p v-if="fmtTs(step.value)" class="text-xs text-gray-400 mt-0.5">{{ fmtTs(step.value) }}</p>
                  </li>
                </template>

              </ol>
            </div>

          </div>

          <!-- Footer actions -->
          <div class="p-5 border-t border-gray-100 bg-gray-50 flex gap-3">
            <button
              v-if="selected.status === 'waiting'"
              @click="markReady(selected); selected = null"
              :class="['flex-1 flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg text-white text-sm font-semibold transition',
                selected.mission_type === 'return' ? 'bg-purple-600 hover:bg-purple-700' : 'bg-yellow-500 hover:bg-yellow-600']"
            >
              <PackageCheck class="h-4 w-4" />
              {{ selected.mission_type === 'return' ? 'Retour prêt pour collecte' : 'Marquer prêt' }}
            </button>
            <button
              v-if="selected.status === 'ready'"
              @click="setAvailable(selected); selected = null"
              :class="['flex-1 flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg text-white text-sm font-semibold transition',
                selected.mission_type === 'return' ? 'bg-purple-600 hover:bg-purple-700' : 'bg-green-600 hover:bg-green-700']"
            >
              <SendHorizonal class="h-4 w-4" />
              {{ selected.mission_type === 'return' ? 'Assigner pour collecte retour' : 'Envoyer en mission' }}
            </button>
            <button
              @click="selected = null"
              class="flex-1 px-4 py-2.5 rounded-lg border border-gray-200 text-gray-600 hover:bg-gray-100 text-sm font-medium transition"
            >
              Fermer
            </button>
          </div>
        </div>
      </div>
    </Teleport>

    <!-- ── Modal assignation livreur ────────────────────────────────────── -->
    <Teleport to="body">
      <div
        v-if="assignTarget"
        class="fixed inset-0 z-50 flex items-center justify-center p-4"
        @click.self="assignTarget = null"
      >
        <div class="absolute inset-0 bg-black/50" @click="assignTarget = null" />

        <div class="relative bg-white rounded-2xl shadow-2xl w-full max-w-md">
          <!-- En-tête -->
          <div class="flex items-center justify-between px-6 py-4 border-b border-gray-100">
            <div>
              <h2 class="text-base font-bold text-gray-900">
                {{ assignTarget.mission_type === 'return' ? '↩ Assigner collecte retour' : 'Assigner un livreur' }}
              </h2>
              <p class="text-xs text-gray-400 font-mono mt-0.5">
                #{{ assignTarget.order_ref || assignTarget.id.substring(0,8).toUpperCase() }}
                — {{ assignTarget.store_name || assignTarget.from_name }}
              </p>
            </div>
            <button @click="assignTarget = null" class="text-gray-400 hover:text-gray-700 p-1">
              <X class="h-5 w-5" />
            </button>
          </div>

          <!-- Corps -->
          <div class="px-6 py-4 space-y-4">

            <!-- Destination + distance -->
            <div class="bg-gray-50 rounded-xl px-4 py-3 text-sm text-gray-600 flex items-center gap-2">
              <span class="text-gray-400">📍</span>
              <span class="truncate">{{ assignTarget.to_address }}</span>
              <span v-if="assignTarget.distance_km" class="ml-auto flex-shrink-0 text-xs text-gray-400">
                {{ assignTarget.distance_km.toFixed(1) }} km
              </span>
            </div>

            <!-- Liste des livreurs -->
            <div>
              <p class="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-2">
                Choisir un livreur actif
              </p>

              <div v-if="loadingLivreurs" class="flex justify-center py-6">
                <div class="w-6 h-6 border-2 border-indigo-500 border-t-transparent rounded-full animate-spin"></div>
              </div>

              <div v-else-if="livreurs.length === 0" class="text-center py-6 text-gray-400 text-sm">
                Aucun livreur actif disponible
              </div>

              <div v-else class="space-y-2 max-h-64 overflow-y-auto pr-1">
                <label
                  v-for="lv in livreurs"
                  :key="lv.id"
                  :class="[
                    'flex items-center gap-3 p-3 rounded-xl border cursor-pointer transition',
                    selectedLivreurId === lv.id
                      ? 'border-indigo-400 bg-indigo-50'
                      : 'border-gray-100 hover:border-indigo-200 hover:bg-gray-50'
                  ]"
                >
                  <input
                    type="radio"
                    :value="lv.id"
                    v-model="selectedLivreurId"
                    class="accent-indigo-600"
                  />
                  <!-- Avatar initiales -->
                  <div class="w-9 h-9 rounded-full bg-indigo-600 flex items-center justify-center text-white text-sm font-bold flex-shrink-0">
                    {{ lv.name.split(' ').map(n => n[0]).join('').toUpperCase().slice(0,2) }}
                  </div>
                  <div class="flex-1 min-w-0">
                    <p class="text-sm font-semibold text-gray-800 truncate">{{ lv.name }}</p>
                    <p class="text-xs text-gray-400 truncate">
                      <span v-if="lv.phone">📞 {{ lv.phone }}</span>
                      <span v-if="lv.coverage_zone" class="ml-2">📍 {{ lv.coverage_zone }}</span>
                    </p>
                  </div>
                  <div class="flex-shrink-0 text-right">
                    <span
                      :class="['inline-block w-2 h-2 rounded-full', lv.is_online ? 'bg-green-400' : 'bg-gray-300']"
                      :title="lv.is_online ? 'En ligne' : 'Hors ligne'"
                    ></span>
                    <p class="text-xs text-gray-400 mt-0.5">{{ lv.total_deliveries }} liv.</p>
                  </div>
                </label>
              </div>
            </div>

            <!-- Erreur -->
            <p v-if="assignError" class="text-sm text-red-600 bg-red-50 rounded-lg px-3 py-2">
              {{ assignError }}
            </p>
          </div>

          <!-- Pied -->
          <div class="px-6 py-4 border-t border-gray-100 space-y-2">
            <!-- Assignation globale (libellé adapté si retour) -->
            <button
              @click="makeAvailableForAll"
              :disabled="assigning"
              :class="['w-full flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl disabled:opacity-40 text-white text-sm font-semibold transition',
                assignTarget?.mission_type === 'return'
                  ? 'bg-purple-600 hover:bg-purple-700'
                  : 'bg-green-600 hover:bg-green-700']"
            >
              <div v-if="assigning" class="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
              <Globe v-else class="h-4 w-4" />
              {{ assignTarget?.mission_type === 'return'
                ? 'Collecte retour — tous les livreurs'
                : 'Disponible pour tous les livreurs' }}
            </button>

            <!-- Séparateur -->
            <div class="flex items-center gap-2 text-xs text-gray-400">
              <div class="flex-1 h-px bg-gray-100"></div>
              <span>ou assigner à un livreur spécifique</span>
              <div class="flex-1 h-px bg-gray-100"></div>
            </div>

            <!-- Assignation individuelle -->
            <div class="flex gap-2">
              <button
                @click="assignTarget = null"
                class="px-4 py-2.5 rounded-xl border border-gray-200 text-gray-600 hover:bg-gray-50 text-sm font-medium transition"
              >
                Annuler
              </button>
              <button
                @click="submitAssign"
                :disabled="!selectedLivreurId || assigning"
                class="flex-1 flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 disabled:opacity-40 text-white text-sm font-semibold transition"
              >
                <div v-if="assigning" class="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                <UserPlus v-else class="h-4 w-4" />
                Assigner ce livreur
              </button>
            </div>
          </div>
        </div>
      </div>
    </Teleport>

  </div>
</template>

<script setup>
import { ref, computed, onMounted, reactive } from 'vue'
import axios from 'axios'
import { RefreshCw, Eye, PackageCheck, SendHorizonal, X, UserPlus, Pencil, Check, Globe } from 'lucide-vue-next'

// ── Statuts ────────────────────────────────────────────────────────────────

const STATUSES = [
  { key: '',            label: 'Tous',       ring: 'ring-gray-200 hover:bg-gray-50'     },
  { key: 'waiting',    label: 'En attente',  ring: 'ring-yellow-200 hover:bg-yellow-50' },
  { key: 'ready',      label: 'Prêt',        ring: 'ring-blue-200 hover:bg-blue-50'     },
  { key: 'available',  label: 'Disponible',  ring: 'ring-indigo-200 hover:bg-indigo-50' },
  { key: 'accepted',   label: 'Accepté',     ring: 'ring-purple-200 hover:bg-purple-50' },
  { key: 'in_transit', label: 'En route',    ring: 'ring-orange-200 hover:bg-orange-50' },
  { key: 'delivered',  label: 'Livré',       ring: 'ring-green-200 hover:bg-green-50'   },
  { key: 'cancelled',  label: 'Annulé',      ring: 'ring-red-200 hover:bg-red-50'       },
]

// ── State ──────────────────────────────────────────────────────────────────

const missions     = ref([])
const loading      = ref(true)
const search       = ref('')
const filterStatus = ref('')
const filterPeriod = ref('30')
const selected     = ref(null)
const busy         = reactive({})

// ── Assignation ────────────────────────────────────────────────────────────
const assignTarget      = ref(null)
const livreurs          = ref([])
const loadingLivreurs   = ref(false)
const selectedLivreurId = ref('')
const assigning         = ref(false)
const assignError       = ref('')

// ── Poids inline ───────────────────────────────────────────────────────────
const editingWeight = ref(false)
const weightInput   = ref(0)

const displayWeight = computed(() => {
  if (!selected.value) return null
  const w = selected.value.total_weight_lb ?? selected.value.product_info?.total_weight_lb
  return (w != null && w > 0) ? Number(w) : null
})

function startEditWeight() {
  weightInput.value  = displayWeight.value ?? 0
  editingWeight.value = true
}

async function saveWeight() {
  if (!selected.value) return
  try {
    const lb = parseFloat(weightInput.value) || 0
    await axios.patch(`/api/missions/${selected.value.id}/weight`, { total_weight_lb: lb })
    selected.value = { ...selected.value, total_weight_lb: lb }
    const idx = missions.value.findIndex(x => x.id === selected.value.id)
    if (idx !== -1) missions.value[idx] = { ...missions.value[idx], total_weight_lb: lb }
    editingWeight.value = false
  } catch (e) {
    console.error('Erreur sauvegarde poids', e)
  }
}

// ── Data ───────────────────────────────────────────────────────────────────

async function load() {
  loading.value = true
  try {
    const res = await axios.get('/api/missions/admin/all', {
      params: { period: filterPeriod.value }
    })
    missions.value = res.data
  } catch (e) {
    console.error('Erreur chargement missions', e)
  } finally {
    loading.value = false
  }
}

onMounted(load)

// ── Filtres ────────────────────────────────────────────────────────────────

const filtered = computed(() => {
  return missions.value.filter(m => {
    if (filterStatus.value && m.status !== filterStatus.value) return false
    if (search.value) {
      const q = search.value.toLowerCase()
      const hay = [m.order_ref, m.store_name, m.from_name, m.to_address, m.tracking_code].join(' ').toLowerCase()
      if (!hay.includes(q)) return false
    }
    return true
  })
})

function count(key) {
  if (!key) return missions.value.length
  return missions.value.filter(m => m.status === key).length
}

// ── Actions ────────────────────────────────────────────────────────────────

async function markReady(m) {
  if (busy[m.id]) return
  busy[m.id] = true
  try {
    await axios.post(`/api/missions/${m.id}/mark-ready`)
    const idx = missions.value.findIndex(x => x.id === m.id)
    if (idx !== -1) missions.value[idx].status = 'ready'
  } catch (e) {
    alert(e.response?.data?.detail || 'Erreur lors du marquage')
  } finally {
    delete busy[m.id]
  }
}

async function setAvailable(m) {
  if (busy[m.id]) return
  busy[m.id] = true
  try {
    await axios.post(`/api/missions/${m.id}/set-available`)
    const idx = missions.value.findIndex(x => x.id === m.id)
    if (idx !== -1) missions.value[idx].status = 'available'
  } catch (e) {
    alert(e.response?.data?.detail || 'Erreur lors de la mise en disponible')
  } finally {
    delete busy[m.id]
  }
}

// ── Assignation ────────────────────────────────────────────────────────────

async function openAssign(m) {
  assignTarget.value      = m
  selectedLivreurId.value = m.livreur_id || ''
  assignError.value       = ''

  if (livreurs.value.length === 0) {
    loadingLivreurs.value = true
    try {
      const res = await axios.get('/api/livreurs/active')
      livreurs.value = res.data
    } catch (e) {
      assignError.value = 'Impossible de charger les livreurs'
    } finally {
      loadingLivreurs.value = false
    }
  }
}

async function makeAvailableForAll() {
  if (!assignTarget.value) return
  assigning.value   = true
  assignError.value = ''
  try {
    const res = await axios.post(`/api/missions/${assignTarget.value.id}/set-available`)
    const idx = missions.value.findIndex(x => x.id === assignTarget.value.id)
    if (idx !== -1) missions.value[idx] = res.data
    assignTarget.value = null
  } catch (e) {
    assignError.value = e.response?.data?.detail || 'Erreur lors de la mise en disponible'
  } finally {
    assigning.value = false
  }
}

async function submitAssign() {
  if (!selectedLivreurId.value || !assignTarget.value) return
  assigning.value   = true
  assignError.value = ''
  try {
    const res = await axios.post(
      `/api/missions/${assignTarget.value.id}/assign`,
      { livreur_id: selectedLivreurId.value }
    )
    // Mettre à jour la mission dans la liste
    const idx = missions.value.findIndex(x => x.id === assignTarget.value.id)
    if (idx !== -1) missions.value[idx] = res.data
    assignTarget.value = null
  } catch (e) {
    assignError.value = e.response?.data?.detail || 'Erreur lors de l\'assignation'
  } finally {
    assigning.value = false
  }
}

// ── Helpers ────────────────────────────────────────────────────────────────

function fmtDate(iso) {
  if (!iso) return '—'
  return new Date(iso).toLocaleDateString('fr-FR', {
    day: '2-digit', month: '2-digit', year: '2-digit',
    hour: '2-digit', minute: '2-digit'
  })
}

// ── Timeline steps ─────────────────────────────────────────────────────────

function timelineSteps(m) {
  if (!m) return []
  const s = m.status
  const steps = [
    { icon: '🛍️', label: 'Commande reçue',         value: m.created_at,   color: 'gray',   show: true },
    { icon: '📦', label: 'Colis préparé',            value: m.ready_at,     color: 'blue',   show: !!m.ready_at     || ['ready','available','accepted','in_transit','delivered'].includes(s) },
    { icon: '📡', label: 'Mis en mission',           value: m.available_at, color: 'indigo', show: !!m.available_at || ['available','accepted','in_transit','delivered'].includes(s) },
    { icon: '🚴', label: 'Accepté par le livreur',  value: m.accepted_at,  color: 'purple', show: !!m.accepted_at  || ['accepted','in_transit','delivered'].includes(s) },
    { icon: '🚚', label: 'Colis ramassé — en route', value: m.pickup_at,   color: 'orange', show: !!m.pickup_at    || ['in_transit','delivered'].includes(s) },
    { icon: '✅', label: 'Livré au client',          value: m.delivered_at, color: 'green',  show: !!m.delivered_at || s === 'delivered' },
    { icon: '❌', label: 'Annulé' + (m.cancel_reason ? ' — ' + m.cancel_reason : ''), value: m.cancelled_at, color: 'red', show: !!m.cancelled_at || s === 'cancelled' },
  ]
  return steps.filter(s => s.show)
}

// ── Helpers statut (remplacent le composant StatusBadge) ─────────────────────

const STATUS_MAP = {
  waiting:    { cls: 'bg-yellow-100 text-yellow-700', label: 'En attente' },
  ready:      { cls: 'bg-blue-100 text-blue-700',     label: 'Prêt'       },
  available:  { cls: 'bg-indigo-100 text-indigo-700', label: 'Disponible' },
  accepted:   { cls: 'bg-purple-100 text-purple-700', label: 'Accepté'    },
  in_transit: { cls: 'bg-orange-100 text-orange-700', label: 'En route'   },
  delivered:  { cls: 'bg-green-100 text-green-700',   label: 'Livré'      },
  cancelled:  { cls: 'bg-red-100 text-red-700',       label: 'Annulé'     },
}

function statusCls(s)   { return (STATUS_MAP[s] ?? { cls: 'bg-gray-100 text-gray-500' }).cls   }
function statusLabel(s) { return (STATUS_MAP[s] ?? { label: s || '—' }).label }

const DOT_COLOR = {
  gray: 'bg-gray-300', blue: 'bg-blue-400', indigo: 'bg-indigo-500',
  purple: 'bg-purple-500', orange: 'bg-orange-400', green: 'bg-green-500', red: 'bg-red-400',
}
function dotCls(color) { return DOT_COLOR[color] || 'bg-gray-300' }

function fmtTs(iso) {
  if (!iso) return ''
  try {
    return new Date(iso).toLocaleString('fr-FR', {
      day: '2-digit', month: '2-digit', year: 'numeric',
      hour: '2-digit', minute: '2-digit'
    })
  } catch { return '' }
}
</script>
