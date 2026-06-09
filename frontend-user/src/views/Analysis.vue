<template>
  <div class="analysis-page">
    <div class="page-header">
      <h1 class="page-title">
        <el-icon><TrendCharts /></el-icon>
        时段分析
      </h1>
      <el-button type="primary" :icon="Download" @click="handleExport" :disabled="!hasData">
        导出 CSV
      </el-button>
    </div>

    <!-- 筛选条件 -->
    <div class="card filter-card">
      <el-form :model="filterForm" inline>
        <el-form-item label="股票">
          <el-select
            v-model="filterForm.stockCodes"
            multiple
            collapse-tags
            :max-collapse-tags="3"
            placeholder="全部股票（可多选）"
            style="width: 280px"
            filterable
            clearable
            no-match-text="无匹配股票"
            no-data-text="暂无股票数据"
            :loading="stockLoading"
          >
            <el-option
              v-for="stock in stockList"
              :key="stock.stock_code"
              :label="`${stock.stock_code} ${stock.stock_name || ''}`"
              :value="stock.stock_code"
            />
          </el-select>
        </el-form-item>
        
        <el-form-item label="日期范围">
          <el-date-picker
            v-model="filterForm.dateRange"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            value-format="YYYY-MM-DD"
          />
        </el-form-item>
        
        <el-form-item label="持仓时长">
          <el-tooltip 
            placement="top"
          >
            <template #content>
              <div style="max-width: 280px">
                <p style="margin: 0 0 8px 0"><strong>策略逻辑</strong></p>
                <p style="margin: 0 0 4px 0">• 第 N 分钟买入，第 N+持仓时长 分钟卖出</p>
                <p style="margin: 0 0 4px 0">• 例如：持仓 4 分钟，第 1 分钟买入则第 5 分钟卖出</p>
                <p style="margin: 8px 0 0 0; color: #E6A23C"><strong>注意</strong>：尾盘时段（第 {{ 240 - filterForm.holdMinutes + 1 }}~240 分钟）因卖出时间超出当日交易时段，不参与分析统计</p>
              </div>
            </template>
            <el-input-number 
              v-model="filterForm.holdMinutes" 
              :min="1" 
              :max="10" 
              controls-position="right"
            />
          </el-tooltip>
          <span class="unit-text">分钟</span>
          <span class="hint-text">（有效分析范围: 1~{{ 240 - filterForm.holdMinutes }} 分钟）</span>
        </el-form-item>
        
        <el-form-item>
          <el-button type="primary" :loading="loading" @click="handleAnalysis">
            <el-icon><Search /></el-icon>
            开始分析
          </el-button>
          <el-button @click="resetFilter">重置</el-button>
        </el-form-item>
      </el-form>
    </div>

    <!-- 汇总统计 -->
    <div v-if="summary.total_trades > 0" class="summary-bar mt-lg">
      <div class="summary-item">
        <span class="label">股票数</span>
        <span class="value number">{{ summary.total_stocks }}</span>
      </div>
      <div class="summary-item">
        <span class="label">交易日</span>
        <span class="value number">{{ summary.total_days }}</span>
      </div>
      <div class="summary-item">
        <span class="label">总交易数</span>
        <span class="value number">{{ summary.total_trades.toLocaleString() }}</span>
      </div>
      <div class="summary-item">
        <span class="label">整体成功率</span>
        <span class="value number" :class="summary.overall_success_rate >= 50 ? 'profit' : ''">
          {{ summary.overall_success_rate.toFixed(1) }}%
        </span>
      </div>
      <div class="summary-item">
        <span class="label">整体平均涨幅</span>
        <span class="value number" :class="summary.overall_avg_return >= 0 ? 'profit' : 'loss'">
          {{ summary.overall_avg_return >= 0 ? '+' : '' }}{{ summary.overall_avg_return.toFixed(4) }}%
        </span>
      </div>
    </div>

    <!-- 图表区域 -->
    <div class="charts-section mt-lg">
      <el-row :gutter="24">
        <!-- 成功率折线图 -->
        <el-col :span="24">
          <div class="card">
            <div class="card-title flex-between">
              <div class="title-with-hint">
                <span>成功率分布</span>
                <span class="chart-hint">（有效范围：第 1~{{ 240 - filterForm.holdMinutes }} 分钟，尾盘 {{ filterForm.holdMinutes }} 分钟因超出交易时段不参与统计）</span>
              </div>
              <el-button-group size="small">
                <el-button :type="chartInterval === 1 ? 'primary' : ''" @click="setChartInterval(1)">全部</el-button>
                <el-button :type="chartInterval === 5 ? 'primary' : ''" @click="setChartInterval(5)">5分钟</el-button>
                <el-button :type="chartInterval === 15 ? 'primary' : ''" @click="setChartInterval(15)">15分钟</el-button>
              </el-button-group>
            </div>
            <div ref="successRateChartRef" class="chart-container"></div>
          </div>
        </el-col>
        
        <!-- 平均涨幅柱状图 -->
        <el-col :span="24" class="mt-lg">
          <div class="card">
            <div class="card-title">
              <span>平均涨幅分布</span>
              <span class="chart-hint">（有效范围：第 1~{{ 240 - filterForm.holdMinutes }} 分钟）</span>
            </div>
            <div ref="avgReturnChartRef" class="chart-container"></div>
          </div>
        </el-col>
      </el-row>
    </div>

    <!-- 推荐买入时点 -->
    <div v-if="recommendation.has_recommendation" class="card mt-lg recommendation-card">
      <div class="card-title flex-between">
        <span>推荐买入/卖出时点</span>
        <el-button text type="primary" @click="handleGetRecommendation" :loading="recommendLoading">
          刷新推荐
        </el-button>
      </div>
      <div class="recommendation-content">
        <div class="best-recommendation">
          <div class="rec-header">
            <span class="rec-badge">最佳推荐</span>
            <span class="rec-score">综合评分: {{ recommendation.best_buy?.score }}</span>
          </div>
          <div class="rec-times">
            <div class="rec-time-item buy">
              <span class="label">买入时点</span>
              <span class="time number">{{ recommendation.best_buy?.buy_time }}</span>
              <span class="minute">第 {{ recommendation.best_buy?.buy_minute }} 分钟</span>
            </div>
            <div class="rec-arrow">→</div>
            <div class="rec-time-item sell">
              <span class="label">卖出时点</span>
              <span class="time number">{{ recommendation.best_buy?.sell_time }}</span>
              <span class="minute">持仓 {{ recommendation.best_buy?.hold_minutes }} 分钟</span>
            </div>
          </div>
          <div class="rec-stats">
            <div class="stat-item">
              <span class="label">历史成功率</span>
              <span class="value number profit">{{ recommendation.best_buy?.success_rate?.toFixed(1) }}%</span>
            </div>
            <div class="stat-item">
              <span class="label">平均收益</span>
              <span class="value number" :class="(recommendation.best_buy?.avg_return || 0) >= 0 ? 'profit' : 'loss'">
                {{ (recommendation.best_buy?.avg_return || 0) >= 0 ? '+' : '' }}{{ ((recommendation.best_buy?.avg_return || 0) * 100).toFixed(2) }}%
              </span>
            </div>
            <div class="stat-item">
              <span class="label">样本数</span>
              <span class="value number">{{ recommendation.best_buy?.total_trades }} 笔</span>
            </div>
          </div>
        </div>
        <div v-if="recommendation.alternatives?.length" class="alternative-recommendations">
          <div class="alt-title">备选时点</div>
          <div class="alt-list">
            <div v-for="(alt, idx) in recommendation.alternatives" :key="idx" class="alt-item">
              <span class="alt-time number">{{ alt.buy_time }} → {{ alt.sell_time }}</span>
              <span class="alt-rate">成功率 {{ alt.success_rate?.toFixed(1) }}%</span>
            </div>
          </div>
        </div>
      </div>
    </div>
    <div v-else-if="hasData && !recommendation.has_recommendation" class="card mt-lg">
      <div class="card-title flex-between">
        <span>推荐买入/卖出时点</span>
        <el-button type="primary" size="small" @click="handleGetRecommendation" :loading="recommendLoading">
          获取推荐
        </el-button>
      </div>
      <el-empty description="点击「获取推荐」按钮，基于分析数据生成最佳买入时点推荐" />
    </div>

    <!-- TOP5 最佳时段 -->
    <div class="card mt-lg">
      <div class="card-title">TOP5 最佳买入时段</div>
      <div class="top5-cards">
        <div 
          v-for="(item, index) in top5Data" 
          :key="index"
          class="top5-item"
          :class="{ 'gold': index === 0, 'silver': index === 1, 'bronze': index === 2 }"
        >
          <div class="rank">{{ index === 0 ? '🥇' : index === 1 ? '🥈' : index === 2 ? '🥉' : index + 1 }}</div>
          <div class="time number">{{ item.trade_time }}</div>
          <div class="metrics">
            <span>成功率 <strong class="number">{{ item.success_rate.toFixed(1) }}%</strong></span>
            <span :class="item.avg_return >= 0 ? 'profit' : 'loss'">
              平均涨幅 <strong class="number">{{ item.avg_return >= 0 ? '+' : '' }}{{ (item.avg_return * 100).toFixed(2) }}%</strong>
            </span>
            <span class="trades">共 {{ item.total_trades }} 笔</span>
          </div>
        </div>
        
        <el-empty v-if="top5Data.length === 0" description="暂无分析数据，请先执行分析" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { TrendCharts, Download, Search } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import * as echarts from 'echarts'
