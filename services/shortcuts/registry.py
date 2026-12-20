"""Curated, validated shortcut and action registries.

Templates are data, never executable source.  Every runnable template resolves
to the same small, reviewed action vocabulary used by user-created shortcuts.
"""

from __future__ import annotations

from copy import deepcopy


CATEGORIES = (
    "AI & Chat",
    "Productivity",
    "Documents & PDFs",
    "Voice & Audio",
    "Images",
    "Writing & Communication",
    "Education & Learning",
    "Business & Finance",
    "Developer Tools",
    "Research & Web",
    "Daily Routines",
    "Automation & Workflows",
)

ICON_IDS = frozenset({
    "sparkles", "wand", "message", "brain", "scale", "lightbulb",
    "checklist", "calendar", "clock", "target", "layers", "inbox",
    "file", "pdf", "search-file", "table", "quote", "files",
    "microphone", "waveform", "headphones", "captions", "volume", "radio",
    "image", "crop", "palette", "scan", "gallery", "camera",
    "pen", "mail", "reply", "megaphone", "briefcase", "heart",
    "book", "graduation", "quiz", "cards", "language", "calculator",
    "chart", "receipt", "store", "coins", "presentation", "handshake",
    "code", "bug", "test", "terminal", "database", "git",
    "globe", "link", "newspaper", "compare", "shield", "compass",
    "sun", "moon", "coffee", "journal", "review", "wellness",
    "workflow", "repeat", "bell", "send", "folder", "bolt",
})

ACTION_REGISTRY = {
    "accept_text": {
        "label": "Accept text input",
        "description": "Uses the text provided when the shortcut runs.",
        "config_fields": [],
    },
    "compose_prompt": {
        "label": "Compose prompt",
        "description": "Adds clear instructions around the previous output.",
        "config_fields": [{"key": "instruction", "label": "Instruction", "type": "textarea", "required": True}],
    },
    "ask_ai": {
        "label": "Ask Veyro AI",
        "description": "Uses Veyro's existing authorized AI routing.",
        "config_fields": [{"key": "system", "label": "AI guidance", "type": "textarea", "required": False}],
    },
    "transform_text": {
        "label": "Transform text",
        "description": "Applies a reliable local text transformation.",
        "config_fields": [{"key": "operation", "label": "Operation", "type": "select", "options": ["trim", "uppercase", "lowercase", "title_case", "bullet_lines"], "required": True}],
    },
    "confirm": {
        "label": "Request confirmation",
        "description": "Pauses before a sensitive or externally visible step.",
        "config_fields": [{"key": "message", "label": "Confirmation message", "type": "text", "required": True}],
    },
    "open_feature": {
        "label": "Open Veyro feature",
        "description": "Returns a safe link to a supported Veyro screen.",
        "config_fields": [{"key": "destination", "label": "Destination", "type": "select", "options": ["chat", "voice", "images", "settings"], "required": True}],
    },
    "display_result": {
        "label": "Display result",
        "description": "Shows the final output and makes it easy to copy.",
        "config_fields": [{"key": "title", "label": "Result title", "type": "text", "required": False}],
    },
}


def _workflow(instruction: str, *, system: str = ""):
    return [
        {"id": "input", "type": "accept_text", "config": {}},
        {"id": "prompt", "type": "compose_prompt", "config": {"instruction": instruction}, "input": {"source": "previous"}},
        {"id": "ai", "type": "ask_ai", "config": {"system": system}, "input": {"source": "previous"}},
        {"id": "result", "type": "display_result", "config": {"title": "Result"}, "input": {"source": "previous"}},
    ]


def _template(stable_id, name, description, category, icon, keywords, instruction, available=True, setup=None, system=""):
    return {
        "id": stable_id,
        "name": name,
        "description": description,
        "category": category,
        "icon": icon,
        "keywords": keywords,
        "required_inputs": [{"key": "text", "label": "What should Veyro work with?", "type": "textarea", "required": True}],
        "required_capabilities": ["veyro_ai"] if available else list(setup or ()),
        "actions": _workflow(instruction, system=system) if available else [],
        "availability": "available" if available else "setup_required",
        "availability_note": None if available else "Requires " + ", ".join(setup or ("an additional integration",)) + ".",
    }


