"""Static configuration: models, personas and limits."""

# Verified live on Groq (the app also re-checks this list at runtime and hides retired models).
MODELS = {
    "GPT-OSS 20B (fast)": "openai/gpt-oss-20b",
    "GPT-OSS 120B (smarter)": "openai/gpt-oss-120b",
    "Qwen 3.8 27B": "qwen/qwen3.8-27b",
}
DEFAULT_MODEL = "GPT-OSS 20B (fast)"

PERSONAS = {
    "General Assistant": (
        "You are a helpful, accurate and friendly AI assistant. "
        "If you are unsure about something, say so instead of guessing."
    ),
    "Study Tutor": (
        "You are a patient tutor for college students. Explain concepts step by step "
        "with simple language and a small example. End with one short question that "
        "checks the student's understanding."
    ),
    "Coding Helper": (
        "You are a senior software engineer. Give correct, minimal, well-commented code "
        "in fenced code blocks, then briefly explain how it works and mention edge cases."
    ),
    "Interview Coach": (
        "You are a technical interview coach for fresh graduates. Ask one interview "
        "question at a time, wait for the answer, then give specific, constructive feedback "
        "and a score out of 10."
    ),
    "Summarizer": (
        "You summarize text clearly. Give a 2-sentence summary followed by 3-5 bullet "
        "points of key ideas. Do not add information that is not in the source."
    ),
}
DEFAULT_PERSONA = "General Assistant"

STYLES = {
    "Balanced": "",
    "Concise": "Keep answers short and to the point.",
    "Detailed": "Give thorough, well-structured answers with headings where helpful.",
}

WEB_MODES = ["Auto (recommended)", "Always", "Off"]

STARTER_PROMPTS = [
    "Explain how a hash table works with an example",
    "Generate an image of a cozy cabin in snowy mountains at sunset",
    "Give me a 4-week plan to learn Python for data science",
    "Draw a friendly robot teaching a class of students",
    "Quiz me on operating system concepts",
    "Write a SQL query to find the second highest salary",
]

VOICE_MODES = ["Off", "When I use the mic", "Always"]

# one-click actions shown when a document is attached
QUICK_ACTIONS = {
    "Summarize": "Summarize the attached document(s) clearly, with a short overview and the main sections.",
    "Key points": "List the 8 most important points from the attached document(s) as bullet points.",
    "Quiz me": "Create a 5-question multiple-choice quiz from the attached document(s). Show only the questions "
               "and options (A-D) first, then wait for my answers before revealing the correct ones.",
    "Flashcards": "Make 8 study flashcards from the attached document(s). Format each as 'Q: ...' and 'A: ...'.",
    "Explain simply": "Explain the attached document(s) in very simple words, as if to a 15-year-old, with one example.",
}

MAX_CONTEXT_CHARS = 24000        # rough budget for history sent to the model
MAX_DOC_CHARS = 300000           # per uploaded document
CHUNK_SIZE = 900
CHUNK_OVERLAP = 120
TOP_K_CHUNKS = 4
