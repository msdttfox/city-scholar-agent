# CityScholar-Agent

CityScholar-Agent 是一个面向学术论文阅读与综述准备的本地科研助教 Agent。项目围绕城市研究、城市治理、城市韧性、城市规划等论文材料，支持读取本地 PDF、构建本地论文知识库、检索问答、单篇论文分析、多篇论文比较、综述提纲生成，以及将完整工作流结果导出为 Markdown 报告。

本项目对应《大语言模型应用技术》结课作业的基础目标：基于现有代码框架完成一个可运行的论文阅读与综述准备 Agent，并提供完整代码、依赖文件、README、运行说明和示例结果。

## 已实现功能

- 本地 PDF 论文读取：自动扫描 `data/raw_papers/` 下的 PDF 文件。
- 本地论文知识库：解析 PDF 文本，按页码与字符区间切分为可检索片段。
- 最小检索问答：用户直接输入问题后，系统从本地论文片段中召回证据并生成回答。
- 单篇论文分析：提取研究问题、研究对象、方法、数据来源、主要发现、局限与治理启示。
- 多篇论文比较：比较多篇论文的研究对象、方法、数据、主要发现和综合启示。
- 综述提纲生成：围绕指定主题生成最小文献综述提纲。
- 多步科研工作流：串联论文选择、论文比较、提纲生成和 Markdown 报告导出。
- 本地向量索引：可调用 DashScope embedding 接口构建本地向量索引并保存到 `data/processed/`。
- 混合检索与回退：有可用向量索引时使用关键词检索 + 向量检索；向量索引不可用时自动回退关键词检索。
- 中文问题增强：对城市研究常见中文词进行英文扩展，例如“城市韧性”会同时检索 `urban resilience` 和 `resilience`，提升中文提问检索英文论文的稳定性。
- 轻量版 GraphRAG：根据论文标题、标题关键词和正文主题词构建论文-主题图谱，并在检索问答时展示相关论文/主题关系。
- 大模型增强：配置 `DASHSCOPE_API_KEY` 后，可使用 Qwen/DashScope 兼容接口增强问答和论文分析结果。

## 项目结构

```text
city-scholar-agent/
├─ app.py                      # 命令行主入口
├─ config.py                   # 项目目录、模型与环境变量配置
├─ llm_dashscope.py            # DashScope 兼容聊天与 embedding 调用封装
├─ core/
│  ├─ agent.py                 # Agent 核心流程：建库、问答、分析、比较、提纲、工作流
│  ├─ workflow.py              # 多步工作流计划、状态与导出编排
│  └─ prompts.py               # 问答提示词与兜底文案
├─ rag/
│  ├─ loader.py                # PDF 文件发现
│  ├─ parser.py                # PDF 文本解析
│  ├─ splitter.py              # 文本切块与页码定位
│  ├─ retriever.py             # 关键词检索与混合检索
│  ├─ graph.py                 # 轻量 GraphRAG 论文-主题关系图谱
│  └─ embedder.py              # 向量索引构建、保存与加载
├─ tools/
│  ├─ analyze_tool.py          # 单篇论文结构化分析
│  ├─ compare_tool.py          # 多篇论文比较
│  ├─ outline_tool.py          # 综述提纲生成
│  ├─ export_tool.py           # Markdown 报告导出
│  └─ log_tool.py              # 运行日志与基础评估记录
├─ scripts/
│  ├─ smoke_test.py            # 本地最小功能验证脚本
│  └─ build_course_notebooks.py
├─ notebooks/                  # 课程过程 notebook 与说明材料
├─ data/
│  ├─ raw_papers/              # 本地 PDF 论文目录
│  └─ processed/               # 本地向量索引等处理后文件
├─ outputs/                    # 工作流导出的 Markdown 报告
│  └─ logs/run_log.jsonl       # 问答和工作流运行日志
└─ requirements.txt            # Python 依赖
```

## 智能体架构

```mermaid
flowchart LR
    User["用户问题或命令"] --> Agent["CityScholarAgent"]
    Agent --> Loader["PDF Loader"]
    Loader --> Parser["PDF Parser"]
    Parser --> Splitter["Text Splitter"]
    Splitter --> KB["本地论文知识库"]
    KB --> Retriever["关键词/向量混合检索"]
    KB --> Graph["轻量 GraphRAG 图谱"]
    Retriever --> QA["检索问答"]
    Graph --> QA
    Agent --> Analyze["单篇分析工具"]
    Agent --> Compare["多篇比较工具"]
    Agent --> Outline["综述提纲工具"]
    Agent --> Workflow["多步工作流"]
    Workflow --> Export["Markdown 报告导出"]
    Agent --> Logs["运行日志 JSONL"]
```

