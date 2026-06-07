import os
from typing import List, Dict

# IPIP-50 simplified implementation: public-domain items (English + Arabic),
# mapping to Big Five traits and reverse scoring flags.

ITEMS = [
    {"id":1, "en":"Is talkative", "ar":"كثير الكلام", "trait":"Extraversion", "reverse":False},
    {"id":2, "en":"Tends to find fault with others", "ar":"يميل إلى انتقاد الآخرين", "trait":"Agreeableness", "reverse":True},
    {"id":3, "en":"Does a thorough job", "ar":"يقوم بالعمل بدقة", "trait":"Conscientiousness", "reverse":False},
    {"id":4, "en":"Is depressed, blue", "ar":"محبط أو حزين", "trait":"Emotional Stability", "reverse":True},
    {"id":5, "en":"Is original, comes up with new ideas", "ar":"مبتكر ويأتي بأفكار جديدة", "trait":"Intellect", "reverse":False},
    {"id":6, "en":"Is reserved", "ar":"منطوٍ/متحفظ", "trait":"Extraversion", "reverse":True},
    {"id":7, "en":"Is helpful and unselfish with others", "ar":"مساعد وغير أناني مع الآخرين", "trait":"Agreeableness", "reverse":False},
    {"id":8, "en":"Can be somewhat careless", "ar":"قد يكون مهملًا بعض الشيء", "trait":"Conscientiousness", "reverse":True},
    {"id":9, "en":"Is relaxed, handles stress well", "ar":"هادئ ويتعامل جيدًا مع الضغوط", "trait":"Emotional Stability", "reverse":False},
    {"id":10, "en":"Has an active imagination", "ar":"لديه خيال نشط", "trait":"Intellect", "reverse":False},
    {"id":11, "en":"Is full of energy", "ar":"مفعم بالطاقة", "trait":"Extraversion", "reverse":False},
    {"id":12, "en":"Starts quarrels with others", "ar":"يبدأ مشاحنات مع الآخرين", "trait":"Agreeableness", "reverse":True},
    {"id":13, "en":"Perseveres until the task is finished", "ar":"يثابر حتى إنجاز المهمة", "trait":"Conscientiousness", "reverse":False},
    {"id":14, "en":"Can be tense", "ar":"قد يكون متوتراً", "trait":"Emotional Stability", "reverse":True},
    {"id":15, "en":"Has few artistic interests", "ar":"له اهتمامات فنية قليلة", "trait":"Intellect", "reverse":True},
    {"id":16, "en":"Generates a lot of enthusiasm", "ar":"يبدي حماسًا كبيرًا", "trait":"Extraversion", "reverse":False},
    {"id":17, "en":"Sympathizes with others' feelings", "ar":"يتعاطف مع مشاعر الآخرين", "trait":"Agreeableness", "reverse":False},
    {"id":18, "en":"Tends to be disorganized", "ar":"يميل لأن يكون غير منظم", "trait":"Conscientiousness", "reverse":True},
    {"id":19, "en":"Worries a lot", "ar":"يقلق كثيرًا", "trait":"Emotional Stability", "reverse":True},
    {"id":20, "en":"Has a vivid imagination", "ar":"لديه خيال حي", "trait":"Intellect", "reverse":False},
    {"id":21, "en":"Talks to a lot of different people at parties", "ar":"يتحدث إلى الكثير من الأشخاص في الحفلات", "trait":"Extraversion", "reverse":False},
    {"id":22, "en":"Is not interested in other people's problems", "ar":"غير مهتم بمشاكل الآخرين", "trait":"Agreeableness", "reverse":True},
    {"id":23, "en":"Keeps things neat and tidy", "ar":"يحافظ على النظام والنظافة", "trait":"Conscientiousness", "reverse":False},
    {"id":24, "en":"Rarely feels anxious or afraid", "ar":"نادراً ما يشعر بالقلق أو الخوف", "trait":"Emotional Stability", "reverse":False},
    {"id":25, "en":"Prefers work that is routine", "ar":"يفضل العمل الروتيني", "trait":"Intellect", "reverse":True},
    {"id":26, "en":"Has little to say", "ar":"قليل الكلام", "trait":"Extraversion", "reverse":True},
    {"id":27, "en":"Is sometimes rude to others", "ar":"أحيانًا يكون وقحًا مع الآخرين", "trait":"Agreeableness", "reverse":True},
    {"id":28, "en":"Does things efficiently", "ar":"يقوم بالأشياء بكفاءة", "trait":"Conscientiousness", "reverse":False},
    {"id":29, "en":"Gets nervous easily", "ar":"يتوتر بسهولة", "trait":"Emotional Stability", "reverse":True},
    {"id":30, "en":"Likes to reflect, play with ideas", "ar":"يحب التأمل والتفكير بالأفكار", "trait":"Intellect", "reverse":False},
    {"id":31, "en":"Wants to have a lot of fun", "ar":"يرغب في قضاء الكثير من المرح", "trait":"Extraversion", "reverse":False},
    {"id":32, "en":"Feels little concern for others", "ar":"يظهر قلقًا ضئيلًا تجاه الآخرين", "trait":"Agreeableness", "reverse":True},
    {"id":33, "en":"Is a reliable worker", "ar":"عامل/موظف موثوق", "trait":"Conscientiousness", "reverse":False},
    {"id":34, "en":"Can be moody", "ar":"قد يكون متقلب المزاج", "trait":"Emotional Stability", "reverse":True},
    {"id":35, "en":"Does not have a good imagination", "ar":"ليس لديه خيال جيد", "trait":"Intellect", "reverse":True},
    {"id":36, "en":"Keeps in the background", "ar":"يبقى في الخلفية", "trait":"Extraversion", "reverse":True},
    {"id":37, "en":"Is considerate and kind to almost everyone", "ar":"مراعٍ ولطيف مع معظم الناس", "trait":"Agreeableness", "reverse":False},
    {"id":38, "en":"Makes a mess of things", "ar":"يفعل فوضى بالأشياء", "trait":"Conscientiousness", "reverse":True},
    {"id":39, "en":"Remains calm in tense situations", "ar":"يبقى هادئًا في المواقف المتوترة", "trait":"Emotional Stability", "reverse":False},
    {"id":40, "en":"Prefers work that is complex and challenging", "ar":"يفضل العمل المعقد والتحديات", "trait":"Intellect", "reverse":False},
    {"id":41, "en":"Is outgoing, sociable", "ar":"منفتح واجتماعي", "trait":"Extraversion", "reverse":False},
    {"id":42, "en":"Is critical, skeptical of others", "ar":"نقدي أو متشكك تجاه الآخرين", "trait":"Agreeableness", "reverse":True},
    {"id":43, "en":"Does things according to a plan", "ar":"يقوم بالأشياء وفق خطة", "trait":"Conscientiousness", "reverse":False},
    {"id":44, "en":"Gets upset easily", "ar":"ينزعج بسهولة", "trait":"Emotional Stability", "reverse":True},
    {"id":45, "en":"Values artistic experiences", "ar":"يقدّر التجارب الفنية", "trait":"Intellect", "reverse":False},
    {"id":46, "en":"Has a lot of friends", "ar":"لديه الكثير من الأصدقاء", "trait":"Extraversion", "reverse":False},
    {"id":47, "en":"Is sometimes not nice to others", "ar":"أحيانًا غير لطيف مع الآخرين", "trait":"Agreeableness", "reverse":True},
    {"id":48, "en":"Makes plans and follows through", "ar":"يضع خططًا وينفذها", "trait":"Conscientiousness", "reverse":False},
    {"id":49, "en":"Has frequent mood swings", "ar":"يتقلب مزاجه كثيرًا", "trait":"Emotional Stability", "reverse":True},
    {"id":50, "en":"Is curious about many different things", "ar":"فضولي بشأن أشياء عديدة", "trait":"Intellect", "reverse":False}
]