import { dataApi, analysisApi } from '../api'

const loading = ref(false)
const stockLoading = ref(false)
const stockList = ref([])
const chartInterval = ref(1)

const filterForm = ref({
  stockCodes: [],
  dateRange: [],
  holdMinutes: 4
})

const minuteData = ref([])
const top5Data = ref([])
const recommendation = ref({
  has_recommendation: false,
  best_buy: null,
  alternatives: []
})
const recommendLoading = ref(false)
const summary = ref({
  total_stocks: 0,
  total_days: 0,
  total_trades: 0,
  overall_success_rate: 0,
  overall_avg_return: 0
})

const hasData = computed(() => minuteData.value.length > 0)

const successRateChartRef = ref(null)
const avgReturnChartRef = ref(null)
let successRateChart = null
let avgReturnChart = null

const fetchStockList = async () => {
  stockLoading.value = true
  try {
    stockList.value = await dataApi.getStocks()
    
    // 自动设置日期范围为所有数据的日期范围
    if (stockList.value.length > 0) {
      const allDates = stockList.value.flatMap(s => [s.date_start, s.date_end]).filter(Boolean)
      if (allDates.length > 0) {
        const startDate = allDates.reduce((min, d) => d < min ? d : min)
        const endDate = allDates.reduce((max, d) => d > max ? d : max)
        filterForm.value.dateRange = [startDate, endDate]
      }
    }
  } catch (error) {
    console.error('获取股票列表失败:', error)
  } finally {
    stockLoading.value = false
  }
}

