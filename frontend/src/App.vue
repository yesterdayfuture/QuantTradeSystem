<script setup>
import { computed, nextTick, onMounted, onUnmounted, reactive, ref, watch } from 'vue'

const apiBase = 'http://127.0.0.1:8000/api'
const activeTab = ref('dashboard')
const loading = ref(false)
// 主题：light / dark，持久化到 localStorage
const theme = ref(localStorage.getItem('qts_theme') || 'light')
function applyTheme(t) { document.documentElement.setAttribute('data-theme', t) }
function toggleTheme() { theme.value = theme.value === 'dark' ? 'light' : 'dark'; localStorage.setItem('qts_theme', theme.value); applyTheme(theme.value); if (activeTab.value === 'dashboard') nextTick(() => trendGroups.forEach(g => renderTrendChart(g))) }
applyTheme(theme.value)
const message = ref('')
// Toast 通知系统：替代单一 message，支持多条自动消失
const toasts = reactive([])
let toastSeq = 0
function pushToast(type, text, duration = 3200) {
  const id = ++toastSeq
  toasts.push({ id, type, text })
  setTimeout(() => dismissToast(id), duration)
}
function dismissToast(id) { const i = toasts.findIndex(t => t.id === id); if (i > -1) toasts.splice(i, 1) }
// 确认弹窗：用于删除等危险操作
const confirmState = reactive({ open: false, text: '', action: null })
function confirmAction(text, action) { confirmState.text = text; confirmState.action = action; confirmState.open = true }
function runConfirm() { const a = confirmState.action; confirmState.open = false; confirmState.action = null; if (a) a() }
const token = ref(localStorage.getItem('qts_token') || '')
const currentUser = ref(JSON.parse(localStorage.getItem('qts_user') || 'null'))
const modal = ref(null)
const modalMode = ref('create')
const selectedItem = ref(null)
const datasetPreview = ref({ columns: [], rows: [], row_count: 0 })

const roles = ref([])
const users = ref([])
const models = ref([])
const prompts = ref([])
const dataSources = ref([])
const datasets = ref([])
const strategies = ref([])
const backtests = ref([])
const llmTasks = ref([])
const companyProfiles = ref([])
const health = ref(null)

const totals = reactive({ users: 0, models: 0, prompts: 0, dataSources: 0, datasets: 0, features: 0, strategies: 0, backtests: 0, llmTasks: 0, companyProfiles: 0 })
const dashboardTotals = reactive({ users: 0, models: 0, prompts: 0, llmTasks: 0, companyProfiles: 0, dataSources: 0, datasets: 0, features: 0, strategies: 0, backtests: 0 })
// 总览趋势数据：按业务分组的多组折线图
const trendGroups = reactive([
  { key: 'ai', title: 'AI 任务趋势', subtitle: '近 30 天', metrics: 'llmTasks,companyProfiles', days: 30, data: { dates: [], series: [] }, hidden: new Set() },
  { key: 'data', title: '数据资产趋势', subtitle: '近 30 天', metrics: 'datasets,dataSources,features', days: 30, data: { dates: [], series: [] }, hidden: new Set() },
  { key: 'research', title: '量化研究趋势', subtitle: '近 30 天', metrics: 'strategies,backtests', days: 30, data: { dates: [], series: [] }, hidden: new Set() },
  { key: 'platform', title: '平台规模趋势', subtitle: '近 30 天', metrics: 'users,models,prompts', days: 30, data: { dates: [], series: [] }, hidden: new Set() },
])
const trendColors = { llmTasks: '#2563eb', companyProfiles: '#7c3aed', datasets: '#059669', dataSources: '#0891b2', features: '#d97706', strategies: '#7c3aed', backtests: '#e11d48', users: '#2563eb', models: '#7c3aed', prompts: '#0891b2' }
const pageSizes = [5, 10, 20, 50]
const pager = reactive({
  users:     { page: 1, page_size: 10, keyword: '', exact: false },
  models:    { page: 1, page_size: 10, keyword: '', exact: false },
  prompts:   { page: 1, page_size: 10, keyword: '', exact: false },
  dataSources: { page: 1, page_size: 10, keyword: '', exact: false },
  datasets:  { page: 1, page_size: 10, keyword: '', exact: false },
  features:  { page: 1, page_size: 20, keyword: '', exact: false },
  strategies:{ page: 1, page_size: 10, keyword: '', exact: false },
  backtests: { page: 1, page_size: 10, keyword: '', exact: false, date_from: '', date_to: '' },
  llmTasks: { page: 1, page_size: 10, keyword: '', exact: false, status: '', date_from: '', date_to: '' },
  companyProfiles: { page: 1, page_size: 10, keyword: '', exact: false },
})

const loginForm = ref({ username: 'admin', password: 'admin123456' })
const userForm = ref({ username: '', email: '', password: '', role_id: 1 })
const profileForm = ref({ username: '', email: '', password: '' })
const modelForm = ref({ name: '', provider: 'OpenAI', endpoint: '', api_key_alias: '', description: '', status: 'active' })
const promptForm = ref({ name: '', scenario: 'strategy_research', content: '', model_id: null })
const sourceType = ref('api')
const sourceForm = ref({
  name: '', status: 'active',
  api: { base_url: '', auth_type: 'none', token_alias: '', description: '' },
  file: { directory: 'storage/uploads', format: 'csv', description: '' },
  database: { dialect: 'postgresql', host: '', port: '', database: '', username: '', password_alias: '' },
})
const datasetName = ref('')
const datasetFile = ref(null)
const apiDataset = ref({ name: '', url: '', method: 'GET', params: '{}', headers: '{}', body: '{}', source_id: null, path: '' })
const featureRules = ref([])
const featureRuleForm = ref({ name: '', category: 'custom', expression: '', description: '', enabled: true })
const customFeatureForm = ref({ builtin_features: [], feature_ids: [], custom_rules: [] })
const newCustomRule = ref({ name: '', expression: '' })
const renameForm = ref({ column_mapping_text: '' })
const splitForm = ref({ column: '', separator: '-', new_columns_text: '' })
const strategyForm = ref({ name: '', description: '', version: '1.0.0', status: 'draft', enabled: true })
const strategyFile = ref(null)
const backtestForm = ref({ name: '', description: '', strategy_id: null, dataset_id: null, initial_cash: 1000000, commission_rate: 0.0003, slippage_rate: 0.0002, market_impact_rate: 0.0001 })
const llmTaskForm = ref({ name: '', description: '', model_id: null, prompt_id: null, company_profile_ids: [], raw_input: '', status: 'pending' })
const companyProfileForm = ref({ company_name: '', industry: '', recent_profit: '', employee_turnover_rate: '', shareholder_changes: '', recent_development: '', cash_collection_profitability: '', source_type: 'manual', source_url: '', source_method: 'GET', request_params: '{}', request_headers: '{}', request_body: '{}', database_config: '{}', fetch_enabled: false, fetch_interval_minutes: 1440, raw_content: '', status: 'active' })
const companyProfileSearch = ref('')
const fetchIntervalValue = ref(1)
const fetchIntervalUnit = ref('day')
const companyProfileSearchResults = ref([])
const selectedCompanyProfileCache = ref([])
let companyProfileSearchTimer = null
const requestParamsExample = '{\n  "symbol": "000001",\n  "company_name": "示例公司",\n  "start_date": "2025-01-01",\n  "end_date": "2025-12-31"\n}'
const requestHeadersExample = '{\n  "Authorization": "Bearer your-token",\n  "Content-Type": "application/json",\n  "User-Agent": "QuantTradeSystem/1.0"\n}'
const requestBodyExample = '{\n  "company_name": "示例公司",\n  "sections": ["policy", "industry", "financial", "shareholder"],\n  "include_raw_report": true\n}'
const databaseConfigExample = '{\n  "dialect": "postgresql",\n  "dsn": "postgresql://user:password@127.0.0.1:5432/market",\n  "query": "select company_name, industry, report_date, profit_summary, employee_turnover_rate, shareholder_changes, cash_collection_profitability, raw_content from company_reports where company_name = :company_name order by report_date desc limit 10",\n  "params": {\n    "company_name": "示例公司"\n  },\n  "schedule": {\n    "enabled": true,\n    "interval_minutes": 1440\n  }\n}'
const backtestEditForm = ref({ name: '', description: '' })
const backtestChartData = ref([])
const backtestChartSeries = ref({ equity: true, daily_return: false, position: false })
const chartColumns = ref([])
const chartIndexColumn = ref('')
const datasetChartSeries = ref(null)
const datasetDropdownId = ref(null)
const listRequestSeq = reactive({ users: 0, models: 0, prompts: 0, dataSources: 0, datasets: 0, features: 0, strategies: 0, backtests: 0, llmTasks: 0, companyProfiles: 0 })
// 各列表独立加载状态，用于骨架屏与空状态展示
const listLoading = reactive({ users: false, models: false, prompts: false, dataSources: false, datasets: false, features: false, strategies: false, backtests: false, llmTasks: false, companyProfiles: false })
// 各列表最近一次加载是否出错，用于显示重试按钮
const listError = reactive({ users: false, models: false, prompts: false, dataSources: false, datasets: false, features: false, strategies: false, backtests: false, llmTasks: false, companyProfiles: false })

const mainTabs = [
  ['dashboard', '总览'], ['models', '大模型'], ['prompts', '提示词'], ['llmTasks', '任务中心'],
  ['companyProfiles', '资料管理'], ['data', '数据接入'], ['datasets', '数据集管理'], ['features', '特征管理'],
  ['strategies', '策略管理'], ['backtests', '历史回测'],
]
// 导航分组：用于侧边栏分区展示
const navGroups = [
  { label: '概览', tabs: [['dashboard', '总览']] },
  { label: 'AI 智能', tabs: [['models', '大模型'], ['prompts', '提示词'], ['llmTasks', '任务中心'], ['companyProfiles', '资料管理']] },
  { label: '数据中心', tabs: [['data', '数据接入'], ['datasets', '数据集管理'], ['features', '特征管理']] },
  { label: '量化研究', tabs: [['strategies', '策略管理'], ['backtests', '历史回测']] },
]
const accountTabs = computed(() => isAdmin.value ? [['users', '用户权限'], ['profile', '个人信息']] : [['profile', '个人信息']])
const allTabs = computed(() => [...mainTabs, ...accountTabs.value])
const isAdmin = computed(() => currentUser.value?.role_id === roles.value.find(r => r.name === 'admin')?.id)
const currentTab = computed(() => allTabs.value.find(t => t[0] === activeTab.value))
const taskCompanyProfileOptions = computed(() => companyProfileSearchResults.value)
function companyProfileName(id) {
  return [...selectedCompanyProfileCache.value, ...companyProfileSearchResults.value, ...companyProfiles.value].find(p => p.id === id)?.company_name || '#' + id
}

const modalTitle = computed(() => ({
  user: '用户信息', profile: '编辑个人信息', model: '模型信息', prompt: '提示词信息',
  source: '数据源配置', dataset: '编辑数据集', datasetFile: '上传数据文件',
  datasetApi: 'API 数据导入', sourceImport: '通过数据源获取数据',
  strategy: '策略信息', backtest: '运行历史回测', backtestEdit: '编辑回测记录',
  preview: '数据预览', renameColumns: '列重命名', splitIndex: '索引拆分',
  featureRule: '特征规则', customFeatures: '生成特征', detail: '详细信息',
  backtestDetail: '回测详情', backtestChart: '权益曲线', datasetChart: '数据折线图',
  llmTask: '大模型任务', llmTaskDetail: '任务详情', companyProfile: '公司资料',
}[modal.value] || ''))

const featureLabels = { ma: '均线 MA', macd: 'MACD', rsi: 'RSI', zscore: 'Z-Score 标准化' }

// ── Canvas-based chart renderer ──
function renderLineChart(canvasId, labels, datasets) {
  const canvas = document.getElementById(canvasId)
  if (!canvas) return
  const dpr = window.devicePixelRatio || 1
  const w = Math.max(canvas.clientWidth || canvas.parentElement?.clientWidth || 600, 320)
  const h = 280; const pad = { top: 20, right: 20, bottom: 40, left: 70 }
  canvas.width = w * dpr; canvas.height = h * dpr
  canvas.style.width = w + 'px'; canvas.style.height = h + 'px'
  const ctx = canvas.getContext('2d')
  ctx.clearRect(0, 0, canvas.width, canvas.height)
  ctx.scale(dpr, dpr)
  const pw = w - pad.left - pad.right; const ph = h - pad.top - pad.bottom

  let allVals = []; const colors = ['#4cc4ff','#2dd4a8','#ff6b8a','#fbbf24','#b794ff']
  datasets.forEach(ds => { ds.data.forEach(v => allVals.push(v)) })
  const minY = Math.min(...allVals, 0); const maxY = Math.max(...allVals, 1)
  const yRange = maxY - minY || 1
  const sx = (i) => pad.left + (labels.length > 1 ? (i / (labels.length - 1)) * pw : pw / 2)
  const sy = (v) => pad.top + ph - ((v - minY) / yRange) * ph

    // Grid
    ctx.strokeStyle = 'rgba(148,163,184,0.08)'; ctx.lineWidth = 0.5
    for (let i = 0; i <= 4; i++) {
      const y = pad.top + (ph * i) / 4
      ctx.beginPath(); ctx.moveTo(pad.left, y); ctx.lineTo(w - pad.right, y); ctx.stroke()
    }
    // Y axis labels
    ctx.fillStyle = '#7c8aa3'; ctx.font = '11px sans-serif'; ctx.textAlign = 'right'
    for (let i = 0; i <= 4; i++) {
      const val = minY + (yRange * i) / 4
      ctx.fillText(Number(val).toFixed(1), pad.left - 8, pad.top + ph - (ph * i) / 4 + 4)
    }
    // X axis labels
    ctx.textAlign = 'center'
    const maxLabels = Math.min(labels.length, 8)
    const step = Math.max(1, Math.floor(labels.length / maxLabels))
    for (let i = 0; i < labels.length; i += step) {
      const lbl = String(labels[i] || i)
      ctx.fillText(lbl.length > 10 ? lbl.slice(0,10)+'…' : lbl, sx(i), h - 8)
    }

    // Lines
    datasets.forEach((ds, di) => {
      const color = colors[di % colors.length]
      ctx.strokeStyle = color; ctx.lineWidth = 1.8; ctx.beginPath()
      ds.data.forEach((v, i) => { const x = sx(i), y = sy(v); i === 0 ? ctx.moveTo(x,y) : ctx.lineTo(x,y) })
      ctx.stroke()
      // Legend
      ctx.fillStyle = color; ctx.textAlign = 'left'
      const ly = pad.top + di * 16
      ctx.fillRect(w - pad.right - 140, ly - 8, 10, 10)
      ctx.fillText(ds.label || `series${di}`, w - pad.right - 126, ly)
    })
}

// ── API helpers ──
async function request(path, options = {}) {
  loading.value = true
  try {
    const headers = { ...(options.headers || {}) }
    if (token.value) headers.Authorization = `Bearer ${token.value}`
    const resp = await fetch(`${apiBase}${path}`, { ...options, headers })
    if (!resp.ok) throw new Error(await resp.text())
    return await resp.json()
  } catch (e) {
    pushToast('error', String(e.message || '请求失败').slice(0, 200))
    if (String(e.message).includes('401')) logout()
    throw e
  } finally { loading.value = false }
}

