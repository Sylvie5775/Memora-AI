"""TF-IDF retrieval, local extractive QA/summarization, and optional LLM API engine."""

from __future__ import annotations

import html
import json
import random
import re
import time
import urllib.error
import urllib.request
from typing import Any

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from pdf_utils import chunk_text


def _split_sentences(text: str) -> list[str]:
    """Split text into clean, non-empty sentences or note lines."""
    cleaned = re.sub(r"\[Page \d+\]\s*", "", text)
    lines = [line.strip() for line in cleaned.splitlines() if line.strip()]
    results: list[str] = []
    for line in lines:
        # Strip leading markdown bullet/list markers from notes
        line = re.sub(r"^(?:[-*•]+|\d+[.)])\s+", "", line).strip()
        if not line:
            continue
        parts = re.split(r"(?<=[.!?])\s+", line)
        for part in parts:
            part = re.sub(r"\s+", " ", part).strip()
            if len(part.split()) >= 3 and len(part) >= 12:
                results.append(part)
    return results


def retrieve_relevant_chunks(
    query: str,
    items: list[dict[str, Any]],
    top_k: int = 4,
) -> list[dict[str, Any]]:
    """Retrieve the top-k most relevant text chunks using TF-IDF and cosine similarity."""
    query = query.strip()
    if not query or not items:
        return []

    chunk_records: list[dict[str, Any]] = []
    corpus: list[str] = []

    for item in items:
        title = item.get("title", "Untitled")
        content = item.get("content", "")
        chunks = chunk_text(content)
        for chunk in chunks:
            chunk_records.append(
                {
                    "source_type": item.get("source_type", "note"),
                    "source_id": item.get("id"),
                    "title": title,
                    "chunk": chunk,
                }
            )
            corpus.append(f"{title}. {chunk}")

    if not corpus:
        return []

    try:
        vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        tfidf_matrix = vectorizer.fit_transform(corpus)
    except ValueError:
        vectorizer = TfidfVectorizer()
        tfidf_matrix = vectorizer.fit_transform(corpus)

    query_vec = vectorizer.transform([query])
    scores = cosine_similarity(query_vec, tfidf_matrix).flatten()

    ranked_indices = scores.argsort()[::-1]
    results: list[dict[str, Any]] = []
    for idx in ranked_indices[:top_k]:
        score = float(scores[idx])
        if score <= 0.0:
            continue
        record = dict(chunk_records[idx])
        record["score"] = round(score, 4)
        results.append(record)

    return results


def _answer_locally(query: str, sources: list[dict[str, Any]]) -> str:
    """Generate an extractive answer from retrieved chunks using sentence-level TF-IDF."""
    if not sources:
        return (
            "I couldn't find relevant information in your saved notes or uploaded PDFs. "
            "Try adding more notes, uploading a PDF, or rephrasing your question."
        )

    sentence_records: list[tuple[str, str]] = []
    for src in sources:
        for sent in _split_sentences(src["chunk"]):
            sentence_records.append((sent, src["title"]))

    if not sentence_records:
        top = sources[0]
        return f"From **{top['title']}**:\n\n{top['chunk']}"

    sentences = [rec[0] for rec in sentence_records]
    try:
        vectorizer = TfidfVectorizer(stop_words="english")
        sent_matrix = vectorizer.fit_transform(sentences)
    except ValueError:
        vectorizer = TfidfVectorizer()
        sent_matrix = vectorizer.fit_transform(sentences)

    query_vec = vectorizer.transform([query])
    scores = cosine_similarity(query_vec, sent_matrix).flatten()

    top_indices = scores.argsort()[::-1]
    best_indices: list[int] = []
    seen_text: set[str] = set()
    for idx in top_indices:
        if float(scores[idx]) <= 0.0:
            break
        sent_text, _ = sentence_records[idx]
        if sent_text not in seen_text:
            seen_text.add(sent_text)
            best_indices.append(int(idx))
        if len(best_indices) >= 3:
            break

    if not best_indices:
        top = sources[0]
        return f"Most relevant excerpt from **{top['title']}**:\n\n{top['chunk']}"

    # Keep selected sentences in their original order so the answer reads coherently.
    best_indices.sort()
    top_sent, top_title = sentence_records[best_indices[0]]
    if len(best_indices) == 1:
        return f"From **{top_title}**:\n\n{top_sent}"

    lines = [
        f"- {sentence_records[i][0]} *(from {sentence_records[i][1]})*"
        for i in best_indices
    ]
    return "Most relevant points from your notes & PDFs:\n\n" + "\n".join(lines)


