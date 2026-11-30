import time

# --------------------------------------------
# OPTIONAL OLLAMA IMPORT
# --------------------------------------------
try:
    import ollama
    OLLAMA_AVAILABLE = True
except ImportError:
    OLLAMA_AVAILABLE = False


# --------------------------------------------
# MAIN GENERATION FUNCTION
# --------------------------------------------

def generate_answer(query, context, temperature=0.2, prompt_mode="conservative"):
    """
    ALWAYS returns:
    (output, generation_time)
    """

    start = time.time()

    # ---------------- PROMPT CONTROL ----------------
    if prompt_mode == "creative":
        system_prompt = "Generate diverse and exploratory research insights."
    elif prompt_mode == "structured":
        system_prompt = "Provide structured bullet-point research gaps."
    else:
        system_prompt = "Be precise and grounded in context."

    # ---------------- OLLAMA ----------------
    if OLLAMA_AVAILABLE:
        try:
            response = ollama.chat(
                model="phi3:mini",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Context:\n{context}\n\nQuestion:\n{query}"}
                ]
            )

            output = response["message"]["content"]

        except Exception:
            output = fallback_generate(context, query)

    else:
        output = fallback_generate(context, query)

    return output, time.time() - start


# --------------------------------------------
# FALLBACK
# --------------------------------------------

def fallback_generate(context, query):
    context_preview = context[:500] if isinstance(context, str) else str(context)

    return f"""
[Fallback Generation]

Query:
{query}

Context (truncated):
{context_preview}

Note:
LLM unavailable → returning structured context summary.
"""
