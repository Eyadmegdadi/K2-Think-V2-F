TRAIT_KEYS = ["Extraversion", "Agreeableness", "Conscientiousness", "Emotional Stability", "Intellect"]

TRAIT_LABELS = {
    "en": {
        "Extraversion": "Extraversion",
        "Agreeableness": "Agreeableness",
        "Conscientiousness": "Conscientiousness",
        "Emotional Stability": "Emotional Stability",
        "Intellect": "Openness to Experience",
    },
    "ar": {
        "Extraversion": "التفاعل الاجتماعي",
        "Agreeableness": "التوافق",
        "Conscientiousness": "الانضباط",
        "Emotional Stability": "الثبات الانفعالي",
        "Intellect": "الانفتاح على الخبرة",
    },
}


def trait_labels_for(lang):
    return TRAIT_LABELS["ar" if str(lang).lower().startswith("ar") else "en"]


def trait_label(trait, lang):
    return trait_labels_for(lang).get(trait, trait)


def validate_unique_arabic_labels():
    labels = list(TRAIT_LABELS["ar"].values())
    return len(labels) == len(set(labels))