def _extract_keywords(text: str, top_n: int = 5) -> list[str]:
    """Extract top representative keywords/phrases from text using TF-IDF."""
    cleaned = re.sub(r"\[Page \d+\]\s*", "", text).strip()
    if not cleaned:
        return []
    try:
        vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=30)
        mat = vec.fit_transform([cleaned])
        names = vec.get_feature_names_out()
        scores = np.asarray(mat.todense()).flatten()
        ranked = sorted(zip(names, scores), key=lambda x: x[1], reverse=True)
        chosen: list[str] = []
        for term, _ in ranked:
            # Avoid adding a unigram if a bigram containing it is already selected (or vice versa)
            if any(term in existing or existing in term for existing in chosen):
                continue
            chosen.append(term)
            if len(chosen) >= top_n:
                break
        return chosen
    except ValueError:
        return []


def summarize_text_local(text: str, num_sentences: int = 4) -> str:
    """Create a structured extractive summary with key topics and core takeaways."""
    sentences = _split_sentences(text)
    if not sentences:
        cleaned = re.sub(r"\s+", " ", text).strip()
        return cleaned[:400] if cleaned else "No text available to summarize."

    keywords = _extract_keywords(text, top_n=5)
    topic_line = f"**Key Topics:** {', '.join(keywords)}\n\n" if keywords else ""

    if len(sentences) <= 2:
        bullets = "\n".join(f"- {s}" for s in sentences)
        return f"{topic_line}**Key Takeaways:**\n{bullets}"

    target_count = min(num_sentences, max(1, len(sentences) - 1))
    if len(sentences) <= num_sentences:
        target_count = max(1, (len(sentences) + 1) // 2)

    try:
        vectorizer = TfidfVectorizer(stop_words="english")
        matrix = vectorizer.fit_transform(sentences)
    except ValueError:
        vectorizer = TfidfVectorizer()
        matrix = vectorizer.fit_transform(sentences)

    # Rank sentences by cosine similarity to the overall document centroid (mean TF-IDF vector).
    centroid = np.asarray(matrix.mean(axis=0))
    centroid_scores = cosine_similarity(matrix, centroid).flatten()

    # Slight boost for the opening sentence (often states the main topic).
    ranked = sorted(
        range(len(sentences)),
        key=lambda i: float(centroid_scores[i]) * (1.1 if i == 0 else 1.0),
        reverse=True,
    )

    selected_indices: list[int] = []
    for idx in ranked:
        if len(selected_indices) >= target_count:
            break
        is_duplicate = any(
            float(cosine_similarity(matrix[idx], matrix[prev])[0][0]) > 0.6
            for prev in selected_indices
        )
        if not is_duplicate:
            selected_indices.append(idx)

    selected_indices.sort()
    bullets = "\n".join(f"- {sentences[i]}" for i in selected_indices)
    orig_words = len(text.split())
    sum_words = sum(len(sentences[i].split()) for i in selected_indices)
    return (
        f"{topic_line}**Key Takeaways** *({sum_words} words from {orig_words} words)*:\n"
        f"{bullets}"
    )


def _call_openai(prompt: str, api_key: str, model: str = "gpt-4o-mini") -> str:
    url = "https://api.openai.com/v1/chat/completions"
    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are MEMORA AI, a helpful personal knowledge assistant. "
                    "Answer concisely and accurately using only the provided context."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.3,
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key.strip()}",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"].strip()


def _extract_http_error(exc: urllib.error.HTTPError) -> str:
    try:
        body = exc.read().decode("utf-8", errors="ignore")
        parsed = json.loads(body)
        if isinstance(parsed, dict) and "error" in parsed:
            err = parsed["error"]
            if isinstance(err, dict) and "message" in err:
                return f"HTTP {exc.code}: {err['message']}"
        return f"HTTP {exc.code}: {body[:200]}"
    except Exception:
        return str(exc)


