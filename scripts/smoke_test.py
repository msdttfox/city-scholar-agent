"""Run a local smoke test for the CityScholar-Agent assignment deliverable."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import OUTPUT_DIR, RAW_PAPERS_DIR
from core.agent import CityScholarAgent
from rag.embedder import get_default_embedding_index_path, load_embedding_index


def print_check(name: str, ok: bool, detail: str = "") -> None:
    """Print one compact smoke-test result line."""

    marker = "PASS" if ok else "FAIL"
    suffix = f" - {detail}" if detail else ""
    print(f"[{marker}] {name}{suffix}")


class FakeEmbeddingClient:
    """Small deterministic embedding client for offline smoke tests."""

    def __init__(self, fail_on_query: bool = False) -> None:
        self.fail_on_query = fail_on_query

    def embed_texts(
        self,
        *,
        model: str,
        texts: list[str],
        dimensions: int | None = None,
    ) -> list[list[float]]:
        """Return deterministic vectors without calling any remote service."""

        if self.fail_on_query and len(texts) == 1:
            raise RuntimeError("simulated embedding query failure")

        vector_size = dimensions or 8
        return [self._embed_one(text, vector_size) for text in texts]

    def _embed_one(self, text: str, dimensions: int) -> list[float]:
        normalized_text = text.lower()
        topic_groups = [
            ("resilience", "urban resilience", "韧性"),
            ("safety", "安全"),
            ("governance", "治理"),
            ("planning", "规划"),
            ("data", "数据"),
            ("method", "方法"),
            ("carbon", "emission", "排放"),
            ("accessibility", "可达性"),
        ]
        vector = [0.0 for _ in range(dimensions)]
        for index, group in enumerate(topic_groups[:dimensions]):
            vector[index] = float(sum(1 for term in group if term in normalized_text))
        if all(value == 0.0 for value in vector):
            vector[0] = 0.1
        return vector


def run_embedding_smoke_test(agent: CityScholarAgent) -> bool:
    """Verify local embedding index save/load, hybrid retrieval, and fallback."""

    model_name = "fake-embedding"
    dimensions = 8
    with tempfile.TemporaryDirectory(prefix="city_scholar_index_") as temp_dir:
        try:
            build_result = agent.prepare_embedding_index(
                client=FakeEmbeddingClient(),
                model_name=model_name,
                dimensions=dimensions,
                processed_data_dir=temp_dir,
                build_if_missing=True,
                force_rebuild=True,
            )
        except Exception as exc:
            print_check("embedding index build", False, str(exc))
            return False

        index_path = get_default_embedding_index_path(temp_dir, model_name, dimensions)
        index_exists = Path(build_result.index_path).exists() and Path(build_result.index_path) == index_path
        print_check("embedding index build", index_exists, f"{build_result.vector_count} vectors")
        if not index_exists:
            return False

        loaded_index = load_embedding_index(index_path)
        load_ok = loaded_index is not None and len(loaded_index.vectors) == build_result.vector_count
        print_check("embedding index load", load_ok, str(index_path))
        if not load_ok:
            return False

        hybrid_answer = agent.answer("urban resilience governance")
        hybrid_ok = hybrid_answer.retrieved_count > 0
        print_check("hybrid retrieval", hybrid_ok, f"{hybrid_answer.retrieved_count} retrieved chunks")
        if not hybrid_ok:
            return False

        agent.embedding_client = FakeEmbeddingClient(fail_on_query=True)
        fallback_answer = agent.answer("urban resilience governance")
        fallback_ok = fallback_answer.retrieved_count > 0
        print_check("embedding fallback retrieval", fallback_ok, f"{fallback_answer.retrieved_count} retrieved chunks")
        return fallback_ok


def main() -> int:
    """Verify the minimum local workflow without requiring network access."""

    agent = CityScholarAgent(raw_papers_dir=RAW_PAPERS_DIR)

    try:
        knowledge_base = agent.build_knowledge_base()
    except Exception as exc:
        print_check("build knowledge base", False, str(exc))
        return 1

    print_check("find PDF files", bool(knowledge_base.pdf_files), f"{len(knowledge_base.pdf_files)} files")
    print_check("parse documents", bool(knowledge_base.documents), f"{len(knowledge_base.documents)} documents")
    print_check("build chunks", bool(knowledge_base.chunk_records), f"{len(knowledge_base.chunk_records)} chunks")
    graph_ok = (
        knowledge_base.paper_graph is not None
        and bool(knowledge_base.paper_graph.nodes)
        and bool(knowledge_base.paper_graph.edges)
    )
    graph_detail = ""
    if knowledge_base.paper_graph is not None:
        graph_detail = f"{len(knowledge_base.paper_graph.nodes)} nodes, {len(knowledge_base.paper_graph.edges)} edges"
    print_check("build GraphRAG graph", graph_ok, graph_detail)
    graph_file_ok = bool(knowledge_base.paper_graph_path) and Path(knowledge_base.paper_graph_path).exists()
    print_check("persist GraphRAG graph", graph_file_ok, knowledge_base.paper_graph_path)

    if not knowledge_base.documents or not knowledge_base.chunk_records or not graph_ok or not graph_file_ok:
        print("Smoke test stopped: no parsed documents or chunks are available.")
        return 1

    try:
        answer = agent.answer("What does urban resilience research focus on?")
    except Exception as exc:
        print_check("retrieval QA", False, str(exc))
        return 1
    print_check("retrieval QA", answer.retrieved_count > 0, f"{answer.retrieved_count} retrieved chunks")
    if answer.retrieved_count <= 0:
        return 1
    graph_relations_ok = bool(answer.graph_relations)
    print_check("GraphRAG relation summary", graph_relations_ok, f"{len(answer.graph_relations)} relations")
    if not graph_relations_ok:
        return 1

    try:
        chinese_answer = agent.answer("城市韧性研究关注哪些问题？")
    except Exception as exc:
        print_check("Chinese query expansion", False, str(exc))
        return 1
    print_check("Chinese query expansion", chinese_answer.retrieved_count > 0, f"{chinese_answer.retrieved_count} retrieved chunks")
    if chinese_answer.retrieved_count <= 0:
        return 1

    if not run_embedding_smoke_test(agent):
        return 1

    try:
        analysis = agent.analyze_paper("1")
    except Exception as exc:
        print_check("single paper analysis", False, str(exc))
        return 1
    print_check("single paper analysis", analysis.analysis is not None, analysis.status_message)

    if len(knowledge_base.documents) >= 2:
        try:
            comparison = agent.compare_papers(["1", "2"], topic_hint="城市研究")
        except Exception as exc:
            print_check("multi-paper comparison", False, str(exc))
            return 1
        print_check("multi-paper comparison", comparison.comparison is not None, comparison.status_message)

        try:
            outline = agent.generate_review_outline("城市韧性研究综述", ["1", "2"])
        except Exception as exc:
            print_check("review outline", False, str(exc))
            return 1
        print_check("review outline", outline.outline is not None, outline.status_message)

        try:
            workflow = agent.run_review_workflow(
                "城市韧性研究综述",
                ["1", "2"],
                output_dir=OUTPUT_DIR,
            )
        except Exception as exc:
            print_check("workflow export", False, str(exc))
            return 1

        artifact = workflow.workflow_result.state.export_artifact if workflow.workflow_result else None
        exported = artifact is not None and Path(artifact.output_path).exists()
        print_check("workflow export", exported, artifact.output_path if artifact else "")
        if not exported:
            return 1
    else:
        print_check("multi-paper tasks", True, "skipped because fewer than 2 documents are available")

    log_path = OUTPUT_DIR / "logs" / "run_log.jsonl"
    log_ok = log_path.exists() and log_path.stat().st_size > 0
    print_check("run log", log_ok, str(log_path))
    if not log_ok:
        return 1

    print("Smoke test completed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
