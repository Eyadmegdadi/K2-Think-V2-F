from copy import deepcopy
from uuid import uuid4

from .k2_adapter import clean_visible_assistant_text, ensure_non_empty_assistant_text, generate_k2_question, generate_narrative, is_weak_english_prompt
from .labels import TRAIT_KEYS, TRAIT_LABELS as CENTRAL_TRAIT_LABELS, trait_label


TRAITS = TRAIT_KEYS
MIN_EVIDENCE_PER_TRAIT = 2
TARGET_CONFIDENCE = 0.68
MAX_QUESTIONS = 12

TRAIT_LABELS = CENTRAL_TRAIT_LABELS

HELPERS = {
    "en": {"clarify": "Clarify", "example": "Example", "options": "Options"},
    "ar": {"clarify": "توضيح", "example": "مثال", "options": "خيارات"},
}

QUESTION_BANK = {
    "Extraversion": {
        "en": "When you are working on school projects, do you usually prefer discussing ideas with classmates, or thinking them through on your own? Why?",
        "ar": "عند العمل في المشاريع المدرسية، هل تفضل عادةً التعاون مع الزملاء وتبادل الأفكار معهم، أم العمل بمفردك والتفكير في المهام؟ ولماذا؟",
    },
    "Agreeableness": {
        "en": "When you disagree with classmates during group work, how do you usually handle it?",
        "ar": "عندما تختلف مع زملائك في مشروع جماعي، كيف تتصرف عادة؟",
    },
    "Conscientiousness": {
        "en": "When you have several tasks to finish, how do you usually organize yourself?",
        "ar": "إذا اجتمع عليك أكثر من واجب في أسبوع واحد، كيف تنظم وقتك عادة؟",
    },
    "Emotional Stability": {
        "en": "When school pressure builds before a test or deadline, what usually happens to your mood and focus?",
        "ar": "عندما يزداد ضغط المدرسة قبل اختبار أو موعد تسليم، ماذا يحدث عادة لمزاجك وتركيزك؟",
    },
    "Intellect": {
        "en": "When a project can be done in different ways, how do you usually choose your approach?",
        "ar": "عندما يكون أمامك أكثر من طريقة لإنجاز مشروع، كيف تختار طريقتك عادة؟",
    },
}

CLARIFY_TEXT = {
    "en": "I am asking about a real school habit, not a perfect answer. Describe what you usually do.",
    "ar": "أسأل عن عادة حقيقية في المدرسة، لا عن إجابة مثالية. صف ما تفعله غالبًا.",
}

EXAMPLES = {
    "Extraversion": {
        "en": "For example: I learn faster when I talk with classmates, or I focus better when I work quietly.",
        "ar": "مثال: أتعلم أسرع عندما أناقش زملائي، أو أركز أكثر عندما أعمل بهدوء وحدي.",
    },
    "Agreeableness": {
        "en": "For example: I listen first and suggest a compromise, or I defend my idea strongly.",
        "ar": "مثال: أستمع أولًا وأقترح حلًا وسطًا، أو أتمسك بفكرتي بقوة.",
    },
    "Conscientiousness": {
        "en": "For example: I write a checklist and start early, or I wait until the deadline is close.",
        "ar": "مثال: أكتب قائمة مهام وأبدأ مبكرًا، أو أنتظر حتى يقترب الموعد.",
    },
    "Emotional Stability": {
        "en": "For example: I stay calm and break the work down, or I become tense and lose focus.",
        "ar": "مثال: أبقى هادئًا وأقسم العمل، أو أتوتر وأفقد التركيز.",
    },
    "Intellect": {
        "en": "For example: I try a new creative method, or I choose the safest familiar method.",
        "ar": "مثال: أجرب طريقة جديدة ومبتكرة، أو أختار الطريقة المألوفة الأكثر أمانًا.",
    },
}

OPTIONS = {
    "Extraversion": {
        "en": ["I prefer discussing with others", "I prefer working alone", "It depends on the task", "I like leading the group"],
        "ar": ["أفضل النقاش مع الآخرين", "أفضل العمل وحدي", "يعتمد على المهمة", "أحب قيادة المجموعة"],
    },
    "Agreeableness": {
        "en": ["I listen and compromise", "I avoid conflict", "I defend my view", "I help the group agree"],
        "ar": ["أستمع وأقبل حلًا وسطًا", "أتجنب الخلاف", "أدافع عن رأيي", "أساعد المجموعة على الاتفاق"],
    },
    "Conscientiousness": {
        "en": ["I plan early", "I use reminders", "I work near the deadline", "I need help organizing"],
        "ar": ["أخطط مبكرًا", "أستخدم تذكيرات", "أعمل قرب الموعد", "أحتاج مساعدة في التنظيم"],
    },
    "Emotional Stability": {
        "en": ["I stay mostly calm", "I get tense but recover", "I lose focus", "I ask for support"],
        "ar": ["أبقى هادئًا غالبًا", "أتوتر ثم أستعيد هدوئي", "أفقد تركيزي", "أطلب الدعم"],
    },
    "Intellect": {
        "en": ["I try new ideas", "I compare options", "I use a familiar method", "I enjoy creative work"],
        "ar": ["أجرب أفكارًا جديدة", "أقارن بين الخيارات", "أستخدم طريقة مألوفة", "أستمتع بالعمل الإبداعي"],
    },
}

