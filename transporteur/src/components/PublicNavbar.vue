<template>
  <header class="bg-white border-b border-gray-200 sticky top-0 z-50">
    <div class="max-w-6xl mx-auto px-6 h-16 flex items-center justify-between">
      <!-- Logo -->
      <RouterLink to="/" class="flex items-center gap-2">
        <div class="bg-primary-600 text-white w-8 h-8 rounded-lg flex items-center justify-center font-bold text-sm">T</div>
        <span class="font-semibold text-gray-900 text-lg">Sure More</span>
      </RouterLink>

      <!-- Nav links -->
      <nav class="hidden md:flex items-center gap-6 text-sm text-gray-600 font-medium">
        <RouterLink to="/"        class="hover:text-primary-600 transition" active-class="text-primary-600">Accueil</RouterLink>
        <RouterLink to="/contact" class="hover:text-primary-600 transition" active-class="text-primary-600">Contact</RouterLink>
      </nav>

      <!-- Auth buttons -->
      <div class="flex items-center gap-3">
        <RouterLink to="/login"    class="text-sm font-medium text-gray-700 hover:text-primary-600 transition">Connexion</RouterLink>
        <RouterLink to="/register" class="btn-primary text-sm py-2 px-4">S'inscrire</RouterLink>
      </div>
    </div>
  </header>
</template>

<script setup>
import { RouterLink } from 'vue-router'
</script>
