<template>
  <div class="stat-card" :style="{ borderLeftColor: color }">
    <div class="stat-header">
      <el-icon :size="16" :style="{ color }">
        <component :is="icon" />
      </el-icon>
      <span class="stat-label">{{ label }}</span>
    </div>
    <div class="stat-value number">
      {{ formattedValue }}
      <span v-if="unit" class="stat-unit">{{ unit }}</span>
    </div>
    <div v-if="change !== undefined" class="stat-change" :class="changeClass">
      <el-icon v-if="change > 0"><Top /></el-icon>
      <el-icon v-else-if="change < 0"><Bottom /></el-icon>
      <span>{{ changeText }}</span>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { Top, Bottom } from '@element-plus/icons-vue'

const props = defineProps({
  label: { type: String, required: true },
  value: { type: [Number, String], default: 0 },
  unit: { type: String, default: '' },
  icon: { type: [String, Object], required: true },
  color: { type: String, default: 'var(--color-primary)' },
  change: { type: Number, default: undefined },
  changeLabel: { type: String, default: '较昨日' }
})

const formattedValue = computed(() => {
  if (typeof props.value === 'number') {
    return props.value.toLocaleString()
  }
  return props.value
})

const changeClass = computed(() => {
  if (props.change > 0) return 'profit'
  if (props.change < 0) return 'loss'
  return ''
})

const changeText = computed(() => {
  if (props.change === undefined) return ''
  const prefix = props.change > 0 ? '+' : ''
  return `${props.changeLabel} ${prefix}${props.change}`
})
</script>

<style scoped>
.stat-card {
  background: linear-gradient(135deg, #ffffff 0%, #f8f9fc 100%);
  border-radius: var(--radius-lg);
  padding: var(--spacing-lg);
  border-left: 4px solid var(--color-primary);
  box-shadow: var(--shadow-card);
  min-width: 200px;
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.stat-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.12);
}

.stat-header {
  display: flex;
  align-items: center;
  gap: var(--spacing-xs);
  margin-bottom: var(--spacing-md);
}

.stat-label {
  font-size: 12px;
  color: var(--color-text-secondary);
}

.stat-value {
  font-size: 28px;
  font-weight: 600;
  color: var(--color-text-primary);
  line-height: 1.2;
}

.stat-unit {
  font-size: 14px;
  font-weight: 400;
  color: var(--color-text-secondary);
  margin-left: 4px;
}

.stat-change {
  display: flex;
  align-items: center;
  gap: 2px;
  margin-top: var(--spacing-sm);
  font-size: 12px;
  color: var(--color-text-secondary);
}

.stat-change.profit {
  color: var(--color-success);
}

.stat-change.loss {
  color: var(--color-danger);
}
</style>
