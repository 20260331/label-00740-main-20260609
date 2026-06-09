<template>
  <el-aside :width="collapsed ? '64px' : '220px'" class="app-sidebar">
    <!-- Logo -->
    <div class="sidebar-logo" @click="$emit('toggle')">
      <el-icon :size="28"><TrendCharts /></el-icon>
      <span v-show="!collapsed" class="logo-text">模拟交易分析</span>
      <el-icon v-show="!collapsed" class="collapse-icon"><DArrowLeft /></el-icon>
    </div>
    
    <!-- 导航菜单 -->
    <el-menu
      :default-active="currentPath"
      :collapse="collapsed"
      :collapse-transition="false"
      router
      class="sidebar-menu"
    >
      <el-menu-item index="/overview">
        <el-icon><DataAnalysis /></el-icon>
        <template #title>数据概览</template>
      </el-menu-item>
      
      <el-menu-item index="/data-import">
        <el-icon><Download /></el-icon>
        <template #title>数据获取</template>
      </el-menu-item>
      
      <el-menu-item index="/analysis">
        <el-icon><TrendCharts /></el-icon>
        <template #title>时段分析</template>
      </el-menu-item>
      
      <el-menu-item index="/backtest">
        <el-icon><RefreshRight /></el-icon>
        <template #title>复盘验证</template>
      </el-menu-item>
    </el-menu>
    
    <!-- 底部状态 -->
    <div class="sidebar-footer">
      <div class="status-dot"></div>
      <span v-show="!collapsed">系统正常</span>
    </div>
  </el-aside>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { 
  DataAnalysis, 
  Download, 
  TrendCharts, 
  RefreshRight,
  DArrowLeft
} from '@element-plus/icons-vue'

const props = defineProps({
  collapsed: Boolean
})

defineEmits(['toggle'])

const route = useRoute()

const currentPath = computed(() => route.path)
</script>

<style scoped>
.app-sidebar {
  background: var(--color-primary);
  display: flex;
  flex-direction: column;
  transition: width 0.3s ease;
  overflow: hidden;
}

.sidebar-logo {
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: var(--spacing-sm);
  color: #ffffff;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
  cursor: pointer;
  transition: background 0.2s;
}

.sidebar-logo:hover {
  background: rgba(255, 255, 255, 0.05);
}

.collapse-icon {
  margin-left: auto;
  margin-right: 4px;
  font-size: 14px;
  opacity: 0.6;
  transition: transform 0.3s;
}

.sidebar-logo:hover .collapse-icon {
  opacity: 1;
}

.logo-text {
  font-size: 16px;
  font-weight: 600;
  white-space: nowrap;
}

.sidebar-menu {
  flex: 1;
  border-right: none;
  background: transparent;
}

.sidebar-menu:not(.el-menu--collapse) {
  width: 100%;
}

/* 菜单项样式 */
:deep(.el-menu-item) {
  color: rgba(255, 255, 255, 0.85);
  height: 50px;
  line-height: 50px;
  margin: 4px 8px;
  border-radius: var(--radius-md);
}

:deep(.el-menu-item:hover) {
  background: rgba(255, 255, 255, 0.1);
  color: #ffffff;
}

:deep(.el-menu-item.is-active) {
  background: rgba(255, 255, 255, 0.15);
  color: #ffffff;
  border-left: 3px solid var(--color-gold);
}

:deep(.el-menu-item .el-icon) {
  color: inherit;
  font-size: 18px;
}

/* 收起状态 */
:deep(.el-menu--collapse .el-menu-item) {
  margin: 4px;
  padding: 0 !important;
  justify-content: center;
}

.sidebar-footer {
  padding: var(--spacing-md);
  display: flex;
  align-items: center;
  justify-content: center;
  gap: var(--spacing-xs);
  color: rgba(255, 255, 255, 0.6);
  font-size: 12px;
  border-top: 1px solid rgba(255, 255, 255, 0.1);
}

.status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--color-success);
  box-shadow: 0 0 6px var(--color-success);
}
</style>