能力结构对应：

- 智能体范式：以 `CityScholarAgent` 统一管理知识库、检索、工具调用和工作流。
- 智能体架构：`core/` 负责 Agent 与流程编排，`rag/` 负责知识库、检索、向量和图谱，`tools/` 负责分析、比较、提纲、导出和日志。
- 提示工程：`core/prompts.py` 管理问答提示词；大模型增强时要求基于来源回答，不编造证据。
- 外部工具调用：`tools/analyze_tool.py`、`compare_tool.py`、`outline_tool.py`、`export_tool.py` 作为可组合工具模块。
- 记忆与检索增强：本地 PDF 知识库、embedding 索引、混合检索、GraphRAG 图谱共同构成检索增强记忆。
- 评估与日志：`outputs/logs/run_log.jsonl` 记录问答、检索模式、来源论文、GraphRAG 关系和工作流导出信息。

## 环境准备

建议使用 Python 3.10 或更高版本。

```bash
cd /path/to/city-scholar-agent
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

如果只使用本地关键词检索、规则问答和规则分析，不需要配置 API Key。

如果需要启用大模型增强和向量索引，请配置 DashScope 环境变量：

```bash
export DASHSCOPE_API_KEY="你的 DashScope API Key"
export DASHSCOPE_ANSWER_MODEL="qwen3.7-plus"
export DASHSCOPE_ANALYSIS_MODEL="qwen3.7-max"
export DASHSCOPE_EMBEDDING_MODEL="text-embedding-v4"
export DASHSCOPE_EMBEDDING_DIMENSIONS="128"
export DASHSCOPE_TIMEOUT_SEC=120
```

## 运行方式

将 PDF 论文放入 `data/raw_papers/` 后运行：

```bash
python app.py
```

程序启动后会自动：

- 检查并创建 `data/`、`data/raw_papers/`、`data/processed/`、`outputs/`。
- 扫描本地 PDF。
- 解析论文文本。
- 构建文本切块知识库。
- 尝试加载已有向量索引。
- 进入命令行交互模式。

## 命令示例

查看论文列表：

```text
papers
```

也可以使用中文别名：

```text
论文列表
```

直接提问，执行本地论文检索问答。英文问题适合当前英文论文库：

```text
What does urban resilience research focus on?
```

中文问题也会经过中英术语扩展后检索英文论文：

```text
城市韧性研究关注哪些问题？
```

分析单篇论文：

```text
analyze 1
```

也可以直接分析默认第一篇，或用中文命令：

```text
analyze
分析 1
```

比较多篇论文：

```text
compare 1,2
```

中文命令也可用：

```text
对比 1,2
```

生成综述提纲：

```text
outline 城市韧性与城市安全治理研究综述
```

基于指定论文生成综述提纲：

```text
outline 1,2,3 :: 城市韧性与城市安全治理研究综述
```

执行完整科研工作流并导出 Markdown：

```text
workflow 城市韧性与城市安全治理研究综述
```

中文命令也可用：

```text
流程 城市韧性与城市安全治理研究综述
```

构建本地向量索引：

```text
build_index
```

也可以使用短命令：

```text
index
```

强制重建本地向量索引：

```text
rebuild_index
```

退出程序：

```text
exit
```

## 示例结果

以下结果来自未配置大模型 API Key 的本地规则模式运行。该模式不依赖在线大模型，能够验证 PDF 读取、本地知识库、关键词检索问答、中文问题召回、GraphRAG 关系提示、论文分析、论文比较、综述提纲和 Markdown 工作流导出等基础能力。

### 1. 启动与本地建库

执行：

```bash
python app.py
```

启动后系统会自动扫描 `data/raw_papers/`，解析 PDF，构建本地论文知识库，并生成轻量 GraphRAG 图谱。本次运行结果如下：

```text
启动项目：CityScholar-Agent
项目目录：/Users/p.l.l/Desktop/研究生/课程/研一（下）/大语言模型/city-scholar-agent
论文目录：/Users/p.l.l/Desktop/研究生/课程/研一（下）/大语言模型/city-scholar-agent/data/raw_papers
发现 PDF 数量：19
解析成功论文数：19
可检索片段数：4122
解析失败论文数：0
GraphRAG 图谱节点数：107
GraphRAG 图谱边数：1020
GraphRAG 图谱文件：/Users/p.l.l/Desktop/研究生/课程/研一（下）/大语言模型/city-scholar-agent/data/processed/paper_theme_graph.json
大模型增强：未启用
当前模式：命令行最小检索、混合检索问答、单篇分析、多篇比较、综述提纲与多步工作流。
```

### 2. 本地论文列表

执行：

```text
papers
```

系统会列出当前知识库中可分析的 PDF 论文。示例节选如下：

```text
当前可用论文：
1. 2025 - Advancements in the application of large language models in urban studies A systematic review_1.pdf | 文档编号：2025_advancements_in_the_application_of_large_language_models_in_urban_studies_a_systematic_review_1 | 页数：20 | 字符数：136982
2. Chelleri和Baravikova - 2021 - Understandings of urban resilience meanings and principles across europe.pdf | 文档编号：chelleri和baravikova_2021_understandings_of_urban_resilience_meanings_and_principles_across_europe | 页数：12 | 字符数：74046
3. Dai和Luo - 2025 - Effects of spatial structure on carbon emissions of urban agglomerations in China.pdf | 文档编号：dai和luo_2025_effects_of_spatial_structure_on_carbon_emissions_of_urban_agglomerations_in_china | 页数：15 | 字符数：98062
...
19. Zhu 等 - 2025 - Global and local feature extraction of urban historical spatial perception using large language mode.pdf | 文档编号：zhu_等_2025_global_and_local_feature_extraction_of_urban_historical_spatial_perception_using_large_language_mode | 页数：16 | 字符数：83130
```

### 3. 检索问答与来源依据

执行英文问题：

```text
What does urban resilience research focus on?
```

系统会基于本地论文片段生成最小回答，并展示来源依据：

```text
模型回答：
根据当前召回的论文片段，可以整理出以下回答：
1. contributes valuable insights into the field of urban resilience research.
2. research aimed at enhancing the resilience of urban agglomerations and
3. (2) Research focusing primarily on hazards, vulnerabilities, impact,
以上内容是基于当前召回片段做出的最小整理，建议继续结合下方来源依据核对。

