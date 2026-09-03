"""Safe, local PDF generation for user-facing Veyro content."""

from __future__ import annotations

from html import escape
from pathlib import Path
import os
import re
import uuid

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import ListFlowable, ListItem, PageBreak, Paragraph, Preformatted, SimpleDocTemplate, Spacer
from werkzeug.utils import secure_filename

MAX_PDF_SOURCE_CHARS = 30_000
MAX_PDF_BYTES = 5 * 1024 * 1024
PDF_MIME_TYPE = "application/pdf"
_PDF_FONT_NAME = "VeyroUnicode"
_CONVERSATIONAL_TITLE_PREFIX = re.compile(
    r"^(?:haan\s*,?\s*bilkul|sure|certainly|here(?:'s|\s+is)|"
    r"main\b.*(?:bana|kar|de)|let\s+me)\b",
    re.IGNORECASE,
)


class PDFGenerationError(ValueError):
    """A safe, user-facing PDF generation failure."""

    def __init__(self, code, message, status=400):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


def detect_pdf_intent(message):
    """Recognise actionable export requests while leaving PDF questions alone."""
    text = " ".join(str(message or "").casefold().split())
    patterns = (
        # English requests in either natural word order.
        r"\b(?:make|create|export|save|convert|turn|generate)\b.*\b(?:as|into|to|of)?\s*pdf\b",
        r"\bpdf\b.*\b(?:make|create|export|save|convert|turn|generate)\b",
        # Roman Hindi / Hinglish.  Keep an action requirement so questions
        # such as "PDF kya hota hai?" remain ordinary assistant requests.
        r"\bpdf\b.*\b(?:bana\s*do|banado|bana|me\s*do|mein\s*do|create\s*karo|convert\s*karo|export\s*karo|save\s*karo|do)\b",
        r"\b(?:is|this|that|ye|yah|answer|reply|response|solution|notes|content|text)\b.*\bpdf\b.*\b(?:bana\s*do|banado|bana|create|convert|export|save|do)\b",
    )
    return bool(text) and any(re.search(pattern, text) for pattern in patterns)


def pdf_request_uses_previous_answer(message):
    """True when an export request refers to prior visible chat content."""
    text = " ".join(str(message or "").casefold().split())
    return bool(re.search(
        r"\b(?:is|this|that|ye|yah|previous|last)\s+(?:answer|reply|response|solution|notes|content|text)\b"
        r"|\b(?:make|export|save)\s+this\s+(?:as\s+)?pdf\b",
        text,
    ))


def inline_pdf_content(message):
    """Return explicitly supplied content after a colon, never inferred history."""
    text = str(message or "").strip()
    if ":" not in text:
        return None
    candidate = text.rsplit(":", 1)[1].strip()
    return candidate or None


