# 金融量化交易系统

一个前后端分离的量化交易管理系统原型：前端使用 Vue + JavaScript，后端使用 Python + FastAPI。系统覆盖用户与权限、大模型信息、提示词、数据接入、数据清洗、特征工程、策略管理、历史回测、图表展示和 KPI 报告。

## 功能范围

- 用户管理：内置 `admin`、`researcher`、`viewer` 角色与权限字符串，支持用户增删改查。
- 大模型信息管理：登记模型供应商、Endpoint、密钥、描述与状态；密钥在前端以密码框输入，不在列表中明文展示。
- 提示词管理：按研究场景维护提示词，并可关联大模型。
- 多源数据接入：支持文件上传、API JSON 导入、数据库型数据源配置登记。
- 数据集管理：支持预览、清洗、特征生成、列重命名、索引拆分、详情查看、启用/停用、删除和折线图展示。
- 数据集图表：支持指定某一列作为横轴索引列，并多选数值列绘制折线图。
- 数据清洗：处理重复、缺失、异常值，统一列名与日期/数值格式。
- 特征工程：生成 MA、MACD、RSI 以及数值列 Z-Score 特征，也支持自定义特征规则。
- 时序存储：保留 TDengine 配置入口，未配置时使用本地文件存储。
- 策略管理：支持上传 Python 策略脚本，并提供增删改查、详情、启用/停用接口。
- 历史回测：运行回测时支持名称和描述；记录支持查询、详情、编辑、删除、重新执行和图表展示。
- 回测图表：支持选择性绘制资金曲线、每日收益率和仓位信号；折线图图例可点击显示/隐藏单条数据系列。
- 管理界面：各管理页面支持分页、分页大小选择、关键字搜索、模糊查询和精确查询。
- 前端体验：亮色/暗色主题切换、骨架屏加载、空数据提示、加载失败重试、表头吸顶、Toast 通知与危险操作确认弹窗。
- 数据导出：用户、任务、公司资料、数据集、回测列表支持一键导出当前页 CSV。
- 日期范围筛选：任务中心和回测列表支持按创建时间区间筛选。
- 总览页面：统计数据使用全量统计，不受各管理页面搜索条件影响。

## 项目结构

```text
backend/
  app/
    api/          # FastAPI 路由
    core/         # 配置、数据库连接
    models/       # SQLAlchemy 实体与 Pydantic Schema
    services/     # 数据处理、回测、LLM 调用等业务逻辑
  storage/        # 本地运行数据、上传文件、示例数据、策略脚本
frontend/
  src/
    App.vue       # 主应用与管理界面
    main.js       # Vue 入口
    style.css     # 全局样式
```

## 启动后端

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app/main.py
```

也可以使用 Uvicorn 命令启动：

```bash
cd backend
uvicorn app.main:app --reload
```

后端默认地址为 `http://127.0.0.1:8000`，接口文档为 `http://127.0.0.1:8000/docs`。

系统首次启动会自动创建管理员账户：

- 用户名：`admin`
- 密码：`admin123456`
- 角色：`admin`

## 启动前端

```bash
cd frontend
npm install
npm run dev
```

前端默认 API 地址为 `http://127.0.0.1:8000/api`，如需修改请调整 `frontend/src/App.vue` 中的 `apiBase`。

生产构建：

```bash
cd frontend
npm run build
```

## 配置说明

配置模板位于 `backend/.env.example`。常用配置包括：

```bash
QTS_DATABASE_URL=sqlite:///./storage/app.db
QTS_TDENGINE_DSN=taos://user:password@host:6030/database
QTS_OPENAI_API_KEY=your-openai-key
QTS_UPLOAD_DIR=storage/uploads
QTS_STRATEGY_DIR=storage/strategies
```

`QTS_DATABASE_URL`、`QTS_UPLOAD_DIR`、`QTS_STRATEGY_DIR` 支持相对路径，相对路径会按 `backend` 目录解析。

大模型调用使用 OpenAI Python SDK。设置 `QTS_OPENAI_API_KEY` 后，后端可通过 `/api/models/chat` 调用 `provider=openai` 的模型；模型记录中的 `endpoint` 会作为可选 `base_url` 使用。

## 数据源与数据集

- 数据源登记：保存 API、文件目录、数据库等连接配置，便于管理数据来源。
- 上传文件/API 导入：执行一次具体数据导入，生成可清洗、可特征工程、可回测的数据集。
- 两者关系：数据源是配置资产，数据集是实际可处理的数据资产。
- 数据集预览接口支持限制行数，前端图表会读取预览数据进行绘制。
- 数据集折线图支持：
  - 选择横轴索引列；
  - 多选需要绘制的数值列；
  - 在同一 Canvas 中展示多条折线。

## 历史回测

运行回测时需要选择策略、数据集，并填写回测名称和描述。回测引擎会考虑：

- 初始资金；
- 手续费率；
- 滑点率；
- 市场冲击率。

回测输出包括：

