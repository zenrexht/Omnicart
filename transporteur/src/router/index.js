import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore }  from '@/stores/auth'
import { useAdminStore } from '@/stores/admin'

import PublicLayout    from '@/components/PublicLayout.vue'
import DashboardLayout from '@/components/DashboardLayout.vue'
import AdminLayout     from '@/components/AdminLayout.vue'

const routes = [
  // ── Suivi public (sans auth) ──────────────────────────────────────────────
  {
    path: '/track/:code',
    name: 'track',
    component: () => import('@/views/public/TrackPage.vue'),
  },

  // ── Public ────────────────────────────────────────────────────────────────
  {
    path: '/',
    component: PublicLayout,
    children: [
      { path: '',         name: 'home',     component: () => import('@/views/public/HomePage.vue') },
      { path: 'contact',  name: 'contact',  component: () => import('@/views/public/ContactPage.vue') },
      { path: 'login',    name: 'login',    component: () => import('@/views/public/LoginPage.vue') },
      { path: 'register', name: 'register', component: () => import('@/views/public/RegisterPage.vue') },
    ]
  },

  // ── Dashboard livreur ─────────────────────────────────────────────────────
  {
    path: '/dashboard',
    component: DashboardLayout,
    meta: { requiresAuth: true },
    children: [
      { path: '',            name: 'dashboard',   component: () => import('@/views/dashboard/DashboardPage.vue') },
      { path: 'livraisons',  name: 'livraisons',  component: () => import('@/views/dashboard/MesLivraisonsPage.vue') },
      { path: 'parametres',  name: 'parametres',  component: () => import('@/views/dashboard/ParametresPage.vue') },
      { path: 'profil',      name: 'profil',      component: () => import('@/views/dashboard/ProfilPage.vue') },
      { path: 'integration', name: 'integration', meta: { requiresAdminRole: true }, component: () => import('@/views/dashboard/ApiIntegrationPage.vue') },
      { path: 'shipping',     name: 'shipping',     component: () => import('@/views/dashboard/CreateShippingPage.vue') },
      { path: 'facturation', name: 'facturation', component: () => import('@/views/dashboard/FacturationPage.vue') },
    ]
  },

  // ── Admin ─────────────────────────────────────────────────────────────────
  {
    path: '/admin/login',
    name: 'admin-login',
    component: () => import('@/views/admin/AdminLoginPage.vue'),
  },
  {
    path: '/admin',
    component: AdminLayout,
    meta: { requiresAdmin: true },
    children: [
      { path: '',           redirect: { name: 'admin-dashboard' } },
      { path: 'dashboard',  name: 'admin-dashboard',  component: () => import('@/views/admin/AdminDashboardPage.vue') },
      { path: 'livreurs',   name: 'admin-livreurs',   component: () => import('@/views/admin/AdminLivreursPage.vue') },
      { path: 'missions',   name: 'admin-missions',   component: () => import('@/views/admin/AdminMissionsPage.vue') },
      { path: 'companies',  name: 'admin-companies',  component: () => import('@/views/admin/AdminCompaniesPage.vue') },
    ]
  },

  { path: '/:pathMatch(.*)*', redirect: '/' }
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 })
})

router.beforeEach(async (to) => {
  const auth  = useAuthStore()
  const admin = useAdminStore()

  // Livreur auth
  if (to.meta.requiresAuth && !auth.isAuthenticated) {
    return { name: 'login' }
  }
  if ((to.name === 'login' || to.name === 'register') && auth.isAuthenticated) {
    return { name: 'dashboard' }
  }

  // Routes réservées aux admins (rôle 'admin' dans JWT)
  if (to.meta.requiresAdminRole) {
    if (!auth.isAuthenticated) return { name: 'login' }
    await auth.fetchMe()
    const roles = auth.user?.roles || []
    if (!roles.includes('admin')) return { name: 'dashboard' }
  }

  // Admin auth
  if (to.meta.requiresAdmin) {
    const ok = await admin.checkAuth()
    if (!ok) return { name: 'admin-login' }
  }
  if (to.name === 'admin-login' && admin.isAuthenticated) {
    return { name: 'admin-dashboard' }
  }
})

export default router
