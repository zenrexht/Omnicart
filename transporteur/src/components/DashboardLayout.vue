<template>
  <div class="min-h-screen bg-gray-50 flex">
    <!-- Sidebar -->
    <aside
      :class="['fixed inset-y-0 left-0 z-40 w-64 bg-gray-900 text-white flex flex-col transition-transform duration-300',
               sidebarOpen ? 'translate-x-0' : '-translate-x-full md:translate-x-0']"
    >
      <!-- Brand -->
      <div class="h-16 flex items-center gap-3 px-6 border-b border-gray-700">
        <div class="bg-primary-600 w-8 h-8 rounded-lg flex items-center justify-center font-bold text-sm shrink-0">T</div>
        <span class="font-semibold text-lg">Sure More</span>
      </div>

      <!-- Navigation -->
      <nav class="flex-1 p-4 space-y-1 overflow-y-auto">
        <SidebarLink to="/dashboard"             :icon="LayoutDashboard" label="Tableau de bord" />
        <SidebarLink to="/dashboard/livraisons"  :icon="Truck"           label="Mes livraisons" />
        <SidebarLink to="/dashboard/parametres"  :icon="Settings"        label="Paramètres" />
        <SidebarLink to="/dashboard/profil"      :icon="UserCircle"      label="Mon profil" />
        <SidebarLink v-if="isAdmin" to="/dashboard/integration"  :icon="KeyRound" label="API & Intégration" />
        <SidebarLink v-if="isAdmin" to="/dashboard/facturation" :icon="Receipt"   label="Facturation" />
        <SidebarLink to="/dashboard/shipping"    :icon="PackageOpen"     label="Service Client" />
      </nav>

      <!-- User & logout -->
      <div class="p-4 border-t border-gray-700">
        <div class="flex items-center gap-3 mb-3">
          <div class="bg-primary-600 w-9 h-9 rounded-full flex items-center justify-center font-bold text-sm shrink-0">
            {{ initials }}
          </div>
          <div class="min-w-0">
            <p class="text-sm font-medium truncate">{{ auth.user?.first_name }} {{ auth.user?.last_name }}</p>
            <p class="text-xs text-gray-400 truncate">{{ auth.user?.email }}</p>
          </div>
        </div>
        <button @click="handleLogout" class="w-full flex items-center gap-2 text-sm text-gray-400 hover:text-white transition px-3 py-2 rounded-lg hover:bg-gray-800">
          <LogOut class="h-4 w-4" /> Se déconnecter
        </button>
      </div>
    </aside>

    <!-- Overlay mobile -->
    <div v-if="sidebarOpen" class="fixed inset-0 bg-black/50 z-30 md:hidden" @click="sidebarOpen = false" />

    <!-- Main -->
    <div class="flex-1 md:ml-64 flex flex-col min-h-screen">
      <!-- Top bar -->
      <header class="h-16 bg-white border-b border-gray-200 flex items-center gap-4 px-6 sticky top-0 z-20">
        <button @click="sidebarOpen = !sidebarOpen" class="md:hidden text-gray-500 hover:text-gray-900">
          <Menu class="h-5 w-5" />
        </button>
        <h1 class="font-semibold text-gray-900 text-lg flex-1">{{ pageTitle }}</h1>
        <div class="flex items-center gap-2 text-sm text-gray-500">
          <div :class="['w-2 h-2 rounded-full', auth.user?.is_online ? 'bg-green-500' : 'bg-gray-300']"></div>
          {{ auth.user?.is_online ? 'En ligne' : 'Hors ligne' }}
        </div>
      </header>

      <main class="flex-1 p-6">
        <RouterView />
      </main>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { RouterView, RouterLink, useRoute, useRouter } from 'vue-router'
import { LayoutDashboard, Truck, Settings, UserCircle, LogOut, Menu, KeyRound, PackageOpen, Receipt } from 'lucide-vue-next'
import { useAuthStore } from '@/stores/auth'
import SidebarLink from './SidebarLink.vue'

const auth   = useAuthStore()
const router = useRouter()
const route  = useRoute()
const sidebarOpen = ref(false)

const isAdmin = computed(() => (auth.user?.roles || []).includes('admin'))

const initials = computed(() => {
  const f = auth.user?.first_name?.[0] || ''
  const l = auth.user?.last_name?.[0]  || ''
  return (f + l).toUpperCase() || 'T'
})

const titles = {
  dashboard:   'Tableau de bord',
  livraisons:  'Mes livraisons',
  parametres:  'Paramètres',
  profil:      'Mon profil',
  integration:  'API & Intégration',
  shipping:     'Service Client — Expédition',
  facturation:  'Facturation & Revenus',
}
const pageTitle = computed(() => titles[route.name] || 'Sure More')

async function handleLogout() {
  auth.logout()
  router.push({ name: 'login' })
}
</script>
