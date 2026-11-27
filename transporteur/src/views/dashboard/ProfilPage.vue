<template>
  <div class="space-y-6 max-w-2xl">
    <!-- Avatar section -->
    <div class="card flex items-center gap-6">
      <div class="relative shrink-0">
        <img v-if="auth.user?.avatar_url" :src="auth.user.avatar_url" class="w-20 h-20 rounded-full object-cover" />
        <div v-else class="bg-primary-600 w-20 h-20 rounded-full flex items-center justify-center text-white text-3xl font-bold">
          {{ initials }}
        </div>
        <label class="absolute bottom-0 right-0 bg-white border border-gray-200 rounded-full p-1 cursor-pointer shadow-sm hover:bg-gray-50">
          <span class="text-xs">📷</span>
          <input type="file" accept="image/*" class="sr-only" @change="uploadAvatar" />
        </label>
      </div>
      <div class="flex-1">
        <h2 class="text-xl font-bold text-gray-900">{{ auth.user?.first_name }} {{ auth.user?.last_name }}</h2>
        <p class="text-gray-500 text-sm">{{ auth.user?.email }}</p>
        <div class="flex items-center gap-3 mt-2">
          <span :class="['text-xs font-medium px-2.5 py-0.5 rounded-full', auth.user?.status === 'active' ? 'bg-green-100 text-green-700' : 'bg-yellow-100 text-yellow-700']">
            {{ auth.user?.status === 'active' ? '✅ Compte actif' : '⏳ En attente' }}
          </span>
        </div>
      </div>
    </div>

    <!-- Form -->
    <div class="card space-y-4">
      <h3 class="font-semibold text-gray-900">Informations personnelles</h3>
      <div v-if="profileError" class="bg-red-50 text-red-700 text-sm px-4 py-3 rounded-lg">{{ profileError }}</div>
      <div class="grid grid-cols-2 gap-4">
        <div>
          <label class="block text-sm font-medium text-gray-700 mb-1.5">Prénom</label>
          <input v-model="form.first_name" type="text" class="input-field" />
        </div>
        <div>
          <label class="block text-sm font-medium text-gray-700 mb-1.5">Nom</label>
          <input v-model="form.last_name" type="text" class="input-field" />
        </div>
      </div>
      <div>
        <label class="block text-sm font-medium text-gray-700 mb-1.5">Téléphone</label>
        <input v-model="form.phone" type="tel" class="input-field" placeholder="+509 3000 0000" />
      </div>
      <div>
        <label class="block text-sm font-medium text-gray-700 mb-1.5">Nom de l'entreprise</label>
        <input v-model="form.company_name" type="text" class="input-field" placeholder="Optionnel" />
      </div>
      <div>
        <label class="block text-sm font-medium text-gray-700 mb-1.5">Zone de couverture</label>
        <input v-model="form.coverage_zone" type="text" class="input-field" placeholder="Ex: Port-au-Prince, Pétion-Ville" />
      </div>
      <button @click="saveProfile" :disabled="savingProfile" class="btn-primary">
        {{ savingProfile ? 'Enregistrement...' : 'Enregistrer les modifications' }}
      </button>
    </div>

    <!-- Change password -->
    <div class="card space-y-4">
      <h3 class="font-semibold text-gray-900">Changer le mot de passe</h3>
      <div v-if="pwdError" class="bg-red-50 text-red-700 text-sm px-4 py-3 rounded-lg">{{ pwdError }}</div>
      <div>
        <label class="block text-sm font-medium text-gray-700 mb-1.5">Mot de passe actuel</label>
        <input v-model="pwd.current" type="password" class="input-field" placeholder="••••••••" />
      </div>
      <div>
        <label class="block text-sm font-medium text-gray-700 mb-1.5">Nouveau mot de passe</label>
        <input v-model="pwd.new" type="password" class="input-field" placeholder="••••••••" />
      </div>
      <div>
        <label class="block text-sm font-medium text-gray-700 mb-1.5">Confirmer le nouveau mot de passe</label>
        <input v-model="pwd.confirm" type="password" class="input-field" />
      </div>
      <button @click="changePassword" :disabled="savingPwd" class="btn-outline">
        {{ savingPwd ? 'Enregistrement...' : 'Changer le mot de passe' }}
      </button>
    </div>

    <div v-if="saved" class="fixed bottom-6 right-6 bg-green-600 text-white px-5 py-3 rounded-xl shadow-lg text-sm font-medium">
      ✅ {{ savedMsg }}
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import axios from 'axios'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const saved       = ref(false)
const savedMsg    = ref('Profil mis à jour')
const savingProfile = ref(false)
const savingPwd     = ref(false)
const profileError  = ref('')
const pwdError      = ref('')

const initials = computed(() => {
  const f = auth.user?.first_name?.[0] || ''
  const l = auth.user?.last_name?.[0]  || ''
  return (f + l).toUpperCase() || 'T'
})

const form = ref({
  first_name:    auth.user?.first_name    || '',
  last_name:     auth.user?.last_name     || '',
  phone:         auth.user?.phone         || '',
  company_name:  auth.user?.company_name  || '',
  coverage_zone: auth.user?.coverage_zone || '',
})

const pwd = ref({ current: '', new: '', confirm: '' })

function showSaved(msg = 'Modifications enregistrées') {
  savedMsg.value = msg
  saved.value = true
  setTimeout(() => { saved.value = false }, 2500)
}

async function saveProfile() {
  profileError.value = ''
  savingProfile.value = true
  try {
    const res = await axios.patch('/api/profile', {
      first_name:    form.value.first_name,
      last_name:     form.value.last_name,
      phone:         form.value.phone,
      company_name:  form.value.company_name,
      coverage_zone: form.value.coverage_zone,
    })
    if (auth.user) Object.assign(auth.user, res.data)
    showSaved('Profil mis à jour')
  } catch (e) {
    profileError.value = e.response?.data?.detail || 'Erreur lors de la sauvegarde'
  } finally {
    savingProfile.value = false
  }
}

async function changePassword() {
  pwdError.value = ''
  if (pwd.value.new !== pwd.value.confirm) {
    pwdError.value = 'Les mots de passe ne correspondent pas.'
    return
  }
  if (pwd.value.new.length < 6) {
    pwdError.value = 'Le nouveau mot de passe doit faire au moins 6 caractères.'
    return
  }
  savingPwd.value = true
  try {
    await axios.post('/api/profile/password', {
      current_password: pwd.value.current,
      new_password:     pwd.value.new,
    })
    pwd.value = { current: '', new: '', confirm: '' }
    showSaved('Mot de passe mis à jour')
  } catch (e) {
    pwdError.value = e.response?.data?.detail || 'Erreur lors du changement de mot de passe'
  } finally {
    savingPwd.value = false
  }
}

async function uploadAvatar(event) {
  const file = event.target.files[0]
  if (!file) return
  const formData = new FormData()
  formData.append('file', file)
  try {
    const res = await axios.post('/api/profile/avatar', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
    if (auth.user) auth.user.avatar_url = res.data.avatar_url
    showSaved('Avatar mis à jour')
  } catch (e) {
    profileError.value = e.response?.data?.detail || 'Erreur upload avatar'
  }
}
</script>