ENGLISH_CLARIFICATIONS = {
    "Extraversion": "I am asking whether school work usually feels easier with classmates and discussion, or with quiet independent work. Which is more typical for you, and why?",
    "Agreeableness": "I am asking how you usually respond when people in a group do not agree. Do you listen, compromise, avoid the conflict, or defend your view?",
    "Conscientiousness": "I am asking how you manage school tasks when there is real pressure, such as homework, deadlines, or tests. What do you usually do first?",
    "Emotional Stability": "I am asking what usually happens to your mood and focus when school becomes stressful. How do you react at first, and what helps or makes it harder?",
    "Intellect": "I am asking how you choose between a familiar method and a new or creative method for school work. What is more typical for you, and why?",
}

ENGLISH_EXAMPLE_REQUESTS = {
    "Extraversion": "For example, think of a class project or discussion. Did talking with classmates help you, or did you do better thinking quietly on your own?",
    "Agreeableness": "For example, think of a disagreement in group work. Did you listen and look for agreement, avoid the conflict, or push your own idea?",
    "Conscientiousness": "For example, think of a week with several assignments or a test. Did you plan early, use reminders, or leave things until later?",
    "Emotional Stability": "For example, think of a test, deadline, or sudden change in class. Did you stay calm, become tense, lose focus, or ask for support?",
    "Intellect": "For example, think of a project where you could use a new idea or a familiar method. Which did you choose, and why?",
}

ENGLISH_FOLLOWUPS = {
    "Extraversion": "Can you give one real school example where working with classmates helped you think more clearly, or where working alone helped more?",
    "Agreeableness": "Can you describe a time when you had to handle disagreement in a group project? What did you do first?",
    "Conscientiousness": "Can you describe a time when you had several school tasks due close together? How did you organize yourself?",
    "Emotional Stability": "Can you describe a time when something stressful happened at school? How did you respond at first?",
    "Intellect": "Can you describe a school task where you chose a new approach or a familiar method? Why did you choose it?",
}


def last_user_answer(state):
    for message in reversed(state.get("messages", [])):
        if message.get("role") == "user" and message.get("text"):
            return message["text"].strip()
    return ""


def short_answer_reference(prior_answer):
    prior = " ".join((prior_answer or "").split())
    if not prior:
        return ""
    if len(prior) > 90:
        prior = prior[:87].rsplit(" ", 1)[0] + "..."
    return prior


def with_prior_answer(base, prior_answer):
    prior = short_answer_reference(prior_answer)
    if not prior:
        return base
    return f"You mentioned: \"{prior}\". {base}"


def build_construct_aware_english_followup(trait, prior_answer=""):
    return with_prior_answer(ENGLISH_FOLLOWUPS.get(trait, ENGLISH_FOLLOWUPS["Extraversion"]), prior_answer)


def build_construct_aware_english_example_request(trait, prior_answer=""):
    return with_prior_answer(ENGLISH_EXAMPLE_REQUESTS.get(trait, ENGLISH_EXAMPLE_REQUESTS["Extraversion"]), prior_answer)


def build_construct_aware_english_clarification(trait, prior_answer=""):
    return with_prior_answer(ENGLISH_CLARIFICATIONS.get(trait, ENGLISH_CLARIFICATIONS["Extraversion"]), prior_answer)


def fallback_english_question(trait, prior_answer=""):
    if prior_answer:
        return build_construct_aware_english_followup(trait, prior_answer)
    return QUESTION_BANK.get(trait, QUESTION_BANK["Extraversion"])["en"]