- 总收益率；
- 年化收益；
- 最大回撤；
- 波动率；
- 夏普比率；
- 胜率；
- 盈亏比；
- 资金曲线；
- 每日收益率；
- 仓位信号。

历史回测记录支持：

- 模糊/精确搜索；
- 查看详情；
- 编辑名称和描述；
- 删除记录；
- 重新执行；
- 绘制资金曲线、每日收益率和仓位信号。

## 策略脚本约定

上传的策略文件必须是 `.py` 文件，并定义唯一入口函数：

```python
def generate_signals(df):
    return signals
```

### 输入数据

- `df` 是 `pandas.DataFrame`，由用户选择的数据集读取而来。
- 推荐行情字段包括 `date`、`open`、`high`、`low`、`close`、`volume`。
- 经过特征工程后的数据还可能包含 `ma_5`、`ma_20`、`macd`、`macd_signal`、`rsi_14` 以及 `*_zscore` 字段。
- 策略必须自行处理字段不存在、缺失值、前几行滚动指标为空等情况。

### 输出信号

- `generate_signals(df)` 必须返回与 `df` 等长的列表、`numpy.ndarray` 或 `pandas.Series`。
- 信号取值会被回测引擎限制在 `[-1, 1]` 区间。
- 推荐语义：`1` 表示多头，`0` 表示空仓，`-1` 表示空头。
- 回测引擎会使用上一期信号作为本期持仓，避免直接使用未来价格。

### 编写要求

- 不要在策略脚本中读取本地敏感文件、调用外部网络接口或修改系统文件。
- 不要在策略脚本中执行无限循环、长时间阻塞任务或启动子进程。
- 不要在策略脚本中直接写数据库；策略只负责根据输入数据生成交易信号。
- 可以使用 `pandas` 和 `numpy` 完成指标计算。
- 需要保证同一份输入数据产生稳定、可复现的输出信号。

### 示例：均线交叉策略

```python
import pandas as pd


def generate_signals(df):
    if "close" not in df.columns:
        return pd.Series(0, index=df.index)

    close = pd.to_numeric(df["close"], errors="coerce").ffill().bfill()
    fast_ma = close.rolling(window=5, min_periods=1).mean()
    slow_ma = close.rolling(window=20, min_periods=1).mean()

    signals = pd.Series(0, index=df.index)
    signals[fast_ma > slow_ma] = 1
    signals[fast_ma < slow_ma] = 0
    return signals
```

### 示例：RSI 反转策略

```python
import pandas as pd


def generate_signals(df):
    if "rsi_14" not in df.columns:
        return pd.Series(0, index=df.index)

    rsi = pd.to_numeric(df["rsi_14"], errors="coerce").fillna(50)
    signals = pd.Series(0, index=df.index)
    signals[rsi < 30] = 1
    signals[rsi > 70] = 0
    return signals.ffill().fillna(0)
```

内置示例策略位于 `backend/storage/strategies/ma_cross.py`。

## 常用接口概览

所有业务接口默认以 `/api` 为前缀。

- `POST /api/auth/login`：登录。
- `GET /api/users`：用户列表，支持分页和搜索。
- `GET /api/models` / `POST /api/models`：大模型列表和新增。
- `GET /api/prompts` / `POST /api/prompts`：提示词列表和新增。
- `GET /api/data-sources` / `POST /api/data-sources`：数据源列表和新增。
- `GET /api/datasets`：数据集列表。
- `GET /api/datasets/{id}/preview`：数据集预览。
- `POST /api/datasets/{id}/clean`：数据清洗。
- `POST /api/datasets/{id}/features`：内置特征生成。
- `GET /api/features` / `POST /api/features`：特征规则列表和新增。
- `GET /api/strategies` / `POST /api/strategies`：策略列表和上传。
- `GET /api/backtests` / `POST /api/backtests`：回测列表（支持 `date_from`/`date_to`）和运行回测。
- `GET /api/backtests/{id}`：回测详情。
- `PUT /api/backtests/{id}`：更新回测名称和描述。
- `POST /api/backtests/{id}/rerun`：重新执行回测。
- `GET /api/backtests/{id}/equity-curve`：获取资金曲线、每日收益率和仓位信号。
- `GET /api/llm-tasks`：大模型任务列表，支持 `status`、`date_from`、`date_to` 过滤。
- `GET /api/company-profiles`：公司资料列表，支持分页和搜索。

## 验证命令

后端语法检查：

```bash
cd backend
python3 -m compileall app
```

前端构建检查：

```bash
cd frontend
npm run build
```

## 示例数据

可上传 `backend/storage/sample_prices.csv` 进行清洗、特征生成与回测验证。

## 安全提示

- 不要提交真实 API Key、数据库密码、上传数据集或本地生成的数据库文件。
- 使用 `backend/.env` 保存本地密钥配置。
- 前端大模型密钥输入使用密码框，但仍应避免将真实密钥写入仓库或截图。
- 上传的 Python 策略脚本会被后端执行，应只运行可信脚本。