def _unicode_font_path():
    configured = os.getenv("VEYRO_PDF_FONT_PATH")
    candidates = [configured] if configured else []
    candidates.extend((r"C:\\Windows\\Fonts\\Mangal.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
    return next((path for path in candidates if path and Path(path).is_file()), None)


def _font_name():
    if _PDF_FONT_NAME in pdfmetrics.getRegisteredFontNames():
        return _PDF_FONT_NAME
    font_path = _unicode_font_path()
    if not font_path:
        return "Helvetica"
    try:
        pdfmetrics.registerFont(TTFont(_PDF_FONT_NAME, font_path))
        return _PDF_FONT_NAME
    except Exception:
        return "Helvetica"


def _inline_markup(text):
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escape(str(text or "")))


def _styles():
    base = getSampleStyleSheet()
    font_name = _font_name()
    return {
        "title": ParagraphStyle("VeyroPdfTitle", parent=base["Title"], fontName=font_name, fontSize=20, leading=25, spaceAfter=12, textColor=colors.HexColor("#1f2937")),
        "h1": ParagraphStyle("VeyroPdfH1", parent=base["Heading1"], fontName=font_name, fontSize=15, leading=20, spaceBefore=12, spaceAfter=7, textColor=colors.HexColor("#1f2937")),
        "h2": ParagraphStyle("VeyroPdfH2", parent=base["Heading2"], fontName=font_name, fontSize=12, leading=16, spaceBefore=10, spaceAfter=5, textColor=colors.HexColor("#374151")),
        "body": ParagraphStyle("VeyroPdfBody", parent=base["BodyText"], fontName=font_name, fontSize=10.5, leading=15, spaceAfter=7, wordWrap="CJK"),
        "note": ParagraphStyle("VeyroPdfNote", parent=base["BodyText"], fontName=font_name, fontSize=10.5, leading=15, leftIndent=10, borderColor=colors.HexColor("#93c5fd"), borderWidth=1, borderPadding=6, spaceAfter=8, wordWrap="CJK"),
        "code": ParagraphStyle("VeyroPdfCode", parent=base["Code"], fontName="Courier", fontSize=8.5, leading=11, leftIndent=8, rightIndent=8, spaceAfter=8, backColor=colors.HexColor("#f3f4f6")),
    }


def _markdown_story(content, title):
    styles = _styles()
    story = [Paragraph(_inline_markup(title), styles["title"])]
    normalized_title = _clean_document_title(title).casefold()
    title_heading_skipped = False
    lines = str(content).replace("\r\n", "\n").replace("\r", "\n").split("\n")
    index, paragraph = 0, []

    def flush_paragraph():
        if paragraph:
            story.append(Paragraph("<br/>".join(_inline_markup(line) for line in paragraph), styles["body"]))
            paragraph.clear()

    while index < len(lines):
        line, stripped = lines[index], lines[index].strip()
        if stripped == "```":
            flush_paragraph()
            index += 1
            code_lines = []
            while index < len(lines) and lines[index].strip() != "```":
                code_lines.append(lines[index])
                index += 1
            story.append(Preformatted(escape("\n".join(code_lines)), styles["code"]))
        elif stripped == "\f":
            flush_paragraph()
            story.append(PageBreak())
        elif not stripped:
            flush_paragraph()
            story.append(Spacer(1, 3))
        elif heading := re.match(r"^(#{1,3})\s+(.+)$", stripped):
            flush_paragraph()
            level, heading_text = heading.groups()
            if (
                not title_heading_skipped
                and _clean_document_title(heading_text).casefold() == normalized_title
            ):
                title_heading_skipped = True
                index += 1
                continue
            story.append(Paragraph(_inline_markup(heading_text), styles["h1" if len(level) == 1 else "h2"]))
        elif stripped.startswith(">"):
            flush_paragraph()
            story.append(Paragraph(_inline_markup(stripped.lstrip(">").strip()), styles["note"]))
        elif re.match(r"^(?:[-*+]\s+|\d+[.)]\s+)", stripped):
            flush_paragraph()
            ordered, items = bool(re.match(r"^\d+[.)]\s+", stripped)), []
            while index < len(lines):
                item_match = re.match(r"^(?:\d+[.)]|[-*+])\s+(.+)$", lines[index].strip())
                if not item_match:
                    break
                items.append(ListItem(Paragraph(_inline_markup(item_match.group(1)), styles["body"])))
                index += 1
            story.append(ListFlowable(items, bulletType="1" if ordered else "bullet", leftIndent=18, spaceAfter=7))
            continue
        else:
            paragraph.append(line)
        index += 1
    flush_paragraph()
    return story


def _page_number(canvas, document):
    canvas.saveState()
    canvas.setFont(_font_name(), 8)
    canvas.setFillColor(colors.HexColor("#6b7280"))
    canvas.drawCentredString(A4[0] / 2, 10 * mm, f"Veyro • Page {document.page}")
    canvas.restoreState()


def _safe_display_name(title):
    safe_title = secure_filename(str(title or "Veyro Notes")).replace("_", " ").strip(" .")
    return f"{(safe_title or 'Veyro Notes')[:80]}.pdf"


def _clean_document_title(value):
    """Return a short semantic heading, never an assistant conversational lead-in."""
    title = re.sub(r"^\s*#{1,3}\s+", "", str(value or "").strip())
    title = re.sub(r"^\s*\*\*(.+?)\*\*\s*$", r"\1", title)
    title = " ".join(title.split()).strip(" \t-–—:;,.!?")
    if not title or _CONVERSATIONAL_TITLE_PREFIX.match(title):
        return ""
    return title[:80].rstrip()


def _document_title(content):
    lines = str(content or "").splitlines()
    # A structured Markdown heading is the strongest title signal, even when
    # a model incorrectly puts conversational prose before the document.
    for line in lines:
        heading = re.match(r"^\s*#{1,3}\s+(.+)$", line)
        if heading and (title := _clean_document_title(heading.group(1))):
            return title
    # Plain-text document exports often use an unmarked title line. Only take
    # a concise, non-sentence line so body prose cannot become a page heading.
    for line in lines:
        candidate = _clean_document_title(line)
        if candidate and len(candidate) <= 80 and not re.search(r"[.!?]$", line.strip()):
            return candidate
    return "Veyro Document"


def create_pdf(storage_root, user_id, content, title=None):
    """Create a bounded, server-named PDF and return safe storage metadata."""
    source = str(content or "").strip()
    if not source:
        raise PDFGenerationError("pdf_content_missing", "There is no content available to put in a PDF.")
    if len(source) > MAX_PDF_SOURCE_CHARS:
        raise PDFGenerationError("pdf_content_too_large", "This content is too long to export as one PDF.")

    document_title = _clean_document_title(title) or _document_title(source)
    display_name = _safe_display_name(document_title)
    file_id = uuid.uuid4().hex
    storage_key = f"u{int(user_id)}/{file_id}.pdf"
    root = Path(storage_root).resolve()
    target = (root / storage_key).resolve()
    if root not in target.parents:
        raise PDFGenerationError("pdf_storage_error", "The PDF could not be stored safely.", 500)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary_target = target.with_suffix(".part")
    try:
        document = SimpleDocTemplate(str(temporary_target), pagesize=A4, rightMargin=18 * mm, leftMargin=18 * mm, topMargin=18 * mm, bottomMargin=18 * mm, title=document_title)
        document.build(_markdown_story(source, document_title), onFirstPage=_page_number, onLaterPages=_page_number)
        if not temporary_target.is_file() or temporary_target.stat().st_size > MAX_PDF_BYTES:
            raise PDFGenerationError("pdf_output_too_large", "The generated PDF is too large to save safely.")
        if not temporary_target.read_bytes().startswith(b"%PDF-"):
            raise PDFGenerationError("pdf_generation_failed", "The PDF could not be generated.", 500)
        temporary_target.replace(target)
    except PDFGenerationError:
        temporary_target.unlink(missing_ok=True)
        raise
    except Exception as error:
        temporary_target.unlink(missing_ok=True)
        raise PDFGenerationError("pdf_generation_failed", "The PDF could not be generated. Please try again.", 500) from error

    return {"file_id": file_id, "display_name": display_name, "mime_type": PDF_MIME_TYPE, "storage_key": storage_key, "size": target.stat().st_size}


def resolve_generated_pdf(storage_root, storage_key):
    root = Path(storage_root).resolve()
    target = (root / str(storage_key)).resolve()
    if root not in target.parents or target.suffix.lower() != ".pdf":
        return None
    return target if target.is_file() else None
