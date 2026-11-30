import requests

OLLAMA_URL = "http://localhost:11434/api/generate"
DEFAULT_MODEL = "llama3.2:3b"

try:
    requests.get("http://localhost:11434", timeout=1)
    OLLAMA_AVAILABLE = True
except Exception:
    OLLAMA_AVAILABLE = False

PROMPT_TEMPLATES = {
    "strict": (
        "Answer ONLY using facts explicitly stated in the provided context. "
        "If the context does not contain the answer, say 'Insufficient evidence in context.' "
        "Do not extrapolate."
    ),
    "cited": (
        "Answer the question using the provided context and cite passages inline as [1], [2], etc. "
        "Do not introduce unsupported claims."
    ),
    "analytical": (
        "Synthesize a structured, analytical answer from the provided context, noting key trade-offs "
        "and limitations supported by the passages."
    ),
}


def generate_answer(
    query: str,
    context: list[str],
    temperature: float = 0.2,
    prompt_mode: str = "cited",
    model: str = DEFAULT_MODEL,
) -> str:
    formatted_context = "\n\n".join(f"[{i+1}] {chunk}" for i, chunk in enumerate(context))
    instruction = PROMPT_TEMPLATES.get(prompt_mode, PROMPT_TEMPLATES["cited"])
    prompt = f"{instruction}\n\nContext:\n{formatted_context}\n\nQuestion: {query}\nAnswer:"

    if not OLLAMA_AVAILABLE:
        preview = " ".join(context)[:350] if context else "No context retrieved."
        return f"[Fallback ({prompt_mode}) - Ollama offline] Based on retrieved context: {preview}"

    try:
        resp = requests.post(
            OLLAMA_URL,
            json={
                "model": model,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": float(temperature)},
            },
            timeout=60,
        )
        resp.raise_for_status()
        return resp.json().get("response", "").strip()
    except Exception as exc:
        preview = " ".join(context)[:350] if context else "No context retrieved."
        return f"[Fallback ({prompt_mode}) - {exc}] Based on retrieved context: {preview}"