function pageParams(k) {
  const s = pager[k]
  const params = new URLSearchParams({ page: String(s.page), page_size: String(s.page_size), keyword: (s.keyword || '').trim(), exact: String(s.exact) })
  if (k === 'llmTasks' && s.status) params.set('status', s.status)
  if ((k === 'llmTasks' || k === 'backtests') && s.date_from) params.set('date_from', s.date_from)
  if ((k === 'llmTasks' || k === 'backtests') && s.date_to) params.set('date_to', s.date_to)
  return params
}
function listRef(k) {
  return { users, models, prompts, dataSources, datasets, features: featureRules, strategies, backtests, llmTasks, companyProfiles }[k]
}
function scheduleTaskCompanyProfileSearch() {
  clearTimeout(companyProfileSearchTimer)
  companyProfileSearchTimer = setTimeout(searchTaskCompanyProfiles, 250)
}
async function searchTaskCompanyProfiles() {
  const params = new URLSearchParams({ page: '1', page_size: '20', keyword: companyProfileSearch.value.trim(), exact: 'false' })
  const r = await request(`/company-profiles?${params.toString()}`)
  companyProfileSearchResults.value = r.items || []
}

async function loadPaged(k, path, target = null) {
  const seq = ++listRequestSeq[k]
  listLoading[k] = true
  listError[k] = false
  try {
    const r = await request(`${path}?${pageParams(k).toString()}`)
    if (seq !== listRequestSeq[k]) return
    const list = target && Object.prototype.hasOwnProperty.call(target, 'value') ? target : listRef(k)
    list.value = Array.isArray(r.items) ? r.items : []
    totals[k] = Number(r.total || 0)
  } catch { /* 错误已由 request 通过 Toast 提示 */
    if (seq === listRequestSeq[k]) listError[k] = true
  }
  finally { if (seq === listRequestSeq[k]) listLoading[k] = false }
}
function retryList(k) {
  const pathMap = { users: '/users', models: '/models', prompts: '/prompts', llmTasks: '/llm-tasks', companyProfiles: '/company-profiles', dataSources: '/data-sources', datasets: '/datasets', features: '/features', strategies: '/strategies', backtests: '/backtests' }
  if (pathMap[k]) loadPaged(k, pathMap[k])
}
// CSV 导出：rows 为对象数组，columns 为 [{key,label}]，仅导出当前页数据
function exportCsv(filename, rows, columns) {
  if (!rows || !rows.length) { pushToast('error', '没有可导出的数据'); return }
  const escape = (v) => {
    if (v === null || v === undefined) return ''
    const s = typeof v === 'object' ? JSON.stringify(v) : String(v)
    return /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s
  }
  const header = columns.map(c => escape(c.label)).join(',')
  const body = rows.map(r => columns.map(c => escape(r[c.key])).join(',')).join('\n')
  const bom = '\uFEFF'
  const blob = new Blob([bom + header + '\n' + body], { type: 'text/csv;charset=utf-8;' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url; a.download = filename
  document.body.appendChild(a); a.click(); document.body.removeChild(a)
  URL.revokeObjectURL(url)
  pushToast('success', `已导出 ${rows.length} 条数据`)
}
async function loadCurrentTab() {
  const map = {
    users: ['/users', users], models: ['/models', models], prompts: ['/prompts', prompts], llmTasks: ['/llm-tasks', llmTasks],
    companyProfiles: ['/company-profiles', companyProfiles], dataSources: ['/data-sources', dataSources], datasets: ['/datasets', datasets], features: ['/features', featureRules],
    strategies: ['/strategies', strategies], backtests: ['/backtests', backtests],
  }
  const cfg = map[activeTab.value]
  if (cfg) await loadPaged(activeTab.value, cfg[0], cfg[1])
}
async function loadDashboardTotals() {
  const params = 'page=1&page_size=1&keyword=&exact=false'
  const loadTotal = (path, key) => request(`${path}?${params}`).then(r => { dashboardTotals[key] = Number(r.total || 0) })
  const calls = [
    isAdmin.value ? loadTotal('/users', 'users') : Promise.resolve(),
    loadTotal('/models', 'models'),
    loadTotal('/prompts', 'prompts'),
    loadTotal('/llm-tasks', 'llmTasks'),
    loadTotal('/company-profiles', 'companyProfiles'),
    loadTotal('/data-sources', 'dataSources'),
    loadTotal('/datasets', 'datasets'),
    loadTotal('/features', 'features'),
    loadTotal('/strategies', 'strategies'),
    loadTotal('/backtests', 'backtests'),
  ]
  await Promise.all(calls)
}

// ── 总览趋势图：从后端 /stats/trends 拉取每个分组的累计折线数据 ──
async function loadTrendGroup(g) {
  try {
    const r = await request(`/stats/trends?days=${g.days}&metrics=${encodeURIComponent(g.metrics)}`)
    g.data = { dates: r.dates || [], series: r.series || [] }
    await nextTick()
    renderTrendChart(g)
  } catch (e) {
    // 趋势接口失败时不影响主流程
  }
}
async function loadAllTrends() {
  await Promise.all(trendGroups.map(g => loadTrendGroup(g)))
}
// 点击图例切换某条折线的显示/隐藏
function toggleSeries(g, key) {
  if (g.hidden.has(key)) g.hidden.delete(key)
  else g.hidden.add(key)
  renderTrendChart(g)
}
// 渲染单个趋势折线图（横轴为日期）
function renderTrendChart(g) {
  const canvas = document.getElementById('trend-' + g.key)
  if (!canvas) return
  const dpr = window.devicePixelRatio || 1
  const w = Math.max(canvas.clientWidth || canvas.parentElement?.clientWidth || 600, 320)
  const h = 220; const pad = { top: 16, right: 16, bottom: 32, left: 48 }
  canvas.width = w * dpr; canvas.height = h * dpr
  canvas.style.width = w + 'px'; canvas.style.height = h + 'px'
  const ctx = canvas.getContext('2d')
  ctx.clearRect(0, 0, canvas.width, canvas.height)
  ctx.scale(dpr, dpr)
  const pw = w - pad.left - pad.right; const ph = h - pad.top - pad.bottom
  const labels = g.data.dates || []
  const allSeries = g.data.series || []
  // 仅渲染未被隐藏的系列（点击图例可切换显示）
  const series = allSeries.filter(s => !g.hidden.has(s.key))
  const dimColor = getComputedStyle(document.documentElement).getPropertyValue('--text-dim').trim() || '#94a0b8'
  const gridColor = theme.value === 'dark' ? 'rgba(148, 160, 184, 0.08)' : 'rgba(148, 160, 184, 0.12)'
  if (!labels.length || !series.length) {
    ctx.fillStyle = dimColor; ctx.font = '12px sans-serif'; ctx.textAlign = 'center'
    ctx.fillText('暂无数据', w / 2, h / 2)
    return
  }
  let allVals = []
  series.forEach(s => s.data.forEach(v => allVals.push(v)))
  const minY = Math.min(...allVals, 0)
  const maxY = Math.max(...allVals, 1)
  const yRange = (maxY - minY) || 1
  const sx = (i) => pad.left + (labels.length > 1 ? (i / (labels.length - 1)) * pw : pw / 2)
  const sy = (v) => pad.top + ph - ((v - minY) / yRange) * ph
  // 网格线
  ctx.strokeStyle = gridColor; ctx.lineWidth = 1
  for (let i = 0; i <= 4; i++) {
    const y = pad.top + (ph * i) / 4
    ctx.beginPath(); ctx.moveTo(pad.left, y); ctx.lineTo(w - pad.right, y); ctx.stroke()
  }
  // Y 轴标签
  ctx.fillStyle = dimColor; ctx.font = '11px sans-serif'; ctx.textAlign = 'right'
  for (let i = 0; i <= 4; i++) {
    const val = minY + (yRange * i) / 4
    ctx.fillText(Math.round(val), pad.left - 8, pad.top + ph - (ph * i) / 4 + 4)
  }
  // X 轴日期标签
  ctx.textAlign = 'center'
  const maxLabels = Math.min(labels.length, 6)
  const step = Math.max(1, Math.floor(labels.length / maxLabels))
  for (let i = 0; i < labels.length; i += step) {
    const lbl = String(labels[i] || '')
    const short = lbl.length > 10 ? lbl.slice(5) : lbl // MM-DD
    ctx.fillText(short, sx(i), h - 8)
  }
  // 折线 + 区域填充
  series.forEach((s) => {
    const color = trendColors[s.key] || '#2563eb'
    // 区域渐变填充
    const grad = ctx.createLinearGradient(0, pad.top, 0, pad.top + ph)
    grad.addColorStop(0, color + '33')
    grad.addColorStop(1, color + '00')
    ctx.fillStyle = grad
    ctx.beginPath()
    s.data.forEach((v, i) => { const x = sx(i), y = sy(v); i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y) })
    ctx.lineTo(sx(s.data.length - 1), pad.top + ph)
    ctx.lineTo(sx(0), pad.top + ph)
    ctx.closePath()
    ctx.fill()
    // 折线
    ctx.strokeStyle = color; ctx.lineWidth = 2; ctx.beginPath()
    s.data.forEach((v, i) => { const x = sx(i), y = sy(v); i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y) })
    ctx.stroke()
    // 数据点
    ctx.fillStyle = color
    s.data.forEach((v, i) => { ctx.beginPath(); ctx.arc(sx(i), sy(v), 2.5, 0, Math.PI * 2); ctx.fill() })
  })
}
async function refreshAll() {
  health.value = await request('/health')
  roles.value = await request('/roles')
  await loadDashboardTotals()
  if (isAdmin.value) await loadPaged('users', '/users', users)
  await Promise.all([
    loadPaged('models', '/models', models),
    loadPaged('prompts', '/prompts', prompts),
    loadPaged('dataSources', '/data-sources', dataSources),
    loadPaged('datasets', '/datasets', datasets),
    loadPaged('features', '/features', featureRules),
    loadPaged('llmTasks', '/llm-tasks', llmTasks),
    loadPaged('companyProfiles', '/company-profiles', companyProfiles),
    loadPaged('strategies', '/strategies', strategies),
    loadPaged('backtests', '/backtests', backtests),
  ])
  if (!isAdmin.value && activeTab.value === 'users') activeTab.value = 'dashboard'
  loadAllTrends() // 非阻塞加载趋势图
}
async function login() {
  const r = await request('/auth/login', { method: 'POST', headers: jsonHeaders(), body: JSON.stringify(loginForm.value) })
  token.value = r.token; currentUser.value = r.user
  localStorage.setItem('qts_token', r.token); localStorage.setItem('qts_user', JSON.stringify(r.user))
  await refreshAll()
}
function logout() {
  token.value = ''; currentUser.value = null
  localStorage.removeItem('qts_token'); localStorage.removeItem('qts_user')
}
function closeModal() { modal.value = null; datasetDropdownId.value = null }
function jsonHeaders() { return { 'Content-Type': 'application/json' } }
function parseIdList(raw) {
  try { return Array.isArray(raw) ? raw : JSON.parse(raw || '[]') } catch { return [] }
}
function resetCompanyProfileForm() {
  return { company_name: '', industry: '', recent_profit: '', employee_turnover_rate: '', shareholder_changes: '', recent_development: '', cash_collection_profitability: '', source_type: 'manual', source_url: '', source_method: 'GET', request_params: '{}', request_headers: '{}', request_body: '{}', database_config: '{}', fetch_enabled: false, fetch_interval_minutes: 1440, raw_content: '', status: 'active' }
}
function setFetchIntervalFields(minutes = 1440) {
  const m = Number(minutes || 1440)
  if (m % 1440 === 0) { fetchIntervalValue.value = m / 1440; fetchIntervalUnit.value = 'day' }
  else if (m % 60 === 0) { fetchIntervalValue.value = m / 60; fetchIntervalUnit.value = 'hour' }
  else { fetchIntervalValue.value = m; fetchIntervalUnit.value = 'minute' }
}
function fetchIntervalMinutes() {
  const value = Math.max(1, Number(fetchIntervalValue.value || 1))
  return fetchIntervalUnit.value === 'day' ? value * 1440 : fetchIntervalUnit.value === 'hour' ? value * 60 : value
}
function toggleSelectedCompanyProfile(profile) {
  if (modalMode.value === 'view') return
  const id = profile.id
  if (llmTaskForm.value.company_profile_ids.includes(id)) removeSelectedCompanyProfile(id)
  else {
    llmTaskForm.value.company_profile_ids.push(id)
    if (!selectedCompanyProfileCache.value.some(p => p.id === id)) selectedCompanyProfileCache.value.push(profile)
  }
}
function removeSelectedCompanyProfile(id) {
  llmTaskForm.value.company_profile_ids = llmTaskForm.value.company_profile_ids.filter(v => v !== id)
}

function openModal(name, mode = 'create', item = null) {
  modalMode.value = mode; selectedItem.value = item
  if (name === 'profile') profileForm.value = { username: currentUser.value.username, email: currentUser.value.email, password: '' }
  if (item && name === 'user') userForm.value = { username: item.username, email: item.email, password: '', role_id: item.role_id }
  if (name === 'model') modelForm.value = item ? { name: item.name, provider: item.provider, endpoint: item.endpoint, api_key_alias: item.api_key_alias, description: item.description || '', status: item.status } : { name: '', provider: 'OpenAI', endpoint: '', api_key_alias: '', description: '', status: 'active' }
  if (item && name === 'prompt') promptForm.value = { name: item.name, scenario: item.scenario, content: item.content, model_id: item.model_id }
  if (item && name === 'source') {
    sourceType.value = item.source_type; sourceForm.value.name = item.name; sourceForm.value.status = item.status
    sourceForm.value[item.source_type] = JSON.parse(item.config || '{}')
  }
  if (item && name === 'dataset') datasetName.value = item.name
  if (item && name === 'featureRule') featureRuleForm.value = item ? { name: item.name, category: item.category, expression: item.expression, description: item.description, enabled: item.enabled } : { name: '', category: 'custom', expression: '', description: '', enabled: true }
  if (name === 'renameColumns') { selectedItem.value = item; renameForm.value = { column_mapping_text: '' } }
  if (name === 'splitIndex') { selectedItem.value = item; splitForm.value = { column: '', separator: '-', new_columns_text: '' } }
  if (name === 'customFeatures') { selectedItem.value = item; customFeatureForm.value = { builtin_features: [], feature_ids: [], custom_rules: [] }; newCustomRule.value = { name: '', expression: '' } }
  if (name === 'strategy') strategyForm.value = item ? { name: item.name, description: item.description, version: item.version, status: item.status, enabled: item.enabled } : { name: '', description: '', version: '1.0.0', status: 'draft', enabled: true }
  if (name === 'llmTask') { llmTaskForm.value = item ? { name: item.name, description: item.description || '', model_id: item.model_id, prompt_id: item.prompt_id, company_profile_ids: parseIdList(item.company_profile_ids), raw_input: item.raw_input || '', status: item.status || 'pending' } : { name: '', description: '', model_id: models.value[0]?.id || null, prompt_id: prompts.value[0]?.id || null, company_profile_ids: [], raw_input: '', status: 'pending' }; companyProfileSearch.value = ''; companyProfileSearchResults.value = companyProfiles.value.slice(0, 20); selectedCompanyProfileCache.value = companyProfiles.value.filter(p => llmTaskForm.value.company_profile_ids.includes(p.id)) }
  if (name === 'companyProfile') { companyProfileForm.value = item ? { ...resetCompanyProfileForm(), ...item } : resetCompanyProfileForm(); setFetchIntervalFields(companyProfileForm.value.fetch_interval_minutes) }
  if (name === 'llmTaskDetail' && item) selectedItem.value = item
  if (name === 'detail' && item) selectedItem.value = item
  if (name === 'backtestDetail' && item) selectedItem.value = item
  if (name === 'backtestEdit' && item) backtestEditForm.value = { name: item.name || '', description: item.description || '' }
  if (name === 'datasetChart' && item) { selectedItem.value = item; chartColumns.value = []; chartIndexColumn.value = ''; datasetChartSeries.value = null }
  if (name === 'backtestChart' && item) selectedItem.value = item
  modal.value = name
}

