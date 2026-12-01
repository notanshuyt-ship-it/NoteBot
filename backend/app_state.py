from backend.core.retrieval import HybridRetriever
from backend.core.strict_answering import StrictAnsweringEngine
from backend.database.conversation_repository import ConversationRepository
from backend.database.document_repository import DocumentRepository
from backend.database.sqlite_db import init_db
from backend.database.vector_store import LocalVectorStore
from backend.ingestion.file_handler import DocumentIngestionService

init_db()

doc_repo = DocumentRepository()
conv_repo = ConversationRepository()
vector_store = LocalVectorStore()
ingestion_service = DocumentIngestionService(repo=doc_repo, vector_store=vector_store)
retriever = HybridRetriever(repo=doc_repo, vector_store=vector_store)
answering_engine = StrictAnsweringEngine(retriever=retriever)