def _call_gemini(prompt: str, api_key: str, model: str = "gemini-3.5-flash-lite") -> str:
    last_exc: Exception | None = None
    for candidate_model in (model, "gemini-3.8-flash"):
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{candidate_model}:generateContent?key={api_key.strip()}"
        )
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.3},
        }
        for attempt in range(2):
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=15) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                return data["candidates"][0]["content"]["parts"][0]["text"].strip()
            except urllib.error.HTTPError as exc:
                last_exc = ValueError(_extract_http_error(exc))
                if exc.code in (429, 503) and attempt == 0:
                    time.sleep(1.5)
                    continue
                if exc.code in (404, 429, 503):
                    break
                raise last_exc from exc
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                last_exc = ValueError(f"{candidate_model} timed out or failed: {exc}")
                break
    assert last_exc is not None
    raise last_exc


def _call_llm(prompt: str, provider: str, api_key: str) -> str:
    if provider == "openai":
        return _call_openai(prompt, api_key)
    if provider == "gemini":
        return _call_gemini(prompt, api_key)
    raise ValueError(f"Unsupported provider: {provider}")


def test_api_connection(provider: str, api_key: str) -> tuple[bool, str]:
    """Verify that the configured LLM API key works."""
    if not api_key.strip():
        return False, "Please enter an API key first."
    try:
        reply = _call_llm("Reply with only the word OK.", provider, api_key)
        return True, f"Connected ({provider.upper()}): {reply[:40]}"
    except Exception as exc:
        return False, f"Connection failed: {exc}"


def answer_question(
    query: str,
    items: list[dict[str, Any]],
    provider: str = "local",
    api_key: str = "",
    top_k: int = 4,
) -> dict[str, Any]:
    """Answer a user question using TF-IDF retrieval and either an LLM API or local fallback."""
    sources = retrieve_relevant_chunks(query, items, top_k=top_k)

    if provider in ("openai", "gemini"):
        if not api_key.strip():
            return {
                "answer": _answer_locally(query, sources),
                "sources": sources,
                "mode_used": "Local TF-IDF Fallback",
                "fallback_note": f"No {provider.upper()} API key entered; used Local TF-IDF instead.",
            }

        if sources:
            context_blocks = [
                f"[{idx}] ({s['source_type'].upper()}: {s['title']})\n{s['chunk']}"
                for idx, s in enumerate(sources, start=1)
            ]
            context_text = "\n".join(context_blocks)
        elif items:
            context_text = "\n".join(
                f"- ({it['source_type'].upper()}: {it['title']}) {it['content'][:500]}"
                for it in items[:4]
            )
        else:
            context_text = "No notes or PDFs have been saved yet."

        prompt = (
            "Use the following excerpts from the user's notes and PDFs to answer the question.\n"
            "If the answer is not in the excerpts, say so clearly.\n\n"
            f"Context:\n{context_text}\n\n"
            f"Question: {query}\n\nAnswer:"
        )
        try:
            answer = _call_llm(prompt, provider, api_key)
            return {
                "answer": answer,
                "sources": sources,
                "mode_used": f"{provider.upper()} API",
                "fallback_note": None,
            }
        except (urllib.error.URLError, urllib.error.HTTPError, KeyError, IndexError, ValueError) as exc:
            local_answer = _answer_locally(query, sources)
            return {
                "answer": local_answer,
                "sources": sources,
                "mode_used": "Local TF-IDF Fallback",
                "fallback_note": f"API call failed ({exc}); used local TF-IDF matching instead.",
            }

    return {
        "answer": _answer_locally(query, sources),
        "sources": sources,
        "mode_used": "Local TF-IDF",
        "fallback_note": None,
    }


def summarize_content(
    text: str,
    title: str = "",
    length: str = "Medium",
    provider: str = "local",
    api_key: str = "",
) -> dict[str, Any]:
    """Summarize text using an LLM API or local TF-IDF extractive summarization."""
    sentence_map = {"Short": 3, "Medium": 5, "Detailed": 8}
    num_sentences = sentence_map.get(length, 5)

    if not text.strip():
        return {
            "summary": "No text available to summarize.",
            "mode_used": "Local TF-IDF",
            "fallback_note": None,
        }

    if provider in ("openai", "gemini") and api_key.strip():
        header = f"Title: {title}\n\n" if title else ""
        prompt = (
            f"Summarize the following content in a {length.lower()} bullet-point summary "
            f"(around {num_sentences} key points):\n\n{header}{text[:12000]}"
        )
        try:
            summary = _call_llm(prompt, provider, api_key)
            return {
                "summary": summary,
                "mode_used": f"{provider.upper()} API",
                "fallback_note": None,
            }
        except (urllib.error.URLError, urllib.error.HTTPError, KeyError, IndexError, ValueError) as exc:
            local_summary = summarize_text_local(text, num_sentences=num_sentences)
            return {
                "summary": local_summary,
                "mode_used": "Local TF-IDF Fallback",
                "fallback_note": f"API call failed ({exc}); used local extractive summary instead.",
            }

    return {
        "summary": summarize_text_local(text, num_sentences=num_sentences),
        "mode_used": "Local TF-IDF",
        "fallback_note": None,
    }