const initCharts = () => {
  if (successRateChartRef.value) {
    successRateChart = echarts.init(successRateChartRef.value)
    updateSuccessRateChart([])
  }
  if (avgReturnChartRef.value) {
    avgReturnChart = echarts.init(avgReturnChartRef.value)
    updateAvgReturnChart([])
  }
}

const getFilteredData = () => {
  if (chartInterval.value === 1) {
    return minuteData.value
  }
  
  // 按间隔采样
  return minuteData.value.filter((_, idx) => idx % chartInterval.value === 0)
}

const updateSuccessRateChart = (data) => {
  const filteredData = data.length ? getFilteredData() : []
  const times = filteredData.map(d => d.trade_time)
  const rates = filteredData.map(d => d.success_rate)
  
  successRateChart?.setOption({
    tooltip: {
      trigger: 'axis',
      formatter: (params) => {
        const p = params[0]
        if (!p || p.value === undefined) return ''
        const item = filteredData[p.dataIndex]
        return `<b>${p.name}</b><br/>
                成功率: ${p.value?.toFixed(1)}%<br/>
                交易次数: ${item?.total_trades || 0}`
      }
    },
    toolbox: {
      show: true,
      right: 10,
      top: 5,
      feature: {
        saveAsImage: { 
          show: true,
          title: '保存图片',
          pixelRatio: 2
        }
      }
    },
    dataZoom: [
      { type: 'inside', start: 0, end: 100 },
      { type: 'slider', start: 0, end: 100, height: 20, bottom: 30 }
    ],
    grid: { left: 60, right: 40, top: 40, bottom: 80 },
    xAxis: {
      type: 'category',
      data: times.length ? times : ['09:31', '10:00', '10:30', '11:00', '11:30', '13:00', '13:30', '14:00', '14:30', '14:56'],
      axisLabel: { interval: 'auto', rotate: 45 }
    },
    yAxis: {
      type: 'value',
      name: '成功率(%)',
      min: (value) => Math.max(0, Math.floor(value.min) - 5),
      max: (value) => Math.min(100, Math.ceil(value.max) + 5),
      splitLine: { lineStyle: { type: 'dashed' } }
    },
    series: [{
      type: 'line',
      data: rates,
      smooth: true,
      symbol: chartInterval.value > 1 ? 'circle' : 'none',
      symbolSize: chartInterval.value > 1 ? 6 : 0,
      sampling: 'lttb',
      lineStyle: { color: '#1a237e', width: 2 },
      itemStyle: { color: '#1a237e' },
      markLine: {
        silent: true,
        data: [{ yAxis: 50, lineStyle: { color: '#909399', type: 'dashed' } }],
        label: { formatter: '50%' }
      },
      areaStyle: {
        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: 'rgba(26, 35, 126, 0.3)' },
          { offset: 1, color: 'rgba(26, 35, 126, 0.05)' }
        ])
      }
    }]
  })
}

