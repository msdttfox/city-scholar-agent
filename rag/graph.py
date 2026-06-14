"""本模块作用：构建轻量论文主题图谱，为 GraphRAG 展示论文、标题关键词与主题关系。"""

from __future__ import annotations

import re
import json
from dataclasses import asdict
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from rag.parser import ParsedDocument
from rag.retriever import RetrievedChunk, extract_search_terms


GRAPH_STOP_WORDS = {
    "the",
    "and",
    "for",
    "with",
    "from",
    "using",
    "based",
    "case",
    "study",
    "studies",
    "research",
    "analysis",
    "paper",
    "article",
    "china",
    "chinese",
    "一种",
    "一个",
    "研究",
    "论文",
    "分析",
    "基于",
}

THEME_ALIASES = {
    "urban resilience": ["urban resilience", "resilience", "城市韧性", "韧性"],
    "urban safety": ["urban safety", "safety perception", "城市安全", "安全感知"],
    "urban governance": ["urban governance", "governance", "城市治理", "治理"],
    "urban planning": ["urban planning", "planning", "城市规划", "规划"],
    "urban agglomeration": ["urban agglomeration", "urban agglomerations", "城市群"],
    "urban renewal": ["urban renewal", "城市更新"],
    "public service accessibility": ["public service", "public services", "accessibility", "公共服务", "可达性"],
    "carbon emissions": ["carbon emission", "carbon emissions", "碳排放"],
    "spatial structure": ["spatial structure", "空间结构"],
    "large language models": ["large language model", "large language models", "llm", "llms", "大语言模型"],
    "deep learning": ["deep learning", "graph deep learning", "深度学习"],
}


@dataclass
class GraphNode:
    """本数据结构作用：保存轻量图谱节点。"""

    node_id: str
    label: str
    node_type: str
    weight: float = 1.0


@dataclass
class GraphEdge:
    """本数据结构作用：保存轻量图谱边。"""

    source: str
    target: str
    relation: str
    weight: float = 1.0


@dataclass
class PaperThemeGraph:
    """本数据结构作用：保存论文、标题关键词与主题词构成的轻量图谱。"""

    nodes: dict[str, GraphNode] = field(default_factory=dict)
    edges: list[GraphEdge] = field(default_factory=list)
    paper_to_themes: dict[str, list[str]] = field(default_factory=dict)
    theme_to_papers: dict[str, list[str]] = field(default_factory=dict)
    paper_titles: dict[str, str] = field(default_factory=dict)


def normalize_graph_term(text: str) -> str:
    """将主题词归一化为稳定的小写形式。"""

    return re.sub(r"\s+", " ", text.strip().lower())


def build_node_id(node_type: str, label: str) -> str:
    """根据节点类型和标签构建稳定节点编号。"""

    normalized_label = re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "_", normalize_graph_term(label)).strip("_")
    return f"{node_type}:{normalized_label or 'unknown'}"


def add_or_update_node(graph: PaperThemeGraph, node_type: str, label: str, weight: float = 1.0) -> str:
    """新增或更新图谱节点，并返回节点编号。"""

    node_id = build_node_id(node_type, label)
    if node_id not in graph.nodes:
        graph.nodes[node_id] = GraphNode(node_id=node_id, label=label, node_type=node_type, weight=weight)
    else:
        graph.nodes[node_id].weight += weight
    return node_id


def add_edge(graph: PaperThemeGraph, source: str, target: str, relation: str, weight: float = 1.0) -> None:
    """新增图谱边；同类边重复出现时累加权重。"""

    for edge in graph.edges:
        if edge.source == source and edge.target == target and edge.relation == relation:
            edge.weight += weight
            return
    graph.edges.append(GraphEdge(source=source, target=target, relation=relation, weight=weight))


def extract_title_keywords(file_name: str, max_terms: int = 8) -> list[str]:
    """从论文文件名中抽取标题关键词。"""

    stem = Path(file_name).stem.lower()
    stem = re.sub(r"\b\d{4}\b", " ", stem)
    raw_terms = re.findall(r"[a-z]{4,}|[\u4e00-\u9fff]{2,}", stem)
    terms: list[str] = []
    for term in raw_terms:
        if term in GRAPH_STOP_WORDS:
            continue
        if term not in terms:
            terms.append(term)
        if len(terms) >= max_terms:
            break
    return terms


def extract_document_themes(document: ParsedDocument, max_themes: int = 8) -> list[str]:
    """从论文标题和正文前部抽取主题词。"""

    text_window = f"{document.file_name}\n{document.full_text[:6000]}".lower()
    theme_scores: Counter[str] = Counter()
    for canonical_theme, aliases in THEME_ALIASES.items():
        for alias in aliases:
            count = text_window.count(alias.lower())
            if count:
                theme_scores[canonical_theme] += count

    title_keywords = extract_title_keywords(document.file_name)
    for keyword in title_keywords:
        theme_scores[keyword] += 1

    return [theme for theme, _ in theme_scores.most_common(max_themes)]


