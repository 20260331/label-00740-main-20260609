# 模拟交易分析软件 - 开发路线图

> **版本**: v1.0  
> **创建日期**: 2026-02-23  
> **项目代号**: TradeSimulator

---

## 📊 项目概览

| 项目 | 内容 |
|-----|------|
| 前端 | `frontend-user` (Vue3 + Element Plus + ECharts) |
| 后端 | `backend` (FastAPI + pandas + AKShare + SQLite) |
| 容器化 | Docker Compose 一键部署 |
| 预估工作量 | 6 个阶段 |

---

## 🚀 开发阶段

### Phase 1: 项目骨架搭建 ✅
> 目标: 完成前后端基础框架 + Docker 环境

| ID | 任务 | 状态 |
|----|------|------|
| 1.1 | 后端 FastAPI 项目初始化 (目录结构、依赖) | ✅ |
| 1.2 | 数据库模型设计 (SQLite + SQLAlchemy) | ✅ |
| 1.3 | 前端 Vue3 + Vite 项目初始化 | ✅ |
| 1.4 | Element Plus + ECharts 集成 | ✅ |
| 1.5 | Docker Compose 完整配置 | ✅ |
| 1.6 | 前后端联调测试 (健康检查 API) | ✅ |

**验收标准**: `docker compose up` 启动成功，访问 `localhost:3000` 显示空白首页

---

### Phase 2: 数据层实现 ✅
> 目标: 完成 API 数据获取 + Excel 导入功能

| ID | 任务 | 状态 |
|----|------|------|
| 2.1 | AKShare 集成 - A股分时数据接口封装 | ✅ |
| 2.2 | AKShare 集成 - 可转债分时数据接口封装 | ✅ |
| 2.3 | Excel 文件上传 + 解析服务 (openpyxl) | ✅ |
| 2.4 | 数据校验服务 (字段检测、异常处理) | ✅ |
| 2.5 | 数据存储服务 (SQLite 写入、去重) | ✅ |
| 2.6 | 前端 - 数据获取页面 (API Tab) | ✅ |
| 2.7 | 前端 - 数据获取页面 (Excel Tab) | ✅ |
| 2.8 | 示例 Excel 数据文件生成 | ✅ |

**验收标准**: 可通过 API 获取股票分时数据，可上传 Excel 并存入数据库

---

### Phase 3: 核心算法实现 ✅
> 目标: 完成模拟交易分析核心逻辑

| ID | 任务 | 状态 |
|----|------|------|
| 3.1 | 交易模拟算法 (N分钟买入，N+4分钟卖出) | ✅ |
| 3.2 | 盈亏计算服务 | ✅ |
| 3.3 | 时段叠加统计算法 (240分钟聚合) | ✅ |
| 3.4 | 成功率计算服务 | ✅ |
| 3.5 | 约束规则实现 (空值跳过、超时取消) | ✅ |
| 3.6 | 分析结果 API 接口 | ✅ |

**验收标准**: 输入股票数据，输出 240 分钟时段的成功率 + 平均涨幅

---

### Phase 4: 时段分析页面 ✅
> 目标: 完成时段分析可视化

| ID | 任务 | 状态 |
|----|------|------|
| 4.1 | 前端 - 股票/日期筛选器组件 | ✅ |
| 4.2 | 前端 - 成功率折线图 (ECharts) | ✅ |
| 4.3 | 前端 - 平均涨幅柱状图 (ECharts) | ✅ |
| 4.4 | 前端 - TOP5 时段卡片组件 | ✅ |
| 4.5 | 前端 - CSV 导出功能 | ✅ |
| 4.6 | 图表交互优化 (hover、缩放、下载) | ✅ |

**验收标准**: 筛选条件后，双图表正确展示，TOP5 卡片数据准确

---

### Phase 5: 复盘验证模块 ✅
> 目标: 完成复盘验证功能

| ID | 任务 | 状态 |
|----|------|------|
| 5.1 | 后端 - 复盘模拟计算服务 | ✅ |
| 5.2 | 后端 - 策略 vs 实际涨幅对比 | ✅ |
| 5.3 | 前端 - 初始资金 + 参数配置表单 | ✅ |
| 5.4 | 前端 - 收益曲线图 (ECharts) | ✅ |
| 5.5 | 前端 - 交易明细表格 (Element Plus) | ✅ |
| 5.6 | 前端 - 对比报表组件 | ✅ |

**验收标准**: 输入初始资金后，显示收益曲线 + 策略对比数据

---

### Phase 6: 数据概览 + 优化 ✅
> 目标: 完成数据概览页 + 整体优化