LEXICON = {
    "en": {
        "Extraversion": {
            "high": ["group", "classmates", "talk", "discuss", "present", "lead", "participate", "friends", "team"],
            "low": ["alone", "quiet", "by myself", "listen more", "avoid speaking", "private"],
        },
        "Agreeableness": {
            "high": ["listen", "help", "compromise", "understand", "kind", "support", "cooperate", "agree together"],
            "low": ["argue", "fight", "blame", "ignore", "criticize", "my way"],
        },
        "Conscientiousness": {
            "high": ["plan", "schedule", "checklist", "early", "organize", "finish", "reminder", "prepare"],
            "low": ["late", "forget", "last minute", "messy", "delay", "procrastinate", "deadline"],
        },
        "Emotional Stability": {
            "high": ["calm", "steady", "recover", "breathe", "handle", "focus", "manage"],
            "low": ["stress", "panic", "nervous", "angry", "worried", "tense", "lose focus", "upset"],
        },
        "Intellect": {
            "high": ["new idea", "creative", "curious", "explore", "different way", "imagine", "experiment", "compare"],
            "low": ["familiar", "routine", "same way", "safe method", "simple way"],
        },
    },
    "ar": {
        "Extraversion": {
            "high": ["مجموعة", "زملاء", "نقاش", "أتحدث", "أشارك", "أقود", "أعرض", "فريق"],
            "low": ["وحدي", "بهدوء", "صامت", "لا أتكلم", "أتجنب الحديث", "منفرد"],
        },
        "Agreeableness": {
            "high": ["أستمع", "أساعد", "حل وسط", "أتفهم", "ألطف", "أتعاون", "أدعم", "نتفق"],
            "low": ["أجادل", "ألوم", "أنتقد", "أتجاهل", "رأيي فقط", "خلاف"],
        },
        "Conscientiousness": {
            "high": ["أخطط", "جدول", "قائمة", "مبكر", "أنظم", "أنهي", "تذكير", "أستعد"],
            "low": ["متأخر", "أنسى", "آخر لحظة", "فوضى", "أؤجل", "الموعد"],
        },
        "Emotional Stability": {
            "high": ["هادئ", "أتماسك", "أستعيد", "أتنفس", "أتعامل", "أركز", "أدير"],
            "low": ["توتر", "أتوتر", "قلق", "غضب", "أخاف", "أفقد التركيز", "أنزعج"],
        },
        "Intellect": {
            "high": ["فكرة جديدة", "إبداع", "فضول", "أستكشف", "طريقة مختلفة", "أتخيل", "أجرب", "أقارن"],
            "low": ["مألوفة", "روتين", "نفس الطريقة", "آمنة", "طريقة بسيطة"],
        },
    },
}


def normalize_language(lang):
    return "ar" if str(lang).lower().startswith("ar") else "en"


def bootstrap_session(name: str, lang: str):
    lang = normalize_language(lang)
    state = {
        "id": str(uuid4()),
        "name": name or ("طالب" if lang == "ar" else "Student"),
        "lang": lang,
        "messages": [],
        "evidence": [],
        "construct_status": {trait: _blank_status() for trait in TRAITS},
        "asked_constructs": [],
        "current_construct": None,
        "current_question": None,
        "turns": 0,
        "completed": False,
        "partial": False,
        "last_assistant_text": "",
        "last_options": [],
        "helper_counts": {},
    }
    append_assistant_message(state, {"kind": "intro", "text": intro_text(lang, state["name"])})
    append_assistant_message(state, build_next_question(state))
    return state


def _blank_status():
    return {
        "evidence_count": 0,
        "confidence": 0.0,
        "sufficient": False,
        "last_signal": None,
        "hidden_score_estimate": 3.0,
        "example_collected": False,
        "contradiction_flag": False,
        "needs_followup": True,
        "scores": [],
    }


def build_default_state(name="Student", lang="en"):
    lang = normalize_language(lang)
    return {
        "id": str(uuid4()),
        "name": name or ("طالب" if lang == "ar" else "Student"),
        "lang": lang,
        "messages": [],
        "evidence": [],
        "construct_status": {trait: _blank_status() for trait in TRAITS},
        "asked_constructs": [],
        "current_construct": None,
        "current_question": None,
        "turns": 0,
        "completed": False,
        "partial": False,
        "last_assistant_text": "",
        "last_options": [],
        "helper_counts": {},
    }


def ensure_state_shape(state, add_initial_question=True):
    """Upgrade old or partial session data to the current conversational state shape."""
    if not isinstance(state, dict):
        state = {}

    lang = normalize_language(state.get("lang", "en"))
    default = build_default_state(name=state.get("name", "Student"), lang=lang)
    upgraded = state

    for key, value in default.items():
        if key not in upgraded or upgraded[key] is None:
            upgraded[key] = deepcopy(value)

    upgraded["lang"] = lang
    if not isinstance(upgraded.get("messages"), list):
        upgraded["messages"] = []
    sanitized_messages = []
    for message in upgraded["messages"]:
        if not isinstance(message, dict):
            continue
        if message.get("role") == "assistant":
            visible_text = clean_visible_assistant_text(message.get("text", ""), lang=lang)
            if not visible_text:
                continue
            message = {**message, "text": visible_text}
        sanitized_messages.append(message)
    upgraded["messages"] = sanitized_messages
    if not isinstance(upgraded.get("evidence"), list):
        upgraded["evidence"] = []
    if not isinstance(upgraded.get("asked_constructs"), list):
        upgraded["asked_constructs"] = []
    if not isinstance(upgraded.get("last_options"), list):
        upgraded["last_options"] = []
    if not isinstance(upgraded.get("helper_counts"), dict):
        upgraded["helper_counts"] = {}
    if upgraded.get("current_question"):
        upgraded["current_question"] = clean_visible_assistant_text(upgraded["current_question"], lang=lang) or None

    raw_status = upgraded.get("construct_status")
    if not isinstance(raw_status, dict):
        raw_status = {}
    normalized_status = {}
    for trait in TRAITS:
        status = raw_status.get(trait, {})
        if not isinstance(status, dict):
            status = {}
        blank = _blank_status()
        blank.update({key: status.get(key, blank[key]) for key in blank})
        if not isinstance(blank.get("scores"), list):
            blank["scores"] = []
        blank["evidence_count"] = int(blank.get("evidence_count") or len(blank["scores"]) or 0)
        blank["confidence"] = float(blank.get("confidence") or 0.0)
        blank["hidden_score_estimate"] = float(blank.get("hidden_score_estimate") or 3.0)
        blank["sufficient"] = blank["evidence_count"] >= MIN_EVIDENCE_PER_TRAIT and blank["confidence"] >= TARGET_CONFIDENCE
        normalized_status[trait] = blank
    upgraded["construct_status"] = normalized_status

    if not upgraded.get("last_assistant_text") and upgraded["messages"]:
        for message in reversed(upgraded["messages"]):
            if message.get("role") == "assistant" and message.get("text"):
                upgraded["last_assistant_text"] = message["text"]
                break

    if add_initial_question and not upgraded.get("completed") and not upgraded.get("current_question"):
        append_assistant_message(upgraded, build_next_question(upgraded))

    return upgraded


