<template>
  <div class="overview-page">
    <div class="page-header">
      <h1 class="page-title">
        <el-icon><DataAnalysis /></el-icon>
        数据概览
      </h1>
      <el-button type="primary" @click="fetchOverview" :loading="loading">
        <el-icon><Refresh /></el-icon>
        刷新数据
      </el-button>
    </div>

    <!-- 统计卡片 -->
    <div class="stat-cards">
      <StatCard
        label="已导入股票"
        :value="overview.stockCount"
        unit="只"
        :icon="Coin"
        color="var(--color-primary)"
      />
      <StatCard
        label="日期范围"
        :value="dateRangeText"
        :icon="Calendar"
        color="var(--color-info)"
      />
      <StatCard
        label="总记录数"
        :value="formatNumber(overview.totalRecords)"
        unit="条"
        :icon="Document"
        color="var(--color-success)"
      />
      <StatCard
        label="今日导入"
        :value="todayImportCount"
        unit="条"
        :icon="Upload"
        color="var(--color-gold)"
      />
    </div>

    <!-- 最近导入记录 -->
    <div class="card mt-lg">
      <div class="card-header flex-between">
        <span class="card-title">最近导入记录</span>
        <el-button text type="primary" @click="$router.push('/data-import')">
          查看全部 <el-icon><ArrowRight /></el-icon>
        </el-button>
      </div>
      
      <el-table 
        :data="overview.recentImports" 
        style="width: 100%"
        :header-cell-style="{ background: '#f5f7fa', color: '#606266' }"
        v-loading="loading"
      >
        <el-table-column prop="created_at" label="时间" width="180">
          <template #default="{ row }">
            {{ formatTime(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column prop="stock_code" label="股票代码" width="180" />
        <el-table-column prop="import_type" label="导入方式" width="100">
          <template #default="{ row }">
            <el-tag :type="row.import_type === 'api' ? 'primary' : 'success'" size="small">
              {{ row.import_type === 'api' ? 'API' : 'Excel' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="record_count" label="记录数" width="100">
          <template #default="{ row }">
            <span class="number">{{ row.record_count?.toLocaleString() }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态">
          <template #default="{ row }">
            <el-tag :type="row.status === 'success' ? 'success' : 'danger'" size="small">
              {{ row.status === 'success' ? '成功' : '失败' }}
            </el-tag>
          </template>
        </el-table-column>
      </el-table>
      
      <el-empty v-if="!loading && overview.recentImports.length === 0" description="暂无导入记录，点击下方按钮开始导入数据" />
    </div>

    <!-- 快速入口 -->
    <div class="quick-actions mt-lg">
      <div class="card-title mb-md">快速入口</div>
      <div class="action-buttons">
        <div class="action-card" @click="$router.push('/data-import')">
          <el-icon class="action-icon" :style="{ color: 'var(--color-primary)' }"><Download /></el-icon>
          <div class="action-label">API数据获取</div>
          <div class="action-desc">从 AKShare 获取实时分时数据</div>
        </div>
        <div class="action-card" @click="$router.push('/data-import')">
          <el-icon class="action-icon" :style="{ color: 'var(--color-success)' }"><Upload /></el-icon>
          <div class="action-label">Excel数据导入</div>
          <div class="action-desc">上传 Excel 文件批量导入</div>
        </div>
        <div class="action-card" @click="$router.push('/analysis')">
          <el-icon class="action-icon" :style="{ color: 'var(--color-info)' }"><TrendCharts /></el-icon>
          <div class="action-label">时段分析</div>
          <div class="action-desc">分析 240 分钟最佳买入时段</div>
        </div>
        <div class="action-card" @click="$router.push('/backtest')">
          <el-icon class="action-icon" :style="{ color: 'var(--color-gold)' }"><RefreshRight /></el-icon>
          <div class="action-label">复盘验证</div>
          <div class="action-desc">回测策略收益表现</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { 
  DataAnalysis, Coin, Calendar, Document, Upload, Download,
  TrendCharts, RefreshRight, ArrowRight, Refresh
} from '@element-plus/icons-vue'
import StatCard from '../components/StatCard.vue'
import { dataApi } from '../api'

const loading = ref(false)
const overview = ref({
  stockCount: 0,
  totalRecords: 0,
  dateRange: { start: null, end: null },
  recentImports: []
})

const dateRangeText = computed(() => {
  const { start, end } = overview.value.dateRange
  if (!start || !end) return '暂无数据'
  return `${start.slice(5)} ~ ${end.slice(5)}`
})

const todayImportCount = computed(() => {
  const today = new Date().toISOString().split('T')[0]
  return overview.value.recentImports
    .filter(r => r.created_at?.startsWith(today))
    .reduce((sum, r) => sum + (r.record_count || 0), 0)
})

const formatNumber = (num) => {
  if (!num) return 0
  if (num >= 10000) {
    return (num / 10000).toFixed(1) + '万'
  }
  return num.toLocaleString()
}

const formatTime = (dateStr) => {
  if (!dateStr) return '-'
  const date = new Date(dateStr)
  return date.toLocaleString('zh-CN', {
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}

const fetchOverview = async () => {
  loading.value = true
  try {
    const data = await dataApi.getOverview()
    overview.value = {
      stockCount: data.stock_count,
      totalRecords: data.total_records,
      dateRange: data.date_range,
      recentImports: data.recent_imports || []
    }
  } catch (error) {
    console.error('获取概览失败:', error)
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  fetchOverview()
})
</script>

<style scoped>
.overview-page {
  width: 100%;
}

.stat-cards {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: var(--spacing-lg);
}

@media (max-width: 1200px) {
  .stat-cards {
    grid-template-columns: repeat(2, 1fr);
  }
}

.card-header {
  margin-bottom: var(--spacing-md);
}

.card-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--color-text-primary);
}

.action-buttons {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: var(--spacing-md);
}

.action-card {
  background: var(--color-surface);
  border-radius: var(--radius-lg);
  padding: var(--spacing-lg);
  cursor: pointer;
  transition: all 0.3s ease;
  border: 1px solid var(--color-border);
}

.action-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 24px rgba(26, 35, 126, 0.12);
  border-color: var(--color-primary);
}

.action-icon {
  font-size: 32px;
  margin-bottom: var(--spacing-sm);
}

.action-label {
  font-size: 16px;
  font-weight: 600;
  color: var(--color-text-primary);
  margin-bottom: var(--spacing-xs);
}

.action-desc {
  font-size: 12px;
  color: var(--color-text-secondary);
}
</style>
