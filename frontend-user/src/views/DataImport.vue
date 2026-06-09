<template>
  <div class="data-import-page">
    <div class="page-header">
      <h1 class="page-title">
        <el-icon><Download /></el-icon>
        数据获取
      </h1>
      <el-button type="success" :loading="generating" @click="handleGenerateSample">
        <el-icon><MagicStick /></el-icon>
        生成示例数据
      </el-button>
    </div>

    <!-- Tab 切换 -->
    <el-tabs v-model="activeTab" class="import-tabs">
      <!-- API 获取 Tab -->
      <el-tab-pane label="API 获取" name="api">
        <div class="card">
          <el-form :model="apiForm" label-width="100px" class="api-form">
            <el-form-item label="股票代码">
              <el-input 
                v-model="apiForm.stockCodes" 
                placeholder="输入股票代码，多个用逗号分隔，如: 000001,600000"
              />
            </el-form-item>
            
            <el-form-item label="数据类型">
              <el-radio-group v-model="apiForm.dataType">
                <el-radio value="stock">A股</el-radio>
                <el-radio value="bond">可转债</el-radio>
              </el-radio-group>
            </el-form-item>
            
            <el-form-item label="日期范围">
              <el-date-picker
                v-model="apiForm.dateRange"
                type="daterange"
                range-separator="至"
                start-placeholder="开始日期"
                end-placeholder="结束日期"
                value-format="YYYY-MM-DD"
                :disabled-date="disabledDate"
              />
            </el-form-item>
            
            <el-form-item>
              <el-button type="primary" :loading="fetching" @click="handleFetchAPI">
                <el-icon><Download /></el-icon>
                开始获取
              </el-button>
              <el-button @click="resetApiForm">重置</el-button>
            </el-form-item>
          </el-form>

          <!-- 获取进度 -->
          <div v-if="fetching" class="fetch-progress mt-lg">
            <el-progress :percentage="fetchProgress" :status="fetchStatus" />
            <p class="progress-text">{{ fetchMessage }}</p>
          </div>

          <!-- 获取结果 -->
          <div v-if="fetchResult" class="fetch-result mt-lg">
            <el-alert
              :title="fetchResult.status === 'success' ? '获取成功' : '获取完成'"
              :type="fetchResult.status === 'success' ? 'success' : 'warning'"
              show-icon
              :closable="true"
              @close="fetchResult = null"
            >
              <template #default>
                <p>{{ fetchResult.message }}</p>
                <p v-if="fetchResult.saved_count > 0" class="result-detail">
                  新增 <strong class="profit">{{ fetchResult.saved_count }}</strong> 条，
                  跳过重复 <strong>{{ fetchResult.skipped_count }}</strong> 条
                </p>
              </template>
            </el-alert>
          </div>

          <!-- 提示信息 -->
          <el-alert
            title="使用说明"
            type="info"
            show-icon
            :closable="false"
            class="mt-lg"
          >
            <template #default>
              <ul class="tips-list">
                <li>数据源：AKShare 开源金融数据接口</li>
                <li>单次建议获取 ≤ 10 只股票，避免请求超时</li>
                <li><strong>日期限制</strong>：最晚只能选择昨天（当日数据可能不完整）</li>
                <li><strong>日期跨度限制</strong>：最多 3 个月（接口单次最多返回 20000 条数据）</li>
                <li>如需导入更长时间范围的数据，请使用「Excel 导入」功能</li>
                <li>已存在的数据会自动跳过，仅获取增量</li>
              </ul>
            </template>
          </el-alert>
        </div>
      </el-tab-pane>

      <!-- Excel 导入 Tab -->
      <el-tab-pane label="Excel 导入" name="excel">
        <div class="card">
          <el-upload
            ref="uploadRef"
            class="excel-upload"
            drag
            :auto-upload="false"
            :limit="1"
            accept=".xlsx,.xls"
            :on-change="handleFileChange"
            :on-exceed="handleExceed"
            :on-remove="handleFileRemove"
          >
            <el-icon class="el-icon--upload"><Upload /></el-icon>
            <div class="el-upload__text">
              拖拽文件到此处，或 <em>点击上传</em>
            </div>
            <template #tip>
              <div class="el-upload__tip">
                仅支持 .xlsx / .xls 格式，单文件 ≤ 50MB
              </div>
            </template>
          </el-upload>

          <div class="upload-actions mt-md flex gap-md">
            <el-button 
              type="primary" 
              :loading="uploading" 
              :disabled="!selectedFile"
              @click="handleUpload"
            >
              <el-icon><Upload /></el-icon>
              开始导入
            </el-button>
            <el-button @click="handleDownloadSample">
              <el-icon><Document /></el-icon>
              下载示例文件
            </el-button>
          </div>

          <!-- 上传结果 -->
          <div v-if="uploadResult" class="upload-result mt-lg">
            <el-alert
              :title="uploadResult.status === 'success' ? '导入成功' : '导入完成'"
              :type="uploadResult.status === 'success' ? 'success' : 'warning'"
              show-icon
              :closable="true"
              @close="uploadResult = null"
            >
              <template #default>
                <p>{{ uploadResult.message }}</p>
                <div v-if="uploadResult.stats" class="result-stats mt-sm">
                  <span>文件行数: {{ uploadResult.stats.total_rows }}</span>
                  <span>有效行数: {{ uploadResult.stats.valid_rows }}</span>
                  <span>股票数: {{ uploadResult.stats.stocks?.length || 0 }}</span>
                </div>
                <div v-if="uploadResult.errors?.length" class="result-errors mt-sm">
                  <el-collapse>
                    <el-collapse-item title="错误详情" name="errors">
                      <ul class="error-list">
                        <li v-for="(err, i) in uploadResult.errors" :key="i">{{ err }}</li>
                      </ul>
                    </el-collapse-item>
                  </el-collapse>
                </div>
              </template>
            </el-alert>
          </div>

          <!-- Excel 格式说明 -->
          <el-alert
            title="Excel 格式要求"
            type="warning"
            show-icon
            :closable="false"
            class="mt-lg"
          >
            <template #default>
              <p>必需字段：股票代码、日期、时间、开盘、收盘、最高、最低、成交量</p>
              <div class="format-example mt-sm">
                <code>
                  股票代码 | 日期 | 时间 | 开盘 | 收盘 | 最高 | 最低 | 成交量<br/>
                  000001 | 2026-01-15 | 09:31 | 10.50 | 10.52 | 10.55 | 10.48 | 125000
                </code>
              </div>
            </template>
          </el-alert>
        </div>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { Download, Upload, Document, MagicStick } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { dataApi } from '../api'

