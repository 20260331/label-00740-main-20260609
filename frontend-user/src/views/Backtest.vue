<template>
  <div class="backtest-page">
    <div class="page-header">
      <h1 class="page-title">
        <el-icon><RefreshRight /></el-icon>
        复盘验证
      </h1>
    </div>

    <!-- 参数配置 -->
    <div class="card">
      <div class="card-title mb-md">参数配置</div>
      <el-form :model="backtestForm" label-width="100px" class="backtest-form">
        <el-row :gutter="24">
          <el-col :span="8">
            <el-form-item label="初始资金">
              <el-input-number
                v-model="backtestForm.initialCapital"
                :min="10000"
                :max="10000000"
                :step="10000"
                controls-position="right"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="买入时段">
              <el-tooltip placement="top">
                <template #content>
                  <div style="max-width: 260px">
                    <p style="margin: 0 0 8px 0"><strong>买入时段说明</strong></p>
                    <p style="margin: 0 0 4px 0">• 可选范围：09:31 ~ 14:56（第 1~236 分钟）</p>
                    <p style="margin: 0; color: #E6A23C">• 尾盘 4 分钟（14:57~15:00）不可选，因为持仓 4 分钟后卖出时间将超出当日交易时段</p>
                  </div>
                </template>
                <el-time-select
                  v-model="backtestForm.buyTime"
                  start="09:31"
                  step="00:01"
                  end="14:56"
                  placeholder="选择时间"
                  style="width: 100%"
                />
              </el-tooltip>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="仓位比例">
              <el-slider 
                v-model="backtestForm.positionRatio" 
                :min="10" 
                :max="100" 
                :step="10"
                :format-tooltip="(val) => `${val}%`"
              />
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="24">
          <el-col :span="8">
            <el-form-item label="股票范围">
              <el-select
                v-model="backtestForm.stockCodes"
                multiple
                collapse-tags
                :max-collapse-tags="2"
                placeholder="全部股票（可多选）"
                style="width: 100%"
                filterable
                clearable
                no-match-text="无匹配股票"
                no-data-text="暂无股票数据"
              >
                <el-option
                  v-for="stock in stockList"
                  :key="stock.stock_code"
                  :label="`${stock.stock_code} ${stock.stock_name || ''}`"
                  :value="stock.stock_code"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="止盈">
              <el-input-number
                v-model="backtestForm.takeProfit"
                :min="0"
                :max="50"
                :step="0.5"
                :precision="1"
                controls-position="right"
                style="width: 100%"
              >
                <template #suffix>%</template>
              </el-input-number>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="止损">
              <el-input-number
                v-model="backtestForm.stopLoss"
                :min="-50"
                :max="0"
                :step="0.5"
                :precision="1"
                controls-position="right"
                style="width: 100%"
              >
                <template #suffix>%</template>
              </el-input-number>
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="24">
          <el-col :span="16">
            <el-form-item label="日期范围">
              <el-date-picker
                v-model="backtestForm.dateRange"
                type="daterange"
                range-separator="至"
                start-placeholder="开始日期"
                end-placeholder="结束日期"
                value-format="YYYY-MM-DD"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item>
              <el-button type="primary" :loading="loading" @click="handleBacktest" style="width: 100%">
                <el-icon><CaretRight /></el-icon>
                开始复盘
              </el-button>
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
    </div>

    <!-- 收益曲线 - 双图表展示 -->
    <el-row :gutter="16" class="mt-lg">
      <el-col :span="12">
        <div class="card">
          <div class="card-title">资金曲线（策略 vs 基准）</div>
          <div ref="equityChartRef" class="chart-container-half"></div>
        </div>
      </el-col>
      <el-col :span="12">
        <div class="card">
          <div class="card-title">收益率曲线对比</div>
          <div ref="returnChartRef" class="chart-container-half"></div>
        </div>
      </el-col>
    </el-row>

    <!-- 收益对比 -->
    <div class="card mt-lg">
      <div class="card-title">收益对比报表</div>
      <div class="comparison-grid">
        <div class="comparison-item">
          <span class="label">策略总收益</span>
          <span class="value number" :class="result.totalReturn >= 0 ? 'profit' : 'loss'">
            {{ result.totalReturn >= 0 ? '+' : '' }}{{ formatMoney(result.totalReturn) }}
          </span>
          <span class="rate number" :class="result.returnRate >= 0 ? 'profit' : 'loss'">
            ({{ result.returnRate >= 0 ? '+' : '' }}{{ result.returnRate.toFixed(2) }}%)
          </span>
        </div>
        <div class="comparison-item">
          <span class="label">同期涨幅</span>
          <span class="value number" :class="result.benchmarkReturn >= 0 ? 'profit' : 'loss'">
            {{ result.benchmarkReturn >= 0 ? '+' : '' }}{{ result.benchmarkReturn.toFixed(2) }}%
          </span>
        </div>
        <div class="comparison-item">
          <span class="label">超额收益</span>
          <span class="value number" :class="result.excessReturn >= 0 ? 'profit' : 'loss'">
            {{ result.excessReturn >= 0 ? '+' : '' }}{{ result.excessReturn.toFixed(2) }}%
          </span>
        </div>
        <div class="comparison-item">
          <span class="label">交易次数</span>
          <span class="value number">{{ result.totalTrades }} 次</span>
        </div>
        <div class="comparison-item">
          <span class="label">胜率</span>
          <span class="value number">{{ result.winRate.toFixed(1) }}%</span>
        </div>
        <div class="comparison-item">
          <span class="label">最大回撤</span>
          <span class="value number loss">{{ result.maxDrawdown.toFixed(2) }}%</span>
        </div>
      </div>
    </div>

    <!-- 每日收益对比表格 -->
    <div class="card mt-lg">
      <div class="card-title flex-between">
        <span>每日收益对比报表</span>
        <el-tag :type="overallComparison >= 0 ? 'success' : 'danger'" size="small">
          策略{{ overallComparison >= 0 ? '跑赢' : '跑输' }}基准 {{ Math.abs(overallComparison).toFixed(2) }}%
        </el-tag>
      </div>
      <el-table 
        :data="dailyComparison" 
        style="width: 100%"
        :header-cell-style="{ background: '#f5f7fa', whiteSpace: 'nowrap' }"
        max-height="300"
        show-summary
        :summary-method="getSummary"
      >
        <el-table-column prop="date" label="日期" min-width="100" sortable />
        <el-table-column prop="strategy_return_rate" label="策略累计收益" min-width="120" sortable>
          <template #default="{ row }">
            <span class="number" :class="row.strategy_return_rate >= 0 ? 'profit' : 'loss'">
              {{ row.strategy_return_rate >= 0 ? '+' : '' }}{{ row.strategy_return_rate?.toFixed(2) }}%
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="benchmark_return_rate" label="基准累计收益" min-width="120" sortable>
          <template #default="{ row }">
            <span class="number" :class="row.benchmark_return_rate >= 0 ? 'profit' : 'loss'">
              {{ row.benchmark_return_rate >= 0 ? '+' : '' }}{{ row.benchmark_return_rate?.toFixed(2) }}%
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="excess_return_rate" label="超额收益" min-width="100" sortable>
          <template #default="{ row }">
            <el-tag :type="row.excess_return_rate >= 0 ? 'success' : 'danger'" size="small">
              {{ row.excess_return_rate >= 0 ? '+' : '' }}{{ row.excess_return_rate?.toFixed(2) }}%
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="day_profit" label="当日盈亏" min-width="110" sortable>
          <template #default="{ row }">
            <span class="number" :class="row.day_profit >= 0 ? 'profit' : 'loss'">
              {{ formatMoney(row.day_profit || 0) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="对比结果" min-width="140">
          <template #default="{ row }">
            <div class="comparison-bar">
              <div 
                class="bar" 
                :class="row.excess_return_rate >= 0 ? 'win' : 'lose'"
                :style="{ width: Math.min(Math.abs(row.excess_return_rate || 0) * 10, 100) + '%' }"
              ></div>
              <span>{{ row.excess_return_rate >= 0 ? '跑赢' : '跑输' }}</span>
            </div>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="dailyComparison.length === 0" description="暂无对比数据，请先执行复盘" />
    </div>

    <!-- 交易明细 -->
    <div class="card mt-lg">
      <div class="card-title flex-between">
        <span>交易明细（含逐笔涨幅对比）</span>
        <el-button text type="primary" :icon="Download" @click="handleExport">导出</el-button>
      </div>
      <el-table 
        :data="tradeDetails" 
        style="width: 100%"
        :header-cell-style="{ background: '#f5f7fa', whiteSpace: 'nowrap' }"
        max-height="400"
      >
        <el-table-column prop="trade_date" label="日期" min-width="90" sortable 
          :filters="dateFilters" :filter-method="filterByDate" />
        <el-table-column prop="stock_code" label="股票代码" min-width="95" sortable
          :filters="stockFilters" :filter-method="filterByStock" />
        <el-table-column prop="stock_name" label="股票名称" min-width="100" />
        <el-table-column prop="buy_time" label="买入时间" min-width="85" />
        <el-table-column prop="buy_price" label="买入价" min-width="80" sortable>
          <template #default="{ row }">
            <span class="number">{{ row.buy_price?.toFixed(2) }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="sell_time" label="卖出时间" min-width="85" />
        <el-table-column prop="sell_price" label="卖出价" min-width="80" sortable>
          <template #default="{ row }">
            <span class="number">{{ row.sell_price?.toFixed(2) }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="profit" label="盈亏" min-width="100" sortable>
          <template #default="{ row }">
            <span class="number" :class="row.profit >= 0 ? 'profit' : 'loss'">
              {{ row.profit >= 0 ? '+' : '' }}{{ formatMoney(row.profit) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="return_rate" label="策略收益" min-width="90" sortable>
          <template #default="{ row }">
            <span class="number" :class="row.return_rate >= 0 ? 'profit' : 'loss'">
              {{ row.return_rate >= 0 ? '+' : '' }}{{ row.return_rate?.toFixed(2) }}%
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="day_change" label="当日涨幅" min-width="90" sortable>
          <template #default="{ row }">
            <span class="number" :class="(row.day_change || 0) >= 0 ? 'profit' : 'loss'">
              {{ (row.day_change || 0) >= 0 ? '+' : '' }}{{ (row.day_change || 0).toFixed(2) }}%
            </span>
          </template>
        </el-table-column>
        <el-table-column label="对比" min-width="110">
          <template #default="{ row }">
            <span class="number" :class="compareResult(row) >= 0 ? 'profit' : 'loss'">
              {{ compareResult(row) >= 0 ? '跑赢' : '跑输' }}
              {{ Math.abs(compareResult(row)).toFixed(2) }}%
            </span>
          </template>
        </el-table-column>
      </el-table>
      
      <el-empty v-if="tradeDetails.length === 0" description="暂无交易记录，请先执行复盘" />
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, nextTick } from 'vue'
import { RefreshRight, CaretRight, Download } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import * as echarts from 'echarts'
import { dataApi, backtestApi } from '../api'

const loading = ref(false)
const stockList = ref([])
const equityChartRef = ref(null)
const returnChartRef = ref(null)
let equityChart = null
let returnChart = null

const backtestForm = ref({
  initialCapital: 100000,
  buyTime: '09:35',
  positionRatio: 30,
  stockCodes: [],
  takeProfit: 5,
  stopLoss: -3,
  dateRange: []
})

const result = ref({
  totalReturn: 0,
  returnRate: 0,
  benchmarkReturn: 0,
  excessReturn: 0,
  totalTrades: 0,
  winRate: 0,
  maxDrawdown: 0
})

const tradeDetails = ref([])
const dailyComparison = ref([])

const formatMoney = (value) => {
  return new Intl.NumberFormat('zh-CN', {
    style: 'currency',
    currency: 'CNY',
    minimumFractionDigits: 0,
    maximumFractionDigits: 0
  }).format(value)
}

const compareResult = (row) => {
  return (row.return_rate || 0) - (row.day_change || 0)
}

const overallComparison = computed(() => {
  if (dailyComparison.value.length === 0) return 0
  const last = dailyComparison.value[dailyComparison.value.length - 1]
  return last?.excess_return_rate || 0
})

const getSummary = ({ columns, data }) => {
  const sums = []
  columns.forEach((column, index) => {
    if (index === 0) {
      sums[index] = '合计/最终'
      return
    }
    if (['strategy_return_rate', 'benchmark_return_rate', 'excess_return_rate'].includes(column.property)) {
      const last = data[data.length - 1]
      const val = last ? last[column.property] : 0
      sums[index] = `${val >= 0 ? '+' : ''}${val?.toFixed(2)}%`
    } else if (column.property === 'day_profit') {
      const total = data.reduce((acc, row) => acc + (row.day_profit || 0), 0)
      sums[index] = formatMoney(total)
    } else {
      sums[index] = ''
    }
  })
  return sums
}

const dateFilters = computed(() => {
  const dates = [...new Set(tradeDetails.value.map(t => t.trade_date))]
  return dates.map(d => ({ text: d, value: d }))
})

const stockFilters = computed(() => {
  const stocks = [...new Set(tradeDetails.value.map(t => t.stock_code))]
  return stocks.map(s => ({ text: s, value: s }))
})

const filterByDate = (value, row) => {
  return row.trade_date === value
}

const filterByStock = (value, row) => {
  return row.stock_code === value
}

const fetchStockList = async () => {
  try {
    stockList.value = await dataApi.getStocks()
    
    // 自动设置日期范围为所有数据的日期范围
    if (stockList.value.length > 0) {
      const allDates = stockList.value.flatMap(s => [s.date_start, s.date_end]).filter(Boolean)
      if (allDates.length > 0) {
        const startDate = allDates.reduce((min, d) => d < min ? d : min)
        const endDate = allDates.reduce((max, d) => d > max ? d : max)
        backtestForm.value.dateRange = [startDate, endDate]
      }
    }
  } catch (error) {
    console.error('获取股票列表失败:', error)
  }
}

const initChart = async () => {
  await nextTick()
  if (equityChartRef.value) {
    equityChart = echarts.init(equityChartRef.value)
    updateEquityChart([])
  }
  if (returnChartRef.value) {
    returnChart = echarts.init(returnChartRef.value)
    updateReturnChart([])
  }
}

const updateEquityChart = (data) => {
  const hasData = data && data.length > 0
  const dates = hasData ? data.map(d => d.date) : ['--']
  const equity = hasData ? data.map(d => d.equity) : [100000]
  const benchmark = hasData ? data.map(d => d.benchmark) : [100000]

  equityChart?.setOption({
    tooltip: {
      trigger: 'axis',
      formatter: (params) => {
        let str = params[0].name + '<br/>'
        params.forEach(p => {
          str += `${p.seriesName}: ¥${p.value?.toLocaleString()}<br/>`
        })
        return str
      }
    },
    legend: {
      data: ['策略收益', '基准收益'],
      top: 10
    },
    toolbox: {
      feature: {
        saveAsImage: { title: '保存图片' }
      }
    },
    grid: { left: 80, right: 30, top: 50, bottom: 30 },
    xAxis: {
      type: 'category',
      data: dates
    },
    yAxis: {
      type: 'value',
      name: '资金(元)',
      axisLabel: {
        formatter: (val) => `¥${(val / 10000).toFixed(1)}万`
      },
      splitLine: { lineStyle: { type: 'dashed' } }
    },
    series: [
      {
        name: '策略收益',
        type: 'line',
        data: equity,
        smooth: true,
        symbol: 'none',
        sampling: 'lttb',
        lineStyle: { color: '#1a237e', width: 2 },
        itemStyle: { color: '#1a237e' },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(26, 35, 126, 0.2)' },
            { offset: 1, color: 'rgba(26, 35, 126, 0.02)' }
          ])
        }
      },
      {
        name: '基准收益',
        type: 'line',
        data: benchmark,
        smooth: true,
        symbol: 'none',
        sampling: 'lttb',
        lineStyle: { color: '#909399', width: 2, type: 'dashed' },
        itemStyle: { color: '#909399' }
      }
    ]
  }, { notMerge: true })
}

const updateReturnChart = (data) => {
  const hasData = data && data.length > 0
  const dates = hasData ? data.map(d => d.date) : ['--']
  const strategyReturn = hasData ? data.map(d => d.strategy_return_rate || 0) : [0]
  const benchmarkReturn = hasData ? data.map(d => d.benchmark_return_rate || 0) : [0]
  const excessReturn = hasData ? data.map(d => d.excess_return_rate || 0) : [0]

  returnChart?.setOption({
    tooltip: {
      trigger: 'axis',
      formatter: (params) => {
        let str = params[0].name + '<br/>'
        params.forEach(p => {
          const color = p.value >= 0 ? '#4caf50' : '#f44336'
          str += `${p.marker}${p.seriesName}: <span style="color:${color};font-weight:600">${p.value >= 0 ? '+' : ''}${p.value?.toFixed(2)}%</span><br/>`
        })
        return str
      }
    },
    legend: {
      data: ['策略收益率', '基准收益率', '超额收益'],
      top: 10
    },
    toolbox: {
      feature: {
        saveAsImage: { title: '保存图片' }
      }
    },
    grid: { left: 60, right: 30, top: 50, bottom: 30 },
    xAxis: {
      type: 'category',
      data: dates
    },
    yAxis: {
      type: 'value',
      name: '收益率(%)',
      axisLabel: {
        formatter: (val) => `${val.toFixed(1)}%`
      },
      splitLine: { lineStyle: { type: 'dashed' } }
    },
    series: [
      {
        name: '策略收益率',
        type: 'line',
        data: strategyReturn,
        smooth: true,
        symbol: 'none',
        sampling: 'lttb',
        lineStyle: { color: '#1a237e', width: 2 },
        itemStyle: { color: '#1a237e' },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(26, 35, 126, 0.15)' },
            { offset: 1, color: 'rgba(26, 35, 126, 0.02)' }
          ])
        }
      },
      {
        name: '基准收益率',
        type: 'line',
        data: benchmarkReturn,
        smooth: true,
        symbol: 'none',
        sampling: 'lttb',
        lineStyle: { color: '#909399', width: 2, type: 'dashed' },
        itemStyle: { color: '#909399' }
      },
      {
        name: '超额收益',
        type: 'bar',
        data: excessReturn,
        large: true,
        largeThreshold: 100,
        barMaxWidth: 8,
        itemStyle: {
          color: (params) => params.value >= 0 ? '#4caf50' : '#f44336'
        }
      }
    ]
  }, { notMerge: true })
}

