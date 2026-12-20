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
from reportlab.platypus import ListFlowable, ListItem, PageBreak, Paragraph, Preformatted, SimpleDocTemplate, Spacer, Table, TableStyle, Image as PDFImage
from reportlab.graphics.shapes import Drawing, Rect, Line, Circle
from reportlab.graphics.charts.piecharts import Pie
from pypdf import PdfReader
import json
import io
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
    if re.search(r"\b(?:do not|don't|no|without)\s+(?:make\s+|create\s+|generate\s+)?(?:a\s+)?pdf\b", text):
        return False
    patterns = (
        # English requests in either natural word order.
        r"\b(?:make|create|export|save|convert|turn|generate)\b.*\b(?:as|into|to|of)?\s*pdf\b",
        r"\bpdf\b.*\b(?:make|create|export|save|convert|turn|generate)\b",
        # Roman Hindi / Hinglish.  Keep an action requirement so questions
        # such as "PDF kya hota hai?" remain ordinary assistant requests.
        r"\bpdf\b.*\b(?:bana\s*do|banado|bana|me\s*do|mein\s*do|create\s*karo|convert\s*karo|export\s*karo|save\s*karo|do)\b",
        r"\b(?:is|this|that|ye|yah|answer|reply|response|solution|notes|content|text)\b.*\bpdf\b.*\b(?:bana\s*do|banado|bana|create|convert|export|save|do)\b",
        r"(?:pdf|पीडीएफ|पी\.डी\.एफ).*(?:बनाओ|बनाएं|बनाएँ|बना|दीजिए|निर्यात|में दो)",
        r"(?:बनाओ|बनाएं|बनाएँ|बना|निर्यात).*(?:pdf|पीडीएफ)",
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
    candidate = text.split(":", 1)[1].strip()
    return candidate or None


def _unicode_font_path():
    configured = os.getenv("VEYRO_PDF_FONT_PATH")
    candidates = [configured] if configured else []
    candidates.extend((r"C:\Windows\Fonts\Mangal.ttf", "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
    return next((path for path in candidates if path and Path(path).is_file()), None)


def _font_name():
    if _PDF_FONT_NAME in pdfmetrics.getRegisteredFontNames():
        return _PDF_FONT_NAME
    font_path = _unicode_font_path()
    if not font_path:
        return "Helvetica"
    try:
        pdfmetrics.registerFont(TTFont(_PDF_FONT_NAME, font_path, shapable=True))
        pdfmetrics.registerFontFamily(_PDF_FONT_NAME, normal=_PDF_FONT_NAME, bold=_PDF_FONT_NAME, italic=_PDF_FONT_NAME, boldItalic=_PDF_FONT_NAME)
        return _PDF_FONT_NAME
    except Exception:
        return "Helvetica"


def _inline_markup(text):
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escape(str(text or "")))


def _styles():
    base = getSampleStyleSheet()
    font_name = _font_name()
    for style in base.byName.values():
        style.shaping = 1
    return {
        "title": ParagraphStyle("VeyroPdfTitle", parent=base["Title"], fontName=font_name, fontSize=20, leading=25, spaceAfter=12, textColor=colors.HexColor("#1f2937")),
        "h1": ParagraphStyle("VeyroPdfH1", parent=base["Heading1"], fontName=font_name, fontSize=15, leading=20, spaceBefore=12, spaceAfter=7, textColor=colors.HexColor("#1f2937")),
        "h2": ParagraphStyle("VeyroPdfH2", parent=base["Heading2"], fontName=font_name, fontSize=12, leading=16, spaceBefore=10, spaceAfter=5, textColor=colors.HexColor("#374151")),
        "body": ParagraphStyle("VeyroPdfBody", parent=base["BodyText"], fontName=font_name, fontSize=10.5, leading=16, spaceAfter=7, splitLongWords=True),
        "note": ParagraphStyle("VeyroPdfNote", parent=base["BodyText"], fontName=font_name, fontSize=10.5, leading=15, leftIndent=10, borderColor=colors.HexColor("#93c5fd"), borderWidth=1, borderPadding=6, spaceAfter=8, wordWrap="CJK"),
        "code": ParagraphStyle("VeyroPdfCode", parent=base["Code"], fontName="Courier", fontSize=8.5, leading=11, leftIndent=8, rightIndent=8, spaceAfter=8, backColor=colors.HexColor("#f3f4f6")),
    }


def _pdf_table(rows, styles):
    if not rows or not 1 <= len(rows[0]) <= 12 or len(rows) > 101:
        raise PDFGenerationError('pdf_table_invalid', 'The PDF table exceeds the supported size.')
    count = len(rows[0])
    if any(len(row) != count for row in rows):
        raise PDFGenerationError('pdf_table_invalid', 'The PDF table has inconsistent columns.')
    cells = [[Paragraph(_inline_markup(str(cell)), styles['body']) for cell in row] for row in rows]
    table = Table(cells, colWidths=[(A4[0] - 36 * mm) / count] * count, repeatRows=1, hAlign='LEFT')
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#edf1f5')),
        ('GRID', (0, 0), (-1, -1), .4, colors.HexColor('#ccd4dd')),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 7), ('RIGHTPADDING', (0, 0), (-1, -1), 7),
        ('TOPPADDING', (0, 0), (-1, -1), 6), ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    return table


def _component_story(value, styles, media):
    """Render canonical components with trusted drawing primitives, never HTML/code."""
    from services.structured_responses import validate_response_components, _fenced_parts
    fence = '```veyro\n' + json.dumps(value, ensure_ascii=False) + '\n```'
    clean = validate_response_components(fence, evidence_text=json.dumps(value), images=tuple(media))
    parts = list(_fenced_parts(clean))
    if not parts or parts[0][2] is None:
        return [Paragraph('This component could not be exported.', styles['body'])]
    value = json.loads(parts[0][2])
    kind = value.get('type')
    result = []
    if value.get('title'):
        result.append(Paragraph(_inline_markup(value['title']), styles['h2']))
    if kind == 'table':
        result.append(_pdf_table([value['columns'], *value['rows']], styles))
    elif kind == 'chart':
        series = value['series']
        width, height = 450, 180
        drawing = Drawing(width, height + 20)
        numbers = [n for item in series for n in item['values']]
        low, high = min(0, *numbers), max(0, *numbers)
        scale = lambda n: 20 + (n - low) * (height - 25) / (high - low or 1)
        step = width / len(value['labels'])
        palette = [colors.HexColor(c) for c in ['#304e70', '#168779', '#c36727', '#5779b5']]
        drawing.add(Line(0, scale(0), width, scale(0), strokeColor=colors.grey))
        for s, item in enumerate(series if value['chart_type'] not in ('pie', 'doughnut') else []):
            for i, number in enumerate(item['values']):
                x, y = (i + .5) * step, scale(number)
                if value['chart_type'] in ('line', 'scatter'):
                    drawing.add(Circle(x, y, 3, fillColor=palette[s], strokeColor=None))
                    if i and value['chart_type'] == 'line':
                        drawing.add(Line(x-step, scale(item['values'][i-1]), x, y, strokeColor=palette[s]))
                else:
                    bar = step * .8 / len(series)
                    drawing.add(Rect(i*step + s*bar, min(y, scale(0)), bar-1, max(1, abs(y-scale(0))), fillColor=palette[s], strokeColor=None))
        if value['chart_type'] in ('pie', 'doughnut'):
            drawing = Drawing(width, height+20)
            pie = Pie(); pie.x = 130; pie.y = 10; pie.width = 180; pie.height = 180
            pie.data = series[0]['values']; pie.labels = [str(i+1) for i in range(len(pie.data))]
            drawing.add(pie)
            if value['chart_type'] == 'doughnut': drawing.add(Circle(220,100,48,fillColor=colors.white,strokeColor=None))
        result.append(drawing)
        result.append(_pdf_table([['Label', *[s['name'] or 'Value' for s in series]], *[[label, *[str(s['values'][i]) for s in series]] for i, label in enumerate(value['labels'])]], styles))
    elif kind == 'diagram':
        labels = {node['id']: node['label'] for node in value['nodes']}
        drawing = Drawing(450, 90)
        count = min(5,len(labels)); size = 450/max(1,count)
        for i in range(count):
            drawing.add(Rect(i*size+2,25,size-18,45,fillColor=colors.HexColor('#edf1f5'),strokeColor=colors.grey))
            from reportlab.graphics.shapes import String
            drawing.add(String(i*size+size/2-6,42,str(i+1),fontSize=14,textAnchor='middle'))
            if i < count-1: drawing.add(Line((i+1)*size-15,46,(i+1)*size+2,46,strokeColor=colors.grey))
        result.append(drawing)
        result.extend(Paragraph(_inline_markup(f'{i+1}. {label}'), styles['body']) for i,label in enumerate(labels.values()))
        result.extend(Paragraph(_inline_markup(f"{labels[e['from']]} → {labels[e['to']]}" + (f" ({e['label']})" if e.get('label') else '')), styles['note']) for e in value['edges'])
    elif kind == 'visual' and value.get('kind') == 'image':
        data = media.get(value.get('attachment_id'))
        if data:
            picture = PDFImage(io.BytesIO(data))
            ratio = min(450/picture.imageWidth, 300/picture.imageHeight, 1)
            picture.drawWidth, picture.drawHeight = picture.imageWidth*ratio, picture.imageHeight*ratio
            result.extend([picture, Paragraph(_inline_markup(value.get('caption') or value['alt']), styles['body'])])
        else:
            result.append(Paragraph('Image unavailable for this export.', styles['body']))
    else:
        result.append(Paragraph(_inline_markup(value.get('caption') or 'Interactive controls are available in the conversation.'), styles['body']))
    return result


def _markdown_story(content, title, media=None):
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
        if stripped.startswith('```'):
            flush_paragraph()
            language = stripped[3:].strip().lower()
            index += 1
            code_lines = []
            while index < len(lines) and lines[index].strip() != "```":
                code_lines.append(lines[index])
                index += 1
            if language in ('veyro', 'veyro-ui', 'rich-response', 'chart'):
                try:
                    component = json.loads('\n'.join(code_lines))
                    if language == 'chart' and component.get('type') != 'chart':
                        component.update(version=1, chart_type=component.get('type'), type='chart')
                    story.extend(_component_story(component, styles, media or {}))
                except (ValueError, TypeError, KeyError):
                    story.append(Paragraph('This component could not be exported.', styles['body']))
            elif language == 'diagram':
                for step in code_lines:
                    story.append(Paragraph(_inline_markup(step), styles['note']))
            else:
                story.append(Preformatted(escape("\n".join(code_lines)), styles["code"], maxLineLength=85))
        elif line == "\f" or stripped == '<!-- pagebreak -->':
            flush_paragraph()
            if index < len(lines) - 1:
                story.append(PageBreak())
        elif '|' in stripped and index + 1 < len(lines) and re.fullmatch(r'[\s|:\-]+', lines[index+1]) and '-' in lines[index+1]:
            flush_paragraph()
            rows = [[cell.strip() for cell in stripped.strip('|').split('|')]]
            index += 2
            while index < len(lines) and '|' in lines[index] and lines[index].strip():
                rows.append([cell.strip() for cell in lines[index].strip().strip('|').split('|')])
                index += 1
            story.append(_pdf_table(rows, styles))
            continue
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


def create_pdf(storage_root, user_id, content, title=None, *, media=None):
    """Create a bounded, server-named PDF and return safe storage metadata."""
    source = str(content or "").strip()
    if not source:
        raise PDFGenerationError("pdf_content_missing", "There is no content available to put in a PDF.")
    if len(source) > MAX_PDF_SOURCE_CHARS:
        raise PDFGenerationError("pdf_content_too_large", "This content is too long to export as one PDF.")

    document_title = _clean_document_title(title) or _document_title(source)
    if re.search(r'[\u0900-\u097f]', source):
        font = pdfmetrics.getFont(_font_name())
        if not getattr(font, 'shapable', False) or not all(ord(c) in font.face.charToGlyph for c in set(source) if '\u0900' <= c <= '\u097f'):
            raise PDFGenerationError('pdf_font_unavailable', 'Hindi PDF rendering needs a Devanagari font with HarfBuzz shaping. Configure VEYRO_PDF_FONT_PATH.', 503)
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
        document.build(_markdown_story(source, document_title, media), onFirstPage=_page_number, onLaterPages=_page_number)
        if not temporary_target.is_file() or temporary_target.stat().st_size > MAX_PDF_BYTES:
            raise PDFGenerationError("pdf_output_too_large", "The generated PDF is too large to save safely.")
        if not temporary_target.read_bytes().startswith(b"%PDF-"):
            raise PDFGenerationError("pdf_generation_failed", "The PDF could not be generated.", 500)
        reader = PdfReader(temporary_target, strict=True)
        if not reader.pages or len(reader.pages) > 50:
            raise PDFGenerationError('pdf_generation_failed', 'The PDF has an unsupported page count.', 500)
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


def owned_pdf_media(reply, user_id, image_root, new_storage=None):
    """Resolve only image IDs already present in the validated response."""
    from database import get_message_image_for_user
    from services.message_attachment_storage import resolve_message_image
    from services.structured_responses import _fenced_parts
    pending = {item['id']:item for item in (new_storage or {}).values()}
    media = {}
    for label, _, body in _fenced_parts(reply):
        if label not in ('veyro','veyro-ui','rich-response') or body is None: continue
        try: value = json.loads(body)
        except ValueError: continue
        if not isinstance(value,dict) or value.get('type') != 'visual' or value.get('kind') != 'image': continue
        key = value.get('attachment_id')
        if not isinstance(key,str): continue
        item = pending.get(key) or get_message_image_for_user(key,user_id)
        path = resolve_message_image(image_root,item['storage_key']) if item else None
        if path: media[key] = path.read_bytes()
    return media