来源依据：
1. 论文：Guo 等 - 2024 - Spatio-temporal evolution of resilience The case of the chengdu-chongqing urban agglomeration in Ch.pdf
   页码：4
   片段编号：guo_等_2024_spatio_temporal_evolution_of_resilience_the_case_of_the_chengdu_chongqing_urban_agglomeration_in_ch_chunk_0057
   匹配词：urban, resilience, research, focus, on
   相关分数：30.8
   片段内容：...Papers that merely mention “resilience” without it being the central focus...
2. 论文：Guo 等 - 2024 - Spatio-temporal evolution of resilience the case of the chengdu-chongqing urban agglomeration in Ch_1.pdf
   页码：4
   匹配词：urban, resilience, research, focus, on
   相关分数：30.8
```

执行中文问题：

```text
城市韧性研究关注哪些问题？
```

系统会通过中英术语扩展召回英文论文片段：

```text
模型回答：
根据当前召回的论文片段，可以整理出以下回答：
1. lowing: “How is urban resilience conceptualised by researchers and
2. of urban resilience meanings, principles and relations to similar con-
3. urban resilience research and practices through the close examination

来源依据：
1. 论文：Chelleri和Baravikova - 2021 - Understandings of urban resilience meanings and principles across europe.pdf
   页码：2
   片段编号：chelleri和baravikova_2021_understandings_of_urban_resilience_meanings_and_principles_across_europe_chunk_0014
   匹配词：urban resilience, resilience
   相关分数：20.06
```

### 4. GraphRAG 关系提示

问答结果还会展示与检索问题相关的图谱关系。示例节选如下：

```text
GraphRAG 相关关系：
1. 主题：urban resilience
   关联论文：Chelleri和Baravikova - 2021 - Understandings of urban resilience meanings and principles across europe.pdf
   同主题论文：Chelleri和Baravikova - 2021 - Understandings of urban resilience meanings and principles across europe.pdf；Gao 等 - 2025 - Perspectives of resilience in mega-event studies in the context of urban development a systematic l.pdf；Guo 等 - 2024 - Spatio-temporal evolution of resilience The case of the chengdu-chongqing urban agglomeration in Ch.pdf；Guo 等 - 2024 - Spatio-temporal evolution of resilience the case of the chengdu-chongqing urban agglomeration in Ch_1.pdf
   关系类型：paper-has-theme