def highlight_keywords(text: str, query: str) -> str:
    """Return HTML-safe text with query keywords wrapped in <mark> tags."""
    safe_text = html.escape(text)
    tokens = sorted(
        {t for t in re.findall(r"[A-Za-z0-9]{3,}", query)},
        key=len,
        reverse=True,
    )
    if not tokens:
        return safe_text
    pattern = re.compile(r"\b(" + "|".join(re.escape(t) for t in tokens) + r")\b", re.IGNORECASE)
    return pattern.sub(r"<mark class='memora-highlight'>\1</mark>", safe_text)


def _extract_json_array(raw: str) -> list[dict[str, Any]]:
    """Extract a JSON array from an LLM response that may include markdown fences."""
    cleaned = raw.strip()
    match = re.search(r"\[.*\]", cleaned, re.DOTALL)
    if not match:
        raise ValueError("No JSON array found in model response.")
    data = json.loads(match.group(0))
    if not isinstance(data, list):
        raise ValueError("Expected JSON array.")
    return data


def _generate_flashcards_local(text: str, count: int = 5) -> list[dict[str, str]]:
    """Build fill-in-the-blank / concept flashcards from sentences and TF-IDF keywords."""
    sentences = _split_sentences(text)
    keywords = _extract_keywords(text, top_n=max(count * 2, 8))
    cards: list[dict[str, str]] = []
    used_sentences: set[int] = set()

    for kw in keywords:
        if len(cards) >= count:
            break
        kw_pattern = re.compile(r"\b" + re.escape(kw) + r"\b", re.IGNORECASE)
        for idx, sent in enumerate(sentences):
            if idx in used_sentences:
                continue
            if kw_pattern.search(sent):
                masked = kw_pattern.sub("______", sent, count=1)
                cards.append(
                    {
                        "front": f"Fill in the key concept:\n\n{masked}",
                        "back": f"**{kw}**\n\n{sent}",
                    }
                )
                used_sentences.add(idx)
                break

    for idx, sent in enumerate(sentences):
        if len(cards) >= count:
            break
        if idx in used_sentences:
            continue
        words = [w.strip(".,!?;:\"'()") for w in sent.split() if len(w.strip(".,!?;:\"'()")) >= 5]
        if not words:
            continue
        target = max(words, key=len)
        masked = re.sub(r"\b" + re.escape(target) + r"\b", "______", sent, count=1)
        cards.append(
            {
                "front": f"Complete the statement:\n\n{masked}",
                "back": f"**{target}**\n\n{sent}",
            }
        )
        used_sentences.add(idx)

    return cards


def generate_flashcards(
    text: str,
    title: str = "",
    count: int = 5,
    provider: str = "local",
    api_key: str = "",
) -> dict[str, Any]:
    """Generate study flashcards using an LLM API or local TF-IDF fallback."""
    if not text.strip():
        return {"cards": [], "mode_used": "Local TF-IDF", "fallback_note": None}

    if provider in ("openai", "gemini") and api_key.strip():
        prompt = (
            f"Create {count} concise study flashcards from the following content"
            f"{f' titled {title!r}' if title else ''}.\n"
            "Return ONLY a JSON array of objects with keys 'front' (question/prompt) "
            "and 'back' (clear answer).\n\n"
            f"Content:\n{text[:10000]}"
        )
        try:
            raw = _call_llm(prompt, provider, api_key)
            parsed = _extract_json_array(raw)
            cards = [
                {"front": str(c["front"]), "back": str(c["back"])}
                for c in parsed
                if isinstance(c, dict) and "front" in c and "back" in c
            ][:count]
            if cards:
                return {"cards": cards, "mode_used": f"{provider.upper()} API", "fallback_note": None}
        except Exception as exc:
            return {
                "cards": _generate_flashcards_local(text, count=count),
                "mode_used": "Local TF-IDF Fallback",
                "fallback_note": f"API call failed ({exc}); generated local flashcards instead.",
            }

    return {
        "cards": _generate_flashcards_local(text, count=count),
        "mode_used": "Local TF-IDF",
        "fallback_note": None,
    }


