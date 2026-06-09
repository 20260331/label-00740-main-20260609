<template>
  <el-container class="app-container">
    <!-- 侧边导航 -->
    <AppSidebar 
      :collapsed="sidebarCollapsed" 
      @toggle="sidebarCollapsed = !sidebarCollapsed" 
    />
    
    <!-- 主内容区 -->
    <el-main class="main-content">
      <router-view v-slot="{ Component }">
        <transition name="fade" mode="out-in">
          <component :is="Component" />
        </transition>
      </router-view>
    </el-main>
  </el-container>
</template>

<script setup>
import { ref } from 'vue'
import AppSidebar from './components/AppSidebar.vue'

const sidebarCollapsed = ref(false)
</script>

<style scoped>
.app-container {
  height: 100vh;
  overflow: hidden;
}

.main-content {
  background-color: var(--color-bg);
  padding: var(--spacing-lg) var(--spacing-xl);
  overflow-y: auto;
}

/* 页面切换动画 */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>