2. 主题：resilience
   关联论文：检索问题
   关系类型：query-related-theme
```

### 5. 单篇论文分析

执行：

```text
analyze 1
```

系统会对指定论文提取结构化学术信息。示例节选如下：

```text
学术分析：
已完成对《2025 - Advancements in the application of large language models in urban studies A systematic review_1.pdf》的结构化提取。

结构化学术分析结果：
论文名称：2025 - Advancements in the application of large language models in urban studies A systematic review_1.pdf
文档编号：2025_advancements_in_the_application_of_large_language_models_in_urban_studies_a_systematic_review_1
1. 研究问题：In this paper, we conduct a systematic review of 233 articles focusing on the application of LLMs in urban studies,...
2. 研究对象：Additionally, the paper also addresses common concerns about LLMs and identifies future research opportunities in urban studies.
3. 方法：Besides, GPT-based and Bidirectional-Encoder-Representations-from-Transformers-based (BERT-based) have emerged as the two mostly used models,...
4. 数据来源：Besides, GPT-based and Bidirectional-Encoder-Representations-from-Transformers-based (BERT-based) have emerged as the two mostly used models,...
5. 主要结论：The findings highlight an exponential growth in related research over the past six years, with LLMs being applied to diverse scenarios such as text analysis and generation,...
6. 局限性：Additionally, the paper also addresses common concerns about LLMs and identifies future research opportunities in urban studies.
7. 对城市治理/规划/安全的启示：Besides, it is worth noting that some articles conducting comprehensive testing of advanced LLMs are included,...
```

### 6. 多篇论文比较

执行：

```text
compare 1,2
```

系统会对多篇论文做最小结构化比较。示例节选如下：

```text
多篇比较：
已完成 2 篇论文的最小比较。

多篇论文比较结果：
比较主题：未指定比较主题
纳入论文数量：2
纳入论文：
1. 《2025 - Advancements in the application of large language models in urban studies A systematic review_1.pdf》
   研究问题：In this paper, we conduct a systematic review of 233 articles focusing on the application of LLMs in urban studies,...
   方法：Besides, GPT-based and Bidirectional-Encoder-Representations-from-Transformers-based (BERT-based) have emerged as the two mostly used models,...
2. 《Chelleri和Baravikova - 2021 - Understandings of urban resilience meanings and principles across europe.pdf》
   研究问题：The paper critically discusses these emerging conceptual misalignment and gaps to overcome in future research and practice.
   方法：The paper critically discusses these emerging conceptual misalignment and gaps to overcome in future research and practice.

共同主题：
- 多篇论文都涉及“future”相关议题。
- 多篇论文都涉及“research”相关议题。
```

### 7. 综述提纲生成

执行：

```text
outline 1,2,3 :: 城市韧性与城市安全治理研究综述
```

系统会基于指定论文生成综述提纲。示例节选如下：

```text
综述提纲：
已基于 3 篇论文生成最小综述提纲。
主题：城市韧性与城市安全治理研究综述
参考论文：2025 - Advancements in the application of large language models in urban studies A systematic review_1.pdf, Chelleri和Baravikova - 2021 - Understandings of urban resilience meanings and principles across europe.pdf, Dai和Luo - 2025 - Effects of spatial structure on carbon emissions of urban agglomerations in China.pdf

1. 研究背景与问题提出
- 围绕“城市韧性与城市安全治理研究综述”梳理研究缘起、应用场景与现实问题。
- 多篇论文都涉及“future”相关议题。
- 多篇论文都涉及“research”相关议题。

2. 研究对象与案例场景
- 《2025 - Advancements in the application of large language models in urban studies A systematic review_1.pdf》关注：Additionally, the paper also addresses common concerns about LLMs and identifies future research opportunities in urban studies.
- 《Chelleri和Baravikova - 2021 - Understandings of urban resilience meanings and principles across europe.pdf》关注：文本中未明确识别出研究对象，建议补充研究区、样本或案例描述。

