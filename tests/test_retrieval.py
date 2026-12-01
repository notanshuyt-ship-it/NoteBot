from backend.core.retrieval import HybridRetriever
from backend.database.document_repository import DocumentRepository
from backend.database.sqlite_db import init_db
from backend.database.vector_store import LocalVectorStore
from backend.ingestion.file_handler import DocumentIngestionService


def test_hybrid_retrieval_and_collection_isolation(tmp_path):
    db_path = tmp_path / "test.db"
    chroma_dir = tmp_path / "chroma"
    init_db(db_path)

    repo = DocumentRepository(db_path=db_path)
    vs = LocalVectorStore(persist_dir=chroma_dir)
    svc = DocumentIngestionService(repo=repo, vector_store=vs)
    retriever = HybridRetriever(repo=repo, vector_store=vs)

    physics_col = repo.create_collection("Physics")
    history_col = repo.create_collection("History")

    phys_file = tmp_path / "physics.txt"
    phys_file.write_text("Newton's second law states that force equals mass times acceleration (F = ma).", encoding="utf-8")
    hist_file = tmp_path / "history.txt"
    hist_file.write_text("The Industrial Revolution began in Britain in the late 18th century.", encoding="utf-8")

    repo.create_document("doc_phys", "physics.txt", "physics.txt", ".txt", 80, "sha1", physics_col["id"], str(phys_file))
    repo.create_document("doc_hist", "history.txt", "history.txt", ".txt", 80, "sha2", history_col["id"], str(hist_file))

    svc.process_document("doc_phys")
    svc.process_document("doc_hist")

    # Query Physics only -> must NOT return History document
    phys_hits = retriever.retrieve("Industrial Revolution Britain", collection_ids=[physics_col["id"]], relevance_threshold=0.05)
    assert all(h["document_id"] != "doc_hist" for h in phys_hits)

    # Query History -> finds History document
    hist_hits = retriever.retrieve("Industrial Revolution", collection_ids=[history_col["id"]], relevance_threshold=0.05)
    assert len(hist_hits) >= 1
    assert hist_hits[0]["document_id"] == "doc_hist"