def restore_state(session):
    return ensure_state_shape(deepcopy(session.get("k2_state"))) if session.get("k2_state") else None


def save_state(session, state):
    session["k2_state"] = deepcopy(ensure_state_shape(state))


def append_assistant_message(state, message):
    message = message or {}
    lang = state.get("lang", "en")
    fallback = fallback_assistant_text(state, message)
    text = ensure_non_empty_assistant_text(
        message.get("text", ""),
        fallback,
        lang=lang,
        context_label=message.get("kind") or "assistant",
    )
    if not text or text == state.get("last_assistant_text"):
        return
    spoken_text = ensure_non_empty_assistant_text(
        message.get("spoken_text") or text,
        text,
        lang=lang,
        context_label=f"{message.get('kind') or 'assistant'} spoken",
    )
    message = {**message, "text": text, "spoken_text": spoken_text}
    state["last_assistant_text"] = text
    state["messages"].append({"role": "assistant", **message})


def fallback_assistant_text(state, message):
    lang = state.get("lang", "en")
    kind = (message or {}).get("kind") or "assistant"
    trait = (message or {}).get("current_construct") or state.get("current_construct") or choose_next_construct(state) or TRAITS[0]
    current_question = state.get("current_question") or QUESTION_BANK[trait][lang]
    prior_answer = last_user_answer(state)
    if kind == "question":
        if lang == "en":
            return fallback_english_question(trait, prior_answer)
        return QUESTION_BANK[trait][lang]
    if kind == "followup":
        if lang == "ar":
            return f"أحتاج مثالًا قصيرًا من المدرسة عن {TRAIT_LABELS[lang][trait]}. ماذا حدث فعلًا؟"
        return build_construct_aware_english_followup(trait, prior_answer)
    if kind == "options":
        return "Choose one option if it fits, or write your own answer." if lang == "en" else "اختر ما يناسبك، أو اكتب إجابتك بأسلوبك."
    if kind == "completion":
        return completion_message(state)["text"] if not (message or {}).get("text") else (message or {}).get("text")
    if kind == "intro":
        return intro_text(lang, state.get("name", "Student"))
    if kind in {"clarify", "assistant"}:
        if lang == "ar":
            return f"{CLARIFY_TEXT[lang]}\n\n{current_question}"
        return build_construct_aware_english_clarification(trait, prior_answer)
    if kind == "example":
        if lang == "en":
            return build_construct_aware_english_example_request(trait, prior_answer)
        return f"{EXAMPLES[trait][lang]}\n\n{current_question}"
    if lang == "ar":
        return "اكتب مثالًا قصيرًا من موقف مدرسي حقيقي كي نتابع."
    return build_construct_aware_english_followup(trait, prior_answer)


def append_user_message(state, text):
    if text:
        state["messages"].append({"role": "user", "text": text})


def intro_text(lang, name):
    if lang == "ar":
        return (
            f"مرحبًا {name}. أنا K2 Think V2، وسأقود مقابلة تعليمية قصيرة عن عاداتك الدراسية والاجتماعية. "
            "أجب بجملة أو مثال من حياتك المدرسية، وسأستخدم إجاباتك لبناء صورة تعليمية مفيدة."
        )
    return (
        f"Hi {name}. I am K2 Think V2, and I will lead a short educational interview about your school and social habits. "
        "Answer naturally with a sentence or a real example from school life. I will use your answers to build a helpful learning profile."
    )