3. 常用方法与数据来源
4. 主要发现与分歧
5. 对城市治理、规划或安全的启示
6. 局限与后续研究方向
```

### 8. 多步工作流与 Markdown 导出

执行：

```text
workflow 城市韧性与城市安全治理研究综述
```

系统会串联论文选择、检索证据记录、GraphRAG 关系记录、多篇比较、提纲生成和 Markdown 导出。运行结果如下：

```text
多步工作流：
已完成主题“城市韧性与城市安全治理研究综述”的最小多步工作流。

工作流计划：
主题：城市韧性与城市安全治理研究综述
目标论文：未显式指定，将使用默认论文集合。
1. select_papers | completed | 根据目标定位纳入论文
2. compare_papers | completed | 执行多篇论文比较
3. generate_outline | completed | 根据比较结果生成综述提纲
4. export_markdown | completed | 将结果导出为 Markdown 文件

工作流日志：
- 步骤 1：已选中 3 篇论文。
- 步骤 1.5：已记录 3 条检索证据和 6 条 GraphRAG 关系。
- 步骤 2：已完成多篇论文比较。
- 步骤 3：已生成综述提纲。
- 步骤 4：已导出 Markdown 报告到 /Users/p.l.l/Desktop/研究生/课程/研一（下）/大语言模型/city-scholar-agent/outputs/城市韧性与城市安全治理研究综述.md

导出文件：/Users/p.l.l/Desktop/研究生/课程/研一（下）/大语言模型/city-scholar-agent/outputs/城市韧性与城市安全治理研究综述.md
导出内容长度：13673
```

导出的 Markdown 报告包含工作流摘要、纳入论文、检索证据、GraphRAG 关系、多篇论文比较和综述提纲，可直接作为综述准备材料继续编辑。

## 配置大模型后的示例

配置大模型 API Key 后，系统会启用问答生成增强、单篇论文分析增强，以及真实 embedding 向量索引构建。以下结果来自 DashScope 兼容接口运行，使用的模型为：

```text
问答模型：qwen3.7-plus
分析模型：qwen3.7-max
向量模型：text-embedding-v4
```

### 1. 启动后识别大模型配置

执行：

```bash
python app.py
```

启动信息显示大模型增强已启用，但当前还没有可用向量索引：

```text
大模型增强：已启用
问答模型：qwen3.7-plus
分析模型：qwen3.7-max
向量模型：text-embedding-v4
向量索引：当前未找到可用向量索引，可执行 build_index 构建。
```

### 2. 大模型增强问答

执行：

```text
What does urban resilience research focus on?
```

配置大模型后，系统不再只是抽取片段，而是基于来源生成更自然的结构化回答：

```text
模型回答：
1) 直接回答
根据给定来源，城市韧性研究主要关注宏观层面（如城市或城市群区域）的整体韧性评估与演变，而非个人或家庭层面，并且需要将“韧性”作为研究的核心焦点。

2) 关键依据
- 研究层面倾向于宏观区域而非微观个体，明确排除了关注个人或家庭（rather than individuals or households）的研究 [来源1] [来源2]。
- 研究必须将“韧性”作为核心焦点（central focus），而非仅仅提及该概念 [来源1] [来源2]。
- 研究内容涉及对特定区域（如成渝城市群）整体韧性（overall resilience）的综合评估 [来源3]。

3) 不确定性提示
提供的来源片段存在文本截断，可能无法涵盖该领域研究的全部关注维度。
```

执行中文问题：

```text
城市韧性研究关注哪些问题？
```

大模型会结合中文问题和英文来源片段生成中文回答：

```text
模型回答：
1) 直接回答
城市韧性研究主要关注城市韧性研究与实践之间的差距，探讨城市韧性的含义、原则及其与相似概念（特别是可持续性）的关系。此外，研究还重点关注适应（Adaptation）、转型（Transformation）、可持续性（Sustainability）以及韧性城市（Resilient cities）等核心议题。

2) 关键依据
- 研究关注城市韧性研究与实践之间的差距，以及城市韧性的含义、原则和与相似概念（特别是可持续性）的关系 [来源1]。
- 研究的核心议题和关键词包括适应（Adaptation）、转型（Transformation）、可持续性（Sustainability）和韧性城市（Resilient cities） [来源3]。