const activeTab = ref('api')

// API 获取表单
const apiForm = ref({
  stockCodes: '',
  dataType: 'stock',
  dateRange: []
})
const fetching = ref(false)
const fetchProgress = ref(0)
const fetchStatus = ref('')
const fetchMessage = ref('')
const fetchResult = ref(null)

// Excel 上传
const uploadRef = ref()
const selectedFile = ref(null)
const uploading = ref(false)
const uploadResult = ref(null)

// 示例数据生成
const generating = ref(false)

const disabledDate = (date) => {
  // 获取昨天的日期（23:59:59），最晚只能选择昨天
  const yesterday = new Date()
  yesterday.setDate(yesterday.getDate() - 1)
  yesterday.setHours(23, 59, 59, 999)
  return date > yesterday
}

const resetApiForm = () => {
  apiForm.value = {
    stockCodes: '',
    dataType: 'stock',
    dateRange: []
  }
  fetchResult.value = null
}

const handleFetchAPI = async () => {
  if (!apiForm.value.stockCodes.trim()) {
    ElMessage.warning('请输入股票代码')
    return
  }
  if (!apiForm.value.dateRange || apiForm.value.dateRange.length !== 2) {
    ElMessage.warning('请选择日期范围')
    return
  }
  
  // 验证日期范围不超过3个月（90天）
  // AKShare 分时接口单次最多返回 20000 条，每交易日 240 分钟，约支持 83 个交易日
  const startDate = new Date(apiForm.value.dateRange[0])
  const endDate = new Date(apiForm.value.dateRange[1])
  const diffDays = Math.ceil((endDate - startDate) / (1000 * 60 * 60 * 24))
  if (diffDays > 90) {
    ElMessageBox.alert(
      `日期跨度不能超过 3 个月（当前选择了 ${diffDays} 天）。<br/><br/>` +
      `<b>原因说明：</b><br/>` +
      `AKShare 分时接口单次最多返回 20000 条数据（约 83 个交易日），超出限制可能导致数据不完整。<br/><br/>` +
      `<b>解决方案：</b><br/>` +
      `如需导入更长时间范围的数据，请使用「Excel 导入」功能。`,
      '日期范围超限',
      { confirmButtonText: '我知道了', type: 'warning', dangerouslyUseHTMLString: true }
    )
    return
  }

  fetching.value = true
  fetchProgress.value = 0
  fetchStatus.value = ''
  fetchMessage.value = '正在连接数据源...'
  fetchResult.value = null

  // 模拟进度动画（因为API是同步的，无法获取真实进度）
  let progressTimer = null
  const startProgress = () => {
    let progress = 0
    const messages = [
      '正在连接 AKShare 数据源...',
      '正在获取股票分时数据...',
      '正在解析数据格式...',
      '正在过滤日期范围...',
      '正在验证数据完整性...',
      '正在保存到数据库...'
    ]
    progressTimer = setInterval(() => {
      if (progress < 90) {
        progress += Math.random() * 8 + 2  // 每次增加 2-10%
        fetchProgress.value = Math.min(90, Math.round(progress))
        fetchMessage.value = messages[Math.min(Math.floor(progress / 18), messages.length - 1)]
      }
    }, 500)
  }
  startProgress()

  try {
    const codes = apiForm.value.stockCodes.split(',').map(s => s.trim()).filter(Boolean)
    
    const result = await dataApi.fetchFromAPI({
      stock_codes: codes,
      start_date: apiForm.value.dateRange[0],
      end_date: apiForm.value.dateRange[1],
      data_type: apiForm.value.dataType
    })
    
    clearInterval(progressTimer)
    fetchProgress.value = 100
    fetchStatus.value = result.status === 'success' ? 'success' : 'warning'
    fetchMessage.value = '获取完成'
    fetchResult.value = result
    
    if (result.status === 'success') {
      ElMessageBox.alert(
        `数据获取成功！<br/><br/>` +
        `• 新增数据: <strong style="color: #4caf50">${result.saved_count}</strong> 条<br/>` +
        `• 跳过重复: ${result.skipped_count} 条`,
        '获取完成',
        { confirmButtonText: '确定', type: 'success', dangerouslyUseHTMLString: true }
      )
    } else {
      ElMessageBox.alert(result.message, '获取完成', { confirmButtonText: '确定', type: 'warning' })
    }
  } catch (error) {
    clearInterval(progressTimer)
    fetchStatus.value = 'exception'
    fetchMessage.value = '获取失败'
    ElMessageBox.alert('获取失败: ' + (error.response?.data?.detail || error.message), '错误', {
      confirmButtonText: '确定',
      type: 'error'
    })
  } finally {
    fetching.value = false
  }
}