const timeToMinute = (timeStr) => {
  const [hour, minute] = timeStr.split(':').map(Number)
  
  // 上午: 09:31=1, 10:00=30, 11:30=120
  if (hour === 9 && minute >= 31) return minute - 30
  if (hour === 10) return 30 + minute
  if (hour === 11 && minute <= 30) return 90 + minute
  
  // 下午: 13:00=121, 14:00=181
  if (hour === 13) return 121 + minute
  if (hour === 14) return 181 + minute
  
  return 5 // 默认
}

const handleBacktest = async () => {
  if (!backtestForm.value.dateRange || backtestForm.value.dateRange.length !== 2) {
    ElMessage.warning('请选择日期范围')
    return
  }

  loading.value = true
  try {
    const res = await backtestApi.run({
      stock_codes: backtestForm.value.stockCodes.length ? backtestForm.value.stockCodes : null,
      start_date: backtestForm.value.dateRange[0],
      end_date: backtestForm.value.dateRange[1],
      initial_capital: backtestForm.value.initialCapital,
      buy_minute: timeToMinute(backtestForm.value.buyTime),
      position_ratio: backtestForm.value.positionRatio / 100,
      take_profit: backtestForm.value.takeProfit || null,
      stop_loss: backtestForm.value.stopLoss || null
    })
    
    if (res.status === 'success' && res.data) {
      const data = res.data
      result.value = {
        totalReturn: data.total_return,
        returnRate: data.return_rate,
        benchmarkReturn: data.benchmark_return,
        excessReturn: data.excess_return,
        totalTrades: data.total_trades,
        winRate: data.win_rate,
        maxDrawdown: data.max_drawdown
      }
      
      tradeDetails.value = data.trade_details || []
      dailyComparison.value = data.equity_curve || []
      updateEquityChart(data.equity_curve || [])
      updateReturnChart(data.equity_curve || [])
      
      if (data.total_trades === 0) {
        ElMessageBox.alert('没有找到符合条件的交易数据，请调整参数后重试', '复盘结果', {
          confirmButtonText: '确定',
          type: 'warning'
        })
      } else {
        const profitClass = data.total_return >= 0 ? 'color: #4caf50' : 'color: #f44336'
        const excessClass = data.excess_return >= 0 ? 'color: #4caf50' : 'color: #f44336'
        ElMessageBox.alert(
          `复盘完成！<br/><br/>` +
          `<b>收益概况:</b><br/>` +
          `• 总交易: ${data.total_trades} 笔<br/>` +
          `• 胜率: ${data.win_rate.toFixed(1)}%<br/>` +
          `• <span style="${profitClass}">策略收益: ${data.return_rate >= 0 ? '+' : ''}${data.return_rate.toFixed(2)}%</span><br/>` +
          `• 同期涨幅: ${data.benchmark_return >= 0 ? '+' : ''}${data.benchmark_return.toFixed(2)}%<br/>` +
          `• <span style="${excessClass}">超额收益: ${data.excess_return >= 0 ? '+' : ''}${data.excess_return.toFixed(2)}%</span><br/>` +
          `• 最大回撤: ${data.max_drawdown.toFixed(2)}%`,
          '复盘完成',
          {
            confirmButtonText: '确定',
            type: 'success',
            dangerouslyUseHTMLString: true
          }
        )
      }
    }
  } catch (error) {
    ElMessageBox.alert('复盘失败: ' + (error.response?.data?.detail || error.message), '错误', {
      confirmButtonText: '确定',
      type: 'error'
    })
  } finally {
    loading.value = false
  }
}