3) 不确定性提示
提供的来源片段主要展示了论文的研究主题、摘要片段和关键词，可能未能全面涵盖城市韧性研究关注的所有具体问题和细节。
```

### 3. 大模型增强单篇论文分析

执行：

```text
analyze 1
```

配置大模型后，单篇分析会使用大模型生成更完整的结构化学术提取结果：

```text
学术分析：
已完成对《2025 - Advancements in the application of large language models in urban studies A systematic review_1.pdf》的结构化提取。（已使用大模型增强：qwen3.7-max）

结构化学术分析结果：
论文名称：2025 - Advancements in the application of large language models in urban studies A systematic review_1.pdf
文档编号：2025_advancements_in_the_application_of_large_language_models_in_urban_studies_a_systematic_review_1
1. 研究问题：What are the developing tendencies and scenarios of LLMs' application in urban studies? Which LLMs are most used in urban studies and in what ways? How are LLMs being applied across different fields of urban studies and what are the similarities and differences?
2. 研究对象：The application of Large Language Models (LLMs) in urban studies, specifically analyzing 233 articles focusing on this integration across various disciplines and subfields.
3. 方法：Systematic literature review following five steps: selecting database sources, choosing appropriate keywords, establishing screening criteria, extracting structured data, and synthesizing analysis results. A customized GPT assistant was also used to aid in extracting information from the articles.
4. 数据来源：Web of Science (WoS) database, which also includes publications from open-access repositories such as arXiv. A total of 233 articles were selected and reviewed.
5. 主要结论：LLM-related research in urban studies has grown rapidly over the past six years. GPT-based and BERT-based models are the most used models, with embedding and fine-tuning being common methods. LLMs are applied across urban sociology, economics, management, public policy, planning, design, transportation, environment and energy domains.
6. 局限性：The review includes pre-prints and conference papers, which may affect source quality. It also does not deeply analyze architectural differences among LLMs.
7. 对城市治理/规划/安全的启示：LLMs can support urban studies through prompt engineering, RAG, intelligent agents, urban pattern discovery, automated planning and design.
```

### 4. 构建真实 embedding 向量索引

执行：

```text
build_index
```

系统会调用 embedding 模型，将 4122 个论文文本片段转换为向量并保存到本地：

```text
向量索引：
已完成本地向量索引构建。
索引路径：/Users/p.l.l/Desktop/研究生/课程/研一（下）/大语言模型/city-scholar-agent/data/processed/embedding_index_text-embedding-v4_dim128.json
向量数量：4122
是否缓存加载：否
```

该结果证明系统能够把论文文本片段构建为 embedding 向量，并将向量索引保存到 `data/processed/`。

### 5. 构建索引后的混合检索问答

构建向量索引后，再执行：

```text
城市韧性研究关注哪些问题？
```

系统会优先使用关键词检索与向量检索结合的混合检索，再由大模型基于召回来源生成回答。示例结果如下：

```text
模型回答：
1) 直接回答
根据给定来源，城市韧性研究关注的问题主要包括：学者与从业者对城市韧性方法及其实施原则的视角、未来城市韧性研究的关键步骤，以及“从隐喻到测量（即什么的韧性，对什么的韧性）”和环境绅士化等具体议题。

2) 关键依据
- [来源1] 提及了未来城市韧性研究的关键步骤（key steps to follow in the future of urban resilience research）。
- [来源2] 提及了学者和从业者对城市韧性方法及其实施原则的视角。
- [来源3] 的参考文献中提及了“From metaphor to measurement: Resilience of what to what?”以及“Environmental gentrification”等具体研究议题。

3) 不确定性提示
提供的来源片段主要为论文的元数据、致谢和参考文献列表，缺乏正文内容的详细支撑，因此上述总结仅基于片段中出现的标题和文献信息。
```

来源依据中可以看到混合检索返回的相关分数变为 0 到 1 附近的综合相似度分数：

```text
来源依据：
1. 论文：Chelleri和Baravikova - 2021 - Understandings of urban resilience meanings and principles across europe.pdf
   页码：8、9
   片段编号：chelleri和baravikova_2021_understandings_of_urban_resilience_meanings_and_principles_across_europe_chunk_0128
   匹配词：urban resilience, resilience
   相关分数：0.73
2. 论文：Chelleri和Baravikova - 2021 - Understandings of urban resilience meanings and principles across europe.pdf
   页码：3、4
   匹配词：urban resilience, resilience
   相关分数：0.72