| ID | 任务 | 状态 |
|----|------|------|
| 6.1 | 前端 - 数据概览页 (统计卡片) | ✅ |
| 6.2 | 前端 - 最近导入记录列表 | ✅ |
| 6.3 | 前端 - 快速入口组件 | ✅ |
| 6.4 | UI 美化 - 深蓝金融风格完善 | ✅ |
| 6.5 | 响应式布局适配 (13-27寸) | ✅ |
| 6.6 | 异常处理完善 + 用户提示优化 | ✅ |
| 6.7 | README.md 编写 | ✅ |
| 6.8 | 最终测试 + 文档完善 | ✅ |

**验收标准**: 全功能可用，UI 美观，`docker compose up` 一键启动成功

---

## 📁 项目结构

```
label-00273/
├── .sop                          # SOP 协议标识
├── .gitignore                    # Git 忽略配置
├── docker-compose.yml            # Docker 编排配置
├── README.md                     # 项目说明文档
│
├── docs/                         # 文档目录
│   ├── Requirements.md           # 需求规格说明
│   ├── Roadmap.md               # 开发路线图
│   ├── DesignSpec.md            # 设计规范 (待创建)
│   └── SelfTestReport.md        # 自测报告 ✅
│
├── backend/                      # 后端服务
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── main.py                  # FastAPI 入口
│   ├── config.py                # 配置文件
│   ├── database.py              # 数据库连接
│   │
│   ├── models/                  # 数据模型
│   │   ├── __init__.py
│   │   └── stock.py
│   │
│   ├── schemas/                 # Pydantic 模型
│   │   ├── __init__.py
│   │   └── stock.py
│   │
│   ├── services/                # 业务逻辑
│   │   ├── __init__.py
│   │   ├── akshare_service.py   # AKShare 数据获取
│   │   ├── excel_service.py     # Excel 解析
│   │   ├── analysis_service.py  # 分析算法
│   │   └── backtest_service.py  # 复盘验证
│   │
│   ├── routers/                 # API 路由
│   │   ├── __init__.py
│   │   ├── data.py              # 数据获取接口
│   │   ├── analysis.py          # 分析接口
│   │   └── backtest.py          # 复盘接口
│   │
│   └── data/                    # 数据存储
│       ├── trade.db             # SQLite 数据库
│       └── sample_data.xlsx     # 示例数据
│
├── frontend-user/               # 前端应用
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── package.json
│   ├── vite.config.js
│   ├── index.html
│   │
│   ├── src/
│   │   ├── main.js
│   │   ├── App.vue
│   │   ├── style.css            # 全局样式
│   │   │
│   │   ├── api/                 # API 调用
│   │   │   └── index.js
│   │   │
│   │   ├── components/          # 通用组件
│   │   │   ├── AppHeader.vue
│   │   │   ├── AppSidebar.vue
│   │   │   └── StatCard.vue
│   │   │
│   │   ├── views/               # 页面视图
│   │   │   ├── Overview.vue     # 数据概览
│   │   │   ├── DataImport.vue   # 数据获取
│   │   │   ├── Analysis.vue     # 时段分析
│   │   │   └── Backtest.vue     # 复盘验证
│   │   │
│   │   └── router/              # 路由配置
│   │       └── index.js
│   │
│   └── public/
│       └── favicon.ico
│
└── sample/                      # 示例数据
    └── sample_stock_data.xlsx
```

---

## 🔧 技术栈详情

### 后端依赖 (requirements.txt)
```
fastapi>=0.109.0
uvicorn>=0.27.0
sqlalchemy>=2.0.0
pandas>=2.2.0
openpyxl>=3.1.0
akshare>=1.12.0
python-multipart>=0.0.6
pydantic>=2.0.0
aiosqlite>=0.19.0
```

### 前端依赖 (package.json 核心)
```json
{
  "dependencies": {
    "vue": "^3.4.0",
    "vue-router": "^4.2.0",
    "element-plus": "^2.5.0",
    "echarts": "^5.5.0",
    "axios": "^1.6.0"
  }
}
```

---

## 🐳 Docker 配置

| 服务 | 端口 | 镜像 |
|-----|------|-----|
| frontend-user | 3000 | node:20-alpine + nginx |
| backend | 8000 | python:3.11-slim |

---

## ✅ 当前进度

- [x] Phase 0: 需求分析 ✅
- [x] Phase 1: 项目骨架搭建 ✅
- [x] Phase 2: 数据层实现 ✅
- [x] Phase 3: 核心算法实现 ✅
- [x] Phase 4: 时段分析页面 ✅
- [x] Phase 5: 复盘验证模块 ✅
- [x] Phase 6: 数据概览 + 优化 ✅

---

> ✅ **项目开发完成！** 执行 `docker compose up` 一键启动
