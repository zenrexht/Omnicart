<template>
  <footer class="bg-gray-900 text-gray-400 py-10 mt-auto">
    <div class="max-w-6xl mx-auto px-6 flex flex-col md:flex-row items-center justify-between gap-4 text-sm">
      <div class="flex items-center gap-2">
        <div class="bg-primary-600 text-white w-6 h-6 rounded flex items-center justify-center font-bold text-xs">T</div>
        <span class="text-white font-medium">Sure More</span>
        <span class="text-gray-500">— Powered by BuyMoreEasy</span>
      </div>
      <div class="flex gap-6">
        <RouterLink to="/"        class="hover:text-white transition">Accueil</RouterLink>
        <RouterLink to="/contact" class="hover:text-white transition">Contact</RouterLink>
        <RouterLink to="/login"   class="hover:text-white transition">Connexion</RouterLink>
      </div>
      <p>&copy; {{ year }} BuyMoreEasy. Tous droits réservés.</p>
    </div>
  </footer>
</template>

<script setup>
import { RouterLink } from 'vue-router'
const year = new Date().getFullYear()
</script>