// ── Save / Action functions ──
async function saveUser() {
  const path = modalMode.value === 'edit' ? `/users/${selectedItem.value.id}` : '/users'
  await request(path, { method: modalMode.value === 'edit' ? 'PUT' : 'POST', headers: jsonHeaders(), body: JSON.stringify(userForm.value) })
  userForm.value = { username: '', email: '', password: '', role_id: 1 }; closeModal(); await refreshAll()
}
async function updateProfile() {
  const r = await request('/auth/me', { method: 'PUT', headers: jsonHeaders(), body: JSON.stringify(profileForm.value) })
  currentUser.value = r; localStorage.setItem('qts_user', JSON.stringify(r)); closeModal(); await refreshAll()
}
async function saveModel() {
  const path = modalMode.value === 'edit' ? `/models/${selectedItem.value.id}` : '/models'
  await request(path, { method: modalMode.value === 'edit' ? 'PUT' : 'POST', headers: jsonHeaders(), body: JSON.stringify(modelForm.value) })
  modelForm.value = { name: '', provider: 'OpenAI', endpoint: '', api_key_alias: '', description: '', status: 'active' }; closeModal(); await refreshAll()
}
async function savePrompt() {
  const path = modalMode.value === 'edit' ? `/prompts/${selectedItem.value.id}` : '/prompts'
  await request(path, { method: modalMode.value === 'edit' ? 'PUT' : 'POST', headers: jsonHeaders(), body: JSON.stringify({ ...promptForm.value, model_id: promptForm.value.model_id || null }) })
  promptForm.value = { name: '', scenario: 'strategy_research', content: '', model_id: null }; closeModal(); await refreshAll()
}
function sourcePayload() { return { name: sourceForm.value.name, source_type: sourceType.value, status: sourceForm.value.status, config: sourceForm.value[sourceType.value] } }
async function saveSource() {
  const path = modalMode.value === 'edit' ? `/data-sources/${selectedItem.value.id}` : '/data-sources'
  await request(path, { method: modalMode.value === 'edit' ? 'PUT' : 'POST', headers: jsonHeaders(), body: JSON.stringify(sourcePayload()) })
  sourceForm.value.name = ''; closeModal(); await refreshAll()
}
async function uploadDataset() {
  const form = new FormData(); form.append('file', datasetFile.value)
  await request(`/datasets/upload?name=${encodeURIComponent(datasetName.value)}`, { method: 'POST', body: form })
  datasetName.value = ''; datasetFile.value = null; closeModal(); await refreshAll()
}
function parseJson(v) { return v ? JSON.parse(v) : {} }
async function importApiDataset() {
  await request('/datasets/from-api', { method: 'POST', headers: jsonHeaders(), body: JSON.stringify({ name: apiDataset.value.name, url: apiDataset.value.url, method: apiDataset.value.method, params: parseJson(apiDataset.value.params), headers: parseJson(apiDataset.value.headers), body: parseJson(apiDataset.value.body), source_id: apiDataset.value.source_id || null }) })
  apiDataset.value = { name: '', url: '', method: 'GET', params: '{}', headers: '{}', body: '{}', source_id: null, path: '' }; closeModal(); await refreshAll()
}
async function importFromSource() {
  await request('/datasets/from-source', { method: 'POST', headers: jsonHeaders(), body: JSON.stringify({ name: apiDataset.value.name, source_id: apiDataset.value.source_id, method: apiDataset.value.method, path: apiDataset.value.path, params: parseJson(apiDataset.value.params), headers: parseJson(apiDataset.value.headers), body: parseJson(apiDataset.value.body) }) })
  closeModal(); await refreshAll()
}
async function uploadStrategy() {
  const form = new FormData(); form.append('file', strategyFile.value)
  await request(`/strategies/upload?${new URLSearchParams(strategyForm.value).toString()}`, { method: 'POST', body: form })
  strategyForm.value = { name: '', description: '', version: '1.0.0', status: 'draft', enabled: true }; strategyFile.value = null; closeModal(); await refreshAll()
}
async function saveStrategy() {
  await request(`/strategies/${selectedItem.value.id}`, { method: 'PUT', headers: jsonHeaders(), body: JSON.stringify(strategyForm.value) })
  closeModal(); await refreshAll()
}
async function saveLlmTask() {
  const path = modalMode.value === 'edit' ? `/llm-tasks/${selectedItem.value.id}` : '/llm-tasks'
  await request(path, { method: modalMode.value === 'edit' ? 'PUT' : 'POST', headers: jsonHeaders(), body: JSON.stringify(llmTaskForm.value) })
  closeModal(); await refreshAll()
}
function companyProfilePayload() {
  const payload = { ...companyProfileForm.value, fetch_interval_minutes: fetchIntervalMinutes() }
  if (payload.source_type !== 'url') {
    payload.source_url = ''; payload.source_method = 'GET'; payload.request_params = '{}'; payload.request_headers = '{}'; payload.request_body = '{}'
  }
  if (payload.source_type === 'url' && payload.source_method !== 'POST') payload.request_body = '{}'
  if (payload.source_type !== 'database') payload.database_config = '{}'
  if (payload.source_type === 'manual') payload.fetch_enabled = false
  return payload
}
async function saveCompanyProfile() {
  const path = modalMode.value === 'edit' ? `/company-profiles/${selectedItem.value.id}` : '/company-profiles'
  await request(path, { method: modalMode.value === 'edit' ? 'PUT' : 'POST', headers: jsonHeaders(), body: JSON.stringify(companyProfilePayload()) })
  closeModal(); await refreshAll()
}
async function fetchCompanyProfile(id) {
  await request(`/company-profiles/${id}/fetch`, { method: 'POST' })
  await refreshAll()
}
async function rerunLlmTask(id) {
  await request(`/llm-tasks/${id}/run`, { method: 'POST' })
  await refreshAll()
}
async function runBacktest() {
  await request('/backtests', { method: 'POST', headers: jsonHeaders(), body: JSON.stringify(backtestForm.value) })
  backtestForm.value = { name: '', description: '', strategy_id: null, dataset_id: null, initial_cash: 1000000, commission_rate: 0.0003, slippage_rate: 0.0002, market_impact_rate: 0.0001 }
  closeModal(); await refreshAll()
}
async function rerunBacktest(id) {
  const item = await request(`/backtests/${id}/rerun`, { method: 'POST' })
  await refreshAll()
  if (item?.id) await fetchBacktestChart(item.id)
}
async function updateBacktest() {
  await request(`/backtests/${selectedItem.value.id}`, { method: 'PUT', headers: jsonHeaders(), body: JSON.stringify(backtestEditForm.value) })
  closeModal(); await refreshAll()
}
async function removeBacktest(id) { await request(`/backtests/${id}`, { method: 'DELETE' }); pushToast('success', '回测已删除'); await refreshAll() }

async function transformDataset(id, action) {
  if (action === 'features') { selectedItem.value = datasets.value.find(d => d.id === id); openModal('customFeatures', 'create', selectedItem.value); return }
  await request(`/datasets/${id}/${action}`, { method: 'POST' }); await refreshAll()
}
async function renameColumns() {
  const lines = renameForm.value.column_mapping_text.trim().split('\n').filter(Boolean); const mapping = {}
  for (const line of lines) { const [oldCol, newCol] = line.split(/\s*->\s*/).map(s => s.trim()); if (oldCol && newCol) mapping[oldCol] = newCol }
  if (!Object.keys(mapping).length) { pushToast('error', '请输入有效的列映射，格式：旧列名 -> 新列名'); return }
  await request(`/datasets/${selectedItem.value.id}/rename-columns`, { method: 'POST', headers: jsonHeaders(), body: JSON.stringify({ column_mapping: mapping }) })
  closeModal(); await refreshAll()
}
async function splitIndex() {
  const newCols = splitForm.value.new_columns_text.split(',').map(s => s.trim()).filter(Boolean)
  if (!splitForm.value.column || !newCols.length) { pushToast('error', '请填写源列名和目标列名'); return }
  await request(`/datasets/${selectedItem.value.id}/split-index`, { method: 'POST', headers: jsonHeaders(), body: JSON.stringify({ column: splitForm.value.column, separator: splitForm.value.separator, new_columns: newCols }) })
  closeModal(); await refreshAll()
}
async function saveFeatureRule() {
  const path = modalMode.value === 'edit' ? `/features/${selectedItem.value.id}` : '/features'
  await request(path, { method: modalMode.value === 'edit' ? 'PUT' : 'POST', headers: jsonHeaders(), body: JSON.stringify(featureRuleForm.value) })
  featureRuleForm.value = { name: '', category: 'custom', expression: '', description: '', enabled: true }; closeModal(); await refreshAll()
}
function addCustomRule() { if (!newCustomRule.value.name.trim() || !newCustomRule.value.expression.trim()) return; customFeatureForm.value.custom_rules.push({ ...newCustomRule.value }); newCustomRule.value = { name: '', expression: '' } }
function removeCustomRule(idx) { customFeatureForm.value.custom_rules.splice(idx, 1) }
async function buildCustomFeaturesForDataset() { await request(`/datasets/${selectedItem.value.id}/custom-features`, { method: 'POST', headers: jsonHeaders(), body: JSON.stringify(customFeatureForm.value) }); closeModal(); await refreshAll() }
async function deleteStrategy(id) { confirmAction('确定删除该策略吗？此操作不可恢复。', async () => { try { await request(`/strategies/${id}`, { method: 'DELETE' }); pushToast('success', '策略已删除'); await refreshAll() } catch {} }) }
// 删除前弹确认框，确认后执行删除
function removeItem(path, label = '该项') { confirmAction(`确定删除${label}吗？此操作不可恢复。`, async () => { try { await request(path, { method: 'DELETE' }); pushToast('success', `${label}已删除`); await refreshAll() } catch {} }) }
async function previewDataset(d) { selectedItem.value = d; datasetPreview.value = await request(`/datasets/${d.id}/preview?limit=20`); modal.value = 'preview' }
function toggleDatasetDropdown(id) { datasetDropdownId.value = datasetDropdownId.value === id ? null : id }
async function toggleEnabled(type, id) { await request(`/${type}/${id}/toggle`, { method: 'PUT' }); await refreshAll() }
async function searchList(k, path) {
  pager[k].keyword = (pager[k].keyword || '').trim()
  pager[k].page = 1
  await loadPaged(k, path)
}
async function clearSearch(k, path) {
  pager[k].keyword = ''
  pager[k].exact = false
  pager[k].page = 1
  await loadPaged(k, path)
}
function pageCount(k) { return Math.max(Math.ceil(totals[k] / pager[k].page_size), 1) }
async function changePage(k, path, target, d) { pager[k].page = Math.min(Math.max(pager[k].page + d, 1), pageCount(k)); await loadPaged(k, path, target) }
async function changePageSize(k, path, target, evt) { pager[k].page_size = Number(evt.target.value); pager[k].page = 1; await loadPaged(k, path, target) }
function safeParseMetrics(raw) {
  try { return JSON.parse(raw) } catch { return {} }
}
function metricVal(raw, key, fmt = 'percent') {
  const m = safeParseMetrics(raw)
  const v = m[key]
  if (v === undefined || v === null) return '-'
  return fmt === 'percent' ? `${(Number(v) * 100).toFixed(2)}%` : Number(v).toFixed(2)
}
function formatPercent(v) { return `${(Number(v || 0) * 100).toFixed(2)}%` }
function formatSeconds(ms) { return `${(Number(ms || 0) / 1000).toFixed(2)}s` }
function formatDate(d) { if (!d) return '-'; return new Date(d).toLocaleString('zh-CN') }

// ── Chart actions ──
async function fetchBacktestChart(id) {
  const r = await request(`/backtests/${id}/equity-curve`)
  openModal('backtestChart', 'view', backtests.value.find(b => b.id === id))
  backtestChartData.value = (r.data || []).map(v => {
    if (typeof v === 'object' && v !== null) return v
    const n = Number(v)
    return { equity: Number.isFinite(n) ? n : 0 }
  })
  backtestChartSeries.value = { equity: true, daily_return: false, position: false }
  await nextTick()
  drawBacktestChart(0)
}

function drawBacktestChart(retries = 0) {
  const canvas = document.getElementById('equityChart')
  // 等待 DOM 渲染完成，最多重试 20 次（约 320ms）
  if (!canvas || !canvas.clientWidth) {
    if (retries < 20) { requestAnimationFrame(() => drawBacktestChart(retries + 1)) }
    return
  }
  const labels = backtestChartData.value.map((_, i) => i)
  const seriesLabels = { equity: '资金曲线', daily_return: '日收益率', position: '仓位信号' }
  const datasets = []
  for (const key of ['equity', 'daily_return', 'position']) {
    if (backtestChartSeries.value[key]) {
      datasets.push({ label: seriesLabels[key], data: backtestChartData.value.map(p => Number(p[key] ?? 0)) })
    }
  }
  if (datasets.length) renderLineChart('equityChart', labels, datasets)
}

async function fetchDatasetChartColumnNames(d) {
  const preview = await request(`/datasets/${d.id}/preview?limit=5`)
  selectedItem.value = { ...d, columns: preview.columns || [] }
  chartColumns.value = []; chartIndexColumn.value = ''; datasetChartSeries.value = null
  openModal('datasetChart', 'create', selectedItem.value)
}

async function drawDatasetChart() {
  if (!chartColumns.value.length) { pushToast('error', '请至少选择一个数值列'); return }
  const preview = await request(`/datasets/${selectedItem.value.id}/preview?limit=100`)
  const rows = preview.rows || []
  const idxCol = chartIndexColumn.value || (rows.length > 0 ? Object.keys(rows[0])[0] : '')
  const labels = rows.map((r, i) => r[idxCol] !== undefined ? String(r[idxCol]) : String(i))
  const datasets = chartColumns.value.map(col => {
    const data = rows.map(r => { const v = parseFloat(r[col]); return isNaN(v) ? 0 : v })
    return { label: String(col), data }
  })
  datasetChartSeries.value = { labels, datasets }
  await nextTick()
  // 等待 canvas 渲染完成再绘制
  requestAnimationFrame(() => {
    requestAnimationFrame(() => renderLineChart('datasetChartCanvas', labels, datasets))
  })
}

onMounted(async () => { if (token.value) await refreshAll().catch(logout) })
// 切换回总览页时重新渲染趋势图（canvas 可能因 v-if 重建）
watch(activeTab, (v) => { if (v === 'dashboard') nextTick(() => trendGroups.forEach(g => renderTrendChart(g))) })
// 窗口尺寸变化时重绘趋势图
function handleResize() { if (activeTab.value === 'dashboard') trendGroups.forEach(g => renderTrendChart(g)) }
let resizeTimer = null
onMounted(() => { window.addEventListener('resize', () => { clearTimeout(resizeTimer); resizeTimer = setTimeout(handleResize, 150) }) })
onUnmounted(() => { window.removeEventListener('resize', handleResize); clearTimeout(resizeTimer) })
</script>