const handleExport = () => {
  if (tradeDetails.value.length === 0) {
    ElMessage.warning('暂无数据可导出')
    return
  }
  
  // 生成 CSV
  const headers = ['日期', '股票代码', '股票名称', '买入时间', '买入价', '卖出时间', '卖出价', '盈亏', '收益率']
  const rows = tradeDetails.value.map(t => [
    t.trade_date,
    t.stock_code,
    t.stock_name || '',
    t.buy_time,
    t.buy_price,
    t.sell_time,
    t.sell_price,
    t.profit,
    t.return_rate + '%'
  ])
  
  const csv = '\ufeff' + [headers.join(','), ...rows.map(r => r.join(','))].join('\n')
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `backtest_trades_${new Date().toISOString().slice(0, 10)}.csv`
  a.click()
  URL.revokeObjectURL(url)
}

const handleResize = () => {
  equityChart?.resize()
  returnChart?.resize()
}

onMounted(() => {
  fetchStockList()
  initChart()
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  equityChart?.dispose()
  returnChart?.dispose()
})
</script>

<style scoped>
.backtest-page {
  width: 100%;
}

.backtest-form {
  width: 100%;
}

.card-title {
  margin-bottom: var(--spacing-md);
}

.chart-container {
  height: 380px;
  margin-top: var(--spacing-md);
}

