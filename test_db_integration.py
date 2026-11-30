"""Test database integration for RAG experiments."""

from utils.db_manager import DatabaseManager
from utils.db_logger import ExperimentDBLogger
from utils.db_analysis import ExperimentAnalyzer

def test_database_setup():
    """Test basic database connectivity and schema."""
    print("🧪 Testing Database Setup...")

    try:
        # Initialize database
        db = DatabaseManager()

        # Test document storage
        test_chunks = [
            {'text': 'This is a test chunk about RAG systems.', 'index': 0, 'size': 8},
            {'text': 'PostgreSQL with pgvector enables vector search.', 'index': 1, 'size': 6}
        ]

        # Mock embeddings (384-dim for all-MiniLM-L6-v2)
        import numpy as np
        embeddings = [np.random.randn(384).astype(np.float32) for _ in test_chunks]

        db.store_document_chunks('test_document.pdf', test_chunks, embeddings)

        # Retrieve and verify
        retrieved = db.get_document_chunks('test_document.pdf')
        print(f"✅ Retrieved {len(retrieved)} chunks from database")

        return True

    except Exception as e:
        print(f"❌ Database test failed: {e}")
        return False

def test_experiment_logging():
    """Test experiment run logging."""
    print("\n🧪 Testing Experiment Logging...")

    logger = ExperimentDBLogger()

    # Simulate an experiment run
    config = {
        'chunking': {'chunk_size': 600, 'overlap': 50},
        'retrieval': {'strategy': 'hybrid', 'top_k': 5},
        'filtering': {'enabled': True}
    }

    logger.start_run(config, "What is RAG?", "sample.pdf")

    logger.log_retrieval_stats({
        'precision': 0.85,
        'recall': 0.72,
        'retrieved_count': 5
    })

    logger.log_latency('retrieval', 245.3)
    logger.log_latency('generation', 1520.7)

    logger.log_generation(
        "RAG (Retrieval-Augmented Generation) combines...",
        {
            'quality_score': 0.78,
            'confidence': 0.92,
            'context_utilization': 0.65,
            'context_density': 0.43
        }
    )

    run_id = logger.finish_run(1800.5, "Test run with hybrid retrieval")
    print(f"✅ Test experiment logged with ID: {run_id}")

    return run_id

def test_analysis():
    """Test analysis queries."""
    print("\n🧪 Testing Analysis Queries...")

    analyzer = ExperimentAnalyzer()

    # Test chunk size analysis
    chunk_analysis = analyzer.chunk_size_sensitivity_report()
    if not chunk_analysis.empty:
        print("✅ Chunk size analysis:")
        print(chunk_analysis[['chunk_size', 'avg_quality_score', 'quality_rating']].head())

    # Test strategy comparison
    strategy_comparison = analyzer.retrieval_strategy_comparison()
    if not strategy_comparison.empty:
        print("\n✅ Retrieval strategy comparison:")
        print(strategy_comparison)

    # Test data export
    analyzer.export_experiment_data("test_export.csv")

    return True

if __name__ == "__main__":
    print("🚀 Starting Database Integration Tests\n")

    if test_database_setup():
        run_id = test_experiment_logging()
        if run_id:
            test_analysis()

    print("\n✨ Database integration testing complete!")
