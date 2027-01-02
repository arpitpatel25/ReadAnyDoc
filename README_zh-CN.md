# ReadAnyDoc（中文说明）

[English](README.md) | 中文

**开源版的 Reducto。** ReadAnyDoc 是面向大模型的开源文档解析工具：用视觉模型逐页读取 PDF、扫描件、照片和
Office 文件，输出带类型的版面块、表格、Markdown，或按你的 Schema 抽取的字段，并且大多数值都附带它在页面上的
位置（页码 + 坐标框）。可以作为 Python 库使用，也可以作为兼容 [Reducto](https://reducto.ai) HTTP API 的服务运行，
已有的 Reducto 集成只需改一个 URL。Apache-2.0 协议。

**第三方实测**：Nutrient 自己运行了 ReadAnyDoc，并把结果放在其公开的 [WholeDoc Bench 榜单](https://www.nutrient.io/benchmarks/parse/)上（480 份完整文档）：总分 55.6，每页 0.49 美分；同榜 Reducto R-1 为 59.9，LlamaParse Agentic 56.5，Docling 40.0。条形码得 0 分、图表得分低，因为 ReadAnyDoc 目前还不读取这两类内容。

```bash
pip install "readanydoc[engine]"   # Python 3.12 或 3.13
```

只装 `pip install readanydoc` 也可以（不带本地模型），但读取 PDF 和图片时必须加 `mode="model-only"`，否则会报错；字段抽取（`extract`）需要 `readanydoc[engine]`。

```python
import readanydoc

result = readanydoc.parse("invoice.pdf")
print(result.markdown)
```

## 能做什么

- **解析**：PDF、扫描件、照片、DOCX、XLSX、PPTX、CSV、邮件 → Markdown / 版面块 / 表格（表格保留结构）。
- **抽取**：给一个 JSON Schema 或 Pydantic 模型，返回结构化字段，大多数值附页码和坐标框引用。
- **拆分、分类、填表**：`/split`、`/classify`、`/edit`（填写 PDF 表单）。
- **服务模式**：`readanydoc serve` 提供与 Reducto v3 相同的接口（`/upload`、`/parse`、`/extract` 等），
  Reducto 官方 SDK 改 `base_url` 即可使用。

## 模型怎么选（中国大陆用户请先看）

默认读取模型是 Claude Haiku 5.5，**目前公开的所有成绩都是用 Claude 测的**（olmOCR-bench 85.4，Reducto 为 80.9）。
Anthropic 的 API 不对中国大陆提供服务。

每个模型都可以自己指定。用你自己部署的模型（vLLM、SGLang、Ollama、LM Studio 等任何 OpenAI 兼容服务），文档不离开
你的网络：

```python
readanydoc.parse(
    "scan.pdf",
    mode="model-only",
    model="openai_compatible:Qwen/Qwen2.5-VL-7B-Instruct@http://localhost:8001/v1",
)
```

抽取时把 `model`、`extract_model` 都设成同一个地址即可；服务模式用环境变量 `READANYDOC_READER`、
`READANYDOC_TASK_LLM`。需要 API Key 的托管服务可以走 `openai:<模型名>`，并设置 `OPENAI_BASE_URL` 和
`OPENAI_API_KEY`。

**请注意：** 其他模型（包括 Qwen-VL 等）可以运行，但它们的准确率我们还没有测过。测完会在这里公布结果，不管好坏。

详见 [模型选择](https://readanydoc.com/docs/concepts/models/) 和 [模型配置格式](https://readanydoc.com/docs/reference/model-specs/)。

## 和 Reducto 比（用 Claude 测）

- **领先**：文字识别（olmOCR-bench 85.4 对 80.9，Reducto 为 r-1，2026 年 11 月测）、多栏、小字、长文档。
- **持平**：表格（Reducto 自家表格基准 88.84 对 88.85）、表单、发票、页眉页脚。
- **落后**：速度（每页 20–50 秒，Reducto 约 4 秒）、公式、版面分析（OmniDocBench 版面约差 1 分）。
- **第三方综合榜**：ParseBench 2 总分 85.05（Reducto 旧版 85.43，r-1 88.30）；WholeDoc Bench（由其维护者运行，已上其公开榜单）55.6（Reducto r-1 59.9，LlamaParse 56.5），失分主要在条形码、图表和字体样式，这些 ReadAnyDoc 目前不读取。
- **OmniDocBench v1.6 总分**：ReadAnyDoc 0.4.9 为 92.85（全部 1,651 页；Claude Haiku 5.5，其中 42 页用 Claude Sonnet 5.5）。用官方评测镜像自行测得，尚未上榜；榜单上 DT-OCR 97.74、Gemini 3 Pro 92.91、MinerU pipeline 86.47、Mistral OCR 85.66（2027 年 1 月 1 日查看）。[方法与原始结果（英文）](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/BENCHMARKS.md#omnidocbench-overall-score)
- **价格**：每页约 $0.003–0.005（Reducto 为 $0.010），按你自己的模型账号计费，没有平台费。

完整对比：[ReadAnyDoc vs Reducto](https://readanydoc.com/docs/compare/reducto/)

## 更多

- 文档（英文）：https://readanydoc.com/docs/
- 服务快速上手：[server quickstart](https://readanydoc.com/docs/get-started/server-quickstart/)
- LangChain：[`langchain-readanydoc`](https://pypi.org/project/langchain-readanydoc/)
- RAGFlow（填 Docling 服务地址即可）：[`examples/docling_serve.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/docling_serve.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#ragflow)
- 芋道 RuoYi-Vue-Pro 与 yudao-cloud（知识库解析引擎选 Docling，填服务地址即可）：[`examples/docling_serve.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/docling_serve.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#ruoyi-vue-pro)
- trpc-agent-go（腾讯 Go 智能体框架，Docling 提取器填服务地址即可）：[`examples/docling_serve.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/docling_serve.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#trpc-agent-go)
- OGX（文件处理器选 `remote::docling-serve`，返回已切分的文本块）：[`examples/docling_serve.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/docling_serve.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#ogx)
- opendataloader-pdf（`--hybrid docling-fast`，表格页和扫描页交给 ReadAnyDoc）：[`examples/docling_serve.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/docling_serve.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#opendataloader-pdf)
- paperless-gpt、gowall 与 Synaplan（填 Docling 服务地址，密钥写在地址里）：[`examples/docling_serve.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/docling_serve.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#paperless-gpt-gowall-and-synaplan)
- haiku.rag（`converter: docling-serve`）与 JamAIBase（设置 `OWL_DOCLING_URL`）：[`examples/docling_serve.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/docling_serve.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#haikurag-and-jamaibase)
- docling-graph（设置 `DOCLING_SERVE_URL` 和 `DOCLING_SERVE_API_KEY`）：[`examples/docling_serve.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/docling_serve.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#docling-graph)
- docling-mcp（设置 `DOCLING_MCP_SERVICE_URL` 和 `DOCLING_MCP_SERVICE_API_KEY`）：[`examples/docling_serve.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/docling_serve.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#docling-mcp)
- PrivateGPT（设置 `PGPT_DOCLING_API_BASE`、`PGPT_DOCLING_API_VERSION=v1` 和 `PGPT_DOCLING_API_KEY`；默认情况下页面会发送给 Claude）：[`examples/docling_serve.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/docling_serve.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#privategpt)
- Langflow 的 Docling Serve 组件（服务器地址填适配器地址，HTTP headers 里加 `X-Api-Key`；在 Docker 里还要设置 `LANGFLOW_SSRF_ALLOWED_HOSTS`）：[`examples/docling_serve.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/docling_serve.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#langflow)
- Apache Camel 的 Docling 组件（设置 `doclingServeUrl`、`authenticationToken`，并把 `processTimeout` 调大，默认只有 30 秒）：[`examples/docling_serve.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/docling_serve.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#apache-camel)
- LangChain4j 的 Docling 文档解析器（`baseUrl` 填适配器地址，`apiKey` 填 `ADAPTER_KEY`，并把 `asyncTimeout` 调大）：[`examples/docling_serve.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/docling_serve.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#langchain4j)
- LangChat（在 `langchat.core.docling` 里设置 `enabled` 和 `base-url`，密钥写在地址里；整份文件最多等 5 分钟，适合短文档）：[`examples/docling_serve.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/docling_serve.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#langchat)
- Label Studio 的 Docling 后端（设置 `DOCLING_SERVICE_URL`、`DOCLING_SERVE_API_KEY` 和 `DOCLING_SERVE_TIMEOUT`）：[`examples/docling_serve.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/docling_serve.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#label-studio)
- Docling Studio（设置 `CONVERSION_MODE=remote`、`DOCLING_SERVE_URL` 和 `DOCLING_SERVE_API_KEY`）：[`examples/docling_serve.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/docling_serve.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#docling-studio)
- Lemma（设置 `DOCUMENT_PROCESSOR=docling` 和 `DOCLING_SERVE_URL`，密钥写在地址里）：[`examples/docling_serve.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/docling_serve.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#lemma)
- LaunchStack（设置 `DOCLING_SERVE_URL`，密钥放在地址末尾的 `/key/` 之后）：[`examples/docling_serve.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/docling_serve.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#launchstack)
- rag.computer（设置 `BIGRAG_DOCLING_URL` 和 `BIGRAG_DOCLING_API_KEY`）：[`examples/docling_serve.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/docling_serve.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#ragcomputer)
- CatWiki（在管理后台的「设置 → 文档解析」中添加类型为 `Docling` 的解析器）：[`examples/docling_serve.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/docling_serve.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#catwiki)
- docbank（在 Docling 文档配置的 `runtime` 中填写 `endpoint`，密钥使用 `ADAPTER_KEY` 的值）：[`examples/docling_serve.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/docling_serve.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#docbank)
- Ragvia（在 `.env` 中设置 `DOCLING_ENABLED=true`、`DOCLING_API_URL` 和 `DOCLING_API_KEY`）和 Eclaire（在 `.env` 中设置 `DOCLING_SERVER_URL`）：[`examples/docling_serve.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/docling_serve.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#ragvia-and-eclaire)
- Wingman（在配置文件的 `extractors` 中设置 `type: docling`、`url` 和 `token`）：[`examples/docling_serve.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/docling_serve.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#wingman)
- AI4J（Java，在 `DoclingConfig` 中设置 `baseUrl` 和 `apiKey`）：[`examples/docling_serve.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/docling_serve.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#ai4j)
- Trenova（在 `config.yaml` 的 `documentConversion` 中设置 `doclingUrl`）：[`examples/docling_serve.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/docling_serve.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#trenova)
- Taiwan Health MCP（在“外部服務”的 OCR 设置中选 MinerU，密钥写在地址里：`http://…:8004/key/密钥`）：[`examples/mineru_api.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/mineru_api.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#taiwan-health-mcp)
- dsh Paper Reader（DeepSeek Harness 论文阅读插件；MinerU 解析后端选“本地”，填地址和密钥）：[`examples/mineru_api.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/mineru_api.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#dsh-paper-reader)
- MemSlides（在 `mcp.private.json` 中设置 `MEMSLIDES_MINERU_API_URL` 和 `MEMSLIDES_PDF_PARSER_API_KEY`；不返回图片）：[`examples/mineru_api.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/mineru_api.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#memslides)
- MinerU Web（设置 `MINERU_API_URL`，密钥写在地址里；不返回图片）：[`examples/mineru_api.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/mineru_api.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#mineru-web)
- KnowFlow（在 `settings.yaml` 里设置 `mineru.fastapi.url`，密钥写在地址里；不返回图片和坐标）：[`examples/mineru_api.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/mineru_api.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#knowflow)
- Loupe（在 `.env` 里设置 `MINERU_API_URL`，密钥写在地址里；Loupe 会跳过表格）：[`examples/mineru_api.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/mineru_api.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#loupe)
- Easy Dataset（项目配置 → 任务配置里的 MinerU Local URL，密钥写在地址里；只处理 PDF）：[`examples/mineru_api.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/mineru_api.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#easy-dataset)
- ScholarAIO（在 `config.local.yaml` 里设置 `mineru_endpoint`，密钥写在地址里，末尾不要加斜杠；把 `chunk_page_limit` 设为 10）：[`examples/mineru_api.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/mineru_api.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#scholaraio)
- PaperRead（在设置里选“本機 / 自架 API”，填写服务地址和访问权杖；先在 `config.json` 的 `mineru` 里把 `timeout` 设为 3600）：[`examples/mineru_api.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/mineru_api.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#paperread)
- docling-agent（环境变量 `DOCLING_AGENT_SERVICE_URL` 和 `DOCLING_AGENT_SERVICE_API_KEY`）：[`examples/docling_serve.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/docling_serve.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#docling-agent)
- docling-pipelines（提取步骤的 `provider` 设为 `docling_serve`，并填写 `base_url` 和 `api_key`）：[`examples/docling_serve.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/docling_serve.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#docling-pipelines)
- CubePlex（设置 `parsers.docling_serve`）：[`examples/docling_serve.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/docling_serve.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#cubeplex)
- DocETL（在流水线文件里用自定义解析函数，直接调用 Python 库）：[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#docetl)
- Nextcloud MCP 服务器（设置 `DOCLING_API_URL`）：[`examples/docling_serve.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/docling_serve.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#nextcloud-mcp-server)
- AgenticOS（Document parser 连接，选 Markdown 类型）：[`examples/agenticos.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/agenticos.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#agenticos)
- FastGPT（增强 PDF 解析）：[`examples/fastgpt.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/fastgpt.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#fastgpt)
- WeKnora 与 Dify 的 MinerU 插件（填自建 MinerU 地址即可）：[`examples/mineru_api.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/mineru_api.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#weknora-and-dify-apps-that-call-mineru)
- OpenViking（PDF 解析策略设为 `mineru`，填地址和 token）：[`examples/mineru_api.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/mineru_api.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#openviking)
- LLM Wiki（MinerU 后端选自部署 mineru-api，填地址和密钥）：[`examples/mineru_api.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/mineru_api.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#llm-wiki)
- SAG（设置 `SAG_MINERU_PROVIDER=self_hosted` 和 `SAG_MINERU_BASE_URL`）：[`examples/mineru_api.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/mineru_api.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#sag)
- Knowhere（设置 `PAGE_MEMORY_FINE_TEXT_EXTRACTOR=mineru` 和 `MINERU_URL`）：[`examples/mineru_api.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/mineru_api.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#knowhere)
- 蕉幻 Banana Slides（设置 `MINERU_API_BASE` 和 `MINERU_TOKEN`）：[`examples/mineru_api.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/mineru_api.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#banana-slides)
- LandPPT（AI 设置里填 MinerU API Key 和 MinerU API Base URL）：[`examples/mineru_api.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/mineru_api.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#landppt)
- PPTAgent（文档转换 MCP 服务的环境变量里填 `MINERU_API_URL`）：[`examples/mineru_api.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/mineru_api.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#pptagent)
- DeepSlide（在 `mcp.json` 里设置 `MINERU_API_URL`，密钥写在地址里；不返回图片）：[`examples/mineru_api.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/mineru_api.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#deepslide)
- MemoryBear（设置 `MINERU_V3_APISERVER`，密钥写在地址里）与毕昇 Bisheng（`loader_provider: mineru`）：[`examples/mineru_api.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/mineru_api.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#memorybear-and-bisheng)
- KnowWork（管理后台 → 模型 → 文档解析，填适配器地址和令牌）：[`examples/mineru_api.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/mineru_api.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#knowwork)
- Cherry Studio（文档处理选 Open MinerU）与 OpenMAIC（设置 `PDF_MINERU_BASE_URL`）：[`examples/mineru_api.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/mineru_api.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#cherry-studio-and-openmaic)
- llm-for-zotero（勾选本地 MinerU 服务）与 DEEIX-Chat（自部署 MinerU）：[`examples/mineru_api.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/mineru_api.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#llm-for-zotero-and-deeix-chat)
- LaTeXSnipper（外部模型选 MinerU）：[`examples/mineru_api.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/mineru_api.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#latexsnipper)
- Zotero AI 管家（自定义 MinerU 服务器，格式选 MinerU 2.x / 3.x）与 DocuTranslate：[`examples/mineru_api.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/mineru_api.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#zotero-ai-butler-and-docutranslate)
- 调用 Unstructured 接口的应用，如 Flowise（在 Unstructured File Loader 中填写 `Unstructured API URL`）和 LangChain 的 `UnstructuredLoader`（设置 `url` 和 `api_key`）：[`examples/unstructured_api.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/unstructured_api.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#apps-that-call-unstructured-flowise-langchain)
- 调用 Apache Tika 服务的应用，如 Open WebUI（文档提取引擎选 Tika）、OpenArchiver（设置 `TIKA_URL`）、DeepTutor 和 tika-python（设置 `TIKA_SERVER_ENDPOINT`），密钥写在地址里：`http://…:9998/key/密钥`：[`examples/tika_server.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/tika_server.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#apps-that-call-apache-tika-open-webui-openarchiver-tika-python)
- 调用 Mistral OCR 且可修改地址的应用，如 LiteLLM（Python 库或代理服务器，设置 `api_base`）、PraisonAI（设置 `base_url`）、Bifrost（设置 `base_url`）、OmniRoute（在 Mistral 连接中覆盖 base URL）、AutoRAG（在 `config.json` 中设置 `baseUrl`）、Sparrow（设置 `MISTRAL_SERVER_URL`）、Open WebUI（文档提取引擎选 Mistral OCR）和 Mistral 的 Python 客户端（设置 `server_url`）；文件不会发给 Mistral：[`examples/mistral_ocr.py`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/mistral_ocr.py)，[配置说明（英文）](https://readanydoc.com/docs/guides/integrations/#apps-that-call-mistral-ocr-litellm-open-webui)

觉得有用的话，欢迎点个 ⭐。问题和建议请提 [Issue](https://github.com/arpitpatel25/ReadAnyDoc/issues)，中文英文都可以。