<template>
  <!-- Login -->
  <main v-if="!token" class="login-page">
    <div class="login-box">
      <div class="login-logo">QT</div>
      <h1>量化交易系统</h1>
      <p class="login-sub">AI Quant Research Platform</p>
      <input v-model="loginForm.username" placeholder="用户名" class="field" />
      <input v-model="loginForm.password" placeholder="密码" type="password" class="field" @keyup.enter="login" />
      <button class="btn btn-primary btn-block" @click="login">登录系统</button>
      <p v-if="message" class="msg msg-error">{{ message }}</p>
    </div>
  </main>

  <!-- Main Shell -->
  <main v-else class="shell">
    <aside class="sidebar">
      <div class="sidebar-brand"><span class="brand-icon">QT</span><div><h1>量化交易系统</h1><p>AI Quant Console</p></div></div>
      <nav class="nav-main">
        <div v-for="g in navGroups" :key="g.label" class="nav-group">
          <div class="nav-section-label">{{ g.label }}</div>
          <button v-for="t in g.tabs" :key="t[0]" :class="{ active: activeTab === t[0] }" @click="activeTab = t[0]">{{ t[1] }}</button>
        </div>
      </nav>
      <div class="sidebar-storage"><span>时序存储</span><strong>{{ health?.storage?.backend || '--' }}</strong></div>
      <nav class="nav-account">
        <button v-for="t in accountTabs" :key="t[0]" :class="{ active: activeTab === t[0] }" @click="activeTab = t[0]">{{ t[1] }}</button>
        <button class="btn-logout" @click="logout">退出登录</button>
      </nav>
    </aside>

    <section class="content" @click="datasetDropdownId = null">
      <header class="topbar"><div><span class="topbar-eyebrow">{{ currentTab?.[1] }}</span></div><div class="topbar-actions"><span class="pill" :class="{ 'pill-busy': loading }">{{ loading ? '处理中' : '就绪' }}</span><button class="theme-toggle" @click="toggleTheme" :title="theme === 'dark' ? '切换到亮色' : '切换到暗色'">{{ theme === 'dark' ? '☀' : '☾' }}</button><span class="user-tag">{{ currentUser?.username }}</span></div></header>

      <!-- Dashboard -->
      <section v-if="activeTab === 'dashboard'" class="tab">
        <div class="hero"><div class="hero-text"><h2>策略研究与回测控制台</h2><p>集中管理数据、模型、提示词和策略脚本，快速完成清洗、特征生成与历史回测。</p></div><div class="hero-dots"><span></span><span></span><span></span><span></span></div></div>
        <div class="grid-4">
          <div class="stat-card stat-clickable t-blue" @click="activeTab='users'"><span>用户</span><strong>{{ dashboardTotals.users }}</strong><em>RBAC</em></div><div class="stat-card stat-clickable t-violet" @click="activeTab='models'"><span>大模型</span><strong>{{ dashboardTotals.models }}</strong><em>LLM</em></div>
          <div class="stat-card stat-clickable t-cyan" @click="activeTab='prompts'"><span>提示词</span><strong>{{ dashboardTotals.prompts }}</strong><em>Prompt</em></div><div class="stat-card stat-clickable t-blue" @click="activeTab='llmTasks'"><span>大模型任务</span><strong>{{ dashboardTotals.llmTasks }}</strong><em>Tasks</em></div>
          <div class="stat-card stat-clickable t-violet" @click="activeTab='companyProfiles'"><span>公司资料</span><strong>{{ dashboardTotals.companyProfiles }}</strong><em>Profiles</em></div><div class="stat-card stat-clickable t-cyan" @click="activeTab='data'"><span>数据源</span><strong>{{ dashboardTotals.dataSources }}</strong><em>Sources</em></div>
          <div class="stat-card stat-clickable t-green" @click="activeTab='datasets'"><span>数据集</span><strong>{{ dashboardTotals.datasets }}</strong><em>Data Lake</em></div><div class="stat-card stat-clickable t-amber" @click="activeTab='features'"><span>特征规则</span><strong>{{ dashboardTotals.features }}</strong><em>Features</em></div>
          <div class="stat-card stat-clickable t-violet" @click="activeTab='strategies'"><span>策略</span><strong>{{ dashboardTotals.strategies }}</strong><em>Python</em></div><div class="stat-card stat-clickable t-red" @click="activeTab='backtests'"><span>回测</span><strong>{{ dashboardTotals.backtests }}</strong><em>Reports</em></div>
          <div class="stat-card stat-accent"><span>最新年化收益</span><strong>{{ backtests[0] ? metricVal(backtests[0].metrics, 'annualized_return') : '--' }}</strong><em>KPI</em></div>
          <div class="stat-card stat-accent"><span>最大回撤</span><strong>{{ backtests[0] ? metricVal(backtests[0].metrics, 'max_drawdown') : '--' }}</strong><em>Risk</em></div>
          <div class="stat-card stat-accent"><span>夏普比率</span><strong>{{ backtests[0] ? metricVal(backtests[0].metrics, 'sharpe_ratio', 'number') : '--' }}</strong><em>Alpha</em></div>
          <div class="stat-card stat-accent"><span>胜率</span><strong>{{ backtests[0] ? metricVal(backtests[0].metrics, 'win_rate') : '--' }}</strong><em>Trades</em></div>
        </div>

        <!-- 趋势折线图：横轴为日期 -->
        <div class="grid-2">
          <div v-for="g in trendGroups" :key="g.key" class="chart-card">
            <div class="chart-card-header">
              <div class="chart-card-title">{{ g.title }}<small>{{ g.subtitle }}</small></div>
              <div class="chart-legend">
                <span v-for="s in g.data.series" :key="s.key" class="chart-legend-item" :class="{ off: g.hidden.has(s.key) }" @click="toggleSeries(g, s.key)" :title="g.hidden.has(s.key) ? '点击显示' : '点击隐藏'">
                  <span class="chart-legend-dot" :style="{ background: trendColors[s.key] || '#2563eb' }"></span>{{ s.label }}
                </span>
              </div>
            </div>
            <div class="chart-card-canvas-wrap"><canvas :id="'trend-' + g.key"></canvas></div>
          </div>
        </div>
      </section>

      <!-- Profile -->
      <section v-if="activeTab === 'profile'" class="tab"><div class="card" style="max-width:480px"><h3>{{ currentUser?.username }}</h3><p class="text-muted">{{ currentUser?.email || '未设置邮箱' }}</p><button class="btn btn-secondary" @click="openModal('profile')">编辑个人信息</button></div></section>

      <!-- Users -->
      <section v-if="activeTab === 'users'" class="tab">
        <div class="card">
          <div class="toolbar">
            <div class="toolbar-search"><input v-model="pager.users.keyword" placeholder="搜索用户名/邮箱" class="field" @keyup.enter="searchList('users','/users',users)" /><label class="checkbox-label"><input type="checkbox" v-model="pager.users.exact" @change="searchList('users','/users',users)" />精确</label><button class="btn btn-secondary" @click="searchList('users','/users',users)">搜索</button><button v-if="pager.users.keyword" class="btn btn-ghost" @click="clearSearch('users','/users',users)">清空</button></div>
            <button class="btn btn-primary" @click="openModal('user')">新增用户</button><button class="btn btn-secondary" @click="exportCsv('users.csv', users, [{key:'id',label:'ID'},{key:'username',label:'用户名'},{key:'email',label:'邮箱'},{key:'role_id',label:'角色ID'},{key:'created_at',label:'创建时间'}])">导出</button>
          </div>
          <table><thead><tr><th>用户名</th><th>邮箱</th><th>角色</th><th>创建时间</th><th>操作</th></tr></thead>
            <tbody>
              <template v-if="listLoading.users"><tr v-for="n in 5" :key="'sk'+n" class="skeleton-row"><td colspan="99"><span class="skeleton"></span></td></tr></template>
              <template v-else>
            <tr v-for="u in users" :key="u.id">
              <td>{{ u.username }}</td><td>{{ u.email }}</td><td><span class="badge">{{ roles.find(r => r.id === u.role_id)?.name }}</span></td><td class="text-muted text-sm">{{ formatDate(u.created_at) }}</td>
              <td class="actions" style="white-space:nowrap"><button class="btn btn-sm btn-ghost" @click="openModal('user','view',u)">查看</button><button class="btn btn-sm btn-ghost" @click="openModal('user','edit',u)">编辑</button><button class="btn btn-sm btn-danger" @click="removeItem(`/users/${u.id}`,'用户')">删除</button></td>
            </tr>
            <tr v-if="listError.users" class="empty-row"><td colspan="99"><span class="empty-row-icon">⚠</span>加载失败 <button class="btn btn-sm btn-secondary" @click="retryList('users')">重试</button></td></tr>
            <tr v-else-if="!users.length" class="empty-row"><td colspan="99"><span class="empty-row-icon">∅</span>暂无数据</td></tr>
              </template>
            </tbody>
          </table>
          <div class="pager">
            <select class="field" style="width:auto" @change="changePageSize('users','/users',users,$event)" :value="pager.users.page_size"><option v-for="s in pageSizes" :key="s" :value="s">{{ s }}条/页</option></select>
            <button class="btn btn-sm btn-ghost" @click="changePage('users','/users',users,-1)" :disabled="pager.users.page<=1">上一页</button>
            <span>{{ pager.users.page }} / {{ pageCount('users') }} · 共 {{ totals.users }} 条</span>
            <button class="btn btn-sm btn-ghost" @click="changePage('users','/users',users,1)" :disabled="pager.users.page>=pageCount('users')">下一页</button>
          </div>
        </div>
      </section>

      <!-- Models -->
      <section v-if="activeTab === 'models'" class="tab">
        <div class="card">
          <div class="toolbar"><div class="toolbar-search"><input v-model="pager.models.keyword" placeholder="搜索模型" class="field" @keyup.enter="searchList('models','/models',models)" /><label class="checkbox-label"><input type="checkbox" v-model="pager.models.exact" @change="searchList('models','/models',models)" />精确</label><button class="btn btn-secondary" @click="searchList('models','/models',models)">搜索</button><button v-if="pager.models.keyword" class="btn btn-ghost" @click="clearSearch('models','/models',models)">清空</button></div><button class="btn btn-primary" @click="openModal('model')">新增模型</button></div>
          <table><thead><tr><th>模型名</th><th>供应商</th><th>Endpoint</th><th>描述</th><th>状态</th><th>操作</th></tr></thead>
            <tbody>
              <template v-if="listLoading.models"><tr v-for="n in 5" :key="'sk'+n" class="skeleton-row"><td colspan="99"><span class="skeleton"></span></td></tr></template>
              <template v-else>
            <tr v-for="m in models" :key="m.id"><td>{{ m.name }}</td><td>{{ m.provider }}</td><td class="text-muted text-sm">{{ m.endpoint || '-' }}</td><td class="text-muted text-sm">{{ m.description || '-' }}</td><td><span class="badge badge-green">{{ m.status }}</span></td><td class="actions" style="white-space:nowrap"><button class="btn btn-sm btn-ghost" @click="openModal('model','view',m)">查看</button><button class="btn btn-sm btn-ghost" @click="openModal('model','edit',m)">编辑</button><button class="btn btn-sm btn-danger" @click="removeItem(`/models/${m.id}`,'大模型')">删除</button></td></tr>
            <tr v-if="listError.models" class="empty-row"><td colspan="99"><span class="empty-row-icon">⚠</span>加载失败 <button class="btn btn-sm btn-secondary" @click="retryList('models')">重试</button></td></tr>
            <tr v-else-if="!models.length" class="empty-row"><td colspan="99"><span class="empty-row-icon">∅</span>暂无数据</td></tr>
              </template>
            </tbody>
          </table>
          <div class="pager">
            <select class="field" style="width:auto" @change="changePageSize('models','/models',models,$event)" :value="pager.models.page_size"><option v-for="s in pageSizes" :key="s" :value="s">{{ s }}条/页</option></select>
            <button class="btn btn-sm btn-ghost" @click="changePage('models','/models',models,-1)" :disabled="pager.models.page<=1">上一页</button>
            <span>{{ pager.models.page }} / {{ pageCount('models') }} · 共 {{ totals.models }} 条</span>
            <button class="btn btn-sm btn-ghost" @click="changePage('models','/models',models,1)" :disabled="pager.models.page>=pageCount('models')">下一页</button>
          </div>
        </div>
      </section>

      <!-- Prompts -->
      <section v-if="activeTab === 'prompts'" class="tab">
        <div class="card">
          <div class="toolbar"><div class="toolbar-search"><input v-model="pager.prompts.keyword" placeholder="搜索提示词" class="field" @keyup.enter="searchList('prompts','/prompts',prompts)" /><label class="checkbox-label"><input type="checkbox" v-model="pager.prompts.exact" @change="searchList('prompts','/prompts',prompts)" />精确</label><button class="btn btn-secondary" @click="searchList('prompts','/prompts',prompts)">搜索</button><button v-if="pager.prompts.keyword" class="btn btn-ghost" @click="clearSearch('prompts','/prompts',prompts)">清空</button></div><button class="btn btn-primary" @click="openModal('prompt')">新增提示词</button></div>
          <table><thead><tr><th>名称</th><th>场景</th><th>关联模型</th><th>内容预览</th><th>操作</th></tr></thead>
            <tbody>
              <template v-if="listLoading.prompts"><tr v-for="n in 5" :key="'sk'+n" class="skeleton-row"><td colspan="99"><span class="skeleton"></span></td></tr></template>
              <template v-else>
            <tr v-for="p in prompts" :key="p.id"><td>{{ p.name }}</td><td>{{ p.scenario }}</td><td>{{ models.find(m => m.id === p.model_id)?.name || '-' }}</td><td class="text-muted text-sm" style="max-width:240px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">{{ p.content }}</td><td class="actions" style="white-space:nowrap"><button class="btn btn-sm btn-ghost" @click="openModal('prompt','view',p)">查看</button><button class="btn btn-sm btn-ghost" @click="openModal('prompt','edit',p)">编辑</button><button class="btn btn-sm btn-danger" @click="removeItem(`/prompts/${p.id}`,'提示词')">删除</button></td></tr>
            <tr v-if="listError.prompts" class="empty-row"><td colspan="99"><span class="empty-row-icon">⚠</span>加载失败 <button class="btn btn-sm btn-secondary" @click="retryList('prompts')">重试</button></td></tr>
            <tr v-else-if="!prompts.length" class="empty-row"><td colspan="99"><span class="empty-row-icon">∅</span>暂无数据</td></tr>
              </template>
            </tbody>
          </table>
          <div class="pager">
            <select class="field" style="width:auto" @change="changePageSize('prompts','/prompts',prompts,$event)" :value="pager.prompts.page_size"><option v-for="s in pageSizes" :key="s" :value="s">{{ s }}条/页</option></select>
            <button class="btn btn-sm btn-ghost" @click="changePage('prompts','/prompts',prompts,-1)" :disabled="pager.prompts.page<=1">上一页</button>
            <span>{{ pager.prompts.page }} / {{ pageCount('prompts') }} · 共 {{ totals.prompts }} 条</span>
            <button class="btn btn-sm btn-ghost" @click="changePage('prompts','/prompts',prompts,1)" :disabled="pager.prompts.page>=pageCount('prompts')">下一页</button>
          </div>
        </div>
      </section>

      <!-- LLM Tasks -->
      <section v-if="activeTab === 'llmTasks'" class="tab">
        <div class="card">
          <div class="toolbar">
            <div class="toolbar-search"><input v-model="pager.llmTasks.keyword" placeholder="搜索任务名称/输入/输出/异常" class="field" @keyup.enter="searchList('llmTasks','/llm-tasks',llmTasks)" /><label class="checkbox-label"><input type="checkbox" v-model="pager.llmTasks.exact" @change="searchList('llmTasks','/llm-tasks',llmTasks)" />精确</label><select v-model="pager.llmTasks.status" class="field" style="width:auto" @change="searchList('llmTasks','/llm-tasks',llmTasks)"><option value="">全部状态</option><option value="pending">pending</option><option value="running">running</option><option value="completed">completed</option><option value="failed">failed</option></select><input type="date" v-model="pager.llmTasks.date_from" class="field" style="width:auto" @change="searchList('llmTasks','/llm-tasks',llmTasks)" /><span class="text-muted">至</span><input type="date" v-model="pager.llmTasks.date_to" class="field" style="width:auto" @change="searchList('llmTasks','/llm-tasks',llmTasks)" /><button class="btn btn-secondary" @click="searchList('llmTasks','/llm-tasks',llmTasks)">搜索</button><button v-if="pager.llmTasks.keyword || pager.llmTasks.status || pager.llmTasks.date_from || pager.llmTasks.date_to" class="btn btn-ghost" @click="pager.llmTasks.status='';pager.llmTasks.date_from='';pager.llmTasks.date_to='';clearSearch('llmTasks','/llm-tasks',llmTasks)">清空</button></div>
            <button class="btn btn-primary" @click="openModal('llmTask')">新增任务</button><button class="btn btn-secondary" @click="exportCsv('llm-tasks.csv', llmTasks, [{key:'id',label:'ID'},{key:'name',label:'任务名'},{key:'model_id',label:'模型ID'},{key:'prompt_id',label:'提示词ID'},{key:'status',label:'状态'},{key:'input_tokens',label:'输入Token'},{key:'output_tokens',label:'输出Token'},{key:'duration_ms',label:'耗时(ms)'},{key:'created_at',label:'创建时间'}])">导出</button>
          </div>
          <table><thead><tr><th>任务</th><th>模型</th><th>提示词</th><th>状态</th><th>Token</th><th>耗时</th><th>操作</th></tr></thead>
            <tbody>
              <template v-if="listLoading.llmTasks"><tr v-for="n in 5" :key="'sk'+n" class="skeleton-row"><td colspan="99"><span class="skeleton"></span></td></tr></template>
              <template v-else>
            <tr v-for="t in llmTasks" :key="t.id">
              <td><div>{{ t.name }}</div><div class="text-muted text-sm" v-if="t.description">{{ t.description }}</div></td>
              <td>{{ models.find(m => m.id === t.model_id)?.name || '#'+t.model_id }}</td>
              <td>{{ prompts.find(p => p.id === t.prompt_id)?.name || '#'+t.prompt_id }}</td>
              <td><span class="badge" :class="t.status === 'completed' ? 'badge-green' : t.status === 'failed' ? 'badge-red' : t.status === 'running' ? 'badge-blue' : 'badge-muted'">{{ t.status }}</span></td>
              <td>{{ t.input_tokens }} / {{ t.output_tokens }}</td>
              <td>{{ formatSeconds(t.duration_ms) }}</td>
              <td class="actions" style="white-space:nowrap"><button class="btn btn-sm btn-ghost" @click="openModal('llmTaskDetail','view',t)">详情</button><button class="btn btn-sm btn-ghost" @click="openModal('llmTask','edit',t)">编辑</button><button class="btn btn-sm btn-primary-outline" @click="rerunLlmTask(t.id)">执行</button><button class="btn btn-sm btn-danger" @click="removeItem(`/llm-tasks/${t.id}`,'任务')">删除</button></td>
            </tr>
            <tr v-if="listError.llmTasks" class="empty-row"><td colspan="99"><span class="empty-row-icon">⚠</span>加载失败 <button class="btn btn-sm btn-secondary" @click="retryList('llmTasks')">重试</button></td></tr>
            <tr v-else-if="!llmTasks.length" class="empty-row"><td colspan="99"><span class="empty-row-icon">∅</span>暂无数据</td></tr>
              </template>
            </tbody>
          </table>
          <div class="pager">
            <select class="field" style="width:auto" @change="changePageSize('llmTasks','/llm-tasks',llmTasks,$event)" :value="pager.llmTasks.page_size"><option v-for="s in pageSizes" :key="s" :value="s">{{ s }}条/页</option></select>
            <button class="btn btn-sm btn-ghost" @click="changePage('llmTasks','/llm-tasks',llmTasks,-1)" :disabled="pager.llmTasks.page<=1">上一页</button>
            <span>{{ pager.llmTasks.page }} / {{ pageCount('llmTasks') }} · 共 {{ totals.llmTasks }} 条</span>
            <button class="btn btn-sm btn-ghost" @click="changePage('llmTasks','/llm-tasks',llmTasks,1)" :disabled="pager.llmTasks.page>=pageCount('llmTasks')">下一页</button>
          </div>
        </div>
      </section>

      <!-- Company Profiles -->
      <section v-if="activeTab === 'companyProfiles'" class="tab">
        <div class="card">
          <div class="toolbar"><div class="toolbar-search"><input v-model="pager.companyProfiles.keyword" placeholder="搜索公司名称/行业领域" class="field" @keyup.enter="searchList('companyProfiles','/company-profiles',companyProfiles)" /><label class="checkbox-label"><input type="checkbox" v-model="pager.companyProfiles.exact" @change="searchList('companyProfiles','/company-profiles',companyProfiles)" />精确</label><button class="btn btn-secondary" @click="searchList('companyProfiles','/company-profiles',companyProfiles)">搜索</button><button v-if="pager.companyProfiles.keyword" class="btn btn-ghost" @click="clearSearch('companyProfiles','/company-profiles',companyProfiles)">清空</button></div><button class="btn btn-primary" @click="openModal('companyProfile')">新增资料</button><button class="btn btn-secondary" @click="exportCsv('company-profiles.csv', companyProfiles, [{key:'id',label:'ID'},{key:'company_name',label:'公司'},{key:'industry',label:'行业'},{key:'recent_profit',label:'盈利'},{key:'employee_turnover_rate',label:'离职率'},{key:'shareholder_changes',label:'股东增减持'},{key:'source_type',label:'来源'},{key:'fetch_enabled',label:'自动拉取'}])">导出</button></div>
          <table><thead><tr><th>公司</th><th>行业领域</th><th>盈利情况</th><th>员工离职率</th><th>股东增减持</th><th>拉取配置</th><th>操作</th></tr></thead>
            <tbody>
              <template v-if="listLoading.companyProfiles"><tr v-for="n in 5" :key="'sk'+n" class="skeleton-row"><td colspan="99"><span class="skeleton"></span></td></tr></template>
              <template v-else>
            <tr v-for="p in companyProfiles" :key="p.id">
              <td>{{ p.company_name }}</td><td>{{ p.industry || '-' }}</td><td class="text-muted text-sm">{{ p.recent_profit || '-' }}</td><td>{{ p.employee_turnover_rate || '-' }}</td><td class="text-muted text-sm">{{ p.shareholder_changes || '-' }}</td>
              <td><span class="badge" :class="p.fetch_enabled ? 'badge-green' : 'badge-muted'">{{ p.fetch_enabled ? p.source_type + ' / ' + p.fetch_interval_minutes + '分钟' : '手动' }}</span></td>
              <td class="actions" style="white-space:nowrap"><button class="btn btn-sm btn-ghost" @click="openModal('companyProfile','view',p)">查看</button><button class="btn btn-sm btn-ghost" @click="openModal('companyProfile','edit',p)">编辑</button><button class="btn btn-sm btn-primary-outline" @click="fetchCompanyProfile(p.id)">拉取</button><button class="btn btn-sm btn-danger" @click="removeItem(`/company-profiles/${p.id}`,'公司资料')">删除</button></td>
            </tr>
            <tr v-if="listError.companyProfiles" class="empty-row"><td colspan="99"><span class="empty-row-icon">⚠</span>加载失败 <button class="btn btn-sm btn-secondary" @click="retryList('companyProfiles')">重试</button></td></tr>
            <tr v-else-if="!companyProfiles.length" class="empty-row"><td colspan="99"><span class="empty-row-icon">∅</span>暂无数据</td></tr>
              </template>
            </tbody>
          </table>
          <div class="pager">
            <select class="field" style="width:auto" @change="changePageSize('companyProfiles','/company-profiles',companyProfiles,$event)" :value="pager.companyProfiles.page_size"><option v-for="s in pageSizes" :key="s" :value="s">{{ s }}条/页</option></select>
            <button class="btn btn-sm btn-ghost" @click="changePage('companyProfiles','/company-profiles',companyProfiles,-1)" :disabled="pager.companyProfiles.page<=1">上一页</button>
            <span>{{ pager.companyProfiles.page }} / {{ pageCount('companyProfiles') }} · 共 {{ totals.companyProfiles }} 条</span>
            <button class="btn btn-sm btn-ghost" @click="changePage('companyProfiles','/company-profiles',companyProfiles,1)" :disabled="pager.companyProfiles.page>=pageCount('companyProfiles')">下一页</button>
          </div>
        </div>
      </section>

      <!-- Data Sources -->
      <section v-if="activeTab === 'data'" class="tab">
        <div class="card">
          <div class="notice"><strong>数据源登记</strong>用于保存 API、文件目录或数据库连接配置；<strong>上传文件</strong>和<strong>接口导入</strong>会基于具体数据生成可清洗、可回测的数据集。</div>
          <div class="toolbar"><div class="toolbar-search"><input v-model="pager.dataSources.keyword" placeholder="搜索数据源" class="field" @keyup.enter="searchList('dataSources','/data-sources',dataSources)" /><label class="checkbox-label"><input type="checkbox" v-model="pager.dataSources.exact" @change="searchList('dataSources','/data-sources',dataSources)" />精确</label><button class="btn btn-secondary" @click="searchList('dataSources','/data-sources',dataSources)">搜索</button><button v-if="pager.dataSources.keyword" class="btn btn-ghost" @click="clearSearch('dataSources','/data-sources',dataSources)">清空</button></div><div class="toolbar-actions-group"><button class="btn btn-primary" @click="openModal('source')">登记数据源</button><button class="btn btn-secondary" @click="openModal('datasetFile')">上传文件</button><button class="btn btn-secondary" @click="openModal('datasetApi')">API 导入</button><button class="btn btn-secondary" @click="openModal('sourceImport')">通过数据源获取</button></div></div>
          <table><thead><tr><th>名称</th><th>类型</th><th>状态</th><th>操作</th></tr></thead>
            <tbody>
              <template v-if="listLoading.dataSources"><tr v-for="n in 5" :key="'sk'+n" class="skeleton-row"><td colspan="99"><span class="skeleton"></span></td></tr></template>
              <template v-else>
            <tr v-for="s in dataSources" :key="s.id"><td>{{ s.name }}</td><td>{{ s.source_type }}</td><td><span class="badge">{{ s.status }}</span></td><td class="actions" style="white-space:nowrap"><button class="btn btn-sm btn-ghost" @click="openModal('source','view',s)">查看</button><button class="btn btn-sm btn-ghost" @click="openModal('source','edit',s)">编辑</button><button class="btn btn-sm btn-danger" @click="removeItem(`/data-sources/${s.id}`,'数据源')">删除</button></td></tr>
            <tr v-if="listError.dataSources" class="empty-row"><td colspan="99"><span class="empty-row-icon">⚠</span>加载失败 <button class="btn btn-sm btn-secondary" @click="retryList('dataSources')">重试</button></td></tr>
            <tr v-else-if="!dataSources.length" class="empty-row"><td colspan="99"><span class="empty-row-icon">∅</span>暂无数据</td></tr>
              </template>
            </tbody>
          </table>
          <div class="pager">
            <select class="field" style="width:auto" @change="changePageSize('dataSources','/data-sources',dataSources,$event)" :value="pager.dataSources.page_size"><option v-for="s in pageSizes" :key="s" :value="s">{{ s }}条/页</option></select>
            <button class="btn btn-sm btn-ghost" @click="changePage('dataSources','/data-sources',dataSources,-1)" :disabled="pager.dataSources.page<=1">上一页</button>
            <span>{{ pager.dataSources.page }} / {{ pageCount('dataSources') }} · 共 {{ totals.dataSources }} 条</span>
            <button class="btn btn-sm btn-ghost" @click="changePage('dataSources','/data-sources',dataSources,1)" :disabled="pager.dataSources.page>=pageCount('dataSources')">下一页</button>
          </div>
        </div>
      </section>

      <!-- Datasets -->
      <section v-if="activeTab === 'datasets'" class="tab">
        <div class="card">
          <div class="toolbar"><div class="toolbar-search"><input v-model="pager.datasets.keyword" placeholder="搜索数据集" class="field" @keyup.enter="searchList('datasets','/datasets',datasets)" /><label class="checkbox-label"><input type="checkbox" v-model="pager.datasets.exact" @change="searchList('datasets','/datasets',datasets)" />精确</label><button class="btn btn-secondary" @click="searchList('datasets','/datasets',datasets)">搜索</button><button v-if="pager.datasets.keyword" class="btn btn-ghost" @click="clearSearch('datasets','/datasets',datasets)">清空</button></div><div class="toolbar-actions-group"><button class="btn btn-primary" @click="openModal('datasetFile')">上传数据</button><button class="btn btn-secondary" @click="exportCsv('datasets.csv', datasets, [{key:'id',label:'ID'},{key:'name',label:'名称'},{key:'row_count',label:'行数'},{key:'status',label:'状态'},{key:'enabled',label:'启用'},{key:'created_at',label:'创建时间'}])">导出</button></div></div>
          <table><thead><tr><th>数据集</th><th>行数</th><th>状态</th><th>启用</th><th>操作</th></tr></thead>
            <tbody>
              <template v-if="listLoading.datasets"><tr v-for="n in 5" :key="'sk'+n" class="skeleton-row"><td colspan="99"><span class="skeleton"></span></td></tr></template>
              <template v-else>
            <tr v-for="d in datasets" :key="d.id" :class="{ 'row-disabled': !d.enabled }">
              <td>{{ d.name }}</td><td>{{ d.row_count.toLocaleString() }}</td>
              <td><span class="badge" :class="d.status === 'raw' ? 'badge-muted' : d.status === 'cleaned' ? 'badge-blue' : 'badge-green'">{{ d.status }}</span></td>
              <td><label class="toggle" @click="toggleEnabled('datasets', d.id)"><input type="checkbox" :checked="d.enabled" readonly /><span class="toggle-slider"></span></label></td>
              <td class="actions" style="white-space:nowrap">
                <button class="btn btn-sm btn-ghost" @click="previewDataset(d)">预览</button>
                <button class="btn btn-sm btn-primary-outline" @click="transformDataset(d.id,'clean')">清洗</button>
                <button class="btn btn-sm btn-ghost" @click="transformDataset(d.id,'features')">特征</button>
                <button class="btn btn-sm btn-ghost" @click="openModal('dataset','edit',d)">编辑</button>
                <div style="position:relative;display:inline-block">
                  <button class="btn btn-sm btn-ghost" @click.stop="toggleDatasetDropdown(d.id)">更多 ▾</button>
                  <div v-if="datasetDropdownId === d.id" class="action-dropdown" @click.stop>
                    <button class="btn btn-sm btn-ghost dropdown-item" @click="openModal('renameColumns','create',d);datasetDropdownId=null">列重命名</button>
                    <button class="btn btn-sm btn-ghost dropdown-item" @click="openModal('splitIndex','create',d);datasetDropdownId=null">索引拆分</button>
                    <button class="btn btn-sm btn-ghost dropdown-item" @click="fetchDatasetChartColumnNames(d);datasetDropdownId=null">折线图</button>
                    <button class="btn btn-sm btn-ghost dropdown-item" @click="openModal('detail','view',d);datasetDropdownId=null">详情</button>
                  </div>
                </div>
                <button class="btn btn-sm btn-danger" @click="removeItem(`/datasets/${d.id}`,'数据集')">删除</button>
              </td>
            </tr>
            <tr v-if="listError.datasets" class="empty-row"><td colspan="99"><span class="empty-row-icon">⚠</span>加载失败 <button class="btn btn-sm btn-secondary" @click="retryList('datasets')">重试</button></td></tr>
            <tr v-else-if="!datasets.length" class="empty-row"><td colspan="99"><span class="empty-row-icon">∅</span>暂无数据</td></tr>
              </template>
            </tbody>
          </table>
          <div class="pager">
            <select class="field" style="width:auto" @change="changePageSize('datasets','/datasets',datasets,$event)" :value="pager.datasets.page_size"><option v-for="s in pageSizes" :key="s" :value="s">{{ s }}条/页</option></select>
            <button class="btn btn-sm btn-ghost" @click="changePage('datasets','/datasets',datasets,-1)" :disabled="pager.datasets.page<=1">上一页</button>
            <span>{{ pager.datasets.page }} / {{ pageCount('datasets') }} · 共 {{ totals.datasets }} 条</span>
            <button class="btn btn-sm btn-ghost" @click="changePage('datasets','/datasets',datasets,1)" :disabled="pager.datasets.page>=pageCount('datasets')">下一页</button>
          </div>
        </div>
      </section>

      <!-- Feature Management -->
      <section v-if="activeTab === 'features'" class="tab">
        <div class="card">
          <div class="notice">特征规则定义了可在数据集中使用的自定义特征。支持基于 pandas DataFrame 表达式的规则，例如 <strong>high / low</strong>、<strong>volume.rolling(window=5).mean()</strong> 等。</div>
          <div class="toolbar"><div class="toolbar-search"><input v-model="pager.features.keyword" placeholder="搜索特征规则" class="field" @keyup.enter="searchList('features','/features',featureRules)" /><label class="checkbox-label"><input type="checkbox" v-model="pager.features.exact" @change="searchList('features','/features',featureRules)" />精确</label><button class="btn btn-secondary" @click="searchList('features','/features',featureRules)">搜索</button><button v-if="pager.features.keyword" class="btn btn-ghost" @click="clearSearch('features','/features',featureRules)">清空</button></div><button class="btn btn-primary" @click="openModal('featureRule')">新增规则</button></div>
          <table><thead><tr><th>名称</th><th>类别</th><th>表达式</th><th>描述</th><th>启用</th><th>操作</th></tr></thead>
            <tbody>
              <template v-if="listLoading.features"><tr v-for="n in 5" :key="'sk'+n" class="skeleton-row"><td colspan="99"><span class="skeleton"></span></td></tr></template>
              <template v-else>
            <tr v-for="f in featureRules" :key="f.id" :class="{ 'row-disabled': !f.enabled }">
              <td>{{ f.name }}</td><td><span class="badge" :class="f.category === 'builtin' ? 'badge-blue' : 'badge-green'">{{ f.category }}</span></td>
              <td class="text-muted text-sm" style="max-width:200px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">{{ f.expression }}</td>
              <td>{{ f.description || '-' }}</td>
              <td><label class="toggle" @click="toggleEnabled('features', f.id)"><input type="checkbox" :checked="f.enabled" readonly /><span class="toggle-slider"></span></label></td>
              <td class="actions" style="white-space:nowrap"><button class="btn btn-sm btn-ghost" @click="openModal('featureRule','edit',f)">编辑</button><button class="btn btn-sm btn-danger" @click="removeItem(`/features/${f.id}`,'特征规则')">删除</button></td>
            </tr>
            <tr v-if="listError.features" class="empty-row"><td colspan="99"><span class="empty-row-icon">⚠</span>加载失败 <button class="btn btn-sm btn-secondary" @click="retryList('features')">重试</button></td></tr>
            <tr v-else-if="!featureRules.length" class="empty-row"><td colspan="99"><span class="empty-row-icon">∅</span>暂无数据</td></tr>
              </template>
            </tbody>
          </table>
          <div class="pager">
            <select class="field" style="width:auto" @change="changePageSize('features','/features',featureRules,$event)" :value="pager.features.page_size"><option v-for="s in pageSizes" :key="s" :value="s">{{ s }}条/页</option></select>
            <button class="btn btn-sm btn-ghost" @click="changePage('features','/features',featureRules,-1)" :disabled="pager.features.page<=1">上一页</button>
            <span>{{ pager.features.page }} / {{ pageCount('features') }} · 共 {{ totals.features }} 条</span>
            <button class="btn btn-sm btn-ghost" @click="changePage('features','/features',featureRules,1)" :disabled="pager.features.page>=pageCount('features')">下一页</button>
          </div>
        </div>
      </section>

      <!-- Strategies -->
      <section v-if="activeTab === 'strategies'" class="tab">
        <div class="card">
          <div class="toolbar"><div class="toolbar-search"><input v-model="pager.strategies.keyword" placeholder="搜索策略" class="field" @keyup.enter="searchList('strategies','/strategies',strategies)" /><label class="checkbox-label"><input type="checkbox" v-model="pager.strategies.exact" @change="searchList('strategies','/strategies',strategies)" />精确</label><button class="btn btn-secondary" @click="searchList('strategies','/strategies',strategies)">搜索</button><button v-if="pager.strategies.keyword" class="btn btn-ghost" @click="clearSearch('strategies','/strategies',strategies)">清空</button></div><button class="btn btn-primary" @click="openModal('strategy')">上传策略</button></div>
          <table><thead><tr><th>名称</th><th>版本</th><th>状态</th><th>启用</th><th>操作</th></tr></thead>
            <tbody>
              <template v-if="listLoading.strategies"><tr v-for="n in 5" :key="'sk'+n" class="skeleton-row"><td colspan="99"><span class="skeleton"></span></td></tr></template>
              <template v-else>
            <tr v-for="s in strategies" :key="s.id" :class="{ 'row-disabled': !s.enabled }">
              <td><div>{{ s.name }}</div><div class="text-muted text-sm" v-if="s.description">{{ s.description }}</div></td>
              <td>{{ s.version }}</td><td><span class="badge" :class="s.status === 'draft' ? 'badge-muted' : s.status === 'active' ? 'badge-green' : 'badge-blue'">{{ s.status }}</span></td>
              <td><label class="toggle" @click="toggleEnabled('strategies', s.id)"><input type="checkbox" :checked="s.enabled" readonly /><span class="toggle-slider"></span></label></td>
              <td class="actions" style="white-space:nowrap"><button class="btn btn-sm btn-ghost" @click="openModal('detail','view',s)">详情</button><button class="btn btn-sm btn-ghost" @click="openModal('strategy','edit',s)">编辑</button><button class="btn btn-sm btn-danger" @click="deleteStrategy(s.id)">删除</button></td>
            </tr>
            <tr v-if="listError.strategies" class="empty-row"><td colspan="99"><span class="empty-row-icon">⚠</span>加载失败 <button class="btn btn-sm btn-secondary" @click="retryList('strategies')">重试</button></td></tr>
            <tr v-else-if="!strategies.length" class="empty-row"><td colspan="99"><span class="empty-row-icon">∅</span>暂无数据</td></tr>
              </template>
            </tbody>
          </table>
          <div class="pager">
            <select class="field" style="width:auto" @change="changePageSize('strategies','/strategies',strategies,$event)" :value="pager.strategies.page_size"><option v-for="s in pageSizes" :key="s" :value="s">{{ s }}条/页</option></select>
            <button class="btn btn-sm btn-ghost" @click="changePage('strategies','/strategies',strategies,-1)" :disabled="pager.strategies.page<=1">上一页</button>
            <span>{{ pager.strategies.page }} / {{ pageCount('strategies') }} · 共 {{ totals.strategies }} 条</span>
            <button class="btn btn-sm btn-ghost" @click="changePage('strategies','/strategies',strategies,1)" :disabled="pager.strategies.page>=pageCount('strategies')">下一页</button>
          </div>
        </div>
      </section>

      <!-- Backtests (full CRUD + chart) -->
      <section v-if="activeTab === 'backtests'" class="tab">
        <div class="card">
          <div class="toolbar">
            <div class="toolbar-search"><input v-model="pager.backtests.keyword" placeholder="搜索回测名称/描述/状态" class="field" @keyup.enter="searchList('backtests','/backtests',backtests)" /><label class="checkbox-label"><input type="checkbox" v-model="pager.backtests.exact" @change="searchList('backtests','/backtests',backtests)" />精确</label><input type="date" v-model="pager.backtests.date_from" class="field" style="width:auto" @change="searchList('backtests','/backtests',backtests)" /><span class="text-muted">至</span><input type="date" v-model="pager.backtests.date_to" class="field" style="width:auto" @change="searchList('backtests','/backtests',backtests)" /><button class="btn btn-secondary" @click="searchList('backtests','/backtests',backtests)">搜索</button><button v-if="pager.backtests.keyword || pager.backtests.date_from || pager.backtests.date_to" class="btn btn-ghost" @click="pager.backtests.date_from='';pager.backtests.date_to='';clearSearch('backtests','/backtests',backtests)">清空</button></div>
            <button class="btn btn-primary" @click="openModal('backtest')">运行回测</button><button class="btn btn-secondary" @click="exportCsv('backtests.csv', backtests, [{key:'id',label:'ID'},{key:'name',label:'名称'},{key:'strategy_id',label:'策略ID'},{key:'dataset_id',label:'数据集ID'},{key:'status',label:'状态'},{key:'metrics',label:'指标'},{key:'created_at',label:'创建时间'}])">导出</button>
          </div>
          <table><thead><tr><th>名称</th><th>策略</th><th>数据</th><th>年化收益</th><th>最大回撤</th><th>夏普</th><th>状态</th><th>操作</th></tr></thead>
            <tbody>
              <template v-if="listLoading.backtests"><tr v-for="n in 5" :key="'sk'+n" class="skeleton-row"><td colspan="99"><span class="skeleton"></span></td></tr></template>
              <template v-else>
            <tr v-for="r in backtests" :key="r.id">
              <td><div>{{ r.name || '回测 #'+r.id }}</div><div class="text-muted text-sm" v-if="r.description">{{ r.description }}</div></td>
              <td>{{ strategies.find(s => s.id === r.strategy_id)?.name || '#'+r.strategy_id }}</td>
              <td>{{ datasets.find(d => d.id === r.dataset_id)?.name || '#'+r.dataset_id }}</td>
              <td>{{ metricVal(r.metrics, 'annualized_return') }}</td>
              <td>{{ metricVal(r.metrics, 'max_drawdown') }}</td>
              <td>{{ metricVal(r.metrics, 'sharpe_ratio', 'number') }}</td>
              <td><span class="badge badge-green">{{ r.status }}</span></td>
              <td class="actions" style="white-space:nowrap">
                <button class="btn btn-sm btn-ghost" @click="openModal('backtestDetail','view',r)">详情</button>
                <button class="btn btn-sm btn-ghost" @click="fetchBacktestChart(r.id)">权益曲线</button>
                <button class="btn btn-sm btn-ghost" @click="openModal('backtestEdit','edit',r)">编辑</button>
                <button class="btn btn-sm btn-primary-outline" @click="rerunBacktest(r.id)">重新执行</button>
                <button class="btn btn-sm btn-danger" @click="removeBacktest(r.id)">删除</button>
              </td>
            </tr>
            <tr v-if="listError.backtests" class="empty-row"><td colspan="99"><span class="empty-row-icon">⚠</span>加载失败 <button class="btn btn-sm btn-secondary" @click="retryList('backtests')">重试</button></td></tr>
            <tr v-else-if="!backtests.length" class="empty-row"><td colspan="99"><span class="empty-row-icon">∅</span>暂无数据</td></tr>
              </template>
            </tbody>
          </table>
          <div class="pager">
            <select class="field" style="width:auto" @change="changePageSize('backtests','/backtests',backtests,$event)" :value="pager.backtests.page_size"><option v-for="s in pageSizes" :key="s" :value="s">{{ s }}条/页</option></select>
            <button class="btn btn-sm btn-ghost" @click="changePage('backtests','/backtests',backtests,-1)" :disabled="pager.backtests.page<=1">上一页</button>
            <span>{{ pager.backtests.page }} / {{ pageCount('backtests') }} · 共 {{ totals.backtests }} 条</span>
            <button class="btn btn-sm btn-ghost" @click="changePage('backtests','/backtests',backtests,1)" :disabled="pager.backtests.page>=pageCount('backtests')">下一页</button>
          </div>
        </div>
      </section>
    </section>

    <!-- Modal -->
    <div v-if="modal" class="modal-overlay" @click.self="closeModal">
      <div class="modal-panel" :class="{ 'modal-wide': ['preview','detail','backtestDetail','backtestChart','datasetChart','llmTaskDetail'].includes(modal) }">
        <div class="modal-header"><h3>{{ modalTitle }}</h3><button class="btn btn-sm btn-ghost modal-close" @click="closeModal">&times;</button></div>

        <!-- Detail View -->
        <div v-if="modal === 'detail' && selectedItem" class="detail-view">
          <div class="detail-grid">
            <div class="detail-item" v-if="selectedItem.name !== undefined"><label>名称</label><span>{{ selectedItem.name }}</span></div>
            <div class="detail-item" v-if="selectedItem.description !== undefined"><label>描述</label><span>{{ selectedItem.description || '-' }}</span></div>
            <div class="detail-item" v-if="selectedItem.version !== undefined"><label>版本</label><span>{{ selectedItem.version }}</span></div>
            <div class="detail-item" v-if="selectedItem.status !== undefined"><label>状态</label><span class="badge" :class="selectedItem.status === 'active' || selectedItem.status === 'featured' ? 'badge-green' : selectedItem.status === 'cleaned' ? 'badge-blue' : 'badge-muted'">{{ selectedItem.status }}</span></div>
            <div class="detail-item" v-if="selectedItem.enabled !== undefined"><label>启用状态</label><span :class="selectedItem.enabled ? 'text-green' : 'text-red'">{{ selectedItem.enabled ? '已启用' : '已禁用' }}</span></div>
            <div class="detail-item" v-if="selectedItem.row_count !== undefined"><label>数据行数</label><span>{{ selectedItem.row_count?.toLocaleString() }}</span></div>
            <div class="detail-item" v-if="selectedItem.path !== undefined"><label>路径</label><span class="text-muted text-sm">{{ selectedItem.path }}</span></div>
            <div class="detail-item" v-if="selectedItem.script_path !== undefined"><label>脚本路径</label><span class="text-muted text-sm">{{ selectedItem.script_path }}</span></div>
            <div class="detail-item" v-if="selectedItem.source_id !== undefined"><label>数据源</label><span>{{ dataSources.find(s => s.id === selectedItem.source_id)?.name || '-' }}</span></div>
            <div class="detail-item" v-if="selectedItem.created_at !== undefined"><label>创建时间</label><span>{{ formatDate(selectedItem.created_at) }}</span></div>
            <div class="detail-item" v-if="selectedItem.updated_at !== undefined"><label>更新时间</label><span>{{ formatDate(selectedItem.updated_at) }}</span></div>
          </div>
        </div>

        <!-- LLM Task Detail -->
        <div v-if="modal === 'llmTaskDetail' && selectedItem" class="detail-view">
          <div class="detail-grid">
            <div class="detail-item"><label>任务名称</label><span>{{ selectedItem.name }}</span></div>
            <div class="detail-item"><label>描述</label><span>{{ selectedItem.description || '-' }}</span></div>
            <div class="detail-item"><label>模型</label><span>{{ models.find(m => m.id === selectedItem.model_id)?.name || '#'+selectedItem.model_id }}</span></div>
            <div class="detail-item"><label>提示词</label><span>{{ prompts.find(p => p.id === selectedItem.prompt_id)?.name || '#'+selectedItem.prompt_id }}</span></div>
            <div class="detail-item"><label>选择资料</label><span>{{ parseIdList(selectedItem.company_profile_ids).map(id => companyProfiles.find(p => p.id === id)?.company_name || '#'+id).join('、') || '未选择' }}</span></div>
            <div class="detail-item"><label>状态</label><span class="badge" :class="selectedItem.status === 'completed' ? 'badge-green' : selectedItem.status === 'failed' ? 'badge-red' : selectedItem.status === 'running' ? 'badge-blue' : 'badge-muted'">{{ selectedItem.status }}</span></div>
            <div class="detail-item"><label>输入 Token</label><span>{{ selectedItem.input_tokens }}</span></div>
            <div class="detail-item"><label>输出 Token</label><span>{{ selectedItem.output_tokens }}</span></div>
            <div class="detail-item"><label>任务耗时</label><span>{{ formatSeconds(selectedItem.duration_ms) }}</span></div>
            <div class="detail-item detail-span"><label>原始输入</label><span class="text-muted text-sm" style="white-space:pre-wrap;word-break:break-all;max-height:220px;overflow-y:auto">{{ selectedItem.executed_input || selectedItem.raw_input || '-' }}</span></div>
            <div class="detail-item detail-span"><label>原始输出</label><span class="text-muted text-sm" style="white-space:pre-wrap;word-break:break-all;max-height:260px;overflow-y:auto">{{ selectedItem.raw_output || '-' }}</span></div>
            <div class="detail-item detail-span" v-if="selectedItem.error_reason"><label>异常原因</label><span class="text-red" style="white-space:pre-wrap;word-break:break-all">{{ selectedItem.error_reason }}</span></div>
            <div class="detail-item"><label>创建时间</label><span>{{ formatDate(selectedItem.created_at) }}</span></div>
          </div>
        </div>

        <!-- Backtest Detail -->
        <div v-if="modal === 'backtestDetail' && selectedItem" class="detail-view">
          <div class="detail-grid">
            <div class="detail-item"><label>名称</label><span>{{ selectedItem.name || '回测 #'+selectedItem.id }}</span></div>
            <div class="detail-item"><label>描述</label><span>{{ selectedItem.description || '-' }}</span></div>
            <div class="detail-item"><label>策略</label><span>{{ strategies.find(s => s.id === selectedItem.strategy_id)?.name || '#'+selectedItem.strategy_id }}</span></div>
            <div class="detail-item"><label>数据集</label><span>{{ datasets.find(d => d.id === selectedItem.dataset_id)?.name || '#'+selectedItem.dataset_id }}</span></div>
            <div class="detail-item"><label>初始资金</label><span>{{ Number(selectedItem.initial_cash).toLocaleString() }}</span></div>
            <div class="detail-item"><label>状态</label><span class="badge badge-green">{{ selectedItem.status }}</span></div>
            <div class="detail-item"><label>年化收益</label><span class="text-green">{{ metricVal(selectedItem.metrics, 'annualized_return') }}</span></div>
            <div class="detail-item"><label>最大回撤</label><span class="text-red">{{ metricVal(selectedItem.metrics, 'max_drawdown') }}</span></div>
            <div class="detail-item"><label>夏普比率</label><span>{{ metricVal(selectedItem.metrics, 'sharpe_ratio', 'number') }}</span></div>
            <div class="detail-item"><label>胜率</label><span>{{ metricVal(selectedItem.metrics, 'win_rate') }}</span></div>
            <div class="detail-item"><label>总收益率</label><span>{{ metricVal(selectedItem.metrics, 'total_return') }}</span></div>
            <div class="detail-item"><label>盈亏比</label><span>{{ metricVal(selectedItem.metrics, 'profit_loss_ratio', 'number') }}</span></div>
            <div class="detail-item"><label>原始结果</label><span class="text-muted text-sm" style="white-space:pre-wrap;word-break:break-all;max-height:120px;overflow-y:auto">{{ JSON.stringify(safeParseMetrics(selectedItem.metrics), null, 2) }}</span></div>
            <div class="detail-item"><label>手续费率</label><span>{{ formatPercent(selectedItem.commission_rate) }}</span></div>
            <div class="detail-item"><label>滑点率</label><span>{{ formatPercent(selectedItem.slippage_rate) }}</span></div>
            <div class="detail-item"><label>市场冲击</label><span>{{ formatPercent(selectedItem.market_impact_rate) }}</span></div>
            <div class="detail-item"><label>创建时间</label><span>{{ formatDate(selectedItem.created_at) }}</span></div>
          </div>
        </div>

        <!-- User modal -->
        <div v-if="modal === 'user'" class="form-grid">
          <label>用户名</label><input v-model="userForm.username" :disabled="modalMode==='view'" class="field" placeholder="用户名" />
          <label>邮箱</label><input v-model="userForm.email" :disabled="modalMode==='view'" class="field" placeholder="邮箱" />
          <label>密码</label><input v-model="userForm.password" :disabled="modalMode==='view'" class="field" type="password" :placeholder="modalMode==='edit'?'留空不修改':'密码'" />
          <label>角色</label><select v-model="userForm.role_id" :disabled="modalMode==='view'" class="field"><option v-for="r in roles" :key="r.id" :value="r.id">{{ r.name }}</option></select>
          <button v-if="modalMode!=='view'" class="btn btn-primary" @click="saveUser">保存</button>
        </div>
        <div v-if="modal === 'profile'" class="form-grid">
          <label>用户名</label><input v-model="profileForm.username" class="field" placeholder="用户名" /><label>邮箱</label><input v-model="profileForm.email" class="field" placeholder="邮箱" /><label>新密码</label><input v-model="profileForm.password" class="field" type="password" placeholder="留空不修改" /><button class="btn btn-primary" @click="updateProfile">保存</button>
        </div>
        <div v-if="modal === 'model'" class="form-grid">
          <label>模型名</label><input v-model="modelForm.name" :disabled="modalMode==='view'" class="field" placeholder="模型名" />
          <label>供应商</label><input v-model="modelForm.provider" :disabled="modalMode==='view'" class="field" placeholder="供应商" />
          <label>Endpoint</label><input v-model="modelForm.endpoint" :disabled="modalMode==='view'" class="field" placeholder="Endpoint" />
          <label>密钥</label><input v-model="modelForm.api_key_alias" :disabled="modalMode==='view'" class="field" type="password" placeholder="请输入密钥或密钥别名" autocomplete="new-password" />
          <label>描述</label><textarea v-model="modelForm.description" :disabled="modalMode==='view'" class="field" placeholder="模型描述"></textarea>
          <label>状态</label><select v-model="modelForm.status" :disabled="modalMode==='view'" class="field"><option value="active">active</option><option value="inactive">inactive</option></select>
          <button v-if="modalMode!=='view'" class="btn btn-primary" @click="saveModel">保存</button>
        </div>
        <div v-if="modal === 'prompt'" class="form-grid">
          <label>名称</label><input v-model="promptForm.name" :disabled="modalMode==='view'" class="field" placeholder="名称" /><label>场景</label><input v-model="promptForm.scenario" :disabled="modalMode==='view'" class="field" placeholder="场景" /><label>关联模型</label><select v-model="promptForm.model_id" :disabled="modalMode==='view'" class="field"><option :value="null">不绑定</option><option v-for="m in models" :key="m.id" :value="m.id">{{ m.name }}</option></select><label>内容</label><textarea v-model="promptForm.content" :disabled="modalMode==='view'" class="field" placeholder="提示词内容" rows="4"></textarea><button v-if="modalMode!=='view'" class="btn btn-primary" @click="savePrompt">保存</button>
        </div>
        <div v-if="modal === 'llmTask'" class="form-grid">
          <label>任务名称</label><input v-model="llmTaskForm.name" :disabled="modalMode==='view'" class="field" placeholder="任务名称" />
          <label>描述</label><input v-model="llmTaskForm.description" :disabled="modalMode==='view'" class="field" placeholder="任务描述" />
          <label>模型</label><select v-model="llmTaskForm.model_id" :disabled="modalMode==='view'" class="field"><option :value="null">选择模型</option><option v-for="m in models" :key="m.id" :value="m.id">{{ m.name }}</option></select>
          <label>提示词</label><select v-model="llmTaskForm.prompt_id" :disabled="modalMode==='view'" class="field"><option :value="null">选择提示词</option><option v-for="p in prompts" :key="p.id" :value="p.id">{{ p.name }}</option></select>
          <label>状态</label><select v-model="llmTaskForm.status" :disabled="modalMode==='view'" class="field"><option value="pending">pending</option><option value="running">running</option><option value="completed">completed</option><option value="failed">failed</option></select>
          <label>选择资料</label><div style="grid-column:2;display:grid;gap:8px"><input v-model="companyProfileSearch" :disabled="modalMode==='view'" class="field" placeholder="输入资料名称或行业后模糊搜索" @input="scheduleTaskCompanyProfileSearch" /><div class="select-list"><button v-for="p in taskCompanyProfileOptions" :key="p.id" type="button" class="select-list-item" :class="{ selected: llmTaskForm.company_profile_ids.includes(p.id) }" :disabled="modalMode==='view'" @click="toggleSelectedCompanyProfile(p)"><span>{{ p.company_name }}</span><span v-if="llmTaskForm.company_profile_ids.includes(p.id)" class="selected-mark">已选</span></button><p v-if="!taskCompanyProfileOptions.length" class="text-muted text-sm">没有匹配的资料。</p></div><div v-if="llmTaskForm.company_profile_ids.length" class="selected-tags"><span v-for="id in llmTaskForm.company_profile_ids" :key="id" class="selected-tag">{{ companyProfileName(id) }}<button type="button" :disabled="modalMode==='view'" @click="removeSelectedCompanyProfile(id)">&times;</button></span></div><p class="text-muted text-sm">输入关键字会调用资料接口模糊搜索；点击资料即可选中或取消。</p><p v-if="!companyProfiles.length && !taskCompanyProfileOptions.length" class="text-muted text-sm">暂无公司资料，可先到资料管理新增。</p></div>
          <label>人工输入</label><textarea v-model="llmTaskForm.raw_input" :disabled="modalMode==='view'" class="field" placeholder="可补充粘贴公司相关数据，例如政策、行业报告、公告、员工离职、股东增减持、回款和盈利等信息" rows="8"></textarea>
          <button v-if="modalMode!=='view'" class="btn btn-primary" @click="saveLlmTask">{{ modalMode === 'edit' ? '保存' : '创建并执行' }}</button>
        </div>
        <div v-if="modal === 'companyProfile'" class="form-grid">
          <label>公司名称</label><input v-model="companyProfileForm.company_name" :disabled="modalMode==='view'" class="field" placeholder="公司名称" />
          <label>涉及行业</label><input v-model="companyProfileForm.industry" :disabled="modalMode==='view'" class="field" placeholder="行业领域" />
          <label>近期盈利情况</label><textarea v-model="companyProfileForm.recent_profit" :disabled="modalMode==='view'" class="field" rows="3" placeholder="近期盈利、营收、毛利率等"></textarea>
          <label>员工离职率</label><input v-model="companyProfileForm.employee_turnover_rate" :disabled="modalMode==='view'" class="field" placeholder="例如 5% 或 较高/较低" />
          <label>股东增减持</label><textarea v-model="companyProfileForm.shareholder_changes" :disabled="modalMode==='view'" class="field" rows="3" placeholder="股东持股变化、增持、减持、回购等"></textarea>
          <label>近期发展趋势</label><textarea v-model="companyProfileForm.recent_development" :disabled="modalMode==='view'" class="field" rows="3" placeholder="业务、订单、产能、研发、市场拓展等"></textarea>
          <label>资金回款盈利</label><textarea v-model="companyProfileForm.cash_collection_profitability" :disabled="modalMode==='view'" class="field" rows="3" placeholder="回款、现金流、应收账款、债务等"></textarea>
          <label>资料来源</label><select v-model="companyProfileForm.source_type" :disabled="modalMode==='view'" class="field"><option value="manual">手动录入</option><option value="url">指定网址</option><option value="database">数据库</option></select>
          <template v-if="companyProfileForm.source_type === 'url'">
            <label>请求方式</label><select v-model="companyProfileForm.source_method" :disabled="modalMode==='view'" class="field"><option value="GET">GET</option><option value="POST">POST</option></select>
            <label>指定网址</label><input v-model="companyProfileForm.source_url" :disabled="modalMode==='view'" class="field" placeholder="https://example.com/report" />
            <label>请求参数</label><textarea v-model="companyProfileForm.request_params" :disabled="modalMode==='view'" class="field" rows="5" :placeholder="requestParamsExample"></textarea>
            <label>请求 Header</label><textarea v-model="companyProfileForm.request_headers" :disabled="modalMode==='view'" class="field" rows="4" :placeholder="requestHeadersExample"></textarea>
            <label v-if="companyProfileForm.source_method === 'POST'">POST Body</label><textarea v-if="companyProfileForm.source_method === 'POST'" v-model="companyProfileForm.request_body" :disabled="modalMode==='view'" class="field" rows="5" :placeholder="requestBodyExample"></textarea>
          </template>
          <template v-if="companyProfileForm.source_type === 'database'">
            <label>数据库配置</label><div style="grid-column:2"><textarea v-model="companyProfileForm.database_config" :disabled="modalMode==='view'" class="field" rows="10" :placeholder="databaseConfigExample"></textarea><p class="text-muted text-sm">数据库配置用于告诉后续采集器连接哪个数据库、执行哪条 SQL、传入哪些参数。当前系统会保存该 JSON 配置；拉取接口只记录状态，真正执行数据库查询需要接入对应数据库采集器。</p></div>
          </template>
          <label v-if="companyProfileForm.source_type !== 'manual'">定时拉取</label><label v-if="companyProfileForm.source_type !== 'manual'" class="checkbox-label"><input type="checkbox" v-model="companyProfileForm.fetch_enabled" :disabled="modalMode==='view'" /> 启用定时任务</label>
          <label v-if="companyProfileForm.source_type !== 'manual'">拉取间隔</label><div v-if="companyProfileForm.source_type !== 'manual'" class="flex-row"><input v-model.number="fetchIntervalValue" :disabled="modalMode==='view'" class="field" type="number" min="1" placeholder="数值" /><select v-model="fetchIntervalUnit" :disabled="modalMode==='view'" class="field" style="width:120px"><option value="minute">分钟</option><option value="hour">小时</option><option value="day">天</option></select></div>
          <label>原始资料</label><textarea v-model="companyProfileForm.raw_content" :disabled="modalMode==='view'" class="field" rows="5" placeholder="粘贴原始报告、公告、新闻或数据摘要"></textarea>
          <label>状态</label><select v-model="companyProfileForm.status" :disabled="modalMode==='view'" class="field"><option value="active">active</option><option value="inactive">inactive</option></select>
          <button v-if="modalMode!=='view'" class="btn btn-primary" @click="saveCompanyProfile">保存</button>
        </div>
        <div v-if="modal === 'source'" class="form-grid">
          <label>名称</label><input v-model="sourceForm.name" :disabled="modalMode==='view'" class="field" placeholder="数据源名称" /><label>类型</label><div class="segmented"><button :class="{ active: sourceType==='api' }" @click="sourceType='api'" :disabled="modalMode==='view'">API</button><button :class="{ active: sourceType==='file' }" @click="sourceType='file'" :disabled="modalMode==='view'">文件</button><button :class="{ active: sourceType==='database' }" @click="sourceType='database'" :disabled="modalMode==='view'">数据库</button></div>
          <template v-if="sourceType==='api'"><label>URL</label><input v-model="sourceForm.api.base_url" :disabled="modalMode==='view'" class="field" placeholder="接口基础 URL" /><label>认证方式</label><select v-model="sourceForm.api.auth_type" :disabled="modalMode==='view'" class="field"><option>none</option><option>bearer</option><option>api_key</option></select><label>密钥别名</label><input v-model="sourceForm.api.token_alias" :disabled="modalMode==='view'" class="field" placeholder="令牌/密钥别名" /><label>说明</label><input v-model="sourceForm.api.description" :disabled="modalMode==='view'" class="field" placeholder="说明" /></template>
          <template v-if="sourceType==='file'"><label>目录</label><input v-model="sourceForm.file.directory" :disabled="modalMode==='view'" class="field" placeholder="文件目录" /><label>格式</label><select v-model="sourceForm.file.format" :disabled="modalMode==='view'" class="field"><option>csv</option><option>json</option><option>parquet</option></select><label>说明</label><input v-model="sourceForm.file.description" :disabled="modalMode==='view'" class="field" placeholder="说明" /></template>
          <template v-if="sourceType==='database'"><label>类型</label><select v-model="sourceForm.database.dialect" :disabled="modalMode==='view'" class="field"><option>postgresql</option><option>mysql</option><option>sqlite</option><option>tdengine</option></select><label>主机</label><input v-model="sourceForm.database.host" :disabled="modalMode==='view'" class="field" placeholder="主机" /><label>端口</label><input v-model="sourceForm.database.port" :disabled="modalMode==='view'" class="field" placeholder="端口" /><label>数据库</label><input v-model="sourceForm.database.database" :disabled="modalMode==='view'" class="field" placeholder="数据库名" /><label>用户名</label><input v-model="sourceForm.database.username" :disabled="modalMode==='view'" class="field" placeholder="用户名" /><label>密码别名</label><input v-model="sourceForm.database.password_alias" :disabled="modalMode==='view'" class="field" placeholder="密码别名" /></template>
          <button v-if="modalMode!=='view'" class="btn btn-primary" @click="saveSource">保存</button>
        </div>
        <div v-if="modal === 'dataset'" class="form-grid"><label>名称</label><input v-model="datasetName" class="field" placeholder="数据集名称" /><button class="btn btn-primary" @click="request(`/datasets/${selectedItem.id}`,{method:'PUT',headers:jsonHeaders(),body:JSON.stringify({name:datasetName})}).then(refreshAll).then(closeModal)">保存</button></div>
        <div v-if="modal === 'datasetFile'" class="form-grid"><label>名称</label><input v-model="datasetName" class="field" placeholder="数据集名称" /><label>文件</label><input type="file" class="field" @change="datasetFile=$event.target.files[0]" /><button class="btn btn-primary" @click="uploadDataset">上传</button></div>
        <div v-if="modal === 'datasetApi'" class="form-grid">
          <label>名称</label><input v-model="apiDataset.name" class="field" placeholder="数据集名称" /><label>URL</label><input v-model="apiDataset.url" class="field" placeholder="API URL" /><label>方法</label><select v-model="apiDataset.method" class="field"><option>GET</option><option>POST</option></select><label>Query 参数</label><textarea v-model="apiDataset.params" class="field" placeholder="JSON" rows="2"></textarea><label>Headers</label><textarea v-model="apiDataset.headers" class="field" placeholder="JSON" rows="2"></textarea><label v-if="apiDataset.method==='POST'">Body</label><textarea v-if="apiDataset.method==='POST'" v-model="apiDataset.body" class="field" placeholder="JSON" rows="2"></textarea><button class="btn btn-primary" @click="importApiDataset">导入</button>
        </div>
        <div v-if="modal === 'sourceImport'" class="form-grid">
          <label>名称</label><input v-model="apiDataset.name" class="field" placeholder="数据集名称" /><label>数据源</label><select v-model="apiDataset.source_id" class="field"><option :value="null">选择数据源</option><option v-for="s in dataSources" :key="s.id" :value="s.id">{{ s.name }} · {{ s.source_type }}</option></select><label>路径</label><input v-model="apiDataset.path" class="field" placeholder="API 路径或文件名" /><label>方法</label><select v-model="apiDataset.method" class="field"><option>GET</option><option>POST</option></select><label>Query 参数</label><textarea v-model="apiDataset.params" class="field" placeholder="JSON" rows="2"></textarea><label>Headers</label><textarea v-model="apiDataset.headers" class="field" placeholder="JSON" rows="2"></textarea><label v-if="apiDataset.method==='POST'">Body</label><textarea v-if="apiDataset.method==='POST'" v-model="apiDataset.body" class="field" placeholder="JSON" rows="2"></textarea><button class="btn btn-primary" @click="importFromSource">获取数据</button>
        </div>
        <div v-if="modal === 'preview'" class="preview-area"><p class="text-muted">共 {{ datasetPreview.row_count?.toLocaleString() }} 行，展示前 20 行</p><div class="table-scroll"><table><thead><tr><th v-for="col in datasetPreview.columns" :key="col">{{ col }}</th></tr></thead><tbody><tr v-for="(row, idx) in datasetPreview.rows" :key="idx"><td v-for="col in datasetPreview.columns" :key="col">{{ row[col] }}</td></tr></tbody></table></div></div>
        <div v-if="modal === 'renameColumns'" class="form-grid"><p class="text-muted" style="grid-column:1/-1;margin-bottom:4px">每行一条映射，格式：旧列名 -> 新列名</p><textarea v-model="renameForm.column_mapping_text" class="field" rows="6" placeholder="date -> trade_date&#10;close -> price&#10;vol -> volume" style="grid-column:1/-1;font-family:monospace"></textarea><button class="btn btn-primary" @click="renameColumns">执行重命名</button></div>
        <div v-if="modal === 'splitIndex'" class="form-grid"><label>源列名</label><input v-model="splitForm.column" class="field" placeholder="例如：date" /><label>分隔符</label><input v-model="splitForm.separator" class="field" placeholder="例如：-" /><label>新列名</label><input v-model="splitForm.new_columns_text" class="field" placeholder="逗号分隔，例如：year,month,day" /><button class="btn btn-primary" @click="splitIndex">执行拆分</button></div>
        <div v-if="modal === 'featureRule'" class="form-grid"><label>名称</label><input v-model="featureRuleForm.name" class="field" placeholder="例如：hl_ratio" /><label>类别</label><input v-model="featureRuleForm.category" class="field" placeholder="custom" /><label>表达式</label><textarea v-model="featureRuleForm.expression" class="field" rows="3" placeholder="例如：high / low&#10;或：close.rolling(window=5).mean()" style="font-family:monospace"></textarea><label>描述</label><input v-model="featureRuleForm.description" class="field" placeholder="特征说明" /><label>启用</label><label class="checkbox-label"><input type="checkbox" v-model="featureRuleForm.enabled" /> 启用此规则</label><button class="btn btn-primary" @click="saveFeatureRule">{{ modalMode === 'edit' ? '更新' : '创建' }}</button></div>
        <div v-if="modal === 'customFeatures'" class="form-grid">
          <p class="text-muted" style="grid-column:1/-1">为数据集 <strong>{{ selectedItem?.name }}</strong> 生成特征</p>
          <label>内置特征</label><div class="checkbox-group" style="grid-column:2"><label v-for="(label, key) in featureLabels" :key="key" class="checkbox-label"><input type="checkbox" :value="key" v-model="customFeatureForm.builtin_features" /> {{ label }}</label></div>
          <label>特征规则</label><div class="checkbox-group" style="grid-column:2"><label v-for="f in featureRules" :key="f.id" class="checkbox-label"><input type="checkbox" :value="f.id" v-model="customFeatureForm.feature_ids" :disabled="!f.enabled" /><span>{{ f.name }}</span><span class="text-muted text-sm" v-if="f.expression">({{ f.expression }})</span><span class="text-muted text-sm" v-if="!f.enabled">[已禁用]</span></label><p v-if="!featureRules.length" class="text-muted text-sm">暂无特征规则</p></div>
          <label>临时规则</label><div style="grid-column:2;display:grid;gap:8px"><div v-for="(rule, idx) in customFeatureForm.custom_rules" :key="idx" class="flex-row"><span>{{ rule.name }}</span><span class="text-muted text-sm">{{ rule.expression }}</span><button class="btn btn-sm btn-danger" @click="removeCustomRule(idx)">&times;</button></div><div class="flex-row"><input v-model="newCustomRule.name" class="field" placeholder="列名" style="flex:1" @keyup.enter="addCustomRule" /><input v-model="newCustomRule.expression" class="field" placeholder="表达式" style="flex:2" @keyup.enter="addCustomRule" /><button class="btn btn-sm btn-secondary" @click="addCustomRule">添加</button></div></div>
          <button class="btn btn-primary" @click="buildCustomFeaturesForDataset">生成特征</button>
        </div>
        <div v-if="modal === 'strategy'" class="form-grid">
          <label>名称</label><input v-model="strategyForm.name" :disabled="modalMode==='view'" class="field" placeholder="策略名称" />
          <label>描述</label><textarea v-model="strategyForm.description" :disabled="modalMode==='view'" class="field" placeholder="说明" rows="3"></textarea>
          <label>状态</label><select v-model="strategyForm.status" :disabled="modalMode==='view'" class="field"><option value="draft">draft</option><option value="active">active</option><option value="archived">archived</option></select>
          <label>启用</label><label class="checkbox-label"><input type="checkbox" v-model="strategyForm.enabled" :disabled="modalMode==='view'" /> 启用策略</label>
          <label v-if="modalMode==='create'">脚本文件</label><input v-if="modalMode==='create'" type="file" accept=".py" class="field" @change="strategyFile=$event.target.files[0]" />
          <button v-if="modalMode==='create'" class="btn btn-primary" @click="uploadStrategy">上传</button><button v-if="modalMode==='edit'" class="btn btn-primary" @click="saveStrategy">保存</button>
        </div>
        <div v-if="modal === 'backtest'" class="form-grid">
          <label>名称</label><input v-model="backtestForm.name" class="field" placeholder="回测名称" />
          <label>描述</label><input v-model="backtestForm.description" class="field" placeholder="回测描述" />
          <label>策略</label><select v-model="backtestForm.strategy_id" class="field"><option :value="null">选择策略</option><option v-for="s in strategies" :key="s.id" :value="s.id">{{ s.name }}</option></select>
          <label>数据集</label><select v-model="backtestForm.dataset_id" class="field"><option :value="null">选择数据集</option><option v-for="d in datasets" :key="d.id" :value="d.id">{{ d.name }}</option></select>
          <label>初始资金</label><input v-model.number="backtestForm.initial_cash" class="field" type="number" />
          <label>手续费率</label><input v-model.number="backtestForm.commission_rate" class="field" type="number" step="0.0001" />
          <label>滑点率</label><input v-model.number="backtestForm.slippage_rate" class="field" type="number" step="0.0001" />
          <label>市场冲击</label><input v-model.number="backtestForm.market_impact_rate" class="field" type="number" step="0.0001" />
          <button class="btn btn-primary" @click="runBacktest">运行回测</button>
        </div>
        <div v-if="modal === 'backtestEdit'" class="form-grid">
          <label>名称</label><input v-model="backtestEditForm.name" class="field" placeholder="回测名称" />
          <label>描述</label><input v-model="backtestEditForm.description" class="field" placeholder="回测描述" />
          <button class="btn btn-primary" @click="updateBacktest">保存</button>
        </div>
        <div v-if="modal === 'backtestChart'" class="form-grid">
          <p class="text-muted" style="grid-column:1/-1">权益曲线 · <strong>{{ selectedItem?.name || '回测 #'+selectedItem?.id }}</strong> · {{ backtestChartData.length }} 个数据点</p>
          <label>选择指标</label>
          <div class="checkbox-group" style="grid-column:2">
            <label class="checkbox-label"><input type="checkbox" v-model="backtestChartSeries.equity" @change="drawBacktestChart" /> 资金曲线</label>
            <label class="checkbox-label"><input type="checkbox" v-model="backtestChartSeries.daily_return" @change="drawBacktestChart" /> 日收益率</label>
            <label class="checkbox-label"><input type="checkbox" v-model="backtestChartSeries.position" @change="drawBacktestChart" /> 仓位信号</label>
          </div>
          <canvas id="equityChart" style="grid-column:1/-1;width:100%"></canvas>
        </div>
        <div v-if="modal === 'datasetChart'" class="form-grid">
          <p class="text-muted" style="grid-column:1/-1">数据集 <strong>{{ selectedItem?.name }}</strong></p>
          <label>横轴列</label>
          <select v-model="chartIndexColumn" class="field">
            <option value="">-- 自动选择（首列） --</option>
            <option v-for="col in (selectedItem?.columns || [])" :key="col" :value="col">{{ col }}</option>
          </select>
          <label>数值列</label>
          <div class="checkbox-group" style="grid-column:2">
            <label v-for="col in (selectedItem?.columns || [])" :key="col" class="checkbox-label">
              <input type="checkbox" :value="col" v-model="chartColumns" /> {{ col }}
            </label>
          </div>
          <p v-if="!selectedItem?.columns" class="text-muted text-sm" style="grid-column:1/-1">请先预览数据集以加载列名</p>
          <button class="btn btn-primary" @click="drawDatasetChart">绘制折线图</button>
          <canvas v-if="datasetChartSeries" id="datasetChartCanvas" style="grid-column:1/-1;width:100%"></canvas>
        </div>
      </div>
    </div>

    <!-- Toast 通知容器 -->
    <div class="toast-container">
      <transition-group name="toast">
        <div v-for="t in toasts" :key="t.id" class="toast" :class="'toast-' + t.type" @click="dismissToast(t.id)">
          <span class="toast-icon">{{ t.type === 'success' ? '✓' : t.type === 'error' ? '!' : 'i' }}</span>
          <span class="toast-text">{{ t.text }}</span>
        </div>
      </transition-group>
    </div>

    <!-- 确认弹窗 -->
    <div v-if="confirmState.open" class="modal-overlay" @click.self="confirmState.open = false">
      <div class="modal modal-sm">
        <h3>操作确认</h3>
        <p class="text-muted" style="margin:10px 0 18px">{{ confirmState.text }}</p>
        <div class="modal-footer"><button class="btn btn-secondary" @click="confirmState.open = false">取消</button><button class="btn btn-danger" @click="runConfirm">确认删除</button></div>
      </div>
    </div>
  </main>
</template>