def current_progress(state):
    state = ensure_state_shape(state, add_initial_question=False)
    confident = sum(1 for trait in TRAITS if is_trait_sufficient(state, trait))
    asked = state.get("turns", 0)
    pct = min(100, int(((confident / len(TRAITS)) * 70) + (min(asked, MAX_QUESTIONS) / MAX_QUESTIONS * 30)))
    remaining_traits = len(TRAITS) - confident
    remaining_questions = max(0, min(MAX_QUESTIONS - asked, remaining_traits + 2))
    return {
        "done": confident,
        "total": len(TRAITS),
        "percent": pct,
        "remaining": remaining_questions,
        "minutes": max(1, round(remaining_questions * 0.6)),
        "asked": asked,
        "max_questions": MAX_QUESTIONS,
    }


def get_chat_payload(state):
    state = ensure_state_shape(state)
    progress = current_progress(state)
    return {
        "name": state["name"],
        "lang": state["lang"],
        "messages": state["messages"],
        "trait_labels": TRAIT_LABELS,
        "item": not is_complete(state),
        "rating_options": [],
        "helper_labels": HELPERS[state["lang"]],
        "helper_options": state.get("last_options", []),
        "current_construct": state.get("current_construct"),
        "construct_status": state.get("construct_status", {}),
        "progress": progress,
        "estimated_time": progress["minutes"],
        "can_end_now": bool(state.get("evidence")),
    }


def is_complete(state):
    state = ensure_state_shape(state, add_initial_question=False)
    return bool(state.get("completed"))


def is_trait_sufficient(state, trait):
    state = ensure_state_shape(state, add_initial_question=False)
    status = state["construct_status"].get(trait, _blank_status())
    sufficient = status["evidence_count"] >= MIN_EVIDENCE_PER_TRAIT and status["confidence"] >= TARGET_CONFIDENCE
    status["sufficient"] = sufficient
    return sufficient


def choose_next_construct(state):
    state = ensure_state_shape(state, add_initial_question=False)
    statuses = state["construct_status"]
    insufficient = [trait for trait in TRAITS if not is_trait_sufficient(state, trait)]
    if not insufficient:
        return None
    return sorted(
        insufficient,
        key=lambda trait: (
            statuses[trait]["confidence"],
            statuses[trait]["evidence_count"],
            state["asked_constructs"].count(trait),
        ),
    )[0]


def build_next_question(state):
    state = ensure_state_shape(state, add_initial_question=False)
    lang = state["lang"]
    trait = choose_next_construct(state)
    if not trait:
        state["completed"] = True
        return completion_message(state)

    state["current_construct"] = trait
    state["asked_constructs"].append(trait)
    base_question = QUESTION_BANK[trait][lang]
    prior_answer = last_user_answer(state)
    if trait == "Extraversion" and not state.get("evidence") and state.get("turns", 0) == 0:
        question = base_question
    else:
        k2_question = generate_k2_question(
            {
                "lang": lang,
                "target_construct": trait,
                "target_label": TRAIT_LABELS[lang][trait],
                "base_question": base_question,
                "last_user_answer": prior_answer,
                "known_evidence_summary": compact_evidence_summary(state, lang),
                "avoid_repeating": state.get("current_question") or "",
            }
        )
        question = k2_question or base_question
    if lang == "en" and is_weak_english_prompt(question):
        question = fallback_english_question(trait, prior_answer)
    state["current_question"] = question
    state["last_options"] = []
    return {
        "kind": "question",
        "title": "K2 Think V2" if lang == "en" else "K2 Think V2",
        "text": question,
        "current_construct": trait,
        "helpers": list(HELPERS[lang].values()),
    }


def compact_evidence_summary(state, lang):
    state = ensure_state_shape(state, add_initial_question=False)
    pieces = []
    for trait in TRAITS:
        status = state.get("construct_status", {}).get(trait, _blank_status())
        if status["evidence_count"]:
            label = TRAIT_LABELS[lang][trait]
            pieces.append(f"{label}: {status['evidence_count']} evidence, confidence {status['confidence']:.2f}")
    return "; ".join(pieces) or ("no prior evidence" if lang == "en" else "لا توجد أدلة سابقة")


def parse_helper(text, helper, lang):
    helper = (helper or "").strip().lower()
    raw = (text or "").strip().lower()
    if helper in {"clarify", "example", "options", "simpler"}:
        return "clarify" if helper == "simpler" else helper
    if len(raw.split()) > 6:
        return None
    maps = {
        "en": {"clarify": ["clarify", "explain", "simpler"], "example": ["example"], "options": ["options", "choices"]},
        "ar": {"clarify": ["وضح", "توضيح", "اشرح", "ببساطة"], "example": ["مثال"], "options": ["خيارات", "اختيارات"]},
    }
    for key, words in maps[lang].items():
        if any(word in raw for word in words):
            return key
    return None


def is_end_request(user_text, helper, lang):
    helper = (helper or "").strip().lower()
    raw = (user_text or "").strip().lower()
    if helper == "end_test":
        return True
    if lang == "ar":
        return any(phrase in raw for phrase in ["انهاء", "إنهاء", "أنهي", "تقرير الآن", "اكتف", "أوقف"])
    return any(phrase in raw for phrase in ["end test", "finish now", "report now", "stop now", "generate report"])


