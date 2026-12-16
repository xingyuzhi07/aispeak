<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import AppShell from './components/AppShell.vue'

const route = useRoute()
const bare = computed(() => Boolean(route.meta.bare))
const focused = computed(() => Boolean(route.meta.focused))
</script>

<template>
  <template v-if="route.matched.length">
    <Transition name="route" mode="out-in">
      <div v-if="bare || focused" :key="`bare-${route.path}`" class="route-view">
        <RouterView />
      </div>
      <AppShell v-else :key="`shell-${route.path}`">
        <RouterView />
      </AppShell>
    </Transition>
  </template>
</template>

<style scoped>
.route-view { min-height: 100vh; }
.route-enter-active, .route-leave-active { transition: opacity .3s cubic-bezier(.22,.61,.36,1), transform .3s cubic-bezier(.22,.61,.36,1); }
.route-enter-from { opacity: 0; transform: translateY(10px) scale(.995); }
.route-leave-to { opacity: 0; transform: translateY(-5px) scale(.998); }
@media (prefers-reduced-motion: reduce) { .route-enter-active, .route-leave-active { transition: none; } }
</style>
