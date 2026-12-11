"""Unit tests for MEMORA AI core modules (SQLite, PDF extraction, TF-IDF AI)."""

from __future__ import annotations

import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ai_engine import (
    answer_question,
    compute_archive_analytics,
    generate_flashcards,
    generate_quiz,
    highlight_keywords,
    retrieve_relevant_chunks,
    summarize_content,
)
from db import (
    add_document,
    add_note,
    delete_document,
    delete_note,
    get_all_knowledge_items,
    get_all_tags,
    get_documents,
    get_notes,
    init_db,
    toggle_pin_note,
    update_note,
)
from pdf_utils import chunk_text


class TestMemoraCore(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp_dir.name) / "test_memora.db"
        init_db(self.db_path)

    def tearDown(self) -> None:
        self.tmp_dir.cleanup()

    def test_notes_crud(self) -> None:
        note_id = add_note(
            "Python Basics",
            "Python is a high-level language. Lists and dicts are core data structures.",
            tags="python, coding",
            db_path=self.db_path,
        )
        notes = get_notes(db_path=self.db_path)
        self.assertEqual(len(notes), 1)
        self.assertEqual(notes[0]["id"], note_id)

        updated = update_note(
            note_id,
            "Python Basics Updated",
            "Python supports OOP and functional programming.",
            tags="python",
            db_path=self.db_path,
        )
        self.assertTrue(updated)
        filtered = get_notes(search="OOP", db_path=self.db_path)
        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0]["title"], "Python Basics Updated")

        self.assertTrue(delete_note(note_id, db_path=self.db_path))
        self.assertEqual(get_notes(db_path=self.db_path), [])

    def test_documents_crud(self) -> None:
        doc_id = add_document(
            "syllabus.pdf",
            "Week 1 covers Linear Algebra. Week 2 covers Gradient Descent.",
            page_count=2,
            db_path=self.db_path,
        )
        docs = get_documents(db_path=self.db_path)
        self.assertEqual(len(docs), 1)
        self.assertEqual(docs[0]["filename"], "syllabus.pdf")
        self.assertTrue(delete_document(doc_id, db_path=self.db_path))
        self.assertEqual(get_documents(db_path=self.db_path), [])

    def test_chunk_text(self) -> None:
        text = " ".join(f"word{i}" for i in range(250))
        chunks = chunk_text(text, max_words=100, overlap_words=20)
        self.assertGreaterEqual(len(chunks), 3)

    def test_tfidf_qa_and_summary_local(self) -> None:
        add_note(
            "RAG Architecture",
            "Retrieval-Augmented Generation combines information retrieval with text generation. "
            "TF-IDF is a lightweight statistical method for ranking document relevance.",
            db_path=self.db_path,
        )
        add_document(
            "notes.pdf",
            "SQLite is an embedded relational database stored in a single file. "
            "Streamlit turns Python scripts into interactive web apps.",
            page_count=1,
            db_path=self.db_path,
        )
        items = get_all_knowledge_items(db_path=self.db_path)

        chunks = retrieve_relevant_chunks("How does TF-IDF work?", items, top_k=2)
        self.assertTrue(len(chunks) >= 1)
        self.assertEqual(chunks[0]["title"], "RAG Architecture")

        qa_res = answer_question("What is SQLite?", items, provider="local")
        self.assertIn("SQLite", qa_res["answer"])
        self.assertEqual(qa_res["mode_used"], "Local TF-IDF")

        sum_res = summarize_content(
            items[0]["content"], title=items[0]["title"], length="Short", provider="local"
        )
        self.assertTrue(len(sum_res["summary"]) > 0)
        self.assertEqual(sum_res["mode_used"], "Local TF-IDF")

    def test_pins_tags_flashcards_quiz_analytics(self) -> None:
        id1 = add_note(
            "First Note",
            "Neural networks learn layered representations through backpropagation.",
            tags="ai, deep-learning",
            db_path=self.db_path,
        )
        id2 = add_note(
            "Second Note",
            "Gradient descent updates weights to minimize the loss function.",
            tags="ml, optimization",
            db_path=self.db_path,
        )
        self.assertTrue(toggle_pin_note(id1, db_path=self.db_path))
        notes = get_notes(db_path=self.db_path)
        self.assertEqual(notes[0]["id"], id1)

        self.assertIn("ai", get_all_tags(db_path=self.db_path))
        ml_notes = get_notes(tag="ml", db_path=self.db_path)
        self.assertEqual(len(ml_notes), 1)
        self.assertEqual(ml_notes[0]["id"], id2)

        long_text = (
            "Neural networks learn layered representations through backpropagation. "
            "Gradient descent updates weights to minimize the loss function. "
            "Activation functions introduce nonlinearity into deep models. "
            "Regularization prevents overfitting on small training datasets."
        )
        fc = generate_flashcards(long_text, count=3, provider="local")
        self.assertGreaterEqual(len(fc["cards"]), 2)

        qz = generate_quiz(long_text, count=2, provider="local")
        self.assertGreaterEqual(len(qz["questions"]), 1)

        highlighted = highlight_keywords("Gradient descent optimizes weights.", "gradient")
        self.assertIn("<mark class='memora-highlight'>Gradient</mark>", highlighted)

        analytics = compute_archive_analytics(get_all_knowledge_items(db_path=self.db_path))
        self.assertGreater(analytics["total_words"], 0)
        self.assertEqual(len(analytics["item_stats"]), 2)
        self.assertEqual(len(analytics["similarity_pairs"]), 4)


if __name__ == "__main__":
    unittest.main()
