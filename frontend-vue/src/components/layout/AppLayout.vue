<template>
  <div class="app-layout">
    <AppSidebar />
    <div class="main-wrapper">
      <router-view v-slot="{ Component }">
        <transition name="fade-slide" mode="out-in">
          <component :is="Component" />
        </transition>
      </router-view>
    </div>
  </div>
</template>

<script setup lang="ts">
import AppSidebar from './AppSidebar.vue'
</script>

<style scoped>
.app-layout {
  display: flex;
  min-height: 100vh;
  background-color: var(--app-bg, #f1f5f9);
}

.main-wrapper {
  margin-left: 230px;
  flex: 1;
  padding: 28px 32px;
  min-width: 0;
}
</style>
