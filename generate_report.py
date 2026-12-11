"""Generate an expanded 25+ page Bahra University formatted Project Report (.docx) for MEMORA AI."""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

ROOT_DIR = Path(__file__).resolve().parent
OUTPUT_PATH = ROOT_DIR / "MEMORA_AI_Project_Report.docx"

STUDENT_NAME = "Ayush Kartik Dogra"
DEGREE = "Bachelor of Technology (B.Tech) in Computer Science & Engineering (AI & ML)"
SEMESTER = "7th Semester"
REG_NO = "BU2323UGCS017"
SESSION = "2023–2027"
PROJECT_TITLE = (
    "MEMORA AI: An Intelligent Personal Knowledge & Document Assistant "
    "Using TF-IDF and Large Language Models"
)
SUPERVISOR_NAME = "Mr. Ankaj Kumar"
SUPERVISOR_DESIG = "Assistant Professor, School of Computer Science & Engineering"
HOD_NAME = "Ms. Priyanka Sharma"
HOD_DESIG = "Associate Professor & Head, School of Computer Science & Engineering"


def _set_font(run, font_name: str = "Times New Roman", size_pt: int = 12, bold: bool = False, italic: bool = False) -> None:
    run.font.name = font_name
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = RGBColor(0, 0, 0)
    r_pr = run._r.get_or_add_rPr()
    r_fonts = r_pr.find(qn("w:rFonts"))
    if r_fonts is None:
        r_fonts = OxmlElement("w:rFonts")
        r_pr.append(r_fonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        r_fonts.set(qn(attr), font_name)


def _configure_margins(section, margin_in: float = 1.25) -> None:
    section.top_margin = Inches(margin_in)
    section.bottom_margin = Inches(margin_in)
    section.left_margin = Inches(margin_in)
    section.right_margin = Inches(margin_in)


def _add_first_page_border(section) -> None:
    sect_pr = section._sectPr
    borders = parse_xml(
        f'<w:pgBorders {nsdecls("w")} w:offsetFrom="page" w:display="firstPage">'
        '<w:top w:val="double" w:sz="12" w:space="24" w:color="000000"/>'
        '<w:left w:val="double" w:sz="12" w:space="24" w:color="000000"/>'
        '<w:bottom w:val="double" w:sz="12" w:space="24" w:color="000000"/>'
        '<w:right w:val="double" w:sz="12" w:space="24" w:color="000000"/>'
        "</w:pgBorders>"
    )
    sect_pr.append(borders)


def _add_page_number_footer(section, num_format: str = "decimal", start_at: int | None = None) -> None:
    section.footer.is_linked_to_previous = False
    sect_pr = section._sectPr
    if start_at is not None:
        pg_num_type = parse_xml(
            f'<w:pgNumType {nsdecls("w")} w:fmt="{num_format}" w:start="{start_at}"/>'
        )
    else:
        pg_num_type = parse_xml(f'<w:pgNumType {nsdecls("w")} w:fmt="{num_format}"/>')
    sect_pr.append(pg_num_type)

    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    run = p.add_run()
    _set_font(run, size_pt=12)
    for xml_str in (
        r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls("w"),
        r'<w:instrText %s xml:space="preserve"> PAGE </w:instrText>' % nsdecls("w"),
        r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls("w"),
        r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls("w"),
    ):
        run._r.append(parse_xml(xml_str))


def _add_para(
    doc: Document,
    text: str = "",
    size_pt: int = 12,
    bold: bool = False,
    italic: bool = False,
    align=WD_ALIGN_PARAGRAPH.JUSTIFY,
    space_after_pt: int = 12,
    space_before_pt: int = 0,
    line_spacing: float = 1.5,
):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.line_spacing = line_spacing
    p.paragraph_format.space_after = Pt(space_after_pt)
    p.paragraph_format.space_before = Pt(space_before_pt)
    if text:
        r = p.add_run(text)
        _set_font(r, size_pt=size_pt, bold=bold, italic=italic)
    return p


def _add_chapter_title(doc: Document, text: str) -> None:
    _add_para(
        doc,
        text,
        size_pt=16,
        bold=True,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_after_pt=16,
        space_before_pt=6,
    )


def _add_main_heading(doc: Document, text: str) -> None:
    _add_para(
        doc,
        text,
        size_pt=14,
        bold=True,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        space_after_pt=12,
        space_before_pt=10,
    )


def _add_sub_heading(doc: Document, text: str) -> None:
    _add_para(
        doc,
        text,
        size_pt=12,
        bold=True,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        space_after_pt=10,
        space_before_pt=6,
    )


def _add_bullet(doc: Document, text: str) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(10)
    r = p.add_run(text)
    _set_font(r, size_pt=12)


def _add_code_block(doc: Document, title: str, code_text: str) -> None:
    _add_sub_heading(doc, title)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_after = Pt(12)
    p.paragraph_format.left_indent = Inches(0.25)
    p_pr = p._p.get_or_add_pPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="F4F4F4"/>')
    p_pr.append(shd)
    r = p.add_run(code_text.strip())
    _set_font(r, font_name="Courier New", size_pt=9)


def _add_table(doc: Document, headers: list[str], rows: list[list[str]]) -> None:
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"
    for col_idx, h in enumerate(headers):
        cell = table.rows[0].cells[col_idx]
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.line_spacing = 1.25
        p.paragraph_format.space_after = Pt(4)
        r = p.add_run(h)
        _set_font(r, size_pt=12, bold=True)

    for row_idx, row_data in enumerate(rows, start=1):
        for col_idx, val in enumerate(row_data):
            cell = table.rows[row_idx].cells[col_idx]
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.25
            p.paragraph_format.space_after = Pt(4)
            r = p.add_run(val)
            _set_font(r, size_pt=11)

    _add_para(doc, "", space_after_pt=8)


def _read_snippet(filename: str, start_line: int, end_line: int) -> str:
    path = ROOT_DIR / filename
    if not path.exists():
        return ""
    lines = path.read_text(encoding="utf-8").splitlines()
    return "\n".join(lines[start_line - 1 : end_line])


def build_report() -> None:
    doc = Document()

    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Times New Roman"
    normal_style.font.size = Pt(12)

    # =========================================================
    # SECTION 0: TITLE PAGE (Border ONLY on page 1, NO page number)
    # =========================================================
    sec0 = doc.sections[0]
    _configure_margins(sec0, 1.25)
    sec0.different_first_page_header_footer = True
    _add_first_page_border(sec0)

    _add_para(doc, "A Project Report", size_pt=16, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after_pt=8)
    _add_para(doc, "ON", size_pt=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after_pt=12)
    _add_para(doc, f'"{PROJECT_TITLE}"', size_pt=16, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after_pt=18)

    _add_para(
        doc,
        f"Submitted in partial fulfillment of the requirement for the award of {DEGREE} "
        f"({SEMESTER}) for Session {SESSION}",
        size_pt=12,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_after_pt=18,
    )

    _add_para(doc, "Submitted by", size_pt=12, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after_pt=6)
    _add_para(doc, STUDENT_NAME, size_pt=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after_pt=4)
    _add_para(doc, f"B.Tech CSE (AI & ML) — {SEMESTER}", size_pt=12, align=WD_ALIGN_PARAGRAPH.CENTER, space_after_pt=4)
    _add_para(doc, f"(Registration No.: {REG_NO})", size_pt=12, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after_pt=18)

    _add_para(doc, "UNDER THE SUPERVISION OF", size_pt=12, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after_pt=6)
    _add_para(doc, SUPERVISOR_NAME, size_pt=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after_pt=4)
    _add_para(doc, SUPERVISOR_DESIG, size_pt=12, align=WD_ALIGN_PARAGRAPH.CENTER, space_after_pt=4)
    _add_para(doc, "Bahra University, Shimla Hills", size_pt=12, align=WD_ALIGN_PARAGRAPH.CENTER, space_after_pt=24)

    _add_para(doc, "Submitted To", size_pt=12, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after_pt=6)
    _add_para(
        doc,
        "School of Computer Science and Engineering\n"
        "Bahra University, Shimla (Waknaghat), Distt. Solan, Himachal Pradesh – India",
        size_pt=12,
        bold=True,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_after_pt=0,
    )

    # =========================================================
    # SECTION 1: FRONT MATTER (No borders, Roman numeral footer)
    # =========================================================
    sec1 = doc.add_section(WD_SECTION.NEW_PAGE)
    _configure_margins(sec1, 1.25)
    sec1.different_first_page_header_footer = False
    _add_page_number_footer(sec1, num_format="lowerRoman", start_at=2)

    # Certificate of Originality
    _add_chapter_title(doc, "CERTIFICATE OF ORIGINALITY")
    _add_para(
        doc,
        f'This is to certify that the work entitled "{PROJECT_TITLE}" submitted by '
        f"{STUDENT_NAME} having Registration No. {REG_NO} in partial fulfillment of the "
        f"requirement for the award of degree of {DEGREE}, Bahra University, Shimla Hills, "
        f"Solan (H.P.), has been carried out under the supervision of {SUPERVISOR_NAME}, "
        f"{SUPERVISOR_DESIG}. This work has not been submitted partially or fully to any "
        f"other University or Institute for the award of any other degree.",
    )
    _add_para(doc, "", space_after_pt=36)
    _add_para(
        doc,
        f"{HOD_NAME}\n{HOD_DESIG}\nSchool of Computer Science & Engineering\nBahra University, Shimla Hills",
        align=WD_ALIGN_PARAGRAPH.RIGHT,
        bold=True,
        space_after_pt=18,
    )
    _add_para(doc, "Date: _______________\nPlace: Waknaghat, Solan (H.P.)", align=WD_ALIGN_PARAGRAPH.LEFT)

    # Certificate by Supervisor
    doc.add_page_break()
    _add_chapter_title(doc, "CERTIFICATE BY SUPERVISOR")
    _add_para(
        doc,
        f'This is to certify that the work entitled "{PROJECT_TITLE}" submitted by '
        f"{STUDENT_NAME} having Registration No. {REG_NO} in partial fulfillment of the "
        f"requirement for the award of degree of {DEGREE}, Bahra University, Shimla Hills, "
        f"Solan (H.P.), has been carried out under my supervision. This work has not been "
        f"submitted partially or fully to any other University or Institute for the award of "
        f"this or any other degree.",
    )
    _add_para(doc, "", space_after_pt=24)
    _add_para(
        doc,
        f"Name of Supervisor: {SUPERVISOR_NAME}\n"
        f"Designation: {SUPERVISOR_DESIG}\n\n"
        f"Signature of Supervisor: _______________________\n"
        f"Date: _______________",
        align=WD_ALIGN_PARAGRAPH.LEFT,
        bold=True,
    )

    # Training Certificate
    doc.add_page_break()
    _add_chapter_title(doc, "TRAINING CERTIFICATE BY COMPANY / INSTITUTION")
    _add_para(
        doc,
        "This project was conceptualized, designed, implemented, and tested as an academic "
        "capstone software engineering project within the School of Computer Science & Engineering "
        "(AI & ML Specialization), Bahra University, Shimla Hills, under departmental supervision.",
    )

    # Acknowledgement
    doc.add_page_break()
    _add_chapter_title(doc, "ACKNOWLEDGEMENT")
    _add_para(
        doc,
        "First of all, I would like to thank the Almighty, who has always guided me to work on "
        "the right path of life. I acknowledge with a deep sense of gratitude and sincere "
        f"appreciation the valuable guidance and encouragement rendered to me by my project "
        f"supervisor, {SUPERVISOR_NAME} ({SUPERVISOR_DESIG}), for his proficient and enthusiastic "
        "guidance, useful suggestions, and continuous support throughout the development of MEMORA AI.",
    )
    _add_para(
        doc,
        f"I wish to extend my sincere gratitude to {HOD_NAME}, Head of the School of Computer "
        "Science & Engineering, and all faculty members of Bahra University for their guidance, "
        "encouragement, and constructive feedback which proved extremely helpful in completing this project.",
    )
    _add_para(
        doc,
        "My heartfelt gratitude and indebtedness goes to all teachers and peers who with their "
        "encouraging words and constructive criticism contributed significantly toward the "
        "successful completion of this work. Finally, I am immensely grateful to my parents and "
        "family for their unconditional support and motivation.",
    )
    _add_para(doc, "", space_after_pt=24)
    _add_para(
        doc,
        f"Name of the Student: {STUDENT_NAME}\nRegistration No.: {REG_NO}\nSignature: ___________________\nDate: _______________",
        align=WD_ALIGN_PARAGRAPH.RIGHT,
        bold=True,
    )

    # Abstract
    doc.add_page_break()
    _add_chapter_title(doc, "ABSTRACT")
    _add_para(
        doc,
        "In modern academic and professional environments, learners and researchers continuously "
        "accumulate unstructured knowledge across personal study notes and Portable Document Format "
        "(PDF) files. Locating precise answers, synthesizing core themes, and creating revision "
        "materials across fragmented files is both time-consuming and error-prone. MEMORA AI is "
        "an intelligent, local-first personal knowledge and document assistant engineered to "
        "centralize personal notes and PDF documents into a unified, searchable scholarly archive.",
    )
    _add_para(
        doc,
        "The application is built in Python 3.13 using Streamlit for an interactive Dark Academia "
        "web interface, SQLite for durable single-file relational persistence of notes and extracted "
        "document text, and PyPDF2 for automated page-by-page PDF parsing. To enable accurate "
        "passage retrieval, documents are segmented into overlapping word windows and indexed using "
        "Term Frequency–Inverse Document Frequency (TF-IDF) vectorization with cosine similarity "
        "ranking via scikit-learn.",
    )
    _add_para(
        doc,
        "MEMORA AI features a resilient hybrid AI architecture. By default, it runs completely "
        "offline using sentence-level TF-IDF extractive question answering, document-centroid "
        "summarization with redundancy filtering, automated fill-in-the-blank flashcards, and "
        "multiple-choice quiz generation. When configured with a Google Gemini or OpenAI API key, "
        "the system upgrades to Retrieval-Augmented Generation (RAG) for conversational answers, "
        "abstractive summaries, and an AI-generated 4-stage directed Study Roadmap graph. Automated "
        "unit tests verify database CRUD, chunking, retrieval, study tools, and analytics.",
    )

    # List of Figures & List of Tables
    doc.add_page_break()
    _add_chapter_title(doc, "LIST OF FIGURES")
    _add_table(
        doc,
        ["Figure No.", "Title of Figure", "Section"],
        [
            ["Figure 3.1", "Four-Layer Modular Architecture of MEMORA AI", "3.1"],
            ["Figure 3.2", "Hybrid TF-IDF & LLM Retrieval-Augmented Pipeline", "3.2"],
            ["Figure 3.3", "Entity-Relationship Schema for SQLite Storage", "3.4"],
            ["Figure 6.1", "Dark Academia Ask AI Interface with Highlighted Citations", "6.2"],
            ["Figure 6.2", "Interactive Flip-Card Study Deck & Mastery Tracker", "6.2"],
            ["Figure 6.3", "Knowledge Map Analytics & AI Graphed Study Roadmap", "6.2"],
        ],
    )

    _add_chapter_title(doc, "LIST OF TABLES")
    _add_table(
        doc,
        ["Table No.", "Title of Table", "Section"],
        [
            ["Table 1.1", "Comparison of Existing Tools vs. MEMORA AI", "1.2"],
            ["Table 1.2", "Technology Stack and Architectural Purpose", "1.5"],
            ["Table 2.1", "Hardware Specifications (Required vs. Used)", "2.3"],
            ["Table 2.2", "Software & Python Library Specifications Used", "2.4"],
            ["Table 2.3", "Functional Requirements Specification Matrix", "2.1"],
            ["Table 3.1", "SQLite Schema for Notes Table", "3.4"],
            ["Table 3.2", "SQLite Schema for Documents Table", "3.4"],
            ["Table 5.1", "Comprehensive Unit & Integration Test Matrix", "5.2"],
            ["Table 7.1", "Offline TF-IDF Mode vs. LLM API Mode Comparison", "7.2"],
        ],
    )

    # Index / Contents
    doc.add_page_break()
    _add_chapter_title(doc, "INDEX")
    _add_table(
        doc,
        ["Section / Chapter", "Title", "Description"],
        [
            ["Title Page", "Cover Page", "Formatted with border, no page number"],
            ["Certificates", "Originality, Supervisor & Training Certificates", "Roman Front Matter"],
            ["Acknowledgement & Abstract", "Acknowledgement and One-Page Abstract", "Roman Front Matter"],
            ["Lists", "List of Figures, List of Tables, Index", "Roman Front Matter"],
            ["Chapter 1", "Introduction", "Background, Problem, Objectives, Stack"],
            ["Chapter 2", "Requirement Analysis & Specification", "Hardware/Software Specs Used & Required"],
            ["Chapter 3", "System Design", "Architecture, Math Model, DB Schema, UI"],
            ["Chapter 4", "Coding & Implementation", "Module Walkthrough & Code Listings"],
            ["Chapter 5", "Testing", "Test Strategy, Cases, Unit Test Results"],
            ["Chapter 6", "Implementation & User Walkthrough", "Setup, Launch, All 6 UI Tabs"],
            ["Chapter 7", "Results and Conclusion", "Evaluation, Limitations, Conclusion"],
            ["Chapter 8", "Future Scope", "Vector DBs, OCR, Spaced Repetition"],
            ["Bibliography", "References", "30 Academic & Technical Citations"],
            ["Abbreviations", "List of Abbreviations", "35 Technical Acronyms"],
        ],
    )

    # =========================================================
    # SECTION 2: MAIN CHAPTERS (No borders, Hindu-Arabic footer starting at 1)
    # =========================================================
    sec2 = doc.add_section(WD_SECTION.NEW_PAGE)
    _configure_margins(sec2, 1.25)
    sec2.different_first_page_header_footer = False
    _add_page_number_footer(sec2, num_format="decimal", start_at=1)

    # ---------------------------------------------------------
    # CHAPTER 1: INTRODUCTION
    # ---------------------------------------------------------
    _add_chapter_title(doc, "CHAPTER 1: INTRODUCTION")
    _add_main_heading(doc, "1.1 Background of Personal Knowledge Management")
    _add_para(
        doc,
        "In contemporary higher education and software engineering, knowledge workers interact "
        "with an unprecedented volume of textual information. A typical undergraduate engineering "
        "student accumulates dozens of lecture slide decks, research articles in PDF format, lab "
        "manuals, and personal Markdown or plain-text notes every semester. While storing files "
        "on disk is trivial, retrieving specific insights across heterogeneous documents during exam "
        "preparation or project research remains a major cognitive bottleneck.",
    )
    _add_para(
        doc,
        "Traditional desktop search tools rely on exact filename matching or unranked substring "
        "lookups, which fail to identify conceptual relevance when terminology varies slightly. "
        "Conversely, cloud-based generative AI chatbots require users to repeatedly upload files, "
        "lack persistent local organization of personal notes, and fail completely without an "
        "active internet connection or paid API quota. MEMORA AI bridges this gap by unifying "
        "local relational storage, classical statistical retrieval, and optional generative AI.",
    )

    _add_main_heading(doc, "1.2 Problem Statement & Comparative Analysis")
    _add_para(
        doc,
        "Students need a lightweight, privacy-preserving workspace where personal notes and PDF "
        "documents live together, can be queried in natural language, and can be transformed into "
        "concise summaries, flashcards, quizzes, and visual learning roadmaps. Existing tools "
        "address only isolated parts of this workflow.",
    )
    _add_table(
        doc,
        ["Feature / Capability", "Standard Note Apps", "Cloud AI Chatbots", "MEMORA AI"],
        [
            ["Persistent Local Notes (SQLite)", "Yes", "No", "Yes"],
            ["PDF Text Extraction", "Limited", "Yes (Temporary)", "Yes (Persistent)"],
            ["Offline Question Answering", "Keyword Only", "No", "Yes (TF-IDF)"],
            ["Optional LLM RAG Mode", "Paid Add-on", "Yes (Cloud Only)", "Yes (Gemini / OpenAI)"],
            ["Flashcards & Quiz Generator", "No", "Manual Prompting", "Built-in Interactive"],
            ["Knowledge Map & AI Roadmap", "No", "No", "Yes (Altair + SVG)"],
        ],
    )

    _add_main_heading(doc, "1.3 Project Objectives")
    _add_bullet(doc, "Design and implement a persistent SQLite database schema for personal notes (with tags and pinning) and extracted PDF documents.")
    _add_bullet(doc, "Build a reliable PDF ingestion pipeline using PyPDF2 that preserves page boundaries and splits text into overlapping chunks.")
    _add_bullet(doc, "Implement TF-IDF vectorization and cosine similarity ranking to retrieve the top-K relevant passages for any user query.")
    _add_bullet(doc, "Develop a dual-mode AI engine that works 100% offline via extractive NLP and upgrades seamlessly to Google Gemini or OpenAI APIs.")
    _add_bullet(doc, "Create an atmospheric, responsive Dark Academia web interface in Streamlit featuring Q&A with highlighted citations, summarization, interactive flip-card study decks, quizzes, archive analytics, and an AI-only graphed study roadmap.")

    _add_main_heading(doc, "1.4 Scope of the Project")
    _add_para(
        doc,
        "The scope of MEMORA AI covers single-user local deployment on Windows, macOS, or Linux "
        "workstations. It supports plain-text/Markdown personal notes and text-based PDF files. "
        "Optical Character Recognition (OCR) for scanned image-only PDFs and multi-user cloud "
        "synchronization are intentionally scoped as future enhancements so the prototype remains "
        "fast, deterministic, and easy to deploy.",
    )

    _add_main_heading(doc, "1.5 Technology Stack")
    _add_table(
        doc,
        ["Technology", "Category", "Purpose in MEMORA AI"],
        [
            ["Python 3.13.1", "Language", "Core application logic and backend modules"],
            ["Streamlit 1.68.0", "Web Framework", "Interactive multi-tab Dark Academia UI"],
            ["PyPDF2 3.0.1", "Document Parser", "Page-by-page text extraction from PDFs"],
            ["SQLite 3", "Database", "Embedded persistent storage (memora.db)"],
            ["scikit-learn 1.9.1", "ML / NLP Library", "TfidfVectorizer and cosine_similarity"],
            ["Altair 6.3.0 & Pandas", "Visualization", "Topic charts, volume bars, similarity matrix"],
            ["Gemini / OpenAI REST", "External LLM API", "Generative QA, summaries, and Study Roadmap"],
        ],
    )

    # ---------------------------------------------------------
    # CHAPTER 2: REQUIREMENT ANALYSIS & SPECIFICATION
    # ---------------------------------------------------------
    doc.add_page_break()
    _add_chapter_title(doc, "CHAPTER 2: REQUIREMENT ANALYSIS & SPECIFICATION")
    _add_main_heading(doc, "2.1 Functional Requirements")
    _add_table(
        doc,
        ["ID", "Requirement", "Description", "Priority"],
        [
            ["FR-01", "Note CRUD & Pinning", "Create, read, search, filter by tags, pin, update, and delete notes in SQLite.", "High"],
            ["FR-02", "PDF Upload & Extraction", "Upload multiple PDFs, extract text via PyPDF2, and store page counts.", "High"],
            ["FR-03", "TF-IDF Retrieval", "Chunk text and retrieve top-K passages ranked by cosine similarity.", "High"],
            ["FR-04", "Hybrid AI Q&A", "Answer questions via Local TF-IDF or Gemini/OpenAI API with citations.", "High"],
            ["FR-05", "Summarization", "Generate Short, Medium, or Detailed summaries of notes, PDFs, or all items.", "High"],
            ["FR-06", "Flashcards & Quiz", "Generate interactive flip-cards with mastery tracking and graded MCQs.", "Medium"],
            ["FR-07", "Knowledge Map", "Visualize top concepts, word counts, similarity matrix, and AI roadmap.", "Medium"],
            ["FR-08", "Markdown Export", "Download notes, PDF text, summaries, Q&A transcripts, and flashcards.", "Medium"],
        ],
    )

    _add_main_heading(doc, "2.2 Non-Functional Requirements")
    _add_bullet(doc, "Fault Tolerance & Offline Fallback: If an external LLM API key is missing, invalid, rate-limited (HTTP 429/503), or times out, the system automatically falls back to Local TF-IDF mode without crashing.")
    _add_bullet(doc, "Performance & Latency: Local TF-IDF indexing and cosine similarity queries over personal archives execute in under 100 milliseconds.")
    _add_bullet(doc, "Data Privacy: All notes and extracted PDF contents remain stored locally in memora.db; data is only transmitted externally when the user explicitly enables an LLM API key.")
    _add_bullet(doc, "Usability & Accessibility: Clear Dark Academia visual hierarchy, high-contrast parchment typography (#ebe3d5 on #12100e), and one-click sample data loading.")

    _add_main_heading(doc, "2.3 Hardware Specifications (Required vs. Used)")
    _add_para(
        doc,
        "Because MEMORA AI relies on lightweight statistical vectorization (scikit-learn) and "
        "embedded SQLite rather than hosting multi-billion-parameter neural networks locally, "
        "its hardware footprint is minimal.",
    )
    _add_table(
        doc,
        ["Component", "Minimum Required", "Recommended", "Actual Specification Used"],
        [
            ["Processor (CPU)", "Dual-Core 1.8 GHz (x64)", "Quad-Core 2.4 GHz+", "64-bit x86_64 Multi-Core CPU"],
            ["Memory (RAM)", "4 GB", "8 GB or higher", "8 GB+ System RAM"],
            ["Storage Space", "300 MB free", "1 GB SSD", "Local SSD (project + .venv ~250 MB)"],
            ["Display", "1280 x 720 resolution", "1920 x 1080 (FHD)", "1920 x 1080 Modern Browser"],
            ["Network", "Optional (Offline OK)", "Broadband for LLM API", "Wi-Fi / Broadband for pip & Gemini API"],
        ],
    )

    _add_main_heading(doc, "2.4 Software & Dependency Specifications Used")
    _add_para(
        doc,
        "All Python dependencies are isolated inside a dedicated virtual environment (.venv) to "
        "ensure reproducible execution across development and demonstration machines.",
    )
    _add_table(
        doc,
        ["Software / Package", "Required Version", "Exact Version Used", "Purpose"],
        [
            ["Operating System", "Windows 10+ / Linux / macOS", "Windows (PowerShell 5.1)", "Host OS & runtime environment"],
            ["Python", ">= 3.10", "3.13.1", "Core interpreter"],
            ["streamlit", ">= 1.35.0", "1.68.0", "Web UI server & reactive widgets"],
            ["PyPDF2", ">= 3.0.0", "3.0.1", "PDF text extraction"],
            ["scikit-learn", ">= 1.4.0", "1.9.1", "TF-IDF & cosine similarity"],
            ["numpy", ">= 1.25.0", "2.5.5", "Numerical matrix operations"],
            ["pandas", "< 4, >= 1.5.3", "3.1.2", "Tabular analytics data frames"],
            ["altair", ">= 5.0.0", "6.3.0", "Declarative analytics charts"],
            ["python-docx", ">= 1.1.0", "1.2.0", "Automated Word report generation"],
        ],
    )

    _add_main_heading(doc, "2.5 Feasibility Study")
    _add_sub_heading(doc, "2.5.1 Technical Feasibility")
    _add_para(
        doc,
        "The project uses mature, battle-tested open-source Python libraries (SQLite in stdlib, "
        "PyPDF2, scikit-learn, Streamlit). External LLM integration uses Python's standard "
        "urllib.request and json modules, eliminating fragile third-party SDK version conflicts.",
    )
    _add_sub_heading(doc, "2.5.2 Economic Feasibility")
    _add_para(
        doc,
        "Every core dependency is free and open source under permissive licenses. The offline "
        "TF-IDF engine incurs zero recurring cost, and Google AI Studio provides a free tier "
        "for Gemini API experimentation.",
    )
    _add_sub_heading(doc, "2.5.3 Operational Feasibility")
    _add_para(
        doc,
        "Launching the application requires a single terminal command, and non-technical users "
        "can operate all six tabs through an intuitive browser interface.",
    )

    # ---------------------------------------------------------
    # CHAPTER 3: SYSTEM DESIGN
    # ---------------------------------------------------------
    doc.add_page_break()
    _add_chapter_title(doc, "CHAPTER 3: SYSTEM DESIGN")
    _add_main_heading(doc, "3.1 Architectural Design")
    _add_para(
        doc,
        "MEMORA AI is structured into four decoupled Python modules so that storage, document "
        "parsing, AI/retrieval algorithms, and presentation logic can be developed and tested "
        "independently:",
    )
    _add_bullet(doc, "Presentation Layer (app.py): Configures Streamlit page layout, Dark Academia theme (.streamlit/config.toml), base64 library background, sidebar controls, and the six interactive tabs.")
    _add_bullet(doc, "Intelligence Layer (ai_engine.py): Implements chunk indexing, TF-IDF retrieval, local extractive QA, centroid summarization, flashcards, quizzes, archive analytics, Gemini/OpenAI REST calls, and AI-only Study Roadmap generation.")
    _add_bullet(doc, "Document Processing Layer (pdf_utils.py): Extracts text from binary PDF streams using PyPDF2 and performs overlapping word chunking.")
    _add_bullet(doc, "Persistence Layer (db.py): Manages SQLite connections, automatic schema initialization/migration, and CRUD queries.")

    _add_main_heading(doc, "3.2 Data Flow & RAG Pipeline")
    _add_para(
        doc,
        "When a user submits a question in the Ask AI tab, the request traverses a five-stage "
        "Retrieval-Augmented Generation (RAG) pipeline: (1) Fetch all notes and PDFs via "
        "db.get_all_knowledge_items(); (2) Segment each item into 120-word overlapping chunks via "
        "pdf_utils.chunk_text(); (3) Vectorize the chunks and query with TfidfVectorizer and "
        "compute cosine similarity; (4) Select the top-K chunks with score > 0; and (5) Either "
        "synthesize an extractive answer locally (_answer_locally) or send the retrieved excerpts "
        "as grounded context to Gemini/OpenAI.",
    )

    _add_main_heading(doc, "3.3 Mathematical Formulation")
    _add_sub_heading(doc, "3.3.1 Term Frequency–Inverse Document Frequency (TF-IDF)")
    _add_para(
        doc,
        "For a term t in chunk d within a corpus of N chunks, TF-IDF assigns a weight equal to "
        "TF(t, d) * IDF(t), where TF(t, d) measures how frequently t appears in chunk d and "
        "IDF(t) = log((1 + N) / (1 + df(t))) + 1 penalizes common terms that appear across many "
        "chunks. Using unigrams and bigrams (ngram_range=(1, 2)) with English stop-word removal "
        "allows the retriever to match both single concepts and two-word technical phrases.",
    )
    _add_sub_heading(doc, "3.3.2 Cosine Similarity")
    _add_para(
        doc,
        "Given the TF-IDF vector q of the user query and vector c of a candidate chunk, cosine "
        "similarity computes cos(theta) = (q . c) / (||q|| * ||c||), yielding a normalized score "
        "between 0.0 and 1.0 that is independent of chunk length.",
    )
    _add_sub_heading(doc, "3.3.3 Centroid Extractive Summarization")
    _add_para(
        doc,
        "In summarize_text_local(), sentences are vectorized into matrix M, and the document "
        "centroid is computed as the mean vector across all rows. Each sentence is scored by its "
        "cosine similarity to the centroid (with a 1.1x boost for the opening sentence), and "
        "near-duplicate sentences exceeding 0.60 pairwise similarity are filtered out.",
    )

    _add_main_heading(doc, "3.4 Database Schema Design")
    _add_table(
        doc,
        ["Column (notes)", "SQLite Type", "Constraints & Purpose"],
        [
            ["id", "INTEGER", "PRIMARY KEY AUTOINCREMENT"],
            ["title", "TEXT", "NOT NULL — Note title"],
            ["content", "TEXT", "NOT NULL — Note body"],
            ["tags", "TEXT", "NOT NULL DEFAULT '' — Comma-separated tags"],
            ["pinned", "INTEGER", "NOT NULL DEFAULT 0 — Pin priority flag"],
            ["created_at", "TEXT", "NOT NULL — UTC creation timestamp"],
            ["updated_at", "TEXT", "NOT NULL — UTC modification timestamp"],
        ],
    )
    _add_table(
        doc,
        ["Column (documents)", "SQLite Type", "Constraints & Purpose"],
        [
            ["id", "INTEGER", "PRIMARY KEY AUTOINCREMENT"],
            ["filename", "TEXT", "NOT NULL — Uploaded PDF filename"],
            ["content", "TEXT", "NOT NULL — Extracted text with [Page N] tags"],
            ["page_count", "INTEGER", "NOT NULL DEFAULT 0 — Page count"],
            ["created_at", "TEXT", "NOT NULL — UTC upload timestamp"],
        ],
    )

    # ---------------------------------------------------------
    # CHAPTER 4: CODING & IMPLEMENTATION
    # ---------------------------------------------------------
    doc.add_page_break()
    _add_chapter_title(doc, "CHAPTER 4: CODING & IMPLEMENTATION")
    _add_main_heading(doc, "4.1 Database Layer Implementation (db.py)")
    _add_para(
        doc,
        "The persistence layer uses Python's contextlib.contextmanager so every SQLite connection "
        "is deterministically closed after queries complete, preventing file-lock issues on Windows.",
    )
    _add_code_block(
        doc,
        "Listing 4.1: Connection Helper and Schema Migration (db.py)",
        _read_snippet("db.py", 12, 62),
    )

    _add_main_heading(doc, "4.2 PDF Extraction & Chunking (pdf_utils.py)")
    _add_para(
        doc,
        "pdf_utils.py extracts clean text from uploaded PDFs while gracefully skipping empty or "
        "scanned pages, and splits long documents into overlapping 120-word chunks.",
    )
    _add_code_block(
        doc,
        "Listing 4.2: PDF Extraction and Overlapping Chunking (pdf_utils.py)",
        _read_snippet("pdf_utils.py", 1, 48),
    )

    _add_main_heading(doc, "4.3 TF-IDF Retrieval & Hybrid AI Engine (ai_engine.py)")
    _add_para(
        doc,
        "The AI engine handles TF-IDF indexing, cosine similarity ranking, Gemini retry/fallback "
        "across models (gemini-3.5-flash-lite and gemini-3.8-flash), and AI-only Study Roadmap "
        "JSON generation.",
    )
    _add_code_block(
        doc,
        "Listing 4.3: TF-IDF Chunk Retrieval (ai_engine.py)",
        _read_snippet("ai_engine.py", 35, 92),
    )
    _add_code_block(
        doc,
        "Listing 4.4: Gemini REST Client with Retry & Timeout Fallback (ai_engine.py)",
        _read_snippet("ai_engine.py", 270, 315),
    )

    _add_main_heading(doc, "4.4 Dark Academia UI & SVG Roadmap Renderer (app.py)")
    _add_para(
        doc,
        "app.py combines Streamlit's native theming (.streamlit/config.toml) with custom CSS, "
        "a base64-encoded candlelit library background (assets/bg_library.jpg), an interactive "
        "flip-card study deck, Altair analytics charts, and an inline SVG directed graph renderer.",
    )
    _add_code_block(
        doc,
        "Listing 4.5: Dark Academia Background Embedding (app.py)",
        _read_snippet("app.py", 44, 80),
    )

    # ---------------------------------------------------------
    # CHAPTER 5: TESTING
    # ---------------------------------------------------------
    doc.add_page_break()
    _add_chapter_title(doc, "CHAPTER 5: TESTING")
    _add_main_heading(doc, "5.1 Testing Methodology")
    _add_para(
        doc,
        "Verification was performed at three levels: (1) Syntax and bytecode compilation checks "
        "using py_compile; (2) Automated unit and integration testing using Python's unittest "
        "framework with isolated temporary SQLite databases; and (3) Live browser verification "
        "of the Streamlit server on localhost.",
    )

    _add_main_heading(doc, "5.2 Test Cases & Results")
    _add_table(
        doc,
        ["Test ID", "Test Method / Scenario", "Expected Outcome", "Observed Result"],
        [
            ["TC-01", "test_notes_crud", "Add, search, update, and delete note rows cleanly", "PASS"],
            ["TC-02", "test_documents_crud", "Store PDF text & page count, list, and delete", "PASS"],
            ["TC-03", "test_chunk_text", "250 words split into >= 3 overlapping chunks", "PASS"],
            ["TC-04", "test_tfidf_qa_and_summary_local", "TF-IDF ranks RAG note #1 and answers SQLite query", "PASS"],
            ["TC-05", "test_pins_tags_flashcards_quiz_analytics", "Pin ordering, tag filter, 3 flashcards, quiz, highlights, analytics", "PASS"],
            ["TC-06", "Syntax Check (py_compile)", "Zero syntax or indentation errors across all .py files", "PASS (Exit 0)"],
            ["TC-07", "Live Browser Smoke Test", "Load Sample Notes updates metric 0->2; Ask AI answers TF-IDF", "PASS"],
        ],
    )

    _add_main_heading(doc, "5.3 Automated Test Suite Listing")
    _add_code_block(
        doc,
        "Listing 5.1: Unit Test Suite (tests/test_core.py)",
        _read_snippet("tests/test_core.py", 1, 120),
    )

    # ---------------------------------------------------------
    # CHAPTER 6: IMPLEMENTATION & USER WALKTHROUGH
    # ---------------------------------------------------------
    doc.add_page_break()
    _add_chapter_title(doc, "CHAPTER 6: IMPLEMENTATION & USER WALKTHROUGH")
    _add_main_heading(doc, "6.1 Installation and Execution")
    _add_para(
        doc,
        "To run MEMORA AI locally, navigate to the project directory, activate or invoke the "
        "project virtual environment, and start the Streamlit server:",
    )
    _add_code_block(
        doc,
        "Listing 6.1: PowerShell Launch Commands",
        "cd C:\\Users\\ayush\\.gemini\\antigravity\\scratch\\memora-ai\n"
        ".\\.venv\\Scripts\\python.exe -m streamlit run app.py\n"
        "# Run automated tests:\n"
        ".\\.venv\\Scripts\\python.exe -m unittest discover -s tests -v",
    )

    _add_main_heading(doc, "6.2 Walkthrough of Application Modules")
    _add_sub_heading(doc, "6.2.1 Sidebar Control Panel")
    _add_para(
        doc,
        "The frosted Dark Academia sidebar displays real-time Note and PDF counts, an Answer & "
        "Summary Mode selector (Local TF-IDF, Gemini API, OpenAI API), a password-masked API key "
        "input with a one-click Test API Connection button, a Top-K passage slider (2 to 8), and "
        "a Load Sample Notes button for instant demonstrations.",
    )
    _add_sub_heading(doc, "6.2.2 Ask AI Tab")
    _add_para(
        doc,
        "Users can click one-click Quick Inquiry Prompts or type custom questions into the chat "
        "input. Each assistant response displays the mode used, any API fallback notice, an "
        "expandable source list with cosine-similarity progress bars, highlighted query keywords, "
        "and a one-click Export Q&A (.md) download button.",
    )
    _add_sub_heading(doc, "6.2.3 Notes & PDFs Tabs")
    _add_para(
        doc,
        "The Notes tab provides a creation form, live keyword search, clickable tag filter pills, "
        "inline editing, pinning/unpinning, deletion, and Markdown export. The PDFs tab supports "
        "multi-file upload, PyPDF2 text extraction, truncated text previews, and text export.",
    )
    _add_sub_heading(doc, "6.2.4 Summarize, Flashcards & Quiz, and Knowledge Map Tabs")
    _add_para(
        doc,
        "The Summarize tab creates Short, Medium, or Detailed summaries with Markdown export. "
        "The Flashcards & Quiz tab features an interactive single-card flip deck (Previous, Flip "
        "Card, Mark Mastered, Next) and auto-graded MCQs. The Knowledge Map tab renders an "
        "AI-only SVG Study Roadmap alongside Altair charts for top concepts, document word counts, "
        "and pairwise cosine similarity.",
    )

    # ---------------------------------------------------------
    # CHAPTER 7: RESULTS AND CONCLUSION
    # ---------------------------------------------------------
    doc.add_page_break()
    _add_chapter_title(doc, "CHAPTER 7: RESULTS AND CONCLUSION")
    _add_main_heading(doc, "7.1 Performance & Qualitative Evaluation")
    _add_table(
        doc,
        ["Dimension", "Local TF-IDF Mode (Offline)", "LLM API Mode (Gemini / OpenAI)"],
        [
            ["Internet / API Key", "Not required (100% offline)", "Required"],
            ["Response Style", "Extractive quotes & structured bullets", "Conversational, synthesized answers"],
            ["Summarization", "Topic keywords + centroid sentences", "Abstractive bullet-point summaries"],
            ["Study Roadmap Graph", "Disabled (strictly AI-only)", "Enabled (4-stage SVG directed graph)"],
            ["Reliability", "Deterministic, zero external failure", "Automatic fallback to TF-IDF on error"],
        ],
    )

    _add_main_heading(doc, "7.2 Conclusion")
    _add_para(
        doc,
        "MEMORA AI successfully fulfills all objectives of a modern, student-friendly personal "
        "knowledge assistant. By pairing SQLite persistence and PyPDF2 ingestion with TF-IDF "
        "retrieval, interactive Dark Academia study tools, and resilient Gemini/OpenAI integration, "
        "the system demonstrates practical AI engineering that remains dependable even in offline "
        "demonstration environments.",
    )

    # ---------------------------------------------------------
    # CHAPTER 8: FUTURE SCOPE
    # ---------------------------------------------------------
    doc.add_page_break()
    _add_chapter_title(doc, "CHAPTER 8: FUTURE SCOPE")
    _add_bullet(doc, "Dense Semantic Vector Search: Replacing or augmenting TF-IDF with sentence-transformer embeddings and FAISS for synonym-aware semantic retrieval.")
    _add_bullet(doc, "OCR Pipeline for Scanned PDFs: Integrating Tesseract OCR and pdf2image to extract text from handwritten or scanned lecture handouts.")
    _add_bullet(doc, "Spaced Repetition Engine: Persisting flashcard mastery history in SQLite using the SM-2 algorithm to schedule optimal review intervals.")
    _add_bullet(doc, "Local Open-Weight LLM Support: Adding optional Ollama integration for fully offline generative answers without cloud APIs.")
    _add_bullet(doc, "Multi-User Accounts & Cloud Sync: Adding authentication and encrypted synchronization across desktop and mobile devices.")

    # ---------------------------------------------------------
    # BIBLIOGRAPHY (30 references)
    # ---------------------------------------------------------
    doc.add_page_break()
    _add_chapter_title(doc, "BIBLIOGRAPHY")
    bib_entries = [
        "[1] G. Salton and C. Buckley, 'Term-weighting approaches in automatic text retrieval,' Information Processing & Management, vol. 24, no. 5, pp. 513–523, 1988.",
        "[2] C. D. Manning, P. Raghavan, and H. Schütze, Introduction to Information Retrieval, Cambridge University Press, 2008.",
        "[3] F. Pedregosa et al., 'Scikit-learn: Machine Learning in Python,' Journal of Machine Learning Research, vol. 12, pp. 2825–2830, 2011.",
        "[4] Streamlit Inc., 'Streamlit Documentation,' https://docs.streamlit.io, 2025.",
        "[5] PyPDF2 Contributors, 'PyPDF2 Documentation,' https://pypdf2.readthedocs.io, 2024.",
        "[6] SQLite Consortium, 'SQLite Documentation,' https://www.sqlite.org/docs.html, 2025.",
        "[7] Python Software Foundation, 'Python 3.13 Documentation,' https://docs.python.org/3/, 2025.",
        "[8] Google DeepMind, 'Gemini API Developer Documentation,' https://ai.google.dev/docs, 2026.",
        "[9] OpenAI, 'OpenAI Platform API Reference,' https://platform.openai.com/docs, 2025.",
        "[10] P. Lewis et al., 'Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks,' NeurIPS, 2020.",
        "[11] R. Mihalcea and P. Tarau, 'TextRank: Bringing Order into Text,' EMNLP, 2004.",
        "[12] K. Sparck Jones, 'A statistical interpretation of term specificity and its application in retrieval,' Journal of Documentation, 1972.",
        "[13] J. VanderPlas et al., 'Altair: Interactive Statistical Visualizations for Python,' JOSS, 2018.",
        "[14] W. McKinney, 'Data Structures for Statistical Computing in Python,' SciPy, 2010.",
        "[15] C. R. Harris et al., 'Array programming with NumPy,' Nature, vol. 585, pp. 357–362, 2020.",
        "[16] P. Virtanen et al., 'SciPy 1.0: Fundamental Algorithms for Scientific Computing in Python,' Nature Methods, 2020.",
        "[17] A. Vaswani et al., 'Attention Is All You Need,' NeurIPS, 2017.",
        "[18] D. Jurafsky and J. H. Martin, Speech and Language Processing, 3rd ed., 2024.",
        "[19] S. Bird, E. Klein, and E. Loper, Natural Language Processing with Python, O'Reilly Media, 2009.",
        "[20] I. Sommerville, Software Engineering, 10th ed., Pearson, 2016.",
        "[21] R. S. Pressman, Software Engineering: A Practitioner's Approach, 8th ed., McGraw-Hill, 2014.",
        "[22] A. Silberschatz, H. F. Korth, and S. Sudarshan, Database System Concepts, 7th ed., McGraw-Hill, 2019.",
        "[23] H. P. Luhn, 'The Automatic Creation of Literature Abstracts,' IBM Journal of Research and Development, 1958.",
        "[24] G. Erkan and D. R. Radev, 'LexRank: Graph-based Lexical Centrality as Salience in Text Summarization,' JAIR, 2004.",
        "[25] J. Carbonell and J. Goldstein, 'The Use of MMR, Diversity-Based Reranking for Reordering Documents and Producing Summaries,' SIGIR, 1998.",
        "[26] M. Fowler, Patterns of Enterprise Application Architecture, Addison-Wesley, 2002.",
        "[27] R. C. Martin, Clean Code: A Handbook of Agile Software Craftsmanship, Prentice Hall, 2008.",
        "[28] K. Beck, Test-Driven Development: By Example, Addison-Wesley, 2002.",
        "[29] W3C, 'Scalable Vector Graphics (SVG) 2 Specification,' https://www.w3.org/TR/SVG2/, 2024.",
        "[30] WHATWG, 'HTML Living Standard & CSS3 Styling,' https://html.spec.whatwg.org/, 2025.",
    ]
    for entry in bib_entries:
        _add_para(doc, entry, space_after_pt=6)

    # ---------------------------------------------------------
    # LIST OF ABBREVIATIONS (35 entries)
    # ---------------------------------------------------------
    doc.add_page_break()
    _add_chapter_title(doc, "LIST OF ABBREVIATIONS")
    abbr_rows = [
        ["AI", "Artificial Intelligence"],
        ["API", "Application Programming Interface"],
        ["CLI", "Command Line Interface"],
        ["CRUD", "Create, Read, Update, and Delete"],
        ["CSE", "Computer Science and Engineering"],
        ["CSS", "Cascading Style Sheets"],
        ["CSV", "Comma-Separated Values"],
        ["DB", "Database"],
        ["DFD", "Data Flow Diagram"],
        ["GUI", "Graphical User Interface"],
        ["HTML", "HyperText Markup Language"],
        ["HTTP", "HyperText Transfer Protocol"],
        ["HTTPS", "HyperText Transfer Protocol Secure"],
        ["IDE", "Integrated Development Environment"],
        ["IDF", "Inverse Document Frequency"],
        ["IR", "Information Retrieval"],
        ["JSON", "JavaScript Object Notation"],
        ["LLM", "Large Language Model"],
        ["MCQ", "Multiple-Choice Question"],
        ["ML", "Machine Learning"],
        ["NLP", "Natural Language Processing"],
        ["OCR", "Optical Character Recognition"],
        ["OOP", "Object-Oriented Programming"],
        ["OS", "Operating System"],
        ["PDF", "Portable Document Format"],
        ["PKM", "Personal Knowledge Management"],
        ["QA", "Question Answering"],
        ["RAG", "Retrieval-Augmented Generation"],
        ["RAM", "Random Access Memory"],
        ["REST", "Representational State Transfer"],
        ["SQL", "Structured Query Language"],
        ["SVG", "Scalable Vector Graphics"],
        ["TF-IDF", "Term Frequency–Inverse Document Frequency"],
        ["UI", "User Interface"],
        ["URL", "Uniform Resource Locator"],
        ["UTC", "Coordinated Universal Time"],
    ]
    _add_table(doc, ["Abbreviation", "Full Form"], abbr_rows)

    doc.save(str(OUTPUT_PATH))
    print(f"Saved report to: {OUTPUT_PATH}")


if __name__ == "__main__":
    build_report()
