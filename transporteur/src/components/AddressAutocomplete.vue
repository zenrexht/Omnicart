<template>
  <div class="relative">
    <input
      ref="inputRef"
      :value="modelValue"
      @input="$emit('update:modelValue', $event.target.value)"
      type="text"
      :placeholder="placeholder"
      :required="required"
      autocomplete="off"
      class="input-field pr-8"
      :class="{ 'border-green-400 bg-green-50': confirmed }"
    />
    <!-- Confirmed indicator -->
    <div v-if="confirmed" class="absolute right-2.5 top-1/2 -translate-y-1/2 pointer-events-none">
      <svg class="w-4 h-4 text-green-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M5 13l4 4L19 7"/>
      </svg>
    </div>
    <!-- Loading indicator -->
    <div v-else-if="loading" class="absolute right-2.5 top-1/2 -translate-y-1/2 pointer-events-none">
      <svg class="w-4 h-4 text-gray-400 animate-spin" fill="none" viewBox="0 0 24 24">
        <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"/>
        <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z"/>
      </svg>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, watch } from 'vue'
import { loadGoogleMaps } from '@/composables/useMapsLoader'

const props = defineProps({
  modelValue: { type: String, default: '' },
  placeholder: { type: String, default: 'Entrez une adresse…' },
  required: { type: Boolean, default: false },
})

const emit = defineEmits(['update:modelValue', 'place-selected'])

const inputRef  = ref(null)
const confirmed = ref(false)
const loading   = ref(true)

let autocomplete = null
let listener     = null

onMounted(async () => {
  try {
    await loadGoogleMaps()
    loading.value = false

    autocomplete = new google.maps.places.Autocomplete(inputRef.value, {
      types: ['geocode', 'establishment'],
      fields: ['formatted_address', 'geometry', 'name'],
    })

    listener = autocomplete.addListener('place_changed', () => {
      const place = autocomplete.getPlace()
      if (!place.geometry?.location) return

      const address = place.formatted_address || place.name || ''
      const lat = place.geometry.location.lat()
      const lng = place.geometry.location.lng()

      confirmed.value = true
      emit('update:modelValue', address)
      emit('place-selected', { address, lat, lng })
    })
  } catch (e) {
    loading.value = false
    console.warn('Google Maps failed to load:', e)
  }
})

// Reset confirmation si l'utilisateur retape manuellement
watch(() => props.modelValue, (val) => {
  if (confirmed.value && val !== inputRef.value?.value) {
    confirmed.value = false
  }
})

onUnmounted(() => {
  if (listener && window.google?.maps) {
    google.maps.event.removeListener(listener)
  }
})
</script>
