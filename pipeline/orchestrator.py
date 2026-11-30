import re
import os
import pickle
import hashlib
import time

from utils.pdf_loader import load_pdf
from pipeline.chunking.chunker import fixed_chunk_document
from pipeline.chunking.adaptive_chunker import adaptive_chunk_document
from pipeline.embedding.embedder import embed_chunks
from pipeline.retrieval.retriever import retrieve
from pipeline.generation.generator import generate_answer
from pipeline.evaluation.metrics import compute_metrics

try:
    from utils.db_logger import ExperimentDBLogger
    DB_LOGGING_AVAILABLE = True
except ImportError:
    DB_LOGGING_AVAILABLE = False

CACHE_DIR = "cache"
os.makedirs(CACHE_DIR, exist_ok=True)


def get_cache_key(text, config):
    return hashlib.md5(
        f"{len(text)}_{config.chunk_size}_{config.chunk_overlap}_{config.chunking_mode}_{config.embedding_model}".encode()
    ).hexdigest()


def extract_gap_sentences(chunks, max_sentences=12):
    keywords = [
        "limitation", "future", "lack", "gap",
        "uncertain", "not fully effective"
    ]
    results = []
    for chunk in chunks:
        sentences = re.split(r'(?<=[.!?])\s+', chunk)
        for s in sentences:
            if any(k in s.lower() for k in keywords):
                results.append(s.strip())
    return results[:max_sentences]


def cap_context_length(sentences, max_chars=2500):
    combined = ""
    selected = []
    for s in sentences:
        if len(combined) + len(s) > max_chars:
            break
        combined += s + " "
        selected.append(s)
    return selected


def safe_db_log(db_logger, method_name, *args, **kwargs):
    if db_logger and hasattr(db_logger, method_name):
        try:
            method = getattr(db_logger, method_name)
            return method(*args, **kwargs)
        except Exception:
            return None
    return None


def run_pipeline(config, document_path, query, enable_db_logging=True):
    db_logger = None
    pipeline_start_time = time.time()

    if enable_db_logging and DB_LOGGING_AVAILABLE:
        try:
            db_logger = ExperimentDBLogger()
            chunk_size = getattr(config, 'chunk_size', 500)
            chunk_overlap = getattr(config, 'chunk_overlap', 0)
            retrieval_strategy = getattr(config, 'retrieval_mode', 'dense')
            top_k = getattr(config, 'top_k', 5)

            safe_db_log(
                db_logger, 'start_run',
                config={
                    'chunking': {
                        'mode': getattr(config, 'chunking_mode', 'fixed'),
                        'chunk_size': chunk_size,
                        'overlap': chunk_overlap
                    },
                    'retrieval': {
                        'strategy': retrieval_strategy,
                        'top_k': top_k
                    },
                    'generation': {
                        'temperature': getattr(config, 'temperature', 0.2),
                        'prompt_mode': getattr(config, 'prompt_mode', 'conservative')
                    },
                    'embedding': {
                        'model': getattr(config, 'embedding_model', 'all-MiniLM-L6-v2')
                    }
                },
                query=query,
                document_name=os.path.basename(document_path)
            )
        except Exception:
            db_logger = None

    text = load_pdf(document_path)

    chunking_start = time.time()
    if config.chunking_mode == "adaptive":
        chunks = adaptive_chunk_document(text)
    else:
        if config.chunk_size is None:
            raise ValueError("chunk_size cannot be None in fixed mode")
        chunks = fixed_chunk_document(
            text,
            config.chunk_size,
            config.chunk_overlap
        )
    chunking_time = (time.time() - chunking_start) * 1000
    safe_db_log(db_logger, 'log_latency', 'chunking', chunking_time)

    key = get_cache_key(text, config)
    path = os.path.join(CACHE_DIR, f"{key}.pkl")

    if os.path.exists(path):
        with open(path, "rb") as f:
            chunks, vectors = pickle.load(f)
        embed_time = 0
    else:
        vectors, embed_time = embed_chunks(chunks, config.embedding_model)
        embed_time_ms = embed_time * 1000
        with open(path, "wb") as f:
            pickle.dump((chunks, vectors), f)
        safe_db_log(db_logger, 'log_latency', 'embedding', embed_time_ms)

    retrieval_start = time.time()
    retrieved_chunks, scores = retrieve(
        query,
        vectors,
        chunks,
        config.retrieval_mode,
        config.top_k
    )
    retrieval_time = (time.time() - retrieval_start) * 1000
    safe_db_log(db_logger, 'log_latency', 'retrieval', retrieval_time)

    retrieval_stats = {
        'retrieved_count': len(retrieved_chunks),
        'top_score': max(scores) if scores else 0,
        'avg_score': sum(scores) / len(scores) if scores else 0
    }
    safe_db_log(db_logger, 'log_retrieval_stats', retrieval_stats)

    filtering_start = time.time()
    filtered = extract_gap_sentences(retrieved_chunks)
    filtering_time = (time.time() - filtering_start) * 1000
    safe_db_log(db_logger, 'log_latency', 'filtering', filtering_time)

    if filtered:
        context = cap_context_length(filtered)
    else:
        context = cap_context_length(retrieved_chunks[:3])

    filtered_context_density = len(filtered) / len(retrieved_chunks) if retrieved_chunks else 0
    context_utilization = sum(len(c) for c in context) / 2500

    gen_start = time.time()
    output = generate_answer(
        query,
        context,
        temperature=getattr(config, "temperature", 0.2),
        prompt_mode=config.prompt_mode,
    )
    gen_time = time.time() - gen_start
    gen_time_ms = gen_time * 1000
    safe_db_log(db_logger, 'log_latency', 'generation', gen_time_ms)

    latency = {
        "embedding_time": embed_time,
        "generation_time": gen_time
    }
    metrics = compute_metrics(retrieved_chunks, output, latency)

    debug = {
        "chunking_mode": config.chunking_mode,
        "total_chunks_created": len(chunks),
        "retrieved_count": len(retrieved_chunks),
        "filtered_sentence_count": len(filtered),
        "context_sentences_used": len(context)
    }

    total_latency_ms = (time.time() - pipeline_start_time) * 1000
    generation_metrics = {
        'quality_score': metrics.get('richness_score', 0.0),
        'confidence': metrics.get('confidence', 0.0),
        'context_utilization': context_utilization,
        'context_density': filtered_context_density
    }
    safe_db_log(db_logger, 'log_generation', output, generation_metrics)

    notes = f"Pipeline completed in {total_latency_ms:.1f}ms. Chunks: {len(chunks)} total, {len(retrieved_chunks)} retrieved, {len(filtered)} filtered."
    run_id = safe_db_log(db_logger, 'finish_run', total_latency_ms, notes)

    return {
        "output": output,
        "context_used": context,
        "retrieved_chunks": retrieved_chunks,
        "filtered_context": filtered,
        "scores": scores,
        "metrics": metrics,
        "latency": latency,
        "debug": debug,
        "db_run_id": run_id
    }


def compute_overlap(a, b):
    if not a and not b:
        return 1.0
    return round(len(set(a) & set(b)) / len(set(a) | set(b)), 3)


def compare_runs(A, B):
    return {
        "retrieval_overlap": compute_overlap(A["retrieved_chunks"], B["retrieved_chunks"]),
        "filtered_overlap": compute_overlap(A["filtered_context"], B["filtered_context"]),
        "output_length_difference": abs(A["metrics"]["output_length"] - B["metrics"]["output_length"]),
        "latency_difference": round(abs(A["metrics"]["total_latency"] - B["metrics"]["total_latency"]), 3)
    }