def _generate_quiz_local(text: str, count: int = 4) -> list[dict[str, Any]]:
    """Build multiple-choice questions locally from key sentences and extracted terms."""
    sentences = _split_sentences(text)
    vocab_pool = _extract_keywords(text, top_n=20)
    if len(vocab_pool) < 4:
        extra_words = list(
            {
                w.strip(".,!?;:\"'()")
                for w in text.split()
                if len(w.strip(".,!?;:\"'()")) >= 5 and w.isalpha()
            }
        )
        vocab_pool.extend(extra_words[:12])

    questions: list[dict[str, Any]] = []
    used_sentences: set[int] = set()
    rng = random.Random(42)

    for kw in vocab_pool:
        if len(questions) >= count:
            break
        kw_pattern = re.compile(r"\b" + re.escape(kw) + r"\b", re.IGNORECASE)
        for idx, sent in enumerate(sentences):
            if idx in used_sentences:
                continue
            if kw_pattern.search(sent):
                distractors = [t for t in vocab_pool if t.lower() != kw.lower() and kw.lower() not in t.lower()]
                if len(distractors) < 3:
                    continue
                chosen_distractors = rng.sample(distractors[:12], 3)
                options = chosen_distractors + [kw]
                rng.shuffle(options)
                masked = kw_pattern.sub("______", sent, count=1)
                questions.append(
                    {
                        "question": f"Which term best completes: \"{masked}\"",
                        "options": options,
                        "answer_index": options.index(kw),
                        "explanation": sent,
                    }
                )
                used_sentences.add(idx)
                break

    return questions


def generate_quiz(
    text: str,
    title: str = "",
    count: int = 4,
    provider: str = "local",
    api_key: str = "",
) -> dict[str, Any]:
    """Generate a multiple-choice quiz using an LLM API or local TF-IDF fallback."""
    if not text.strip():
        return {"questions": [], "mode_used": "Local TF-IDF", "fallback_note": None}

    if provider in ("openai", "gemini") and api_key.strip():
        prompt = (
            f"Create {count} multiple-choice quiz questions from the following content"
            f"{f' titled {title!r}' if title else ''}.\n"
            "Return ONLY a JSON array of objects with keys: "
            "'question' (string), 'options' (array of 4 strings), "
            "'answer_index' (integer 0-3), and 'explanation' (string).\n\n"
            f"Content:\n{text[:10000]}"
        )
        try:
            raw = _call_llm(prompt, provider, api_key)
            parsed = _extract_json_array(raw)
            questions: list[dict[str, Any]] = []
            for q in parsed[:count]:
                if (
                    isinstance(q, dict)
                    and "question" in q
                    and isinstance(q.get("options"), list)
                    and len(q["options"]) == 4
                    and isinstance(q.get("answer_index"), int)
                ):
                    questions.append(
                        {
                            "question": str(q["question"]),
                            "options": [str(o) for o in q["options"]],
                            "answer_index": int(q["answer_index"]) % 4,
                            "explanation": str(q.get("explanation", "")),
                        }
                    )
            if questions:
                return {"questions": questions, "mode_used": f"{provider.upper()} API", "fallback_note": None}
        except Exception as exc:
            return {
                "questions": _generate_quiz_local(text, count=count),
                "mode_used": "Local TF-IDF Fallback",
                "fallback_note": f"API call failed ({exc}); generated local quiz instead.",
            }

    return {
        "questions": _generate_quiz_local(text, count=count),
        "mode_used": "Local TF-IDF",
        "fallback_note": None,
    }


