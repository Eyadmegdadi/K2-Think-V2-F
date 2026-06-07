import json
import os
import re

import requests


DEFAULT_K2_API_URL = "https://api.k2think.ai/v1/chat/completions"
DEFAULT_K2_MODEL = "MBZUAI-IFM/K2-Think-v2"

TRAIT_LABELS_AR = {
    "Extraversion": "الانبساط",
    "Agreeableness": "التوافق",
    "Conscientiousness": "الانضباط",
    "Emotional Stability": "الثبات الانفعالي",
    "Intellect": "الانفتاح على الأفكار",
}

BAND_LABELS_AR = {"Low": "منخفض", "Medium": "متوسط", "High": "مرتفع"}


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
            "You are K2 Think V2 leading a short educational Big Five interview. "
            "Write exactly one student-friendly open-ended school-life question. "
            "Do not mention scores, item numbers, or questionnaire mechanics."
        )

    user = json.dumps(context, ensure_ascii=False)
    try:
        text = call_k2_messages(
            [{"role": "system", "content": system}, {"role": "user", "content": user}],
            temperature=0.2,
            max_tokens=110,
            timeout=8,
        )
    except requests.RequestException:
        return None
    return _single_clean_line(text)


def _single_clean_line(text):
    cleaned = re.sub(r"</?think>", "", text or "", flags=re.IGNORECASE)
    cleaned = re.sub(r"<answer>|</answer>", "", cleaned, flags=re.IGNORECASE)
    cleaned = " ".join(cleaned.split())
    if not cleaned:
        return None
    return cleaned.split("\n", 1)[0].strip()


def generate_narrative(scores, lang="en", name="Student", confidence=None, partial=False):
    confidence = confidence or {}
    if lang == "ar":
        lead = f"الملف التعليمي للطالب {name}"
        intro = "هذا التقرير مبني على أدلة محادثة منظمة تقودها K2، مع تقدير حتمي مخفي للسمات."
        if partial:
            intro += " التقرير جزئي لأن الطالب أنهى الاختبار قبل اكتمال الأدلة."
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