def get_items(lang: str = 'en') -> List[Dict]:
    items = []
    for it in ITEMS:
        text = it['en'] if lang == 'en' else it.get('ar', it['en'])
        items.append({'id': it['id'], 'text': text, 'trait': it['trait'], 'reverse': it['reverse']})
    return items


def score(answers: Dict[str, int]) -> Dict:
    # answers keys are string indices '1'..'50' with values 1..5
    traits = {"Extraversion": [], "Agreeableness": [], "Conscientiousness": [], "Emotional Stability": [], "Intellect": []}
    for it in ITEMS:
        q = str(it['id'])
        raw = int(answers.get(q, 0))
        if raw <= 0:
            # unanswered treated as neutral (3)
            raw = 3
        val = 6 - raw if it['reverse'] else raw
        traits[it['trait']].append(val)

    results = {}
    for trait, vals in traits.items():
        total = sum(vals)
        # each trait has 10 items, raw range 10..50
        percent = round((total - 10) / 40 * 100, 1)
        if percent < 35:
            band = 'Low'
        elif percent < 65:
            band = 'Medium'
        else:
            band = 'High'
        results[trait] = {'raw_sum': total, 'percent': percent, 'band': band}
    return results


def generate_student_report(scores: Dict, lang: str = 'en') -> Dict:
    # Return simple deterministic student-facing explanations per trait
    texts_en = {
        'Extraversion': 'How outgoing and energetic you tend to be.',
        'Agreeableness': 'How cooperative and compassionate you are with others.',
        'Conscientiousness': 'How organized, responsible, and hardworking you are.',
        'Emotional Stability': 'How calm and emotionally steady you tend to be.',
        'Intellect': 'How curious, imaginative, and open to ideas you are.'
    }
    suggestions_en = {
        'Extraversion': 'Join group study or present in class to build social learning skills.',
        'Agreeableness': 'Practice active listening and peer collaboration activities.',
        'Conscientiousness': 'Use checklists and planning tools to improve study habits.',
        'Emotional Stability': 'Learn stress-management techniques and ask for support when needed.',
        'Intellect': 'Try creative projects and open-ended problems to explore ideas.'
    }

    texts_ar = {
        'Extraversion': 'مقدار انفتاحك ونشاطك الاجتماعي.',
        'Agreeableness': 'مدى تعاملك بتعاون وتعاطف مع الآخرين.',
        'Conscientiousness': 'مدى تنظيمك ومسؤوليتك واجتهادك.',
        'Emotional Stability': 'مدى هدوئك واستقامتك العاطفية.',
        'Intellect': 'مدى فضولك وخيالك وانفتاحك على الأفكار.'
    }
    suggestions_ar = {
        'Extraversion': 'شارك في مجموعات دراسية أو قدم عروضًا لتقوية المهارات الاجتماعية.',
        'Agreeableness': 'مارس الاستماع الفعّال وأنشطة التعاون مع الأقران.',
        'Conscientiousness': 'استخدم قوائم مهام وأدوات تخطيط لتحسين عادات الدراسة.',
        'Emotional Stability': 'تعلّم تقنيات إدارة الضغوط واطلب الدعم عند الحاجة.',
        'Intellect': 'جرّب مشاريع إبداعية ومسائل مفتوحة لاستكشاف الأفكار.'
    }

    report = {'summary': {}, 'disclaimer': {}}
    for trait, data in scores.items():
        if lang == 'en':
            desc = texts_en[trait]
            sugg = suggestions_en[trait]
        else:
            desc = texts_ar[trait]
            sugg = suggestions_ar[trait]
        report['summary'][trait] = {
            'band': data['band'],
            'score_percent': data['percent'],
            'description': desc,
            'suggestion': sugg
        }

    report['disclaimer'] = {
        'en': 'This report is for educational guidance only and not a clinical diagnosis.',
        'ar': 'هذا التقرير مخصّص للإرشاد التعليمي فقط وليس تشخيصًا طبيًا.'
    }
    return report


