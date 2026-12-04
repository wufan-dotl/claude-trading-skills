# A股投资分析系统 V1.0（实验版）

本目录是面向中国市场、默认人民币（CNY）的独立离线分析层，保留上游 main 分支及其美股技能原样。不会连接券商或下单。它是新编写的基础分析模块，并非原美股市场宽度算法的直接移植。

## 快速开始（Python 3.11–3.13，无第三方依赖）

从仓库根目录执行：

```bash
git clone -b a-share-v1 https://github.com/wufan-dotl/claude-trading-skills.git
cd claude-trading-skills
python -m unittest discover -s a_share_v1 -v
python a_share_v1/firecrawl_adapter.py manifest.json input.json
python a_share_v1/analyze.py input.json --output reports/a_share_report.json
```

也可直接提供符合下述约定的 input.json，跳过适配器。Windows 可将 python 替换为 py -3（若已安装对应版本）。

## Firecrawl 与 ChatGPT 的配合

1. 先确认具体证券/指数代码、数据口径、交易日历和最近一个已完成交易日。
2. 使用已连接的 Firecrawl 对可信行情来源进行定向抓取（query 格式），请求仅返回真实历史收盘记录的 JSON 数组，元素为 {"date":"YYYY-MM-DD","close":数值}。要求至少 65 个连续已完成交易日，禁止补造缺失数据、混用复权口径或把盘中行情当收盘价。
3. 对照原始行情表逐条校验证券、日期、价格和数据口径，保存真实响应中的 answer（JSON 字符串）与 creditsCost。若返回 markdown、代码围栏或其他格式，需要人工审核后转换；适配器不会自动解析任意网页。
4. 构造 manifest.json，执行适配器、分析脚本，检查报告的日期、来源和限制。程序本身不直接请求 Firecrawl API，不需要 API 密钥。

manifest 结构（以下为字段示意，不是完整可运行数据）：

```json
{
  "as_of": "2025-04-01",
  "last_session": "2025-03-31",
  "pages": [
    {
      "symbol": "示例代码",
      "kind": "dividend",
      "basis": "total_return",
      "source_url": "https://example.org/example",
      "retrieved_at": "2025-04-01T00:00:00Z",
      "response": {
        "answer": "[{\"date\":\"2025-03-31\",\"close\":100}]",
        "creditsCost": null
      }
    }
  ]
}
```

真实运行须替换上述占位信息并提供至少 65 条记录。creditsCost 不知道时为 null，不当作零；多个页面成本仅在全部已知时相加，不包含搜索或其他调用成本。原始响应可离线保存，不要将密钥或个人持仓写入公开仓库。

input.json 由适配器生成：顶层 market=CN、currency=CNY、as_of、last_session、provider、credits、assets；每个资产含 symbol、kind、basis、source_url、retrieved_at、rows（date/close 数组）。kind 可为 index、dividend、bond、etf；basis 可为 price（价格）、adjusted（复权价格）、total_return（全收益）、nav（净值）。输入应确保同一资产统一口径。指数点位并非人民币金额。

## 输出及算法

- MA20、MA60、5 条观察值前的 MA60 对比：收盘 > MA20 > MA60 且 MA60 上升标为 up；反向标为 down；其他为 mixed（混合信号，不等同于已确认震荡市）。
- 1/20/60 个观察期收益率、样本期间最大回撤、日收益样本标准差乘 sqrt(252) 年化波动率。
- 最近 20 个收盘值的最低、最高仅是支撑/压力代理，不是实际盘中高低或交易信号。
- 红利和债券比较宜使用同口径全收益序列；ETF 价格、净值和全收益不可混为一谈。债券价格与到期收益率是不同指标，本模块不计算久期或信用利差。
- 记录行情来源 URL、抓取时间、观察数、数据日期、提供方、已知积分及限制。

## 手机端使用指令

在 ChatGPT 项目中连接 GitHub 和 Firecrawl，然后发送：

> 使用 wufan-dotl/claude-trading-skills 的 a-share-v1 分支，先读 a_share_v1/README.zh-CN.md。获取并校验指定 A 股指数、红利指数、债券指数、ETF 最近至少 65 个完整交易日的同口径行情。按 Firecrawl 适配器要求构造输入，实际运行 firecrawl_adapter.py 与 analyze.py，报告脚本版本、行情日期、来源、已知积分、均线、收益、回撤和风险。数据不足、无法运行或积分未知时如实说明。不得虚构，不得交易。

## 验证记录（2026-12-04）

在 Python 3.13.5 中运行已核对 Git blob 哈希的四个远端源文件：compileall 成功；unittest 15/15 通过；命令行适配器至分析器的端到端离线测试成功。人工构造的 65 个观察值从 100 递增到 164，输出 MA20=154.5、MA60=134.5、趋势 up、20期收益约 13.8889%、最大回撤 0%。测试中的 2 积分为模拟字段，不是实际扣费。

可复现命令行示例（仅人工测试数据）：
```bash
cd a_share_v1
python -c "import json; from test_firecrawl_adapter import manifest; open('synthetic_manifest.json','w').write(json.dumps(manifest()))"
python firecrawl_adapter.py synthetic_manifest.json synthetic_input.json
python analyze.py synthetic_input.json --output synthetic_report.json
```

## 已知限制 / 后续工作

- 尚未用真实 Firecrawl 行情响应验证，未调用行情抓取；未测试市场收益或策略盈利能力。
- 只检查日期排序、重复、最小样本数、末日是否等于调用方指定的 last_session 等；不核验交易日历缺口、实际最新交易日、来源真实性或复权正确性。
- 未实现成交量、资金流、市场宽度、债券久期、组合权重、交易费用、涨跌停或交易制度、策略回测。没有自动调仓。
- 原项目的 skills-index.yaml 和 workflows 仍为上游定义，V1.0 必须明确调用本目录脚本，不应自动运行美股工作流代替 A 股分析。