const handleFileChange = (file) => {
  selectedFile.value = file.raw
  uploadResult.value = null
}

const handleFileRemove = () => {
  selectedFile.value = null
  uploadResult.value = null
}

const handleExceed = () => {
  ElMessage.warning('只能上传一个文件，请先删除已选文件')
}

const handleUpload = async () => {
  if (!selectedFile.value) return

  uploading.value = true
  uploadResult.value = null
  
  try {
    const result = await dataApi.uploadExcel(selectedFile.value)
    uploadResult.value = result
    
    if (result.status === 'success') {
      const stats = result.stats || {}
      ElMessageBox.alert(
        `Excel 导入成功！<br/><br/>` +
        `• 文件行数: ${stats.total_rows || 0} 行<br/>` +
        `• 有效行数: <strong style="color: #4caf50">${stats.valid_rows || 0}</strong> 行<br/>` +
        `• 股票数量: ${stats.stocks?.length || 0} 只`,
        '导入完成',
        { confirmButtonText: '确定', type: 'success', dangerouslyUseHTMLString: true }
      )
      uploadRef.value?.clearFiles()
      selectedFile.value = null
    } else {
      ElMessageBox.alert(result.message, '导入完成', { confirmButtonText: '确定', type: 'warning' })
    }
  } catch (error) {
    ElMessageBox.alert('上传失败: ' + (error.response?.data?.detail || error.message), '错误', {
      confirmButtonText: '确定',
      type: 'error'
    })
  } finally {
    uploading.value = false
  }
}

const handleDownloadSample = () => {
  window.open('/api/data/sample-excel', '_blank')
}

const handleGenerateSample = async () => {
  try {
    await ElMessageBox.confirm(
      '将生成 5 只股票 10 个交易日的模拟分时数据，用于演示和测试。是否继续？',
      '生成示例数据',
      { confirmButtonText: '确定', cancelButtonText: '取消', type: 'info' }
    )
    
    generating.value = true
    const result = await dataApi.generateSample()
    ElMessage.success(result.message)
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('生成失败: ' + (error.response?.data?.detail || error.message))
    }
  } finally {
    generating.value = false
  }
}
</script>

<style scoped>
.data-import-page {
  width: 100%;
}

.import-tabs {
  margin-top: var(--spacing-md);
}

.api-form {
  max-width: 800px;
}

.tips-list {
  margin: 0;
  padding-left: 20px;
  line-height: 1.8;
}

.excel-upload {
  width: 100%;
  max-width: 600px;
}

:deep(.el-upload-dragger) {
  width: 100%;
  border: 2px dashed var(--color-border);
  transition: border-color 0.3s;
}

:deep(.el-upload-dragger:hover) {
  border-color: var(--color-primary);
}

.format-example {
  background: #f5f7fa;
  padding: var(--spacing-sm);
  border-radius: var(--radius-sm);
  overflow-x: auto;
}

.format-example code {
  font-family: var(--font-family-mono);
  font-size: 12px;
  white-space: nowrap;
}

.fetch-progress {
  max-width: 500px;
}

.progress-text {
  margin-top: var(--spacing-sm);
  font-size: 12px;
  color: var(--color-text-secondary);
}

.fetch-result,
.upload-result {
  max-width: 800px;
}

.result-detail {
  margin-top: var(--spacing-xs);
  font-size: 13px;
}

.result-stats {
  display: flex;
  gap: var(--spacing-md);
  font-size: 12px;
  color: var(--color-text-secondary);
}

.result-errors {
  font-size: 12px;
}

.error-list {
  margin: 0;
  padding-left: var(--spacing-md);
  color: var(--color-danger);
}

.error-list li {
  margin-bottom: 4px;
}
</style>
