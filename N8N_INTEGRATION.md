# n8n 集成指南

本文档介绍如何将国家电网电费查询功能集成到 n8n 工作流中，实现每日自动查询电费余额和用电量。

## 目录

- [简介](#简介)
- [工作原理](#工作原理)
- [快速开始](#快速开始)
- [n8n 工作流配置](#n8n-工作流配置)
- [数据格式说明](#数据格式说明)
- [常见问题](#常见问题)

---

## 简介

本项目提供了一个专门用于 n8n 的 Python 脚本 `n8n_electricity_fetcher.py`，可以：

- ✅ 获取国家电网账户的电费余额
- ✅ 获取每日用电量数据
- ✅ 获取月度和年度用电统计
- ✅ 返回标准 JSON 格式，方便 n8n 处理
- ✅ 支持多个用户 ID（如多个电表）
- ✅ 支持查询最近 7 天或 30 天数据

---

## 工作原理

### 数据获取流程

1. **登录验证**：使用 Selenium 自动化登录国家电网网站
2. **验证码识别**：使用离线 ONNX 神经网络模型识别滑动验证码
3. **数据抓取**：从网页中提取以下数据：
   - 电费余额（预付费显示余额，后付费显示欠费金额）
   - 最近一天用电量和日期
   - 年度累计用电量和电费
   - 月度用电量和电费
   - 每日历史用电量（7天或30天）
4. **JSON 输出**：将所有数据整理成 JSON 格式输出

### 核心技术

- **Selenium WebDriver**：自动化浏览器操作
- **ONNX 神经网络**：离线验证码识别，无需第三方 API
- **Firefox Headless**：无界面浏览器，适合服务器环境

---

## 快速开始

### 方法一：直接运行 Python 脚本（推荐）

#### 1. 安装依赖

```bash
cd /home/engine/project
pip install -r requirements.txt
```

#### 2. 运行脚本

```bash
cd scripts
python n8n_electricity_fetcher.py --phone 你的手机号 --password 你的密码 --days 7
```

**参数说明：**

- `--phone`：国家电网登录手机号（必填）
- `--password`：登录密码（必填）
- `--days`：获取天数，可选 7 或 30（默认 7）
- `--output`：输出格式，`json` 或 `pretty`（默认 json）

#### 3. 输出示例

```json
{
  "success": true,
  "timestamp": "2024-01-20 10:30:00",
  "users": [
    {
      "user_id": "1234567890",
      "balance": 102.3,
      "balance_unit": "CNY",
      "last_daily": {
        "date": "2024-01-19",
        "usage": 6.56,
        "unit": "kWh"
      },
      "yearly": {
        "usage": "1691",
        "charge": "758.57",
        "usage_unit": "kWh",
        "charge_unit": "CNY"
      },
      "monthly": {
        "months": ["01月", "02月", "03月"],
        "usage": ["150", "160", "155"],
        "charge": ["67.5", "72.0", "69.75"],
        "unit": "kWh/CNY"
      },
      "daily_history": [
        {"date": "2024-01-13", "usage": 5.2, "unit": "kWh"},
        {"date": "2024-01-14", "usage": 6.8, "unit": "kWh"},
        {"date": "2024-01-15", "usage": 7.1, "unit": "kWh"}
      ]
    }
  ]
}
```

---

## n8n 工作流配置

### 方案 1：使用 Execute Command 节点（推荐）

#### 步骤 1：创建定时触发器

在 n8n 中添加 **Cron** 节点：

```
节点：Cron
模式：每天
时间：07:00
```

#### 步骤 2：添加 Execute Command 节点

```
节点：Execute Command
命令：cd /path/to/project/scripts && python3 n8n_electricity_fetcher.py --phone {{$env.SGCC_PHONE}} --password {{$env.SGCC_PASSWORD}} --days 7
```

**注意：**需要先在 n8n 环境变量中配置：

- `SGCC_PHONE`：你的手机号
- `SGCC_PASSWORD`：你的密码

#### 步骤 3：添加 JSON Parse 节点

```
节点：Set
模式：手动映射
映射：{{ $json.stdout }}
```

#### 步骤 4：处理数据

添加你需要的后续操作，例如：

- **IF 节点**：检查余额是否低于阈值
- **Send Email 节点**：余额不足时发送邮件提醒
- **HTTP Request 节点**：将数据推送到其他系统
- **Database 节点**：保存数据到数据库

### 方案 2：使用 Python Code 节点

如果你的 n8n 支持 Python Code 节点，可以直接在节点中编写代码：

```python
import subprocess
import json

# 执行脚本
result = subprocess.run(
    ['python3', '/path/to/scripts/n8n_electricity_fetcher.py', 
     '--phone', '你的手机号', 
     '--password', '你的密码', 
     '--days', '7'],
    capture_output=True,
    text=True
)

# 解析输出
data = json.loads(result.stdout)
return data
```

### 方案 3：使用 Docker 容器

如果环境配置复杂，可以使用 Docker：

1. 构建包含所有依赖的 Docker 镜像
2. 在 n8n 的 Execute Command 节点中运行容器：

```bash
docker run --rm \
  arcw/sgcc_electricity:latest \
  python /app/scripts/n8n_electricity_fetcher.py \
  --phone 手机号 --password 密码 --days 7
```

---

## n8n 工作流示例

### 示例 1：余额不足提醒

```
Cron (每天 7:00)
  → Execute Command (查询电费)
  → Set (解析 JSON)
  → IF (余额 < 50)
    → 是: Send Email (发送提醒邮件)
    → 否: NoOp
```

### 示例 2：记录用电数据到 Google Sheets

```
Cron (每天 7:00)
  → Execute Command (查询电费)
  → Set (解析 JSON)
  → Loop (遍历每日数据)
  → Google Sheets (添加行)
```

### 示例 3：发送微信通知

```
Cron (每天 7:00)
  → Execute Command (查询电费)
  → Set (解析 JSON)
  → HTTP Request (调用 PushPlus API)
    URL: http://www.pushplus.plus/send
    Body: {
      "token": "你的token",
      "title": "每日用电报告",
      "content": "昨日用电: {{$json.users[0].last_daily.usage}} kWh\n余额: {{$json.users[0].balance}} 元"
    }
```

---

## 数据格式说明

### 响应结构

```typescript
{
  success: boolean,          // 是否成功
  timestamp: string,         // 查询时间
  error?: string,            // 错误信息（失败时）
  users: [                   // 用户数组（可能有多个电表）
    {
      user_id: string,       // 用户ID/电表编号
      balance: number,       // 余额（CNY）
      balance_unit: string,  // 单位
      last_daily: {
        date: string,        // 最近日期
        usage: number,       // 用电量（kWh）
        unit: string         // 单位
      },
      yearly: {
        usage: string,       // 年度用电量
        charge: string,      // 年度电费
        usage_unit: string,
        charge_unit: string
      },
      monthly: {
        months: string[],    // 月份列表
        usage: string[],     // 每月用电量
        charge: string[],    // 每月电费
        unit: string
      },
      daily_history: [       // 每日历史记录
        {
          date: string,
          usage: number,
          unit: string
        }
      ]
    }
  ]
}
```

---

## 常见问题

### Q1: 脚本执行失败，显示 "登录失败"

**可能原因：**

1. 账号密码错误
2. 国网限制登录次数（每天只能登录有限次数）
3. 验证码识别失败

**解决方法：**

- 检查账号密码是否正确
- 减少运行频率，建议每天只运行 1-2 次
- 查看日志，如果是验证码问题，可能需要等待一段时间后重试

### Q2: 如何获取 30 天数据？

国家电网默认只能查询 7 天数据。要查询 30 天数据，需要：

1. 在国家电网 APP 或网站上开通"智能缴费"
2. 使用参数 `--days 30`

**注意：** 开通智能缴费后，可能从"后付费"变为"预付费"（欠费即停电），请谨慎选择。

### Q3: 在 n8n 中如何使用环境变量？

在 n8n 设置中配置环境变量：

1. 进入 Settings → Environment Variables
2. 添加变量：
   - `SGCC_PHONE`
   - `SGCC_PASSWORD`
3. 在工作流中使用 `{{$env.SGCC_PHONE}}`

### Q4: 脚本运行时间很长

这是正常现象。由于需要：

- 启动浏览器
- 加载网页
- 等待元素加载
- 识别验证码

整个过程可能需要 1-3 分钟。这是自动化爬取的必然代价。

### Q5: 如何在 Docker 中运行？

使用项目提供的 Docker 镜像：

```bash
docker run --rm \
  -e PHONE_NUMBER=你的手机号 \
  -e PASSWORD=你的密码 \
  arcw/sgcc_electricity:latest \
  python /app/scripts/n8n_electricity_fetcher.py \
  --phone $PHONE_NUMBER \
  --password $PASSWORD
```

### Q6: 支持多个账号吗？

支持！如果你的国家电网账号绑定了多个电表，脚本会自动获取所有电表的数据，返回的 `users` 数组包含每个电表的信息。

### Q7: 如何调试？

使用 `--output pretty` 参数查看格式化的输出：

```bash
python n8n_electricity_fetcher.py \
  --phone 手机号 \
  --password 密码 \
  --output pretty
```

---

## 技术支持

- **GitHub Issues**: https://github.com/ARC-MX/sgcc_electricity_new/issues
- **原项目文档**: 查看主 README.md

---

## 许可证

本项目继承原项目的开源许可证，详见 LICENSE 文件。