3. 论文：Chelleri和Baravikova - 2021 - Understandings of urban resilience meanings and principles across europe.pdf
   页码：11
   匹配词：urban resilience, resilience
   相关分数：0.72
```

### 6. 重启后加载已有向量索引

退出程序后重新运行：

```bash
python app.py
```

启动信息显示系统已自动加载本地向量索引：

```text
大模型增强：已启用
问答模型：qwen3.7-plus
分析模型：qwen3.7-max
向量模型：text-embedding-v4
向量索引：已加载本地向量索引。
向量数量：4122
```

该结果证明向量索引不是一次性内存结果，而是已经保存到本地，并能在下次启动时复用。

## 本地验证

可以运行最小 smoke test，快速检查项目是否满足基础功能链路：

```bash
python scripts/smoke_test.py
```

该脚本会验证：

- 能否发现 PDF。
- 能否构建论文知识库。
- 能否构建轻量 GraphRAG 论文-主题图谱。
- 能否执行关键词检索问答。
- 能否在问答时返回相关论文/主题关系。
- 能否用中文问题检索英文论文。
- 能否离线构建、保存、加载向量索引。
- 能否执行关键词 + 向量的混合检索。
- 能否在向量查询失败时回退到关键词检索。
- 能否执行单篇论文分析。
- 在论文数量足够时，能否执行比较、提纲和 Markdown 工作流导出。
- 能否生成本地图谱文件 `data/processed/paper_theme_graph.json`。
- 能否写入运行日志 `outputs/logs/run_log.jsonl`。

一次本地验证输出示例：

```text
[PASS] find PDF files - 19 files
[PASS] parse documents - 19 documents
[PASS] build chunks - 4122 chunks
[PASS] build GraphRAG graph - 107 nodes, 1020 edges
[PASS] persist GraphRAG graph - .../data/processed/paper_theme_graph.json
[PASS] retrieval QA - 3 retrieved chunks
[PASS] GraphRAG relation summary - 5 relations
[PASS] Chinese query expansion - 3 retrieved chunks
[PASS] embedding index build - 4122 vectors
[PASS] embedding index load - /tmp/.../embedding_index_fake-embedding_dim8.json
[PASS] hybrid retrieval - 3 retrieved chunks
[PASS] embedding fallback retrieval - 3 retrieved chunks
[PASS] single paper analysis - 已完成对《2025 - Advancements in the application of large language models in urban studies A systematic review_1.pdf》的结构化提取。
[PASS] multi-paper comparison - 已完成 2 篇论文的最小比较。
[PASS] review outline - 已基于 2 篇论文生成最小综述提纲。
[PASS] workflow export - .../outputs/城市韧性研究综述.md
[PASS] run log - .../outputs/logs/run_log.jsonl
Smoke test completed.
```

## 模型与检索说明

系统默认可以在无 API Key 的情况下运行本地关键词检索和规则分析，保证基础功能可复现。

轻量版 GraphRAG 会在本地建库阶段从论文文件名、标题关键词和正文前部主题词中抽取主题节点，建立“论文 -> 主题”和“主题 -> 共同出现主题”的关系。问答检索完成后，系统会结合召回论文和用户问题展示相关主题、关联论文和同主题论文，帮助用户理解当前答案在本地论文库中的主题位置。

GraphRAG 图谱会保存到 `data/processed/paper_theme_graph.json`，其中包含节点、边、论文到主题映射、主题到论文映射和图谱统计信息。

每次问答和工作流运行会追加写入 `outputs/logs/run_log.jsonl`，用于查看检索模式、来源论文、命中数量、GraphRAG 主题关系和导出路径。

配置 `DASHSCOPE_API_KEY` 后：

- 问答模块会在检索结果基础上调用大模型生成更自然的中文回答。
- 单篇论文分析会优先使用大模型输出结构化 JSON，再用本地规则结果兜底。
- `build_index` 会调用 embedding 接口，为本地文本块生成向量并保存为 JSON 索引。
- 后续问答会优先使用关键词检索与向量相似度结合的混合检索。

如果向量索引不存在、损坏、模型参数不一致或接口调用失败，系统会自动回退到关键词检索。

当前示例论文多为英文文献。系统已经内置一组城市研究常见中英术语扩展，在未构建向量索引时也能提升中文问题召回；构建向量索引后，中英文自然语言问题的召回效果会更稳定。
