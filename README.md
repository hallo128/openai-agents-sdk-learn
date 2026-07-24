# OpenAI Agents SDK 学习项目（DeepSeek 版）

> 配套教程：`openai-agents-sdk-guide.md`

---

## 配套视频课程

### [5天掌握AI Agent开发：OpenAI Agents SDK + DeepSeek 实战通关课](https://www.bilibili.com/cheese/play/ss733498509)

用 OpenAI Agents SDK + DeepSeek，从零搭建你的第一个 AI Agent。每章配可运行代码，学完即上手，最终完成一个完整的智能客服系统。

**课程特色**

- **边学边练**：每个概念配套可执行代码，拒绝纸上谈兵
- **国内友好**：DeepSeek 直连，无需梯子，开箱即用
- **附赠文档+代码仓库**：复制即跑，零踩坑
- **全链路覆盖**：Tools / Handoffs / Guardrails / Sessions / MCP 一个不落
- **项目写进简历**：完整智能客服系统，面试直接拿出来讲

**课程大纲**


| 篇章               | 章节                                                                                                                                                                            |
| ---------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 起步篇：从零到能跑        | 00-导学：学完这门课你能做什么 01-环境搭建：5分钟配好开发环境 02-第一个 Agent：5分钟体验"让AI自己干活"的快感 03-Agent 核心三件套：关键输出 + 动态指令 + 结构化输出                                                                          |
| 进阶篇：让 Agent 真正强大 | 04-Runner 全模式：同步/异步/流式，生产环境怎么选 05-Tools 基础：让 Agent 调用外部工具，从"会说"到"会做" 05-Tools 高级：异步工具 + 权限控制 + 人工审批，企业级必备 05-MCP 协议：接入 MCP 生态，Agent 能力无限扩展 06-Handoffs：多 Agent 协作，让 AI 团队各司其职 |
| 生产篇：安全、记忆与实战     | 07-Guardrails：输入输出双重校验，生产环境的安全底线 08-Sessions：短期+长期记忆，让 Agent"记住你" 09-实战项目：从0搭建一个完整的智能客服系统                                                                                     |


> 🔗 **课程链接**：[https://www.bilibili.com/cheese/play/ss733498509](https://www.bilibili.com/cheese/play/ss733498509)

---



## 使用说明

```bash
# 1. 克隆项目后进入目录
cd openai-agents-sdk-learn

# 2. 一键搭建环境
chmod +x setup.sh && ./setup.sh

# 3. 配置 API Key
cp .env.example .env
# 编辑 .env 填入你的 DeepSeek API Key

# 4. 按顺序学习运行
python3 02_hello_world/hello_world.py
```



## 学习路线（与教程章节对应）



### 第3章：环境搭建


| 编号  | 目录                   | 对应教程     | 知识点           |
| --- | -------------------- | -------- | ------------- |
| 01  | `01_verify_install/` | 3.7 验证安装 | 检查 SDK 是否正确安装 |




### 第4章：第一个 Agent


| 编号  | 目录                | 对应教程              | 知识点                 |
| --- | ----------------- | ----------------- | ------------------- |
| 02  | `02_hello_world/` | 4. 五分钟写出第一个 Agent | Hello World，同步/异步对比 |




### 第6章：Agent 核心概念


| 编号  | 目录          | 对应教程    | 知识点                       |
| --- | ----------- | ------- | ------------------------- |
| 03  | `03_agent/` | 6.1-6.4 | 三个子文件：创建 Agent、动态指令、结构化输出 |


> `03_agent/` 包含：
>
> - `01_simple_agent.py` — 6.1 创建 Agent（配置、属性、克隆）
> - `02_dynamic_instructions.py` — 6.3 动态指令（VIP 上下文）
> - `03_structured_output.py` — 6.4 结构化输出（JSON 格式）



### 第7章：Runner 运行方式


| 编号  | 目录           | 对应教程    | 知识点                 |
| --- | ------------ | ------- | ------------------- |
| 04  | `04_runner/` | 7.1-7.4 | 三个子文件：异步、同步、流式 + 并发 |


> `04_runner/` 包含：
>
> - `01_async_run.py` — 异步运行（并发演示）
> - `02_sync_vs_async.py` — 同步 vs 异步性能对比
> - `03_stream_run.py` — 流式实时输出



### 第8章：Tools 工具


| 编号  | 目录          | 对应教程    | 知识点                  |
| --- | ----------- | ------- | -------------------- |
| 05  | `05_tools/` | 8.1-8.4 | 三个子文件：基础工具、高级配置、审批工具 |


> `05_tools/` 包含：
>
> - `01_basic_tool.py` — 基础工具定义与使用
> - `02_tool_options.py` — name_override、异步工具、context 权限
> - `03_approval_tool.py` — needs_approval 完整审批流程



### 第9章：Handoffs 任务交接


| 编号  | 目录            | 对应教程    | 知识点            |
| --- | ------------- | ------- | -------------- |
| 06  | `06_handoff/` | 9. 交接任务 | 多 Agent 协作交接演示 |




### 第10章：Guardrails 安全护栏


| 编号  | 目录               | 对应教程      | 知识点             |
| --- | ---------------- | --------- | --------------- |
| 07  | `07_guardrails/` | 10.1-10.2 | 两个子文件：输入护栏、输出护栏 |


> `07_guardrails/` 包含：
>
> - `01_input_guardrail.py` — @input_guardrail 输入检查
> - `02_output_guardrail.py` — @output_guardrail 输出检查



### 第11章：Sessions 对话记忆


| 编号  | 目录            | 对应教程     | 知识点            |
| --- | ------------- | -------- | -------------- |
| 08  | `08_session/` | 11. 对话记忆 | 多轮对话 + 数据库管理工具 |




### 第12章：完整实战


| 编号  | 目录                     | 对应教程     | 知识点                             |
| --- | ---------------------- | -------- | ------------------------------- |
| 09  | `09_complete_example/` | 12. 完整实战 | 客服系统（单 Agent 生产版 + 多 Agent 演示版） |




## 项目结构

```
.
├── config.py              # DeepSeek 模型配置（所有示例共享）
├── requirements.txt       # 依赖列表
├── .env.example          # 环境变量模板
├── setup.sh              # 一键搭建脚本
├── README.md             # 本文件
│
├── 01_verify_install/    # 验证安装
├── 02_hello_world/       # Hello World（同步/异步对比）
├── 03_agent/             # Agent 核心（创建/动态指令/结构化输出）
├── 04_runner/            # Runner 运行（异步/同步/流式）
├── 05_tools/             # Tools 工具（基础/高级/审批）
├── 06_handoff/           # Handoffs 任务交接
├── 07_guardrails/        # Guardrails 安全护栏（输入/输出）
├── 08_session/           # Sessions 对话记忆 + 管理工具
└── 09_complete_example/  # 完整示例（单 Agent + 多 Agent）
```



## DeepSeek 配置说明

本项目使用 DeepSeek 替代 OpenAI 官方模型：

- 国内直连，无需代理
- 成本低（约 1/30 价格）
- 兼容 OpenAI API 格式

配置在 `config.py` 中统一管理，所有示例自动生效。

## 注意事项

1. 先配置 `.env` 文件中的 API Key 再运行
2. 每个文件都有详细中文注释
3. 建议按编号顺序学习
4. CPU 即可运行，不需要 GPU

