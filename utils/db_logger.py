"""
Database logger for RAG experiments.
Integrates with existing orchestrator without breaking changes.
"""

from typing import Dict, Any, Optional
import os
import sys

# Try to import DatabaseManager, fallback gracefully if not available
try:
    from .db_manager import DatabaseManager
    DB_AVAILABLE = True
except ImportError:
    DB_AVAILABLE = False
    print("⚠️ DatabaseManager not available - DB logging disabled")


class ExperimentDBLogger:
    """Lightweight database logger for RAG experiments."""

    def __init__(self, connection_string: Optional[str] = None):
        """Initialize with database manager if available."""
        if not DB_AVAILABLE:
            self.db = None
            self.current_run_data = {}
            return

        try:
            self.db = DatabaseManager(connection_string)
            self.current_run_data = {}
        except Exception as e:
            print(f"⚠️ Failed to connect to database: {e}")
            self.db = None
            self.current_run_data = {}

    def start_run(self, config: Dict[str, Any], query: str, document_name: str):
        """Initialize a new experiment run record."""
        if not self.db:
            return

        self.current_run_data = {
            'chunk_size': config.get('chunking', {}).get('chunk_size', 500),
            'chunk_overlap': config.get('chunking', {}).get('overlap', 0),
            'retrieval_strategy': config.get('retrieval', {}).get('strategy', 'dense'),
            'retrieval_depth': config.get('retrieval', {}).get('top_k', 5),
            'context_filtering': True,  # Your pipeline always does gap filtering
            'document_name': document_name,
            'query_text': query,
            'full_config': config,
            'latency_breakdown': {}
        }

    def log_retrieval_stats(self, stats: Dict[str, Any]):
        """Log retrieval phase statistics."""
        if not self.db:
            return
        self.current_run_data['retrieval_stats'] = stats

    def log_latency(self, stage: str, latency_ms: float):
        """Log latency for a specific pipeline stage."""
        if not self.db:
            return
        if 'latency_breakdown' not in self.current_run_data:
            self.current_run_data['latency_breakdown'] = {}
        self.current_run_data['latency_breakdown'][stage] = latency_ms

    def log_generation(self, response: str, metrics: Dict[str, Any]):
        """Log generation output and metrics."""
        if not self.db:
            return
        self.current_run_data['generated_response'] = response
        self.current_run_data['output_length'] = len(response.split())
        self.current_run_data['output_quality_score'] = metrics.get('quality_score')
        self.current_run_data['confidence_score'] = metrics.get('confidence')
        self.current_run_data['context_utilization'] = metrics.get('context_utilization')
        self.current_run_data['filtered_context_density'] = metrics.get('context_density')

    def finish_run(self, total_latency_ms: float, notes: str = None):
        """Save the completed experiment run to database."""
        if not self.db:
            return None

        self.current_run_data['total_latency_ms'] = total_latency_ms
        if notes:
            self.current_run_data['notes'] = notes

        try:
            run_id = self.db.log_experiment_run(self.current_run_data)
            self.current_run_data = {}
            return run_id
        except Exception as e:
            print(f"⚠️ Failed to save experiment to database: {e}")
            return None
