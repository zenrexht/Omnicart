import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import axios from 'axios'

const TOKEN_KEY = 'transporteur_token'
const API = (import.meta.env.VITE_BACKEND_URL || '') + '/api'

export const useAuthStore = defineStore('auth', () => {
  const token = ref(localStorage.getItem(TOKEN_KEY) || null)
  const user  = ref(null)
  const loading = ref(false)

  const isAuthenticated = computed(() => !!token.value)

  // Restaurer le header axios si un token existe déjà (après refresh de page)
  if (token.value) {
    axios.defaults.headers.common['Authorization'] = `Bearer ${token.value}`
  }

  function setToken(t) {
    token.value = t
    if (t) {
      localStorage.setItem(TOKEN_KEY, t)
      axios.defaults.headers.common['Authorization'] = `Bearer ${t}`
    } else {
      localStorage.removeItem(TOKEN_KEY)
      delete axios.defaults.headers.common['Authorization']
    }
  }

  async function fetchMe() {
    if (!token.value) return
    axios.defaults.headers.common['Authorization'] = `Bearer ${token.value}`
    try {
      const res = await axios.get(`${API}/auth/me`)
      user.value = res.data
    } catch {
      setToken(null)
      user.value = null
    }
  }

  async function login(email, password) {
    loading.value = true
    try {
      const res = await axios.post(`${API}/auth/login`, { email, password })
      setToken(res.data.access_token)
      user.value = res.data.user
      return { success: true }
    } catch (e) {
      return { success: false, message: e.response?.data?.detail || 'Identifiants incorrects' }
    } finally {
      loading.value = false
    }
  }

  async function register(data) {
    loading.value = true
    try {
      const res = await axios.post(`${API}/auth/register`, data)
      setToken(res.data.access_token)
      user.value = res.data.user
      return { success: true }
    } catch (e) {
      return { success: false, message: e.response?.data?.detail || "Erreur lors de l'inscription" }
    } finally {
      loading.value = false
    }
  }

  function logout() {
    setToken(null)
    user.value = null
  }

  return { token, user, loading, isAuthenticated, login, register, logout, fetchMe }
})