def handle_user_input(state, user_text="", helper=""):
    state = ensure_state_shape(deepcopy(state))
    lang = state["lang"]
    if is_complete(state):
        return state, None

    if is_end_request(user_text, helper, lang):
        state["completed"] = True
        state["partial"] = True
        return state, completion_message(state)

    display_text = (user_text or "").strip()
    helper_key = parse_helper(display_text, helper, lang)
    if display_text:
        append_user_message(state, display_text)

    if helper_key:
        return state, helper_response(state, helper_key)

    evidence = extract_evidence(display_text, lang, state.get("current_construct"))
    if not evidence:
        return state, insufficient_answer_message(state)

    state["turns"] += 1
    for entry in evidence:
        add_evidence(state, entry, display_text)

    if should_finish(state):
        state["completed"] = True
        return state, completion_message(state)

    if answer_needs_followup(display_text, evidence):
        return state, followup_message(state)

    next_question = build_next_question(state)
    next_question["text"] = transition_text(lang, evidence) + "\n\n" + next_question["text"]
    return state, next_question


def helper_response(state, helper_key):
    state = ensure_state_shape(state, add_initial_question=False)
    lang = state["lang"]
    trait = state.get("current_construct") or choose_next_construct(state) or TRAITS[0]
    prior_answer = last_user_answer(state)
    count_key = f"{trait}:{helper_key}"
    state["helper_counts"][count_key] = state["helper_counts"].get(count_key, 0) + 1
    if state["helper_counts"][count_key] > 2:
        text = build_construct_aware_english_example_request(trait, prior_answer) if lang == "en" else "أوضحت الفكرة بما يكفي. اذكر مثالًا مدرسيًا واحدًا كي نتابع."
        return {"kind": "assistant", "text": text, "helpers": []}
    if helper_key == "clarify":
        if lang == "en":
            return {"kind": "clarify", "text": build_construct_aware_english_clarification(trait, prior_answer), "helpers": []}
        return {"kind": "clarify", "text": f"{CLARIFY_TEXT[lang]}\n\n{state.get('current_question') or QUESTION_BANK[trait][lang]}", "helpers": []}
    if helper_key == "example":
        if lang == "en":
            return {"kind": "example", "text": build_construct_aware_english_example_request(trait, prior_answer), "helpers": []}
        return {"kind": "example", "text": f"{EXAMPLES[trait][lang]}\n\n{state.get('current_question') or QUESTION_BANK[trait][lang]}", "helpers": []}
    if helper_key == "options":
        state["last_options"] = OPTIONS[trait][lang]
        text = "Choose one if it fits, or write your own answer." if lang == "en" else "اختر ما يناسبك، أو اكتب إجابتك بأسلوبك."
        return {"kind": "options", "text": text, "helper_options": state["last_options"], "helpers": []}
    return None


def extract_evidence(text, lang, current_construct=None):
    raw = (text or "").strip()
    if not raw:
        return []
    lowered = raw.lower()
    entries = []
    for trait in TRAITS:
        score_hits = []
        for word in LEXICON[lang][trait]["high"]:
            if word.lower() in lowered:
                score_hits.append(4.4)
        for word in LEXICON[lang][trait]["low"]:
            if word.lower() in lowered:
                score_hits.append(1.8)
        if score_hits:
            avg = sum(score_hits) / len(score_hits)
            confidence = min(0.82, 0.42 + 0.12 * len(score_hits))
            entries.append(_evidence_entry(trait, avg, confidence, "keyword_pattern", raw))

    if current_construct and not any(entry["construct"] == current_construct for entry in entries):
        score = option_score_for_text(raw, lang, current_construct)
        if score:
            entries.append(_evidence_entry(current_construct, score, 0.55, "choice_or_short_answer", raw))

    if len(raw.split()) >= 16 and current_construct and not any(entry["construct"] == current_construct for entry in entries):
        entries.append(_evidence_entry(current_construct, 3.0, 0.36, "general_example", raw))
    return entries


def option_score_for_text(text, lang, trait):
    raw = text.lower()
    options = OPTIONS[trait][lang]
    if any(option.lower() == raw for option in options):
        index = [option.lower() for option in options].index(raw)
        score_maps = {
            "Extraversion": [4.4, 1.8, 3.0, 4.7],
            "Agreeableness": [4.6, 3.0, 2.4, 4.5],
            "Conscientiousness": [4.6, 4.1, 2.0, 2.7],
            "Emotional Stability": [4.6, 3.2, 1.8, 3.4],
            "Intellect": [4.6, 4.0, 2.3, 4.7],
        }
        return score_maps[trait][index]
    if lang == "en":
        if raw in {"agree", "strongly agree"}:
            return 4.0
        if raw in {"disagree", "strongly disagree"}:
            return 2.0
    return None


