<template>
  <div class="min-h-screen flex flex-col bg-gray-50">
    <PublicNavbar />
    <main class="flex-1">
      <RouterView />
    </main>
    <PublicFooter />
  </div>
</template>

<script setup>
import PublicNavbar from './PublicNavbar.vue'
import PublicFooter from './PublicFooter.vue'
import { RouterView } from 'vue-router'
</script>