const updateAvgReturnChart = (data) => {
  const filteredData = data.length ? getFilteredData() : []
  const times = filteredData.map(d => d.trade_time)
  const returns = filteredData.map(d => d.avg_return * 100) // 转换为百分比显示
  
  avgReturnChart?.setOption({
    tooltip: {
      trigger: 'axis',
      formatter: (params) => {
        const p = params[0]
        if (!p || p.value === undefined) return ''
        const val = p.value || 0
        const item = filteredData[p.dataIndex]
        return `<b>${p.name}</b><br/>
                平均涨幅: ${val >= 0 ? '+' : ''}${val.toFixed(4)}%<br/>
                盈利次数: ${item?.win_trades || 0}/${item?.total_trades || 0}`
      }
    },
    toolbox: {
      show: true,
      right: 10,
      top: 5,
      feature: {
        saveAsImage: { 
          show: true,
          title: '保存图片',
          pixelRatio: 2
        }
      }
    },
    dataZoom: [
      { type: 'inside', start: 0, end: 100 },
      { type: 'slider', start: 0, end: 100, height: 20, bottom: 30 }
    ],
    grid: { left: 60, right: 40, top: 40, bottom: 80 },
    xAxis: {
      type: 'category',
      data: times.length ? times : ['09:31', '10:00', '10:30', '11:00', '11:30', '13:00', '13:30', '14:00', '14:30', '14:56'],
      axisLabel: { interval: 'auto', rotate: 45 }
    },
    yAxis: {
      type: 'value',
      name: '涨幅(%)',
      splitLine: { lineStyle: { type: 'dashed' } },
      axisLabel: { formatter: '{value}%' }
    },
    series: [{
      type: 'bar',
      data: returns.map(v => ({
        value: v,
        itemStyle: { color: v >= 0 ? '#4caf50' : '#f44336' }
      })),
      large: true,
      largeThreshold: 200,
      barMaxWidth: chartInterval.value > 1 ? 30 : 15,
      itemStyle: { borderRadius: [4, 4, 0, 0] },
      markLine: {
        silent: true,
        data: [{ yAxis: 0, lineStyle: { color: '#303133', width: 1 } }]
      }
    }]
  })
}

const setChartInterval = (interval) => {
  chartInterval.value = interval
  if (minuteData.value.length) {
    updateSuccessRateChart(minuteData.value)
    updateAvgReturnChart(minuteData.value)
  }
}

const handleAnalysis = async () => {
  loading.value = true
  try {
    const result = await analysisApi.calculate({
      stock_codes: filterForm.value.stockCodes.length ? filterForm.value.stockCodes : null,
      start_date: filterForm.value.dateRange?.[0] || null,
      end_date: filterForm.value.dateRange?.[1] || null,
      hold_minutes: filterForm.value.holdMinutes
    })
    
    if (result.status === 'success' && result.data) {
      minuteData.value = result.data.minute_data || []
      top5Data.value = result.data.top5 || []
      summary.value = result.data.summary || {}
      
      updateSuccessRateChart(minuteData.value)
      updateAvgReturnChart(minuteData.value)
      
      if (minuteData.value.length === 0) {
        ElMessageBox.alert('没有找到符合条件的数据，请调整筛选条件后重试', '分析结果', {
          confirmButtonText: '确定',
          type: 'warning'
        })
      } else {
        ElMessageBox.alert(
          `分析完成！<br/><br/>` +
          `<b>统计概况:</b><br/>` +
          `• 股票数: ${summary.value.total_stocks} 只<br/>` +
          `• 交易日: ${summary.value.total_days} 天<br/>` +
          `• 总交易: ${summary.value.total_trades.toLocaleString()} 笔<br/>` +
          `• 整体成功率: ${summary.value.overall_success_rate.toFixed(1)}%<br/>` +
          `• 整体平均涨幅: ${summary.value.overall_avg_return >= 0 ? '+' : ''}${summary.value.overall_avg_return.toFixed(4)}%`,
          '分析完成',
          {
            confirmButtonText: '确定',
            type: 'success',
            dangerouslyUseHTMLString: true
          }
        )
      }
    }
  } catch (error) {
    ElMessageBox.alert('分析失败: ' + (error.response?.data?.detail || error.message), '错误', {
      confirmButtonText: '确定',
      type: 'error'
    })
  } finally {
    loading.value = false
  }
}