def _evidence_entry(trait, score, confidence, evidence_type, source):
    return {
        "construct": trait,
        "evidence_type": evidence_type,
        "inferred_meaning": "high" if score >= 3.6 else "low" if score <= 2.4 else "mixed",
        "hidden_score": round(score, 2),
        "confidence": round(confidence, 2),
        "followup_needed": confidence < 0.5,
        "source": source[:220],
    }


def add_evidence(state, entry, source_text):
    state = ensure_state_shape(state, add_initial_question=False)
    trait = entry["construct"]
    status = state["construct_status"].setdefault(trait, _blank_status())
    previous_scores = list(status["scores"])
    status["scores"].append(entry["hidden_score"])
    status["evidence_count"] += 1
    status["hidden_score_estimate"] = round(sum(status["scores"]) / len(status["scores"]), 2)
    status["confidence"] = round(min(0.95, status["confidence"] + entry["confidence"] * 0.42), 2)
    status["example_collected"] = status["example_collected"] or len(source_text.split()) >= 10
    if previous_scores and (max(previous_scores + [entry["hidden_score"]]) - min(previous_scores + [entry["hidden_score"]]) >= 2.2):
        status["contradiction_flag"] = True
        status["confidence"] = round(max(0.25, status["confidence"] - 0.16), 2)
    status["needs_followup"] = not is_trait_sufficient(state, trait)
    status["last_signal"] = entry.get("inferred_meaning")
    state["evidence"].append(entry)


def answer_needs_followup(text, evidence):
    if len((text or "").split()) < 5:
        return True
    return any(entry["followup_needed"] for entry in evidence)


def followup_message(state):
    state = ensure_state_shape(state, add_initial_question=False)
    lang = state["lang"]
    trait = state.get("current_construct") or choose_next_construct(state) or TRAITS[0]
    prior_answer = last_user_answer(state)
    if lang == "ar":
        text = f"هذا مفيد. أحتاج مثالًا قصيرًا من المدرسة عن {TRAIT_LABELS[lang][trait]}. ماذا حدث فعلًا؟"
    else:
        text = build_construct_aware_english_followup(trait, prior_answer)
    return {"kind": "followup", "text": text, "helpers": list(HELPERS[lang].values())}


def insufficient_answer_message(state):
    state = ensure_state_shape(state, add_initial_question=False)
    lang = state["lang"]
    trait = state.get("current_construct") or choose_next_construct(state) or TRAITS[0]
    if lang == "ar":
        text = "أحتاج إلى تفصيل أكثر. اكتب جملة عن موقف مدرسي حقيقي، أو اطلب خيارات إذا أردت."
    else:
        text = build_construct_aware_english_clarification(trait, last_user_answer(state))
    return {"kind": "assistant", "text": text, "helpers": list(HELPERS[lang].values())}


def transition_text(lang, evidence):
    traits = []
    for entry in evidence:
        label = TRAIT_LABELS[lang][entry["construct"]]
        if label not in traits:
            traits.append(label)
    if lang == "ar":
        return "اتضحت لدي مؤشرات مفيدة عن: " + "، ".join(traits) + "."
    return "Thanks, that gives me a clearer picture of: " + ", ".join(traits) + "."


def should_finish(state):
    state = ensure_state_shape(state, add_initial_question=False)
    if state.get("turns", 0) >= MAX_QUESTIONS:
        return True
    sufficient_count = sum(1 for trait in TRAITS if is_trait_sufficient(state, trait))
    return sufficient_count == len(TRAITS) or (sufficient_count >= 4 and state.get("turns", 0) >= 7)


def completion_message(state):
    state = ensure_state_shape(state, add_initial_question=False)
    lang = state["lang"]
    if state.get("partial"):
        text = "أنهيت التقييم الآن. سأعرض تقريرًا جزئيًا يوضح ما تدعمه الإجابات الحالية وما يحتاج إلى توضيح إضافي." if lang == "ar" else "You ended the test now. I will show a partial report that separates supported evidence from areas needing more input."
    else:
        text = "اكتملت المقابلة التعليمية. سأعرض التقرير الآن." if lang == "ar" else "The educational interview is complete. I will show the report now."
    return {"kind": "completion", "text": text, "helpers": []}


def get_result_payload(state):
    state = ensure_state_shape(state, add_initial_question=False)
    scores = score_from_evidence(state)
    confidence = confidence_summary(state)
    lang = state["lang"]
    student_report = build_student_report(scores, confidence, lang, state.get("partial", False))
    educator_report = build_educator_report(scores, confidence, lang)
    return {
        "response_id": state["id"],
        "name": state["name"],
        "lang": lang,
        "scores": scores,
        "confidence": confidence,
        "student_report": student_report,
        "educator_report": educator_report,
        "assistant_summary": build_result_context(scores, lang, state),
        "messages": state["messages"],
        "trait_labels": TRAIT_LABELS,
        "evidence": state.get("evidence", []),
        "partial": state.get("partial", False),
    }


