import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import axios from 'axios'

const KEY_STORAGE = 'admin_key'

export const useAdminStore = defineStore('admin', () => {
  const adminKey  = ref(localStorage.getItem(KEY_STORAGE) || null)
  const verified  = ref(false)

  const isAuthenticated = computed(() => !!adminKey.value && verified.value)

  // Instance axios avec X-Admin-Key
  function api() {
    return axios.create({
      headers: { 'X-Admin-Key': adminKey.value || '' }
    })
  }

  async function login(key) {
    try {
      await axios.get('/api/admin/stats', { headers: { 'X-Admin-Key': key } })
      adminKey.value = key
      verified.value = true
      localStorage.setItem(KEY_STORAGE, key)
      return { success: true }
    } catch {
      return { success: false, message: 'Clé admin invalide' }
    }
  }

  async function checkAuth() {
    if (!adminKey.value) return false
    try {
      await api().get('/api/admin/stats')
      verified.value = true
      return true
    } catch {
      logout()
      return false
    }
  }

  function logout() {
    adminKey.value = null
    verified.value = false
    localStorage.removeItem(KEY_STORAGE)
  }

  return { adminKey, verified, isAuthenticated, api, login, checkAuth, logout }
})
