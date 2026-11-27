<template>
  <div class="min-h-screen bg-gray-100 flex">
    <!-- Sidebar -->
    <aside :class="['fixed inset-y-0 left-0 z-40 w-64 bg-slate-900 text-white flex flex-col transition-transform duration-300',
      sidebarOpen ? 'translate-x-0' : '-translate-x-full md:translate-x-0']">
      <!-- Brand -->
      <div class="h-16 flex items-center gap-3 px-6 border-b border-slate-700">
        <div class="bg-red-600 w-8 h-8 rounded-lg flex items-center justify-center font-bold text-sm shrink-0">A</div>
        <div>
          <p class="font-semibold text-sm leading-tight">Admin Panel</p>
          <p class="text-xs text-slate-400">Sure More</p>
        </div>
      </div>

      <!-- Nav -->
      <nav class="flex-1 p-4 space-y-1 overflow-y-auto">
        <AdminLink to="/admin/dashboard"  :icon="LayoutDashboard" label="Tableau de bord" />
        <AdminLink to="/admin/livreurs"   :icon="Users"           label="Livreurs" :badge="pendingCount || null" />
        <AdminLink to="/admin/missions"   :icon="Truck"           label="Missions" />
        <AdminLink to="/admin/companies"  :icon="Building2"       label="Partenaires" />
      </nav>

      <!-- Logout -->
      <div class="p-4 border-t border-slate-700">
        <button @click="handleLogout"
          class="w-full flex items-center gap-2 text-sm text-slate-400 hover:text-white px-3 py-2 rounded-lg hover:bg-slate-800 transition">
          <LogOut class="w-4 h-4" /> Déconnexion
        </button>
      </div>
    </aside>

    <!-- Overlay mobile -->
    <div v-if="sidebarOpen" class="fixed inset-0 bg-black/50 z-30 md:hidden" @click="sidebarOpen = false" />

    <!-- Main -->
    <div class="flex-1 md:ml-64 flex flex-col min-h-screen">
      <header class="h-16 bg-white border-b border-gray-200 flex items-center gap-4 px-6 sticky top-0 z-20">
        <button @click="sidebarOpen = !sidebarOpen" class="md:hidden text-gray-500">
          <Menu class="w-5 h-5" />
        </button>
        <h1 class="font-semibold text-gray-900 flex-1">{{ pageTitle }}</h1>
        <span class="text-xs bg-red-100 text-red-700 font-semibold px-2.5 py-1 rounded-full">Admin</span>
      </header>
      <main class="flex-1 p-6">
        <RouterView />
      </main>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { RouterView, useRoute, useRouter } from 'vue-router'
import { LayoutDashboard, Users, Truck, Building2, LogOut, Menu } from 'lucide-vue-next'
import { useAdminStore } from '@/stores/admin'

const admin  = useAdminStore()
const route  = useRouter()
const r      = useRoute()
const sidebarOpen  = ref(false)
const pendingCount = ref(0)

const titles = {
  'admin-dashboard':  'Tableau de bord',
  'admin-livreurs':   'Gestion des livreurs',
  'admin-missions':   'Gestion des missions',
  'admin-companies':  'Partenaires API',
}
const pageTitle = computed(() => titles[r.name] || 'Admin')

async function handleLogout() {
  admin.logout()
  route.push({ name: 'admin-login' })
}

onMounted(async () => {
  try {
    const res = await admin.api().get('/api/admin/stats')
    pendingCount.value = res.data.pending_livreurs || 0
  } catch {}
})
</script>

<script>
import { RouterLink, useLink } from 'vue-router'
import { computed } from 'vue'

export default {
  components: {
    AdminLink: {
      props: ['to', 'icon', 'label', 'badge'],
      setup(props) {
        const { isActive } = useLink({ to: props.to })
        return { isActive }
      },
      template: `
        <RouterLink :to="to" class="flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm transition relative"
          :class="isActive ? 'bg-slate-700 text-white font-semibold' : 'text-slate-300 hover:bg-slate-800 hover:text-white'">
          <component :is="icon" class="w-4 h-4 shrink-0" />
          <span class="flex-1">{{ label }}</span>
          <span v-if="badge" class="bg-amber-500 text-white text-xs font-bold px-1.5 py-0.5 rounded-full min-w-[20px] text-center">{{ badge }}</span>
        </RouterLink>`
    }
  }
}
</script>