def score_from_evidence(state):
    state = ensure_state_shape(state, add_initial_question=False)
    results = {}
    for trait in TRAITS:
        status = state["construct_status"].get(trait, _blank_status())
        estimate = status["hidden_score_estimate"] if status["evidence_count"] else 3.0
        percent = round((estimate - 1) / 4 * 100, 1)
        band = "Low" if percent < 35 else "Medium" if percent < 65 else "High"
        results[trait] = {"raw_sum": round(estimate * 10, 1), "percent": percent, "band": band}
    return results


def confidence_summary(state):
    state = ensure_state_shape(state, add_initial_question=False)
    summary = {}
    for trait in TRAITS:
        status = state["construct_status"].get(trait, _blank_status())
        confidence = status["confidence"]
        if confidence >= 0.68 and status["evidence_count"] >= 2:
            label, label_ar, group = "strong evidence", "دليل قوي", "strong"
        elif confidence >= 0.38 and status["evidence_count"] >= 1:
            label, label_ar, group = "moderate evidence", "دليل متوسط", "moderate"
        else:
            label, label_ar, group = "needs more input", "يحتاج إلى إجابات أكثر", "insufficient"
        summary[trait] = {
            "confidence": confidence,
            "evidence_count": status["evidence_count"],
            "label": label,
            "label_ar": label_ar,
            "group": group,
            "needs_more_input": group == "insufficient",
            "contradiction_flag": status["contradiction_flag"],
        }
    return summary


def build_student_report(scores, confidence, lang, partial):
    descriptions = {
        "en": {
            "High": "This appears to be a relative strength in the current evidence.",
            "Medium": "The current evidence suggests a balanced or situational pattern.",
            "Low": "The current evidence suggests this may need support or may be less preferred.",
        },
        "ar": {
            "High": "تظهر الأدلة الحالية أن هذه السمة قد تكون نقطة قوة نسبية.",
            "Medium": "تشير الأدلة الحالية إلى نمط متوازن أو مرتبط بالموقف.",
            "Low": "تشير الأدلة الحالية إلى أن هذه السمة قد تحتاج إلى دعم أو أنها أقل تفضيلًا.",
        },
    }
    suggestions = {
        "Extraversion": {"en": "Use a mix of discussion and quiet work.", "ar": "وازن بين النقاش والعمل الهادئ."},
        "Agreeableness": {"en": "Practice clear disagreement with respectful listening.", "ar": "تدرّب على الاختلاف الواضح مع الاستماع باحترام."},
        "Conscientiousness": {"en": "Use short plans, reminders, and visible deadlines.", "ar": "استخدم خططًا قصيرة وتذكيرات ومواعيد واضحة."},
        "Emotional Stability": {"en": "Break stressful work into smaller steps and ask for support early.", "ar": "قسّم العمل الضاغط إلى خطوات صغيرة واطلب الدعم مبكرًا."},
        "Intellect": {"en": "Use creative options while keeping a clear completion path.", "ar": "استخدم أفكارًا إبداعية مع الحفاظ على طريق واضح للإنجاز."},
    }
    summary = {}
    for trait, data in scores.items():
        conf = confidence[trait]
        summary[trait] = {
            "label": trait_label(trait, lang),
            "band": data["band"],
            "score_percent": data["percent"],
            "description": descriptions[lang][data["band"]],
            "suggestion": suggestions[trait][lang],
            "confidence_label": conf["label_ar"] if lang == "ar" else conf["label"],
            "evidence_count": conf["evidence_count"],
            "needs_more_input": conf["needs_more_input"],
        }
    disclaimer = {
        "en": "This is educational guidance only, not a clinical diagnosis. Limited evidence is marked clearly.",
        "ar": "هذا إرشاد تعليمي فقط وليس تشخيصًا سريريًا. يتم توضيح الأدلة المحدودة بوضوح.",
    }
    return {"summary": summary, "disclaimer": disclaimer, "partial": partial}


def build_educator_report(scores, confidence, lang):
    notes = {}
    for trait, data in scores.items():
        conf = confidence[trait]
        if lang == "ar":
            note = f"{TRAIT_LABELS[lang][trait]}: {conf['label_ar']} من {conf['evidence_count']} دليل. قدّر الدعم وفق هذا المستوى من الثقة."
        else:
            note = f"{trait}: {conf['label']} from {conf['evidence_count']} evidence point(s). Match support to this confidence level."
        notes[trait] = {**conf, "label": trait_label(trait, lang), "band": data["band"], "score_percent": data["percent"], "note": note}
    disclaimer = {
        "en": "For classroom support only; collect more evidence before high-stakes decisions.",
        "ar": "للدعم التعليمي فقط؛ اجمع أدلة إضافية قبل أي قرار عالي الأثر.",
    }
    return {"overview": notes, "disclaimer": disclaimer}


def build_result_context(scores, lang, state=None):
    state = ensure_state_shape(state or {}, add_initial_question=False)
    return generate_narrative(
        scores,
        lang=lang,
        name=state.get("name", "Student"),
        confidence=confidence_summary(state) if state.get("construct_status") else None,
        partial=state.get("partial", False),
    )