const resetFilter = () => {
  filterForm.value = {
    stockCodes: [],
    dateRange: [],
    holdMinutes: 4
  }
  minuteData.value = []
  top5Data.value = []
  recommendation.value = { has_recommendation: false, best_buy: null, alternatives: [] }
  summary.value = { total_stocks: 0, total_days: 0, total_trades: 0, overall_success_rate: 0, overall_avg_return: 0 }
  updateSuccessRateChart([])
  updateAvgReturnChart([])
}

const handleGetRecommendation = async () => {
  if (!hasData.value) {
    ElMessage.warning('请先执行分析')
    return
  }
  
  recommendLoading.value = true
  try {
    const result = await analysisApi.getRecommendation({
      stock_codes: filterForm.value.stockCodes.length ? filterForm.value.stockCodes : null,
      start_date: filterForm.value.dateRange?.[0] || null,
      end_date: filterForm.value.dateRange?.[1] || null,
      hold_minutes: filterForm.value.holdMinutes
    })
    
    if (result.status === 'success' && result.data) {
      recommendation.value = result.data
      
      if (result.data.has_recommendation) {
        ElMessage.success('推荐时点已生成')
      } else {
        ElMessage.warning(result.data.message || '数据不足，无法生成推荐')
      }
    }
  } catch (error) {
    ElMessage.error('获取推荐失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    recommendLoading.value = false
  }
}

const handleExport = () => {
  if (!hasData.value) {
    ElMessage.warning('暂无数据可导出')
    return
  }
  
  const params = new URLSearchParams()
  if (filterForm.value.stockCodes.length) {
    params.append('stock_codes', filterForm.value.stockCodes.join(','))
  }
  if (filterForm.value.dateRange?.[0]) {
    params.append('start_date', filterForm.value.dateRange[0])
  }
  if (filterForm.value.dateRange?.[1]) {
    params.append('end_date', filterForm.value.dateRange[1])
  }
  params.append('hold_minutes', filterForm.value.holdMinutes)
  
  window.open(`/api/analysis/export-csv?${params.toString()}`, '_blank')
}

const handleResize = () => {
  successRateChart?.resize()
  avgReturnChart?.resize()
}

onMounted(() => {
  fetchStockList()
  initCharts()
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  successRateChart?.dispose()
  avgReturnChart?.dispose()
})
</script>

<style scoped>
.analysis-page {
  width: 100%;
}

.filter-card {
  padding: var(--spacing-md) var(--spacing-lg);
}

.unit-text {
  margin-left: var(--spacing-xs);
  color: var(--color-text-secondary);
}

.hint-text {
  margin-left: var(--spacing-sm);
  font-size: 12px;
  color: var(--color-text-placeholder);
}

.title-with-hint {
  display: flex;
  align-items: baseline;
  gap: var(--spacing-xs);
  flex-wrap: wrap;
}

.chart-hint {
  font-size: 12px;
  font-weight: normal;
  color: var(--color-text-secondary);
}

.summary-bar {
  display: flex;
  flex-wrap: wrap;
  gap: var(--spacing-xl);
  padding: var(--spacing-md) var(--spacing-lg);
  background: var(--color-surface);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-card);
}

.summary-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.summary-item .label {
  font-size: 12px;
  color: var(--color-text-secondary);
}

.summary-item .value {
  font-size: 20px;
  font-weight: 600;
  color: var(--color-text-primary);
}

.chart-container {
  height: 360px;
  margin-top: var(--spacing-md);
  position: relative;
  z-index: 1;
}

.card-title {
  position: relative;
  z-index: 0;
}

.top5-cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: var(--spacing-md);
  margin-top: var(--spacing-md);
}