.chart-container-half {
  height: 320px;
  margin-top: var(--spacing-md);
}

.comparison-grid {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: var(--spacing-md);
  margin-top: var(--spacing-md);
}

@media (max-width: 1200px) {
  .comparison-grid {
    grid-template-columns: repeat(3, 1fr);
  }
}

.comparison-item {
  background: var(--color-bg);
  padding: var(--spacing-md);
  border-radius: var(--radius-md);
  text-align: center;
}

.comparison-item .label {
  display: block;
  font-size: 12px;
  color: var(--color-text-secondary);
  margin-bottom: var(--spacing-xs);
}

.comparison-item .value {
  display: block;
  font-size: 20px;
  font-weight: 600;
  color: var(--color-text-primary);
}

.comparison-item .rate {
  font-size: 14px;
}

.comparison-bar {
  display: flex;
  align-items: center;
  gap: var(--spacing-xs);
}

.comparison-bar .bar {
  height: 6px;
  border-radius: 3px;
  min-width: 4px;
  transition: width 0.3s ease;
}

.comparison-bar .bar.win {
  background: linear-gradient(90deg, #4caf50, #81c784);
}

.comparison-bar .bar.lose {
  background: linear-gradient(90deg, #f44336, #e57373);
}

.comparison-bar span {
  font-size: 12px;
  color: var(--color-text-secondary);
}
</style>
