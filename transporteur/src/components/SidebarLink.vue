<template>
  <RouterLink
    :to="to"
    :class="[
      'flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors',
      isActive
        ? 'bg-primary-600 text-white'
        : 'text-gray-400 hover:text-white hover:bg-gray-800'
    ]"
  >
    <component :is="icon" class="h-4 w-4 shrink-0" />
    {{ label }}
  </RouterLink>
</template>

<script setup>
import { computed } from 'vue'
import { RouterLink, useRoute } from 'vue-router'

const props = defineProps({
  to:    { type: String, required: true },
  icon:  { required: true },
  label: { type: String, required: true }
})

const route = useRoute()
const isActive = computed(() => route.path === props.to)
</script>