.top5-item {
  padding: var(--spacing-md);
  background: var(--color-bg);
  border-radius: var(--radius-md);
  border: 1px solid var(--color-border);
  transition: transform 0.2s, box-shadow 0.2s;
}

.top5-item:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.top5-item.gold {
  background: linear-gradient(135deg, #fff9e6 0%, #fff3cd 100%);
  border-color: var(--color-gold);
}

.top5-item.silver {
  background: linear-gradient(135deg, #f5f5f5 0%, #e8e8e8 100%);
  border-color: #c0c0c0;
}

.top5-item.bronze {
  background: linear-gradient(135deg, #fff5f0 0%, #ffe6d9 100%);
  border-color: #cd7f32;
}

.top5-item .rank {
  font-size: 20px;
  margin-bottom: var(--spacing-xs);
}

.top5-item .time {
  font-size: 18px;
  font-weight: 600;
  color: var(--color-text-primary);
}

.top5-item .metrics {
  margin-top: var(--spacing-sm);
  font-size: 12px;
  color: var(--color-text-secondary);
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.top5-item .metrics strong {
  font-weight: 600;
}

.top5-item .trades {
  font-size: 11px;
  color: var(--color-text-placeholder);
  margin-top: 4px;
}

/* 推荐买入时点样式 */
.recommendation-card {
  border: 2px solid var(--color-primary);
  background: linear-gradient(135deg, #f8f9ff 0%, #fff 100%);
}

.recommendation-content {
  margin-top: var(--spacing-md);
}

.best-recommendation {
  background: var(--color-surface);
  border-radius: var(--radius-md);
  padding: var(--spacing-lg);
  border: 1px solid var(--color-border);
}

.rec-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: var(--spacing-md);
}

.rec-badge {
  background: linear-gradient(135deg, var(--color-primary) 0%, var(--color-primary-light) 100%);
  color: white;
  padding: 4px 12px;
  border-radius: 12px;
  font-size: 12px;
  font-weight: 600;
}

.rec-score {
  font-size: 14px;
  color: var(--color-primary);
  font-weight: 600;
}

.rec-times {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: var(--spacing-xl);
  margin: var(--spacing-lg) 0;
}

.rec-time-item {
  text-align: center;
  padding: var(--spacing-md);
  border-radius: var(--radius-md);
  min-width: 120px;
}

.rec-time-item.buy {
  background: rgba(76, 175, 80, 0.1);
  border: 1px solid rgba(76, 175, 80, 0.3);
}

.rec-time-item.sell {
  background: rgba(244, 67, 54, 0.1);
  border: 1px solid rgba(244, 67, 54, 0.3);
}

.rec-time-item .label {
  font-size: 12px;
  color: var(--color-text-secondary);
  display: block;
}

.rec-time-item .time {
  font-size: 24px;
  font-weight: 700;
  color: var(--color-text-primary);
  display: block;
  margin: 4px 0;
}

.rec-time-item .minute {
  font-size: 11px;
  color: var(--color-text-placeholder);
}

.rec-arrow {
  font-size: 24px;
  color: var(--color-text-secondary);
}

.rec-stats {
  display: flex;
  justify-content: center;
  gap: var(--spacing-xl);
  padding-top: var(--spacing-md);
  border-top: 1px solid var(--color-border);
}

.rec-stats .stat-item {
  text-align: center;
}

.rec-stats .stat-item .label {
  font-size: 12px;
  color: var(--color-text-secondary);
  display: block;
}

.rec-stats .stat-item .value {
  font-size: 18px;
  font-weight: 600;
  display: block;
  margin-top: 4px;
}

.alternative-recommendations {
  margin-top: var(--spacing-md);
  padding-top: var(--spacing-md);
  border-top: 1px dashed var(--color-border);
}

.alt-title {
  font-size: 13px;
  color: var(--color-text-secondary);
  margin-bottom: var(--spacing-sm);
}

.alt-list {
  display: flex;
  flex-wrap: wrap;
  gap: var(--spacing-sm);
}

.alt-item {
  background: var(--color-bg);
  padding: 8px 12px;
  border-radius: var(--radius-sm);
  font-size: 12px;
  display: flex;
  align-items: center;
  gap: var(--spacing-sm);
}

.alt-time {
  color: var(--color-text-primary);
  font-weight: 500;
}

.alt-rate {
  color: var(--color-text-secondary);
}
</style>
