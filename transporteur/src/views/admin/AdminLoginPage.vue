<template>
  <div class="min-h-screen bg-slate-900 flex items-center justify-center p-4">
    <div class="w-full max-w-sm">
      <!-- Logo -->
      <div class="text-center mb-8">
        <div class="bg-red-600 w-14 h-14 rounded-2xl flex items-center justify-center font-bold text-2xl text-white mx-auto mb-4">A</div>
        <h1 class="text-2xl font-bold text-white">Admin Panel</h1>
        <p class="text-slate-400 text-sm mt-1">Sure More</p>
      </div>

      <!-- Card -->
      <div class="bg-white rounded-2xl p-8 shadow-2xl">
        <h2 class="font-semibold text-gray-900 mb-5">Connexion administrateur</h2>
        <form @submit.prevent="handleLogin" class="space-y-4">
          <div class="space-y-1.5">
            <label class="block text-sm font-medium text-gray-700">Clé admin</label>
            <input
              v-model="key"
              type="password"
              class="input-field"
              placeholder="Entrez la clé secrète"
              required
              autofocus
            />
          </div>
          <p v-if="error" class="text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg px-3 py-2">
            {{ error }}
          </p>
          <button type="submit" :disabled="loading" class="btn-primary w-full flex items-center justify-center gap-2">
            <svg v-if="loading" class="animate-spin w-4 h-4" fill="none" viewBox="0 0 24 24">
              <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"/>
              <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z"/>
            </svg>
            Accéder au panel
          </button>
        </form>
      </div>

      <p class="text-center text-slate-500 text-xs mt-6">
        Accès réservé aux administrateurs Sure More
      </p>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAdminStore } from '@/stores/admin'

const admin   = useAdminStore()
const router  = useRouter()
const key     = ref('')
const loading = ref(false)
const error   = ref('')

async function handleLogin() {
  loading.value = true
  error.value   = ''
  const res = await admin.login(key.value.trim())
  if (res.success) {
    router.push({ name: 'admin-dashboard' })
  } else {
    error.value = res.message
  }
  loading.value = false
}
</script>
