# n8n 工作流示例

本目录包含可直接导入 n8n 的工作流示例文件。

## 工作流列表

### 1. daily_electricity_check.json - 每日电费查询与提醒

**功能：**
- 每天早上 7:00 自动查询电费
- 如果余额低于 50 元，发送邮件和微信提醒

**节点说明：**
1. **每天早上7点触发** (Schedule Trigger) - 定时触发器，每天 7:00 执行
2. **执行电费查询** (Execute Command) - 调用 Python 脚本查询电费
3. **解析JSON** (Code) - 解析脚本返回的 JSON 数据
4. **余额是否小于50元** (IF) - 判断余额是否低于阈值
5. **发送邮件提醒** (Email Send) - 余额不足时发送邮件
6. **发送微信通知** (HTTP Request) - 通过 PushPlus 发送微信通知

**使用方法：**

1. 在 n8n 中导入该 JSON 文件
2. 配置环境变量：
   - `SGCC_PHONE` - 你的国家电网手机号
   - `SGCC_PASSWORD` - 你的国家电网密码
   - `PUSHPLUS_TOKEN` - PushPlus 的 token（可选）
3. 修改节点中的文件路径为你的实际路径：
   ```
   /path/to/project/scripts → 改为实际路径
   ```
4. 配置邮件节点的发件人和收件人地址
5. 激活工作流

## 如何导入工作流

### 方法 1：通过 UI 导入

1. 打开 n8n 界面
2. 点击右上角的 "+" 按钮
3. 选择 "Import from File"
4. 选择对应的 JSON 文件
5. 点击 "Import"

### 方法 2：通过复制粘贴

1. 打开对应的 JSON 文件
2. 复制全部内容
3. 在 n8n 界面中，点击右上角的 "..." 按钮
4. 选择 "Import from Clipboard"
5. 粘贴内容并点击 "Import"

## 环境变量配置

在 n8n 中配置以下环境变量（Settings → Environment Variables）：

```bash
SGCC_PHONE=你的手机号
SGCC_PASSWORD=你的密码
PUSHPLUS_TOKEN=你的pushplus_token（可选）
```

**注意：** 为了安全，强烈建议使用环境变量而不是直接在工作流中硬编码账号密码。

## 自定义修改

### 修改查询时间

在 "每天早上7点触发" 节点中，修改 cron 表达式：

```
0 7 * * *  → 每天 7:00
0 8 * * *  → 每天 8:00
0 */12 * * * → 每 12 小时
```

### 修改余额阈值

在 "余额是否小于50元" 节点中，修改判断条件：

```javascript
{{$json.users[0].balance}} < 50  → 改为你想要的阈值
```

### 添加更多通知方式

可以添加以下节点：

- **Telegram** - 发送 Telegram 消息
- **Slack** - 发送 Slack 消息
- **Webhook** - 调用自定义 API
- **Discord** - 发送 Discord 消息

## 其他工作流想法

### 记录用电数据到 Google Sheets

```
Cron → Execute Command → Parse JSON → Loop → Google Sheets (Append)
```

### 记录用电数据到数据库

```
Cron → Execute Command → Parse JSON → PostgreSQL/MySQL (Insert)
```

### 与智能家居集成

```
Cron → Execute Command → Parse JSON → Home Assistant (Update Sensor)
```

### 用电量异常检测

```
Cron → Execute Command → Parse JSON 
  → IF (昨日用电 > 平均值 * 1.5)
    → 发送异常提醒
```

## 故障排查

### 问题 1：Execute Command 节点报错

**检查：**
- Python 路径是否正确（`which python3`）
- 脚本路径是否正确（使用绝对路径）
- 环境变量是否正确配置
- n8n 运行用户是否有执行权限

### 问题 2：JSON 解析失败

**检查：**
- 脚本是否成功执行（查看 stdout）
- 是否返回了有效的 JSON（使用 `--output pretty` 测试）

### 问题 3：邮件发送失败

**检查：**
- SMTP 服务器配置是否正确
- 邮箱密码/授权码是否正确
- 防火墙是否阻止了 SMTP 端口

## 贡献

欢迎提交更多的工作流示例！请确保：

1. 工作流可以正常运行
2. 包含详细的注释
3. 提供清晰的使用说明

## 技术支持

如有问题，请：

1. 查看主文档 [N8N_INTEGRATION.md](../N8N_INTEGRATION.md)
2. 查看项目 Issues
3. 在社区寻求帮助
