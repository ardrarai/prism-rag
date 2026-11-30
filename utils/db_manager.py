"""
PostgreSQL + pgvector database manager for RAG experiment logging.
Replaces file-based logging with structured, queryable experiment records.
"""

import os
import json
import numpy as np
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from contextlib import contextmanager
import pandas as pd
import psycopg2
from psycopg2.extras import Json, RealDictCursor
from psycopg2.pool import SimpleConnectionPool
from pgvector.psycopg2 import register_vector

class DatabaseManager:
    """Manages PostgreSQL connections and schema for RAG experiments."""

    def __init__(self, connection_string: str = None):
        """
        Initialize database connection pool.

        Args:
            connection_string: PostgreSQL connection string.
                             Defaults to local postgres with 'rag_experiments' db.
        """
        if connection_string is None:
            # Default local connection - adjust credentials as needed
            connection_string = "postgresql://postgres:2907@localhost:5432/rag_experiments"

        self.connection_string = connection_string
        self.pool = None
        self._initialize_pool()
        self._initialize_database()

    def _initialize_pool(self):
        """Create connection pool for efficient connection reuse."""
        try:
            self.pool = SimpleConnectionPool(
                minconn=1,
                maxconn=10,
                dsn=self.connection_string
            )
            print(f"✅ Database connection pool initialized")
        except Exception as e:
            print(f"❌ Failed to initialize connection pool: {e}")
            raise

    def _initialize_database(self):
        """Create database if it doesn't exist and set up schema."""
        # First, connect to default postgres database to create our database
        default_conn = self.connection_string.replace('/rag_experiments', '/postgres')

        try:
            conn = psycopg2.connect(default_conn)
            conn.autocommit = True
            cursor = conn.cursor()

            # Check if database exists
            cursor.execute("SELECT 1 FROM pg_database WHERE datname = 'rag_experiments'")
            if not cursor.fetchone():
                cursor.execute("CREATE DATABASE rag_experiments")
                print("📦 Created 'rag_experiments' database")

            cursor.close()
            conn.close()

            # Now create schema in our database
            with self.get_connection() as conn:
                cursor = conn.cursor()

                # Enable pgvector extension
                cursor.execute("CREATE EXTENSION IF NOT EXISTS vector")

                # Create documents table (stores chunks with embeddings)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS documents (
                        id SERIAL PRIMARY KEY,
                        document_name VARCHAR(255) NOT NULL,
                        chunk_index INTEGER NOT NULL,
                        chunk_text TEXT NOT NULL,
                        chunk_size INTEGER NOT NULL,
                        embedding vector(384),  -- all-MiniLM-L6-v2 dimension
                        metadata JSONB DEFAULT '{}'::jsonb,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE(document_name, chunk_index)
                    )
                """)

                # Create experiment_runs table (your core observability table)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS experiment_runs (
                        id SERIAL PRIMARY KEY,
                        run_id VARCHAR(64) UNIQUE NOT NULL,
                        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                        -- Experimental Variables (from your README)
                        chunk_size INTEGER NOT NULL,
                        chunk_overlap INTEGER DEFAULT 0,
                        retrieval_strategy VARCHAR(50) NOT NULL,  -- 'dense', 'hybrid'
                        retrieval_depth INTEGER NOT NULL,  -- top-k
                        context_filtering BOOLEAN DEFAULT FALSE,

                        -- Document context
                        document_name VARCHAR(255),
                        query_text TEXT NOT NULL,

                        -- Observability Metrics (from your README)
                        retrieval_stats JSONB,  -- precision, recall, etc.
                        filtered_context_density FLOAT,
                        context_utilization FLOAT,
                        output_length INTEGER,
                        latency_breakdown JSONB,  -- detailed timing per stage
                        total_latency_ms FLOAT,

                        -- Generation output
                        generated_response TEXT,

                        -- Evaluation metrics
                        output_quality_score FLOAT,  -- Your richness/diversity scoring
                        confidence_score FLOAT,

                        -- Full configuration snapshot for reproducibility
                        full_config JSONB,

                        -- Additional metadata
                        notes TEXT,
                        tags TEXT[]
                    )
                """)

                # Create indices for fast querying (critical for your analysis)
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_experiments_chunk_size
                    ON experiment_runs(chunk_size)
                """)

                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_experiments_retrieval_strategy
                    ON experiment_runs(retrieval_strategy)
                """)

                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_experiments_timestamp
                    ON experiment_runs(timestamp DESC)
                """)

                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_experiments_document
                    ON experiment_runs(document_name)
                """)

                # Vector similarity search index
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_documents_embedding
                    ON documents USING ivfflat (embedding vector_cosine_ops)
                    WITH (lists = 100)
                """)

                conn.commit()
                print("✅ Database schema initialized")

        except Exception as e:
            print(f"❌ Database initialization failed: {e}")
            raise

    @contextmanager
    def get_connection(self):
        """Context manager for database connections."""
        conn = self.pool.getconn()
        try:
            # Register pgvector extension for this connection
            register_vector(conn)
            yield conn
        finally:
            self.pool.putconn(conn)

    def get_cursor(self, cursor_factory=RealDictCursor):
        """Get a cursor with connection context."""
        return self.get_connection(), cursor_factory

    # ============ Document Management ============

    def store_document_chunks(self, document_name: str, chunks: List[Dict],
                             embeddings: List[np.ndarray] = None):
        """
        Store document chunks with their embeddings.

        Args:
            document_name: Name of source document
            chunks: List of chunk dicts with 'text', 'index', 'size' keys
            embeddings: Optional list of embedding vectors
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()

            for i, chunk in enumerate(chunks):
                embedding = embeddings[i].tolist() if embeddings is not None else None

                cursor.execute("""
                    INSERT INTO documents
                        (document_name, chunk_index, chunk_text, chunk_size, embedding, metadata)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    ON CONFLICT (document_name, chunk_index)
                    DO UPDATE SET
                        chunk_text = EXCLUDED.chunk_text,
                        embedding = EXCLUDED.embedding,
                        metadata = EXCLUDED.metadata
                """, (
                    document_name,
                    chunk.get('index', i),
                    chunk['text'],
                    chunk.get('size', len(chunk['text'].split())),
                    embedding,
                    Json(chunk.get('metadata', {}))
                ))

            conn.commit()
            print(f"📄 Stored {len(chunks)} chunks for '{document_name}'")

    def get_document_chunks(self, document_name: str) -> List[Dict]:
        """Retrieve all chunks for a document."""
        with self.get_connection() as conn:
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            cursor.execute("""
                SELECT * FROM documents
                WHERE document_name = %s
                ORDER BY chunk_index
            """, (document_name,))
            return cursor.fetchall()

    # ============ Experiment Logging ============

    def log_experiment_run(self, run_data: Dict) -> int:
        """
        Log a complete experiment run with all observability metrics.

        Args:
            run_data: Dictionary containing all experiment variables and metrics

        Returns:
            The ID of the inserted record
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Generate run_id if not provided
            if 'run_id' not in run_data:
                import hashlib
                run_hash = hashlib.md5(
                    f"{run_data.get('timestamp', datetime.now())}-{run_data.get('query_text')}".encode()
                ).hexdigest()[:16]
                run_data['run_id'] = f"run_{run_hash}"

            cursor.execute("""
                INSERT INTO experiment_runs (
                    run_id, chunk_size, chunk_overlap, retrieval_strategy,
                    retrieval_depth, context_filtering, document_name, query_text,
                    retrieval_stats, filtered_context_density, context_utilization,
                    output_length, latency_breakdown, total_latency_ms,
                    generated_response, output_quality_score, confidence_score,
                    full_config, notes, tags
                ) VALUES (
                    %(run_id)s, %(chunk_size)s, %(chunk_overlap)s, %(retrieval_strategy)s,
                    %(retrieval_depth)s, %(context_filtering)s, %(document_name)s, %(query_text)s,
                    %(retrieval_stats)s, %(filtered_context_density)s, %(context_utilization)s,
                    %(output_length)s, %(latency_breakdown)s, %(total_latency_ms)s,
                    %(generated_response)s, %(output_quality_score)s, %(confidence_score)s,
                    %(full_config)s, %(notes)s, %(tags)s
                )
                RETURNING id
            """, {
                'run_id': run_data.get('run_id'),
                'chunk_size': run_data['chunk_size'],
                'chunk_overlap': run_data.get('chunk_overlap', 0),
                'retrieval_strategy': run_data['retrieval_strategy'],
                'retrieval_depth': run_data['retrieval_depth'],
                'context_filtering': run_data.get('context_filtering', False),
                'document_name': run_data.get('document_name'),
                'query_text': run_data['query_text'],
                'retrieval_stats': Json(run_data.get('retrieval_stats', {})),
                'filtered_context_density': run_data.get('filtered_context_density'),
                'context_utilization': run_data.get('context_utilization'),
                'output_length': run_data.get('output_length'),
                'latency_breakdown': Json(run_data.get('latency_breakdown', {})),
                'total_latency_ms': run_data.get('total_latency_ms'),
                'generated_response': run_data.get('generated_response'),
                'output_quality_score': run_data.get('output_quality_score'),
                'confidence_score': run_data.get('confidence_score'),
                'full_config': Json(run_data.get('full_config', {})),
                'notes': run_data.get('notes'),
                'tags': run_data.get('tags', [])
            })

            run_id = cursor.fetchone()[0]
            conn.commit()
            print(f"📊 Logged experiment run: {run_data['run_id']} (ID: {run_id})")
            return run_id

    # ============ Analysis Queries (Replacing manual log review) ============

    def get_chunk_size_analysis(self, document_name: str = None) -> List[Dict]:
        """
        Analyze impact of chunk size on output quality.
        Replaces your manual "Chunk Size Sensitivity" table analysis.
        """
        with self.get_connection() as conn:
            cursor = conn.cursor(cursor_factory=RealDictCursor)

            query = """
                SELECT
                    chunk_size,
                    COUNT(*) as run_count,
                    AVG(output_quality_score) as avg_quality_score,
                    AVG(total_latency_ms) as avg_latency_ms,
                    AVG(filtered_context_density) as avg_context_density,
                    STDDEV(output_quality_score) as quality_stddev
                FROM experiment_runs
                WHERE output_quality_score IS NOT NULL
            """

            if document_name:
                query += " AND document_name = %s"
                cursor.execute(query + " GROUP BY chunk_size ORDER BY chunk_size", (document_name,))
            else:
                cursor.execute(query + " GROUP BY chunk_size ORDER BY chunk_size")

            return cursor.fetchall()

    def compare_retrieval_strategies(self) -> Dict:
        """
        Compare dense vs hybrid retrieval performance.
        Replaces your "Retrieval Strategy Comparison" analysis.
        """
        with self.get_connection() as conn:
            cursor = conn.cursor(cursor_factory=RealDictCursor)

            cursor.execute("""
                SELECT
                    retrieval_strategy,
                    COUNT(*) as run_count,
                    AVG(output_quality_score) as avg_quality,
                    AVG((retrieval_stats->>'precision')::float) as avg_precision,
                    AVG((retrieval_stats->>'recall')::float) as avg_recall,
                    AVG(total_latency_ms) as avg_latency,
                    AVG(context_utilization) as avg_context_use
                FROM experiment_runs
                WHERE retrieval_stats IS NOT NULL
                GROUP BY retrieval_strategy
            """)

            return {row['retrieval_strategy']: dict(row) for row in cursor.fetchall()}

    def analyze_stability(self, config_filter: Dict = None) -> List[Dict]:
        """
        Analyze output stability for identical configurations.
        Addresses your "Stability Check" findings.
        """
        with self.get_connection() as conn:
            cursor = conn.cursor(cursor_factory=RealDictCursor)

            query = """
                SELECT
                    chunk_size,
                    retrieval_strategy,
                    retrieval_depth,
                    COUNT(*) as run_count,
                    AVG(output_quality_score) as mean_quality,
                    STDDEV(output_quality_score) as quality_variance,
                    MAX(output_quality_score) - MIN(output_quality_score) as quality_range
                FROM experiment_runs
                WHERE output_quality_score IS NOT NULL
            """

            params = []
            if config_filter:
                conditions = []
                for key, value in config_filter.items():
                    conditions.append(f"{key} = %s")
                    params.append(value)
                query += " AND " + " AND ".join(conditions)

            query += """
                GROUP BY chunk_size, retrieval_strategy, retrieval_depth
                HAVING COUNT(*) > 1
                ORDER BY quality_variance DESC
            """

            cursor.execute(query, params)
            return cursor.fetchall()

    def get_parameter_sweep_results(self, variable: str,
                                   fixed_params: Dict = None) -> pd.DataFrame:
        """
        Get results from parameter sweeps for statistical analysis.
        Perfect for your "Parameter sweeps across defined ranges" feature.
        """
        import pandas as pd

        with self.get_connection() as conn:
            query = """
                SELECT
                    chunk_size, retrieval_strategy, retrieval_depth,
                    output_quality_score, total_latency_ms,
                    filtered_context_density, context_utilization
                FROM experiment_runs
                WHERE output_quality_score IS NOT NULL
            """

            params = []
            if fixed_params:
                conditions = []
                for key, value in fixed_params.items():
                    conditions.append(f"{key} = %s")
                    params.append(value)
                query += " AND " + " AND ".join(conditions)

            query += f" ORDER BY {variable}"

            return pd.read_sql(query, conn, params=params)