def build_paper_theme_graph(documents: list[ParsedDocument]) -> PaperThemeGraph:
    """基于论文标题关键词与主题词构建轻量图谱。"""

    graph = PaperThemeGraph()
    theme_to_papers: dict[str, list[str]] = defaultdict(list)

    for document in documents:
        paper_id = add_or_update_node(graph, "paper", document.file_name)
        graph.paper_titles[document.document_id] = document.file_name
        themes = extract_document_themes(document)
        graph.paper_to_themes[document.document_id] = themes

        for theme in themes:
            theme_id = add_or_update_node(graph, "theme", theme)
            add_edge(graph, paper_id, theme_id, "has_theme")
            if document.file_name not in theme_to_papers[theme]:
                theme_to_papers[theme].append(document.file_name)

        for index, source_theme in enumerate(themes):
            source_id = build_node_id("theme", source_theme)
            for target_theme in themes[index + 1 :]:
                target_id = build_node_id("theme", target_theme)
                add_edge(graph, source_id, target_id, "co_occurs")
                add_edge(graph, target_id, source_id, "co_occurs")

    graph.theme_to_papers = dict(theme_to_papers)
    return graph


def save_paper_theme_graph(graph: PaperThemeGraph, output_path: str | Path) -> Path:
    """将轻量 GraphRAG 图谱保存为本地 JSON 文件。"""

    path = Path(output_path).expanduser().resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "nodes": {node_id: asdict(node) for node_id, node in graph.nodes.items()},
        "edges": [asdict(edge) for edge in graph.edges],
        "paper_to_themes": graph.paper_to_themes,
        "theme_to_papers": graph.theme_to_papers,
        "paper_titles": graph.paper_titles,
        "summary": {
            "node_count": len(graph.nodes),
            "edge_count": len(graph.edges),
            "paper_count": len(graph.paper_titles),
            "theme_count": len(graph.theme_to_papers),
        },
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def load_paper_theme_graph(input_path: str | Path) -> PaperThemeGraph | None:
    """从本地 JSON 文件加载轻量 GraphRAG 图谱。"""

    path = Path(input_path).expanduser().resolve()
    if not path.exists():
        return None

    payload = json.loads(path.read_text(encoding="utf-8"))
    graph = PaperThemeGraph()
    raw_nodes = payload.get("nodes", {})
    if isinstance(raw_nodes, dict):
        graph.nodes = {
            str(node_id): GraphNode(
                node_id=str(node_data.get("node_id", node_id)),
                label=str(node_data.get("label", "")),
                node_type=str(node_data.get("node_type", "")),
                weight=float(node_data.get("weight", 1.0)),
            )
            for node_id, node_data in raw_nodes.items()
            if isinstance(node_data, dict)
        }

    raw_edges = payload.get("edges", [])
    if isinstance(raw_edges, list):
        graph.edges = [
            GraphEdge(
                source=str(edge_data.get("source", "")),
                target=str(edge_data.get("target", "")),
                relation=str(edge_data.get("relation", "")),
                weight=float(edge_data.get("weight", 1.0)),
            )
            for edge_data in raw_edges
            if isinstance(edge_data, dict)
        ]

    graph.paper_to_themes = {
        str(key): [str(item) for item in value]
        for key, value in payload.get("paper_to_themes", {}).items()
        if isinstance(value, list)
    }
    graph.theme_to_papers = {
        str(key): [str(item) for item in value]
        for key, value in payload.get("theme_to_papers", {}).items()
        if isinstance(value, list)
    }
    graph.paper_titles = {
        str(key): str(value)
        for key, value in payload.get("paper_titles", {}).items()
    }
    return graph


def select_query_themes(question: str, graph: PaperThemeGraph, max_themes: int = 6) -> list[str]:
    """根据用户问题和图谱主题选择相关主题。"""

    question_terms = extract_search_terms(question)
    question_text = normalize_graph_term(" ".join([question, *question_terms]))
    scored_themes: list[tuple[float, str]] = []

    for theme in graph.theme_to_papers:
        theme_text = normalize_graph_term(theme)
        score = 0.0
        if theme_text in question_text:
            score += 4.0
        for term in question_terms:
            normalized_term = normalize_graph_term(term)
            if normalized_term and (normalized_term in theme_text or theme_text in normalized_term):
                score += 2.0
        if score > 0:
            scored_themes.append((score, theme))

    scored_themes.sort(key=lambda item: (-item[0], item[1]))
    return [theme for _, theme in scored_themes[:max_themes]]


def summarize_graph_relations(
    question: str,
    retrieved_chunks: list[RetrievedChunk],
    graph: PaperThemeGraph | None,
    max_items: int = 5,
) -> list[dict[str, object]]:
    """根据问题、召回论文和图谱生成可展示的 GraphRAG 关系。"""

    if graph is None:
        return []

    related_document_ids = [chunk.document_id for chunk in retrieved_chunks]
    query_themes = select_query_themes(question, graph)
    relation_items: list[dict[str, object]] = []
    seen_keys: set[tuple[str, str]] = set()

    for document_id in related_document_ids:
        paper_title = graph.paper_titles.get(document_id, document_id)
        themes = graph.paper_to_themes.get(document_id, [])
        matched_themes = [theme for theme in themes if theme in query_themes]
        if not matched_themes:
            matched_themes = themes[:3]

        for theme in matched_themes[:3]:
            key = (paper_title, theme)
            if key in seen_keys:
                continue
            seen_keys.add(key)
            relation_items.append(
                {
                    "paper": paper_title,
                    "theme": theme,
                    "related_papers": graph.theme_to_papers.get(theme, [])[:4],
                    "relation": "paper-has-theme",
                }
            )
            if len(relation_items) >= max_items:
                return relation_items

    for theme in query_themes:
        key = ("__query__", theme)
        if key in seen_keys:
            continue
        seen_keys.add(key)
        relation_items.append(
            {
                "paper": "检索问题",
                "theme": theme,
                "related_papers": graph.theme_to_papers.get(theme, [])[:4],
                "relation": "query-related-theme",
            }
        )
        if len(relation_items) >= max_items:
            break

    return relation_items
