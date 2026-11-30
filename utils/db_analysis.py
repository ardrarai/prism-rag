"""
Database analysis tools for RAG experiments.
Replaces manual JSON log analysis with SQL queries.
"""

import pandas as pd
import matplotlib.pyplot as plt
from typing import Dict, List, Optional
from .db_manager import DatabaseManager

class ExperimentAnalyzer:
    """Analyze experiment results stored in PostgreSQL."""

    def __init__(self, connection_string: Optional[str] = None):
        self.db = DatabaseManager(connection_string)

    def chunk_size_sensitivity_report(self, document_name: str = None) -> pd.DataFrame:
        """Generate chunk size sensitivity analysis (Table 6.1 from README)."""
        results = self.db.get_chunk_size_analysis(document_name)
        df = pd.DataFrame(results)

        if not df.empty:
            # Format for display
            df['quality_rating'] = pd.cut(df['avg_quality_score'],
                                         bins=[0, 0.3, 0.6, 1.0],
                                         labels=['Low', 'Medium', 'High'])
            df['latency_rating'] = pd.cut(df['avg_latency_ms'],
                                         bins=[0, 1000, 2000, float('inf')],
                                         labels=['Low', 'Moderate', 'High'])

        return df

    def retrieval_strategy_comparison(self) -> pd.DataFrame:
        """Compare retrieval strategies (Table 6.2 from README)."""
        results = self.db.compare_retrieval_strategies()

        comparison_data = []
        for strategy, metrics in results.items():
            comparison_data.append({
                'Strategy': strategy.capitalize(),
                'Avg Precision': round(metrics.get('avg_precision', 0), 3),
                'Avg Recall': round(metrics.get('avg_recall', 0), 3),
                'Avg Quality': round(metrics.get('avg_quality', 0), 3),
                'Avg Latency (ms)': round(metrics.get('avg_latency', 0), 1),
                'Context Use': round(metrics.get('avg_context_use', 0), 3),
                'Run Count': metrics['run_count']
            })

        return pd.DataFrame(comparison_data)

    def stability_analysis(self) -> pd.DataFrame:
        """Analyze output stability across repeated configurations."""
        results = self.db.analyze_stability()
        return pd.DataFrame(results)

    def plot_chunk_size_impact(self, save_path: str = None):
        """Generate visualization of chunk size impact."""
        df = self.chunk_size_sensitivity_report()

        if df.empty:
            print("No data available for visualization")
            return

        fig, axes = plt.subplots(1, 2, figsize=(12, 4))

        # Quality vs Chunk Size
        axes[0].errorbar(df['chunk_size'], df['avg_quality_score'],
                        yerr=df['quality_stddev'], fmt='o-', capsize=5)
        axes[0].set_xlabel('Chunk Size (tokens)')
        axes[0].set_ylabel('Output Quality Score')
        axes[0].set_title('Chunk Size Impact on Quality')
        axes[0].grid(True, alpha=0.3)

        # Latency vs Chunk Size
        axes[1].plot(df['chunk_size'], df['avg_latency_ms'], 's-', color='orange')
        axes[1].set_xlabel('Chunk Size (tokens)')
        axes[1].set_ylabel('Average Latency (ms)')
        axes[1].set_title('Chunk Size Impact on Latency')
        axes[1].grid(True, alpha=0.3)

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            print(f"📈 Plot saved to {save_path}")
        else:
            plt.show()

    def export_experiment_data(self, filepath: str = "experiment_data.csv"):
        """Export all experiment data to CSV for external analysis."""
        with self.db.get_connection() as conn:
            df = pd.read_sql("""
                SELECT
                    run_id, timestamp, chunk_size, retrieval_strategy,
                    retrieval_depth, output_quality_score, total_latency_ms,
                    filtered_context_density, context_utilization,
                    document_name, query_text
                FROM experiment_runs
                ORDER BY timestamp DESC
            """, conn)

            df.to_csv(filepath, index=False)
            print(f"📁 Exported {len(df)} experiment records to {filepath}")
            return df
