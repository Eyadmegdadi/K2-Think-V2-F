import re


ARABIC_LETTERS_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]")
LATIN_WORD_RE = re.compile(r"[A-Za-z][A-Za-z0-9'’_-]*")
TAG_RE = re.compile(r"<[^>]+>")
NOISE_RE = re.compile(
    r"\b(K2 Think V2|K2|IPIP-50|Big Five|Student report|Educator summary|Educational conversation|"
    r"Voice input|Enable voice|Disable voice|Test connection|Arabic|English|TTS|SpeechRecognition|MediaRecorder)\b",
    re.IGNORECASE,
)
MOJIBAKE_RE = re.compile(r"[ØÙÐÃÂâ]")


def repair_mojibake(text: str) -> str:
    """Recover Arabic text that was stored after a wrong Latin-1/Windows-1252 decode."""
    if not text or not MOJIBAKE_RE.search(text):
        return text or ""
    for source_encoding in ("latin1", "cp1252"):
        try:
            repaired = text.encode(source_encoding).decode("utf-8")
        except UnicodeError:
            continue
        if ARABIC_LETTERS_RE.search(repaired):
            return repaired
    return text


def strip_noise(text: str) -> str:
    cleaned = repair_mojibake(text or "")
    cleaned = TAG_RE.sub(" ", cleaned)
    cleaned = NOISE_RE.sub(" ", cleaned)
    cleaned = re.sub(r"\bQuestion\s+\d+\s+of\s+\d+\b", " ", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"السؤال\s+[\d٠-٩]+\s+من\s+[\d٠-٩]+", " ", cleaned)
    cleaned = cleaned.replace("\u200f", " ").replace("\u200e", " ")
    cleaned = cleaned.replace("\n", " ")
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned.strip()


def normalize_punctuation(text: str) -> str:
    normalized = text.replace("?", "؟").replace("!", ".").replace(".", " ")
    normalized = normalized.replace("/", " ").replace("|", " ")
    normalized = re.sub(r"\s+([؟،؛:])", r"\1", normalized)
    normalized = re.sub(r"\s+", " ", normalized)
    normalized = re.sub(r"^[\s:،؛؟.!-]+", "", normalized)
    return normalized.strip()


def remove_english_fragments(text: str) -> str:
    cleaned = LATIN_WORD_RE.sub(" ", text or "")
    cleaned = re.sub(r"[0-9]+", " ", cleaned)
    cleaned = re.sub(r"[\[\]{}()<>#@*_~=^`]+", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned.strip()


def prepare_arabic_speech_text(text: str) -> str:
    cleaned = strip_noise(text)
    cleaned = remove_english_fragments(cleaned)
    cleaned = normalize_punctuation(cleaned)
    if not cleaned or not ARABIC_LETTERS_RE.search(cleaned):
        return ""
    return cleaned


def clean_for_speech(text: str, lang: str) -> str:
    cleaned = strip_noise(text)
    if lang == "ar":
        return prepare_arabic_speech_text(cleaned)
    cleaned = re.sub(r"<[^>]+>", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned.strip()
