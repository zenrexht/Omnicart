<template>
  <div class="min-h-[calc(100vh-8rem)] flex items-center justify-center py-12 px-4">
    <div class="w-full max-w-sm">
      <!-- Header -->
      <div class="text-center mb-8">
        <div class="bg-primary-600 w-12 h-12 rounded-xl flex items-center justify-center mx-auto mb-4">
          <span class="text-white font-bold text-xl">T</span>
        </div>
        <h1 class="text-2xl font-bold text-gray-900">Connexion</h1>
        <p class="text-gray-500 text-sm mt-2">Accédez à votre espace transporteur</p>
      </div>

      <div class="card">
        <form @submit.prevent="handleLogin" class="space-y-4">
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1.5">Email</label>
            <input
              v-model="email"
              type="email"
              class="input-field"
              placeholder="votre@email.com"
              required
              autofocus
            />
          </div>

          <div>
            <div class="flex items-center justify-between mb-1.5">
              <label class="text-sm font-medium text-gray-700">Mot de passe</label>
              <a href="#" class="text-xs text-primary-600 hover:underline">Mot de passe oublié ?</a>
            </div>
            <div class="relative">
              <input
                v-model="password"
                :type="showPwd ? 'text' : 'password'"
                class="input-field pr-10"
                placeholder="••••••••"
                required
              />
              <button type="button" @click="showPwd = !showPwd" class="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600">
                {{ showPwd ? '🙈' : '👁️' }}
              </button>
            </div>
          </div>

          <div v-if="error" class="bg-red-50 border border-red-200 text-red-700 text-sm px-4 py-3 rounded-lg">
            {{ error }}
          </div>

          <button type="submit" :disabled="loading" class="btn-primary w-full">
            {{ loading ? 'Connexion...' : 'Se connecter' }}
          </button>
        </form>

        <div class="relative my-5">
          <div class="absolute inset-0 flex items-center"><div class="w-full border-t border-gray-200"></div></div>
          <div class="relative flex justify-center"><span class="bg-white px-3 text-xs text-gray-400">Pas encore inscrit ?</span></div>
        </div>

        <RouterLink to="/register" class="btn-outline w-full text-center text-sm block">
          Créer un compte transporteur
        </RouterLink>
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

const email    = ref('')
const password = ref('')
const showPwd  = ref(false)
const error    = ref('')
const loading  = ref(false)

async function handleLogin() {
  error.value = ''
  loading.value = true
  const result = await auth.login(email.value, password.value)
  loading.value = false
  if (result.success) {
    router.push({ name: 'dashboard' })
  } else {
    error.value = result.message
  }
}
</script>
