import json
import logging
import os
import re

import requests

from .labels import TRAIT_LABELS


logger = logging.getLogger(__name__)


DEFAULT_K2_API_URL = "https://api.k2think.ai/v1/chat/completions"
DEFAULT_K2_MODEL = "MBZUAI-IFM/K2-Think-v2"

BAND_LABELS_AR = {"Low": "منخفض", "Medium": "متوسط", "High": "مرتفع"}


TRAIT_LABELS_AR = TRAIT_LABELS["ar"]


def _k2_configured():
    return bool(os.environ.get("K2_API_URL", DEFAULT_K2_API_URL).strip() and os.environ.get("K2_API_KEY", "").strip())


def call_k2_messages(messages, temperature=0.25, max_tokens=220, timeout=12):
    api_url = os.environ.get("K2_API_URL", DEFAULT_K2_API_URL).strip()
    api_key = os.environ.get("K2_API_KEY", "").strip()
    model = os.environ.get("K2_MODEL", DEFAULT_K2_MODEL).strip()
    if not api_key:
        return None

    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"}
    payload = {
        "model": model,
        "messages": messages,
        "stream": False,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    response = requests.post(api_url, headers=headers, json=payload, timeout=timeout)
    response.raise_for_status()
    parsed = response.json()
    return extract_answer(parsed, response.text)


LEAKAGE_TOKENS = [
    "the user is asking",
    "they provide a json",
    "json with fields",
    "system instruction",
    "developer instruction",
    "hidden instruction",
    "internal instruction",
    "raw json",
    "target_construct",
    "target_label",
    "known_evidence_summary",
    "avoid_repeating",
    "base_question",
    "write exactly one",
    "do not mention scores",
    "questionnaire mechanics",
    "you are k2 think v2",
    "return only",
    "topic for your internal focus",
    "previous useful context",
    "question to avoid repeating",
    "student-visible output",
    "internal focus",
    "orchestration",
    '{"',
    "```json",
]

WEAK_ENGLISH_PATTERNS = [
    r"\btell me about one real school situation\b",
    r"\btell me one short school example\b",
    r"\bcan you say more\b",
    r"\bsay more\b",
    r"\bgive me a school example\b",
    r"\bgive one real school example\b",
    r"\bwrite one sentence about a real school situation\b",
    r"\bi need a little more detail\b",
    r"\bwhat do you usually do\??$",
]


def generate_k2_question(context):
    """Use K2 to phrase the visible interview turn; deterministic logic chooses the target."""
    lang = context.get("lang", "en")
    if not _k2_configured():
        return None

    if lang == "ar":
        system = (
            "أنت K2 Think V2 تقود مقابلة تعليمية قصيرة عن سمات الشخصية الخمس. "
            "اكتب سؤالًا واحدًا فقط بالعربية الفصحى، طبيعيًا ومناسبًا لطالب مدرسة. "
            "لا تذكر أسماء المقاييس أو الدرجات. لا تضف خيارات إلا إذا طلب النظام ذلك."
        )
    else:
        system = (
            "You are K2 Think V2 speaking directly to a student in a short educational interview. "
            "Return only one natural school-life question that is specific to the requested personality area "
            "and, when prior student context exists, builds on that context. No preface, no explanation, no labels, no JSON, "
            "no instruction text, and no references to constructs, prompts, evidence, scores, or questionnaire mechanics. "
            "Never use vague filler follow-ups; ask for a construct-specific school behavior or example. "
            "Sound like a calm teacher or educational guide."
        )

    user = build_question_prompt(context)
    try:
        text = call_k2_messages(
            [{"role": "system", "content": system}, {"role": "user", "content": user}],
            temperature=0.2,
            max_tokens=110,
            timeout=8,
        )
    except requests.RequestException:
        return None
    return sanitize_k2_output(text, fallback_question=context.get("base_question"), lang=lang)


def build_question_prompt(context):
    lang = context.get("lang", "en")
    if lang == "ar":
        return json.dumps(context, ensure_ascii=False)
    return (
        "Rewrite the base question as one friendly student-facing school-life question.\n"
        "The question must stay specific to the topic and ask for behavior in a school situation.\n"
        "If the student has already answered, use that answer to ask for the missing detail or a concrete example.\n"
        "Do not ask a generic follow-up; ask for a specific missing detail tied to the topic.\n"
        f"Base question: {context.get('base_question', '')}\n"
        f"Topic for your internal focus: {context.get('target_label', '')}\n"
        f"Latest student answer to build on: {context.get('last_user_answer', 'none') or 'none'}\n"
        f"Previous useful context: {context.get('known_evidence_summary', 'none')}\n"
        f"Question to avoid repeating: {context.get('avoid_repeating', '')}\n"
        "Student-visible output:"
    )


def _single_clean_line(text):
    cleaned = clean_visible_assistant_text(text)
    if not cleaned:
        return None
    return cleaned.split("\n", 1)[0].strip()


def sanitize_k2_output(text, fallback_question=None, lang="en"):
    if is_empty_assistant_message(text):
        logger.debug("K2 returned empty %s message; checking fallback.", lang)
    cleaned = clean_visible_assistant_text(text, lang=lang)
    if is_usable_english_assistant_text(cleaned) if lang == "en" else bool(cleaned):
        return cleaned
    if text and not cleaned:
        logger.debug("K2 %s message became empty after cleanup; using fallback.", lang)
    fallback = clean_visible_assistant_text(fallback_question or "", lang=lang)
    return fallback


def is_empty_assistant_message(text):
    if text is None:
        return True
    raw = str(text).strip()
    if not raw:
        return True
    without_wrappers = re.sub(r"</?(think|answer)>", "", raw, flags=re.IGNORECASE).strip()
    return not without_wrappers


def is_usable_english_assistant_text(text):
    if is_empty_assistant_message(text):
        return False
    value = " ".join(str(text).split())
    if len(value) < 8:
        return False
    if not re.search(r"[A-Za-z]", value):
        return False
    if contains_prompt_leakage(value):
        return False
    if is_weak_english_prompt(value):
        return False
    return True


def is_weak_english_prompt(text):
    value = " ".join(str(text or "").lower().split()).strip(" .")
    if not value:
        return True
    return any(re.search(pattern, value, flags=re.IGNORECASE) for pattern in WEAK_ENGLISH_PATTERNS)


def ensure_non_empty_assistant_text(text, fallback_text, lang="en", context_label="assistant"):
    cleaned = clean_visible_assistant_text(text, fallback=fallback_text, lang=lang)
    usable = is_usable_english_assistant_text(cleaned) if lang == "en" else bool(cleaned)
    if usable:
        return cleaned
    fallback = clean_visible_assistant_text(fallback_text or "", lang=lang)
    fallback_usable = is_usable_english_assistant_text(fallback) if lang == "en" else bool(fallback)
    if fallback_usable:
        logger.debug("Using fallback %s message for %s.", lang, context_label)
        return fallback
    emergency = emergency_assistant_fallback(lang=lang, context_label=context_label)
    logger.debug("Using emergency %s message for %s.", lang, context_label)
    return emergency


def emergency_assistant_fallback(lang="en", context_label="assistant"):
    if lang == "ar":
        return "اكتب مثالًا قصيرًا من موقف مدرسي حقيقي كي نتابع."
    if context_label == "confirmation":
        return "Do I understand correctly that this is usually how you respond?"
    if context_label == "example":
        return "For example, think about a recent class project. What did you usually do?"
    if context_label == "clarify":
        return "I mean a real school situation in simple terms. What do you usually do?"
    if context_label == "options":
        return "Choose one option if it fits, or write your own answer."
    return "Choose one recent school moment from a project, class discussion, homework deadline, or stressful class situation, and describe what you did first."


def clean_visible_assistant_text(text, fallback=None, lang="en"):
    cleaned = strip_internal_prompt_artifacts(text or "")
    cleaned = re.sub(r"</?think>", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"</?answer>", "", cleaned, flags=re.IGNORECASE)
    cleaned = " ".join(cleaned.split()).strip(" -:")
    if cleaned and not contains_prompt_leakage(cleaned):
        return cleaned
    candidate = extract_user_facing_question(cleaned, lang=lang)
    if candidate:
        return candidate
    fallback_cleaned = extract_user_facing_question(fallback or "", lang=lang)
    return fallback_cleaned


def contains_prompt_leakage(text):
    lowered = (text or "").lower()
    return any(token in lowered for token in LEAKAGE_TOKENS)


def strip_internal_prompt_artifacts(text):
    cleaned = text or ""
    cleaned = re.sub(r"</?think>", " ", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"</?answer>", " ", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"```(?:json)?[\s\S]*?```", " ", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\{[\s\S]*?(target_construct|target_label|known_evidence_summary|base_question|avoid_repeating)[\s\S]*?\}", " ", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\b(The user is asking|User request|Assistant response|System|Developer)\s*:?", " ", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"^.*(Write exactly one|Do not mention scores|questionnaire mechanics|They provide a JSON|JSON with fields|Topic for your internal focus|Previous useful context|Question to avoid repeating|Student-visible output).*$", " ", cleaned, flags=re.IGNORECASE | re.MULTILINE)
    if cleaned.strip().startswith("{") and cleaned.strip().endswith("}"):
        return ""
    return cleaned


def extract_user_facing_question(text, lang="en"):
    raw = " ".join((text or "").replace("\r", "\n").split())
    if not raw:
        return None
    pieces = re.split(r"(?<=[?؟])\s+|\n+", raw)
    candidates = []
    for piece in pieces:
        candidate = piece.strip(" \"'`-:;")
        if not candidate:
            continue
        if contains_prompt_leakage(candidate):
            continue
        if lang == "en" and re.search(r"[A-Za-z]", candidate) and "?" in candidate:
            candidates.append(candidate)
        elif lang == "ar" and re.search(r"[\u0600-\u06FF]", candidate):
            candidates.append(candidate)
    if not candidates:
        return None
    question = max(candidates, key=len)
    question = re.sub(r"^(Final answer|Question|Student-visible output)\s*:?\s*", "", question, flags=re.IGNORECASE).strip()
    if lang == "en" and not question.endswith("?"):
        question += "?"
    return question


def generate_narrative(scores, lang="en", name="Student", confidence=None, partial=False):
    confidence = confidence or {}
    if lang == "ar":
        lead = f"الملف التعليمي للطالب {name}"
        intro = "هذا التقرير مبني على إجابات الطالب في محادثة تعليمية منظمة يقودها K2."
        if partial:
            intro += " التقرير جزئي لأن التقييم انتهى قبل اكتمال جميع الإجابات المطلوبة."
        lines = []
        for trait, data in scores.items():
            label = TRAIT_LABELS_AR.get(trait, trait)
            band = BAND_LABELS_AR.get(data["band"], data["band"])
            conf = confidence.get(trait, {}).get("label_ar", "ثقة محدودة")
            lines.append(f"{label}: {band} ({data['percent']}%) - {conf}")
    else:
        lead = f"{name}'s educational profile"
        intro = "This report is built from K2-led conversation evidence with hidden deterministic scoring."
        if partial:
            intro += " It is partial because the student ended before full evidence was collected."
        lines = []
        for trait, data in scores.items():
            conf = confidence.get(trait, {}).get("label", "limited confidence")
            lines.append(f"{trait}: {data['band']} ({data['percent']}%) - {conf}")
    return {"lead": lead, "intro": intro, "lines": lines}


def test_connection(timeout=12, include_debug=None):
    api_url = os.environ.get("K2_API_URL", DEFAULT_K2_API_URL).strip()
    api_key = os.environ.get("K2_API_KEY", "").strip()
    model = os.environ.get("K2_MODEL", DEFAULT_K2_MODEL).strip()
    if include_debug is None:
        include_debug = os.environ.get("K2_TEST_DEBUG", "0") == "1"

    if not api_key:
        return {
            "ok": False,
            "message": "K2_API_KEY is not configured. Add it to a local .env file or set it as an environment variable, then restart the app.",
            "details": {"configured": False, "url": api_url, "model": model},
        }

    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"}
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "Return a one-line acknowledgement for a connectivity check."},
            {"role": "user", "content": "K2 connection test."},
        ],
        "stream": False,
        "temperature": 0,
        "max_tokens": 32,
    }

    try:
        response = requests.post(api_url, headers=headers, json=payload, timeout=timeout)
        parsed = response.json() if "application/json" in response.headers.get("content-type", "") else None
        parsed_text = response.text[:800]
        result = {
            "ok": response.ok,
            "status_code": response.status_code,
            "message": "K2 API request completed.",
            "answer_text": extract_answer(parsed, parsed_text),
            "details": {"configured": True, "model": model, "url": api_url},
        }
        if include_debug:
            result["response_json"] = parsed
            result["response_text"] = parsed_text
        return result
    except requests.RequestException as exc:
        return {
            "ok": False,
            "message": str(exc),
            "details": {"configured": True, "model": model, "url": api_url},
        }


def extract_answer(parsed_response, fallback_text):
    if isinstance(parsed_response, dict):
        try:
            content = parsed_response["choices"][0]["message"]["content"]
            cleaned = re.sub(r"</?think>", "", content, flags=re.IGNORECASE).strip()
            match = re.search(r"<answer>(.*?)</answer>", cleaned, flags=re.IGNORECASE | re.DOTALL)
            if match:
                return match.group(1).strip()
            if cleaned:
                return cleaned
        except (KeyError, IndexError, TypeError):
            pass

    match = re.search(r"<answer>(.*?)</answer>", fallback_text or "", flags=re.IGNORECASE | re.DOTALL)
    if match:
        return match.group(1).strip()
    return re.sub(r"</?think>", "", fallback_text or "", flags=re.IGNORECASE).strip()