def generate_educator_report(scores: Dict, lang: str = 'en') -> Dict:
    # Short, actionable notes for educators
    notes_en = {
        'Extraversion': 'Consider group work and opportunities for participation.',
        'Agreeableness': 'Encourage cooperative tasks and teach conflict resolution.',
        'Conscientiousness': 'Support with routines, checklists, and time management.',
        'Emotional Stability': 'Monitor stressors and provide calming strategies.',
        'Intellect': 'Offer enrichment and open-ended tasks to stimulate curiosity.'
    }
    notes_ar = {
        'Extraversion': 'قدّم أنشطة جماعية وفرصًا للمشاركة.',
        'Agreeableness': 'شجّع الأعمال التعاونية وعلّم حل النزاعات.',
        'Conscientiousness': 'ادعم بالروتين وقوائم المهام وإدارة الوقت.',
        'Emotional Stability': 'راقب مصادر التوتر وقدّم استراتيجيات للهدوء.',
        'Intellect': 'وفّر مهامًا إثرائية ومفتوحة لتحفيز الفضول.'
    }
    report = {'overview': {}, 'disclaimer': {}}
    for trait, data in scores.items():
        report['overview'][trait] = {
            'band': data['band'],
            'score_percent': data['percent'],
            'note': notes_en[trait] if lang == 'en' else notes_ar[trait]
        }
    report['disclaimer'] = {
        'en': 'For classroom support only; refer to specialists for clinical concerns.',
        'ar': 'للدعم في الصف فقط؛ راجع الاختصاصيين للمخاوف السريرية.'
    }
    return report
