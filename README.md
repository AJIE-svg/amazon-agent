# 竞品分析智能体

这是一个 Python 自动化项目，用于批量采集商品页面信息，使用 GPT 分析竞品，并生成 Excel 和 Markdown 报告。

## 功能特性

- 从 `data/products.txt` 读取商品链接
- 使用 Playwright 采集商品页面
- 商品字段缺失时自动填充 `None`
- 保存原始采集数据到 `data/raw.json`
- 清洗价格、评分、评论数量等字段
- 使用 Pandas 生成统计分析
- 调用 OpenAI API 生成 GPT 竞品分析
- 导出 Excel 报告：`output/report.xlsx`
- 导出 Markdown 报告：`output/report.md`
- 保存运行日志：`logs/app.log`
- 单个商品采集失败时不中断整体流程

## 环境要求

- Python 3.12+
- Playwright
- Pandas
- OpenAI API
- openpyxl
- python-dotenv

## 安装

在项目根目录执行：

```powershell
python -m venv .venv
.\.venv\Scripts\activate
python -m pip install -r requirements.txt
python -m playwright install chromium
```

如果 PyPI 下载较慢，可以使用镜像源：

```powershell
python -m pip install -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt
```

本项目也支持将 Playwright 浏览器安装到项目本地目录：

```powershell
$env:PLAYWRIGHT_BROWSERS_PATH = ".playwright-browsers"
python -m playwright install chromium
```

## 配置

复制配置模板：

```powershell
copy .env.example .env
```

编辑 `.env`：

```env
OPENAI_API_KEY=
OPENAI_BASE_URL=
MODEL=gpt-4.1
```

说明：

- `OPENAI_API_KEY`：OpenAI API Key。
- `OPENAI_BASE_URL`：可选。如果使用 OpenAI 官方接口可以留空；如果使用兼容 OpenAI 的第三方接口，在这里填写 Base URL。
- `MODEL`：GPT 分析使用的模型。

## 使用方法

编辑 `data/products.txt`，一行填写一个商品链接：

```text
https://example.com/product1
https://example.com/product2
https://example.com/product3
```

运行项目：

```powershell
.\.venv\Scripts\activate
$env:PLAYWRIGHT_BROWSERS_PATH = ".playwright-browsers"
python main.py
```

命令行输出示例：

```text
Loading products...
3 products found.
Start crawling...
Product 1 OK
Product 2 OK
Product 3 OK
Generating report...
Done.
Success: 3
Failed: 0
```

## 输出文件

- 原始数据：`data/raw.json`
- Excel 报告：`output/report.xlsx`
- Markdown 报告：`output/report.md`
- 运行日志：`logs/app.log`
- 截图目录预留：`output/screenshots/`

## 测试

运行单元测试：

```powershell
python -m unittest
```

运行语法检查：

```powershell
python -m compileall main.py config.py crawler.py parser.py analyzer.py report.py prompt.py utils.py tests
```

## 项目结构

```text
competitor-analysis-agent/
  README.md
  requirements.txt
  .env.example
  .gitignore
  main.py
  config.py
  crawler.py
  parser.py
  analyzer.py
  report.py
  prompt.py
  utils.py
  logs/
  data/
  output/
  tests/
```

## 模块职责

- `config.py`：读取 `.env` 配置和项目路径。
- `utils.py`：通用工具函数和商品链接读取。
- `crawler.py`：Playwright 爬虫策略接口和通用爬虫。
- `parser.py`：清洗和规范化商品字段。
- `analyzer.py`：Pandas 统计分析和 GPT 分析。
- `report.py`：生成 raw JSON、Excel 和 Markdown 报告。
- `prompt.py`：GPT 分析提示词。
- `main.py`：命令行入口、流程编排、日志和成功/失败统计。

## 平台扩展

爬虫模块使用策略模式。后续新增 Amazon、Temu、AliExpress、Shopify、TikTok Shop 等平台时，建议按以下方式扩展：

1. 新增平台爬虫文件，例如 `crawler_amazon.py`。
2. 实现 `ProductCrawler` 接口。
3. 在 `crawler.py` 的 `select_crawler()` 中按域名选择对应策略。

这样可以避免修改主流程、分析模块和报告模块。

## 注意事项

- 不要把 API Key 写入代码，只写入 `.env`。
- 如果未配置 `OPENAI_API_KEY`，GPT 分析会失败，但程序会继续生成基础报告。
- 不同电商平台页面结构不同，通用爬虫只能做基础字段提取；正式接入平台时应新增专用爬虫策略。

## License

MIT
