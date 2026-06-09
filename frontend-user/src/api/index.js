import axios from 'axios'
import { ElMessage } from 'element-plus'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
})

// 请求拦截器
api.interceptors.request.use(
  (config) => {
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// 响应拦截器
api.interceptors.response.use(
  (response) => {
    return response.data
  },
  (error) => {
    const message = error.response?.data?.detail || error.message || '请求失败'
    ElMessage.error(message)
    return Promise.reject(error)
  }
)

// 数据管理 API
export const dataApi = {
  getOverview: () => api.get('/data/overview'),
  getStocks: () => api.get('/data/stocks'),
  getMinuteData: (stockCode, tradeDate) => 
    api.get('/data/minute-data', { params: { stock_code: stockCode, trade_date: tradeDate } }),
  fetchFromAPI: (data) => api.post('/data/fetch-api', data, { timeout: 120000 }),
  uploadExcel: (file) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post('/data/upload-excel', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 60000
    })
  },
  getImportRecords: (limit = 20) => api.get('/data/import-records', { params: { limit } }),
  generateSample: () => api.post('/data/generate-sample'),
  downloadSampleExcel: () => api.get('/data/sample-excel', { responseType: 'blob' })
}

// 分析 API
export const analysisApi = {
  calculate: (data) => api.post('/analysis/calculate', data),
  exportCsv: (params) => api.get('/analysis/export-csv', { params }),
  getRecommendation: (data) => api.post('/analysis/recommend', data)
}

// 复盘 API
export const backtestApi = {
  run: (data) => api.post('/backtest/run', data),
  getHistory: () => api.get('/backtest/history')
}

// 健康检查
export const healthCheck = () => api.get('/health')

export default api