def compute_archive_analytics(items: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute top topics, word counts, and pairwise TF-IDF similarity across all items."""
    if not items:
        return {"top_topics": [], "item_stats": [], "similarity_pairs": [], "total_words": 0}

    item_stats = [
        {
            "title": item["title"],
            "type": item["source_type"].upper(),
            "words": len(item["content"].split()),
        }
        for item in items
    ]
    total_words = sum(s["words"] for s in item_stats)

    combined_text = "\n".join(f"{it['title']}. {it['content']}" for it in items)
    top_topics: list[dict[str, Any]] = []
    try:
        vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=30)
        mat = vec.fit_transform([re.sub(r"\[Page \d+\]\s*", "", combined_text)])
        names = vec.get_feature_names_out()
        scores = np.asarray(mat.todense()).flatten()
        ranked = sorted(zip(names, scores), key=lambda x: x[1], reverse=True)
        for term, score in ranked[:10]:
            top_topics.append({"topic": term, "score": round(float(score), 4)})
    except ValueError:
        pass

    similarity_pairs: list[dict[str, Any]] = []
    if len(items) >= 2:
        docs = [f"{it['title']}. {it['content']}" for it in items]
        try:
            sim_vec = TfidfVectorizer(stop_words="english")
            sim_mat = sim_vec.fit_transform(docs)
        except ValueError:
            sim_vec = TfidfVectorizer()
            sim_mat = sim_vec.fit_transform(docs)
        sim_scores = cosine_similarity(sim_mat)
        for i, src in enumerate(items):
            for j, dst in enumerate(items):
                similarity_pairs.append(
                    {
                        "source": src["title"][:22],
                        "target": dst["title"][:22],
                        "similarity": round(float(sim_scores[i][j]), 3),
                    }
                )

    return {
        "top_topics": top_topics,
        "item_stats": item_stats,
        "similarity_pairs": similarity_pairs,
        "total_words": total_words,
    }


def generate_study_roadmap(
    items: list[dict[str, Any]],
    provider: str = "local",
    api_key: str = "",
) -> dict[str, Any]:
    """Generate a graphed study roadmap strictly using an LLM API (no TF-IDF fallback)."""
    if provider not in ("openai", "gemini") or not api_key.strip():
        return {
            "ok": False,
            "error": "AI Roadmap requires Gemini API or OpenAI API with a valid API key in the sidebar.",
            "nodes": [],
            "edges": [],
        }

    if not items:
        return {
            "ok": False,
            "error": "Add at least one note or PDF first so the AI can build your study roadmap.",
            "nodes": [],
            "edges": [],
        }

    digest = "\n\n".join(
        f"[{it['source_type'].upper()}] {it['title']}\n{it['content'][:1500]}"
        for it in items[:8]
    )
    prompt = (
        "Analyze the user's study archive below and design a logical, step-by-step graphed learning roadmap.\n"
        "Return ONLY a JSON object with two keys:\n"
        "- 'nodes': array of 5 to 8 objects, each with 'id' (e.g. 'n1'), 'label' (short 2-4 word topic), "
        "'stage' (integer 1 to 4, representing learning order), and 'description' (1 concise sentence).\n"
        "- 'edges': array of directed connections, each with 'from' (node id) and 'to' (node id).\n\n"
        f"Archive:\n{digest[:12000]}"
    )

    try:
        raw = _call_llm(prompt, provider, api_key)
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if not match:
            raise ValueError("Model did not return a JSON object.")
        parsed = json.loads(match.group(0))
        nodes = parsed.get("nodes", [])
        edges = parsed.get("edges", [])
        if not isinstance(nodes, list) or not nodes:
            raise ValueError("No roadmap nodes returned.")
        clean_nodes = [
            {
                "id": str(n["id"]),
                "label": str(n["label"])[:32],
                "stage": max(1, min(4, int(n.get("stage", 1)))),
                "description": str(n.get("description", "")),
            }
            for n in nodes
            if isinstance(n, dict) and "id" in n and "label" in n
        ]
        valid_ids = {n["id"] for n in clean_nodes}
        clean_edges = [
            {"from": str(e["from"]), "to": str(e["to"])}
            for e in edges
            if isinstance(e, dict) and str(e.get("from")) in valid_ids and str(e.get("to")) in valid_ids
        ]
        return {"ok": True, "error": None, "nodes": clean_nodes, "edges": clean_edges}
    except Exception as exc:
        return {"ok": False, "error": f"AI Roadmap generation failed: {exc}", "nodes": [], "edges": []}