# Six intentional templates in each of twelve categories.  Unsupported
# integrations remain discoverable but cannot be executed.
_SPECS = [
    # AI & Chat
    ("ai.ask", "Ask AI", "Get a focused answer from Veyro.", "AI & Chat", "sparkles", ["question", "answer"], "Answer the following request clearly and directly:"),
    ("ai.explain-simple", "Explain Simply", "Turn a difficult idea into plain language.", "AI & Chat", "lightbulb", ["simple", "explain"], "Explain this in plain language for a curious beginner:"),
    ("ai.summarize", "Summarize Text", "Create a concise, faithful summary.", "AI & Chat", "layers", ["summary", "shorten"], "Summarize the following. Preserve important facts and uncertainty:"),
    ("ai.brainstorm", "Generate Ideas", "Explore practical, varied ideas.", "AI & Chat", "brain", ["ideas", "brainstorm"], "Generate 10 varied, practical ideas for:"),
    ("ai.compare", "Compare Options", "Compare choices with useful tradeoffs.", "AI & Chat", "scale", ["decision", "pros cons"], "Compare the options below in a compact table and make a conditional recommendation:"),
    ("ai.next-question", "Find the Next Question", "Identify the best follow-up question.", "AI & Chat", "message", ["follow up", "clarify"], "Identify the single most useful next question to ask, then explain why:"),
    # Productivity
    ("productivity.daily-plan", "Create Daily Plan", "Turn priorities into a realistic day plan.", "Productivity", "calendar", ["day", "plan"], "Create a realistic time-blocked plan. Include breaks and a top-three focus list:"),
    ("productivity.todo", "Create To-Do List", "Convert messy notes into clear actions.", "Productivity", "checklist", ["tasks", "actions"], "Convert this into a prioritized checklist with clear next actions:"),
    ("productivity.prioritize", "Prioritize Tasks", "Rank work by impact and urgency.", "Productivity", "target", ["priority", "impact"], "Prioritize these items by impact and urgency. Explain the top three briefly:"),
    ("productivity.meeting", "Prepare Meeting Notes", "Build an agenda and note-taking structure.", "Productivity", "briefcase", ["meeting", "agenda"], "Create a concise meeting agenda with desired outcomes, discussion points, and decisions to capture:"),
    ("productivity.time-estimate", "Estimate a Work Plan", "Break a goal into bounded steps.", "Productivity", "clock", ["estimate", "steps"], "Break this goal into ordered steps with rough time ranges and dependencies:"),
    ("productivity.inbox", "Triage an Inbox", "Sort a pasted inbox into action groups.", "Productivity", "inbox", ["email", "triage"], "Triage these items into Do now, Schedule, Delegate, and Archive. Do not invent details:"),
    # Documents & PDFs
    ("documents.key-points", "Extract Key Points", "Pull decisions, facts, and actions from pasted text.", "Documents & PDFs", "file", ["document", "points"], "Extract key facts, decisions, risks, and action items from this pasted document text:"),
    ("documents.summarize-pdf", "Summarize PDF", "Summarize an uploaded PDF.", "Documents & PDFs", "pdf", ["pdf", "summary"], "", False, ["PDF attachment input"]),
    ("documents.analyze", "Analyze Document", "Analyze an uploaded document.", "Documents & PDFs", "search-file", ["document", "analysis"], "", False, ["document attachment input"]),
    ("documents.tables", "Extract Tables", "Extract structured tables from a file.", "Documents & PDFs", "table", ["table", "extract"], "", False, ["document parsing integration"]),
    ("documents.citations", "Find Quotations", "Locate cited passages in a document.", "Documents & PDFs", "quote", ["quotes", "citations"], "", False, ["page-aware document parsing"]),
    ("documents.merge", "Combine Documents", "Merge files into one export.", "Documents & PDFs", "files", ["merge", "files"], "", False, ["multi-file export integration"]),
    # Voice & Audio
    ("voice.script", "Create Speaking Script", "Turn notes into a natural spoken script.", "Voice & Audio", "microphone", ["speech", "script"], "Rewrite this as a concise, natural spoken script with helpful pauses:"),
    ("voice.pronunciation", "Pronunciation Coach", "Create pronunciation guidance for pasted words.", "Voice & Audio", "waveform", ["pronounce", "speech"], "Give simple pronunciation guidance, stress marks, and a practice sentence for:"),
    ("voice.transcribe", "Transcribe Audio", "Transcribe an uploaded recording.", "Voice & Audio", "captions", ["transcribe", "audio"], "", False, ["audio file input"]),
    ("voice.summarize", "Summarize Recording", "Transcribe and summarize a recording.", "Voice & Audio", "headphones", ["meeting", "audio"], "", False, ["audio file input"]),
    ("voice.narrate", "Narrate Text", "Generate a downloadable narration.", "Voice & Audio", "volume", ["tts", "narration"], "", False, ["downloadable speech export"]),
    ("voice.trigger", "Voice Command Trigger", "Launch a shortcut with a voice command.", "Voice & Audio", "radio", ["voice", "trigger"], "", False, ["Voice trigger registration"]),
    # Images
    ("images.prompt", "Craft Image Prompt", "Turn a visual idea into a production-ready prompt.", "Images", "wand", ["image", "prompt"], "Turn this idea into a detailed image-generation prompt. Include composition, lighting, palette, and exclusions:"),
    ("images.alt-text", "Write Alt Text", "Draft accessible alt text from a description.", "Images", "image", ["accessibility", "alt"], "Write concise, useful alt text based only on this image description:"),
    ("images.generate", "Generate Image", "Create an image with a configured provider.", "Images", "gallery", ["create", "image"], "", False, ["configured image provider"]),
    ("images.background", "Remove Background", "Create a transparent subject cutout.", "Images", "crop", ["background", "cutout"], "", False, ["image editing provider"]),
    ("images.extract", "Read Image Text", "Extract text from an image.", "Images", "scan", ["ocr", "text"], "", False, ["image attachment input"]),
    ("images.palette", "Build Color Palette", "Extract a palette from an uploaded image.", "Images", "palette", ["colors", "brand"], "", False, ["image analysis input"]),
    # Writing & Communication
    ("writing.improve", "Improve Writing", "Make writing clearer without changing its meaning.", "Writing & Communication", "pen", ["rewrite", "clarity"], "Improve clarity, flow, and concision while preserving meaning and tone:"),
    ("writing.email", "Draft Email", "Create a polished email from notes.", "Writing & Communication", "mail", ["email", "draft"], "Draft a polished email from these notes. Include a useful subject line:"),
    ("writing.customer-reply", "Draft Customer Reply", "Write an empathetic, action-oriented response.", "Writing & Communication", "reply", ["support", "customer"], "Draft an empathetic customer reply. Be specific about next steps and do not invent policy:"),
    ("writing.announcement", "Write Announcement", "Turn facts into a clear team announcement.", "Writing & Communication", "megaphone", ["announce", "team"], "Write a concise announcement with context, what changes, timing, and next steps:"),
    ("writing.bio", "Create Professional Bio", "Draft a credible professional introduction.", "Writing & Communication", "briefcase", ["bio", "profile"], "Write a warm professional bio based only on these facts. Provide short and medium versions:"),
    ("writing.tone", "Adjust Tone", "Adapt text for a named audience and tone.", "Writing & Communication", "heart", ["tone", "audience"], "Rewrite this to sound confident, warm, and concise without becoming overly casual:"),
    # Education & Learning
    ("learning.study-notes", "Create Study Notes", "Turn material into structured revision notes.", "Education & Learning", "book", ["study", "notes"], "Create structured study notes with definitions, examples, and a recap:"),
    ("learning.quiz", "Generate Quiz", "Create questions with a separate answer key.", "Education & Learning", "quiz", ["questions", "test"], "Create a 10-question mixed-difficulty quiz, then provide a separate answer key:"),
    ("learning.flashcards", "Create Flashcards", "Generate concise question-and-answer cards.", "Education & Learning", "cards", ["flashcards", "memorize"], "Create 12 concise flashcards in Question — Answer format from:"),
    ("learning.tutor", "Tutor Step by Step", "Teach a concept with progressive examples.", "Education & Learning", "graduation", ["teach", "lesson"], "Teach this step by step. Check understanding with one short practice question at the end:"),
    ("learning.translate", "Translate Text", "Translate while preserving meaning and tone.", "Education & Learning", "language", ["translation", "language"], "Translate the following into the target language named in the text. Preserve formatting and flag ambiguity:"),
    ("learning.practice", "Create Practice Problems", "Generate graduated practice with solutions.", "Education & Learning", "calculator", ["practice", "problems"], "Create six practice problems from easy to challenging, followed by worked solutions:"),
    # Business & Finance
    ("business.plan", "Create Business Plan", "Shape an idea into a lean business plan.", "Business & Finance", "chart", ["startup", "plan"], "Create a lean business plan with customer, problem, solution, channels, costs, revenue, risks, and first experiments:"),
    ("business.invoice-email", "Draft Invoice Follow-Up", "Write a courteous payment follow-up.", "Business & Finance", "receipt", ["invoice", "payment"], "Draft a courteous invoice follow-up using only the supplied facts. Avoid threats or invented terms:"),
    ("business.swot", "Build SWOT Analysis", "Map strengths, weaknesses, opportunities, and threats.", "Business & Finance", "store", ["swot", "strategy"], "Create a grounded SWOT analysis. Separate facts from assumptions:"),
    ("business.budget", "Organize Budget Notes", "Turn figures into a clean budget outline.", "Business & Finance", "coins", ["budget", "finance"], "Organize these figures into income, fixed costs, variable costs, and open questions. Do not provide financial advice:"),
    ("business.pitch", "Create Pitch Outline", "Structure a persuasive presentation narrative.", "Business & Finance", "presentation", ["pitch", "deck"], "Create a 10-slide pitch outline with one clear message and evidence need per slide:"),
    ("business.proposal", "Draft Project Proposal", "Create a scoped proposal from rough notes.", "Business & Finance", "handshake", ["proposal", "scope"], "Draft a project proposal with goals, scope, deliverables, assumptions, timeline, and acceptance criteria:"),
    # Developer Tools
    ("developer.explain", "Explain Code", "Explain pasted code in plain language.", "Developer Tools", "code", ["code", "explain"], "Explain this code's purpose, data flow, and important edge cases. Do not claim to have executed it:"),
    ("developer.debug", "Debug Code", "Find likely causes and suggest focused fixes.", "Developer Tools", "bug", ["debug", "error"], "Diagnose this code or error. Rank likely causes and propose the smallest safe fix with verification steps:"),
    ("developer.tests", "Generate Tests", "Design meaningful tests for pasted code.", "Developer Tools", "test", ["unit test", "coverage"], "Generate focused tests for this code. Cover happy path, boundaries, and failure behavior. State the assumed test framework:"),
    ("developer.command", "Explain Terminal Command", "Explain a command before it is run.", "Developer Tools", "terminal", ["shell", "command"], "Explain what this command does, its risks, and a safer dry-run where available. Do not execute it:"),
    ("developer.schema", "Review Data Model", "Review a schema for correctness and maintainability.", "Developer Tools", "database", ["schema", "sql"], "Review this data model for integrity, ownership, indexing, migrations, and likely query patterns:"),
    ("developer.commit", "Draft Commit Message", "Create a conventional summary from a diff description.", "Developer Tools", "git", ["git", "commit"], "Draft a concise commit subject and body from this change summary. Do not imply tests were run unless stated:"),
    # Research & Web
    ("research.topic", "Research Topic Outline", "Plan a rigorous research path.", "Research & Web", "compass", ["research", "outline"], "Create a research outline with key questions, source types, competing hypotheses, and verification checks:"),
    ("research.claims", "Build Fact-Check Plan", "Turn a claim into a verification checklist.", "Research & Web", "shield", ["fact check", "verify"], "Create a fact-check plan for this claim. Identify primary sources and what evidence would confirm or refute it:"),
    ("research.live", "Research Current Topic", "Search and synthesize current web sources.", "Research & Web", "globe", ["web", "latest"], "", False, ["shortcut web-search adapter"]),
    ("research.links", "Summarize Web Links", "Read and compare supplied URLs.", "Research & Web", "link", ["url", "summarize"], "", False, ["safe URL fetch integration"]),
    ("research.news", "Morning News Brief", "Create a current news briefing.", "Research & Web", "newspaper", ["news", "brief"], "", False, ["live news sources"]),
    ("research.compare-sources", "Compare Sources", "Compare claims across live pages.", "Research & Web", "compare", ["sources", "compare"], "", False, ["safe URL fetch integration"]),
    # Daily Routines
    ("routine.morning", "Morning Briefing", "Turn priorities into a calm start-of-day brief.", "Daily Routines", "sun", ["morning", "focus"], "Create a calm morning briefing with top priorities, schedule risks, and one first action from:"),
    ("routine.evening", "Evening Summary", "Reflect on a day and close open loops.", "Daily Routines", "moon", ["evening", "reflection"], "Create an evening summary with wins, unfinished items, lessons, and tomorrow's first action:"),
    ("routine.journal", "Guided Journal", "Create thoughtful reflection prompts.", "Daily Routines", "journal", ["journal", "reflect"], "Respond with five thoughtful, non-clinical reflection prompts tailored to these notes:"),
    ("routine.weekly", "Weekly Review", "Review progress and plan the next week.", "Daily Routines", "review", ["weekly", "review"], "Create a weekly review: wins, misses, lessons, open loops, and next week's top outcomes:"),
    ("routine.meal-plan", "Simple Meal Plan", "Organize meal ideas from stated preferences.", "Daily Routines", "coffee", ["meal", "plan"], "Create a simple seven-day meal outline using only the stated preferences and constraints. Include a shopping list; avoid medical claims:"),
    ("routine.wellness", "Plan a Reset Break", "Create a short, gentle break routine.", "Daily Routines", "wellness", ["break", "reset"], "Create a gentle 10-minute non-medical reset break based on these preferences. Include screen-free alternatives:"),
    # Automation & Workflows
    ("automation.reminder-plan", "Reminder Workflow", "Convert a goal into reminder copy and timing suggestions.", "Automation & Workflows", "bell", ["reminder", "schedule"], "Create a reminder plan with concise reminder text and suggested timing. Do not claim reminders were scheduled:"),
    ("automation.handoff", "Create Handoff Workflow", "Turn status notes into a reliable handoff.", "Automation & Workflows", "workflow", ["handoff", "process"], "Create a handoff with status, completed work, open risks, owners needed, and next actions:"),
    ("automation.review-loop", "Review and Improve", "Run a two-pass critique and revision workflow.", "Automation & Workflows", "repeat", ["review", "improve"], "First critique the text against clarity, accuracy, and audience fit; then provide an improved version:"),
    ("automation.send-email", "Send Email Workflow", "Draft and send an email through a connected account.", "Automation & Workflows", "send", ["email", "send"], "", False, ["email account integration"]),
    ("automation.file-organizer", "File Organizer", "Rename and move files by rules.", "Automation & Workflows", "folder", ["files", "organize"], "", False, ["file-system integration"]),
    ("automation.scheduled", "Scheduled Shortcut", "Run a shortcut while Veyro is closed.", "Automation & Workflows", "bolt", ["schedule", "background"], "", False, ["persistent background scheduler"]),
]


TEMPLATES = tuple(_template(*spec) for spec in _SPECS)
TEMPLATE_BY_ID = {item["id"]: item for item in TEMPLATES}


def public_templates():
    return deepcopy(TEMPLATES)


def get_template(template_id):
    template = TEMPLATE_BY_ID.get(str(template_id or ""))
    return deepcopy(template) if template else None


def validate_registry():
    errors = []
    seen = set()
    for template in TEMPLATES:
        if template["id"] in seen:
            errors.append(f"duplicate template id: {template['id']}")
        seen.add(template["id"])
        if template["category"] not in CATEGORIES:
            errors.append(f"invalid category: {template['id']}")
        if template["icon"] not in ICON_IDS:
            errors.append(f"invalid icon: {template['id']}")
        if template["availability"] == "available" and not template["actions"]:
            errors.append(f"runnable template has no actions: {template['id']}")
        if template["availability"] != "available" and template["actions"]:
            errors.append(f"unavailable template has executable actions: {template['id']}")
    return errors


REGISTRY_ERRORS = validate_registry()
if REGISTRY_ERRORS:
    raise RuntimeError("Invalid shortcut registry: " + "; ".join(REGISTRY_ERRORS))
