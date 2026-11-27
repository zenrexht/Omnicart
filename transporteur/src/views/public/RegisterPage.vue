<template>
  <div class="min-h-[calc(100vh-8rem)] flex items-center justify-center py-12 px-4">
    <div class="w-full max-w-md">
      <!-- Header -->
      <div class="text-center mb-8">
        <div class="bg-primary-600 w-12 h-12 rounded-xl flex items-center justify-center mx-auto mb-4">
          <span class="text-white font-bold text-xl">T</span>
        </div>
        <h1 class="text-2xl font-bold text-gray-900">Créer un compte transporteur</h1>
        <p class="text-gray-500 text-sm mt-2">Rejoignez le réseau BuyMoreEasy dès aujourd'hui</p>
      </div>

      <div class="card">
        <form @submit.prevent="handleRegister" class="space-y-4">
          <!-- Nom / Prénom -->
          <div class="grid grid-cols-2 gap-4">
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1.5">Prénom <span class="text-red-500">*</span></label>
              <input v-model="form.first_name" type="text" class="input-field" placeholder="Jean" required />
            </div>
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1.5">Nom <span class="text-red-500">*</span></label>
              <input v-model="form.last_name" type="text" class="input-field" placeholder="Dupont" required />
            </div>
          </div>

          <!-- Email -->
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1.5">Email <span class="text-red-500">*</span></label>
            <input v-model="form.email" type="email" class="input-field" placeholder="votre@email.com" required />
          </div>

          <!-- Téléphone -->
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1.5">Téléphone <span class="text-gray-400 font-normal">(optionnel)</span></label>
            <input v-model="form.phone" type="tel" class="input-field" placeholder="+509 3000 0000" />
          </div>

          <!-- Nom entreprise -->
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1.5">Nom de l'entreprise / enseigne</label>
            <input v-model="form.company_name" type="text" class="input-field" placeholder="Livraison Express HT (optionnel)" />
          </div>

          <!-- Zone de couverture -->
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1.5">Zone de couverture <span class="text-red-500">*</span></label>
            <select v-model="form.coverage_zone" class="input-field" required>
              <option value="">Sélectionner une zone...</option>
              <option>Port-au-Prince</option>
              <option>Pétion-Ville</option>
              <option>Delmas</option>
              <option>Tabarre</option>
              <option>Croix-des-Bouquets</option>
              <option>Jacmel</option>
              <option>Cap-Haïtien</option>
              <option>Gonaïves</option>
              <option>Les Cayes</option>
              <option>Toute l'île</option>
            </select>
          </div>

          <!-- Mot de passe -->
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1.5">Mot de passe <span class="text-red-500">*</span></label>
            <div class="relative">
              <input
                v-model="form.password"
                :type="showPwd ? 'text' : 'password'"
                class="input-field pr-10"
                placeholder="••••••••"
                required minlength="6"
              />
              <button type="button" @click="showPwd = !showPwd" class="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600">
                {{ showPwd ? '🙈' : '👁️' }}
              </button>
            </div>
          </div>

          <!-- Confirmer mot de passe -->
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1.5">Confirmer le mot de passe <span class="text-red-500">*</span></label>
            <div class="relative">
              <input
                v-model="confirmPwd"
                :type="showConfirmPwd ? 'text' : 'password'"
                class="input-field pr-10"
                :class="confirmPwd && confirmPwd !== form.password ? 'border-red-400 focus:ring-red-400' : ''"
                placeholder="••••••••"
                required minlength="6"
              />
              <button type="button" @click="showConfirmPwd = !showConfirmPwd" class="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600">
                {{ showConfirmPwd ? '🙈' : '👁️' }}
              </button>
            </div>
            <p v-if="confirmPwd && confirmPwd !== form.password" class="text-red-500 text-xs mt-1">
              Les mots de passe ne correspondent pas
            </p>
          </div>

          <!-- CGU -->
          <div class="flex items-start gap-2">
            <input v-model="acceptCGU" type="checkbox" id="cgu" class="mt-1 accent-primary-600" required />
            <label for="cgu" class="text-sm text-gray-600">
              J'accepte les <a href="#" class="text-primary-600 underline">conditions générales d'utilisation</a>
            </label>
          </div>

          <!-- Error / Success -->
          <div v-if="error" class="bg-red-50 border border-red-200 text-red-700 text-sm px-4 py-3 rounded-lg">{{ error }}</div>

          <button type="submit" :disabled="loading || (confirmPwd !== form.password)" class="btn-primary w-full">
            {{ loading ? 'Création du compte...' : 'Créer mon compte' }}
          </button>
        </form>

        <p class="text-center text-sm text-gray-500 mt-5">
          Déjà un compte ?
          <RouterLink to="/login" class="text-primary-600 font-medium hover:underline">Se connecter</RouterLink>
        </p>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const auth   = useAuthStore()
const router = useRouter()

const form = ref({
  first_name: '',
  last_name: '',
  email: '',
  phone: '',
  company_name: '',
  coverage_zone: '',
  password: ''
})
const confirmPwd     = ref('')
const showPwd        = ref(false)
const showConfirmPwd = ref(false)
const acceptCGU      = ref(false)
const error          = ref('')
const loading        = ref(false)

async function handleRegister() {
  error.value = ''
  if (form.value.password !== confirmPwd.value) {
    error.value = 'Les mots de passe ne correspondent pas.'
    return
  }
  loading.value = true
  const result = await auth.register(form.value)
  loading.value = false
  if (result.success) {
    router.push({ name: 'dashboard' })
  } else {
    error.value = result.message
  }
}
</script>
