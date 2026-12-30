#!/usr/bin/env python3
"""
Build a French-tutor training set for "Camille" from French Coach's own course data.

No AI model writes this data: every example comes from the 12-week course in
french-coach.html (phrases, vocabulary, Hindi meanings, Devanagari pronunciation)
plus rule-based "learner mistakes" with their corrections. That keeps it legal to
use for fine-tuning and keeps the answers correct.

Usage:
    python build_dataset.py --html ../french-coach.html --out camille_train.jsonl

Each line is a chat example:
    {"messages":[{"role":"system",...},{"role":"user",...},{"role":"assistant",...}]}
The assistant message is the same JSON that French Coach expects from Camille:
    {"reply","translation","corrections":[...],"native_tip","new_words":[...],"score"}
"""
import argparse, json, random, re, unicodedata

random.seed(7)

# ---------------------------------------------------------------- course data
def load_course(path):
    html = open(path, encoding="utf-8").read()
    raw = html[html.index("const RAW=["): html.index("const split=")]
    weeks = []
    for blk in re.split(r"\n\{w:", raw)[1:]:
        w = int(re.match(r"(\d+)", blk).group(1))
        lvl = re.search(r'lvl:"(A\d|B\d)"', blk).group(1)
        title = re.search(r'en:\{title:"([^"]+)"', blk).group(1)
        grammar = re.search(r'en:\{title:"[^"]+",grammar:"([^"]+)"', blk).group(1)
        def items(key):
            m = re.search(key + r':\[(.*?)\]\}?', blk, re.S)
            out = []
            for s in re.findall(r'"([^"]*\|[^"]*\|[^"]*\|[^"]*)"', m.group(1)):
                fr, en, hi, pr = s.split("|")
                out.append(dict(fr=fr.replace("{N}", "Abhi"), en=en.replace("{N}", "Abhi"),
                                hi=hi.replace("{N}", "अभि"), pr=pr.replace("{N}", "अभि")))
            return out
        weeks.append(dict(w=w, lvl=lvl, title=title, grammar=grammar,
                          ph=items(r"\bph"), vo=items(r"\bvo")))
    return weeks

# ---------------------------------------------------------------- mistakes
def strip_accents(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")

# each rule: (name, type, function(sentence) -> wrong or None, why_en, why_hi)
RULES = [
    ("gender_le_la", "gender",
     lambda s: re.sub(r"\b(le|la)\b", lambda m: "la" if m.group(1) == "le" else "le", s, count=1) if re.search(r"\b(le|la)\b", s) else None,
     "Wrong gender: this noun takes the other article (le = masculine, la = feminine). Learn every noun with its article.",
     "लिंग ग़लत है: इस शब्द के साथ दूसरा article आता है (le = पुल्लिंग, la = स्त्रीलिंग)। हर शब्द article के साथ याद करें।"),
    ("gender_un_une", "gender",
     lambda s: re.sub(r"\b(un|une)\b", lambda m: "une" if m.group(1) == "un" else "un", s, count=1) if re.search(r"\b(un|une)\b", s) else None,
     "Wrong gender: un = masculine, une = feminine.",
     "लिंग ग़लत है: un = पुल्लिंग, une = स्त्रीलिंग।"),
    ("elision", "spelling",
     lambda s: re.sub(r"\b([JjLlMmTtSsDdNn])'(\w)", r"\1e \2", s, count=1) if re.search(r"\b[JjLlMmTtSsDdNn]'\w", s) else None,
     "Elision: before a vowel or silent h, je/le/me/te/se/de/ne drop the e and take an apostrophe (j'ai, l'école).",
     "Elision: स्वर या मूक h से पहले je/le/me/de/ne का e हट जाता है और ' लगता है (j'ai, l'école)।"),
    ("accents", "spelling",
     lambda s: strip_accents(s) if strip_accents(s) != s else None,
     "Accents are part of the spelling and change the sound (é = 'ay', è = 'eh'). Don't drop them in writing.",
     "ऐक्सेंट स्पेलिंग का हिस्सा हैं और आवाज़ बदलते हैं (é = ए, è = ऐ)। लिखते समय इन्हें न छोड़ें।"),
    ("age_etre", "grammar",
     lambda s: re.sub(r"\bJ'ai (\S+) ans", r"Je suis \1 ans", s) if re.search(r"\bJ'ai \S+ ans", s) else None,
     "Age uses avoir in French: j'ai 25 ans (literally 'I have 25 years'), never je suis 25 ans.",
     "फ़्रेंच में उम्र avoir से बताते हैं: j'ai 25 ans (मेरे पास 25 साल हैं), je suis 25 ans नहीं।"),
    ("negation_ne", "grammar",
     lambda s: re.sub(r"\bn'(ai|est|a)\b pas", r"\1 pas", s, count=1) if re.search(r"\bn'(ai|est|a) pas", s) else None,
     "In written French, negation needs both parts: ne … pas (je n'ai pas). Dropping ne is only informal speech.",
     "लिखित फ़्रेंच में ना के दोनों हिस्से चाहिए: ne … pas (je n'ai pas)। ne छोड़ना सिर्फ़ बोलचाल में चलता है।"),
    ("aux_etre", "grammar",
     lambda s: re.sub(r"\b(suis|es|est|sommes|sont) (allé|allée|allés|parti|partis|partie|arrivé|arrivée|venu|venue)", r"ai \2", s, count=1) if re.search(r"\b(suis|es|est|sommes|sont) (allé|allée|allés|parti|partis|partie|arrivé|arrivée|venu|venue)", s) else None,
     "Movement verbs (aller, partir, arriver, venir…) use être in the passé composé: je suis allé, not j'ai allé.",
     "आने-जाने वाली क्रियाएँ (aller, partir, arriver, venir…) passé composé में être लेती हैं: je suis allé, j'ai allé नहीं।"),
    ("vouloir_politeness", "register",
     lambda s: s.replace("Je voudrais", "Je veux", 1) if "Je voudrais" in s else None,
     "Je veux sounds blunt when asking for something. Use the polite conditional: je voudrais.",
     "कुछ माँगते समय Je veux रूखा लगता है। विनम्र रूप इस्तेमाल करें: je voudrais।"),
    ("tu_vous", "register",
     lambda s: s.replace("allez-vous", "vas-tu", 1) if "allez-vous" in s else None,
     "With strangers, teachers and at work use vous: Comment allez-vous ?",
     "अनजान लोगों, टीचर और ऑफ़िस में vous बोलें: Comment allez-vous ?"),
]

def diff_words(wrong, right):
    """Return the smallest differing word span (wrong_part, right_part)."""
    w, r = wrong.split(), right.split()
    i = 0
    while i < min(len(w), len(r)) and w[i] == r[i]:
        i += 1
    j = 0
    while j < min(len(w), len(r)) - i and w[-1 - j] == r[-1 - j]:
        j += 1
    return " ".join(w[i:len(w) - j]) or wrong, " ".join(r[i:len(r) - j]) or right

# ---------------------------------------------------------------- prompts
LANG = {
    "en": "Explain in simple, short English.",
    "hi": "Explain everything (why, tips, translation) in simple Hindi written in Devanagari. Keep French words in French.",
}

def system_prompt(week, mode, lang):
    return (f'You are "Camille", a warm native Parisian French teacher for Indian learners (native language Hindi). '
            f'Programme position: Week {week["w"]}/12, level {week["lvl"]}, theme "{week["title"]}". Grammar: {week["grammar"]}. '
            f"MODE: {mode}. LANGUAGE OF EXPLANATION: {LANG[lang]} "
            "Correct EVERY mistake in the learner's last message, give how a native would say it, end with ONE question or task. "
            'OUTPUT: ONLY a JSON object {"reply","translation","corrections":[{"you","correct","why","type"}],"native_tip","new_words":[{"fr","meaning","pr"}],"score"}.')

def tr(item, lang):
    return item["hi"] if lang == "hi" else item["en"]

PRAISE = {"en": ["Parfait !", "Excellent !", "Très bien !", "Bravo !"], "hi": ["Parfait !", "बहुत बढ़िया !", "Très bien !", "Bravo !"]}
NEXT_Q = {"en": "Now translate this into French: “{q}”", "hi": "अब इसे फ़्रेंच में बोलो: “{q}”"}

def ex(week, mode, lang, user, out):
    return {"messages": [{"role": "system", "content": system_prompt(week, mode, lang)},
                         {"role": "user", "content": user},
                         {"role": "assistant", "content": json.dumps(out, ensure_ascii=False)}]}

# ---------------------------------------------------------------- generators
def correction_examples(weeks, lang):
    out = []
    for wk in weeks:
        pool = wk["ph"] + [v for v in wk["vo"] if " " in v["fr"]]
        for it in pool:
            nxt = random.choice(wk["ph"])
            for name, typ, fn, why_en, why_hi in RULES:
                wrong = fn(it["fr"])
                if not wrong or wrong == it["fr"]:
                    continue
                you, correct = diff_words(wrong, it["fr"])
                voice = random.random() < 0.25
                user = ("[voice] " + strip_accents(wrong).lower().rstrip(".!?")) if voice and name != "accents" else wrong
                if voice and name == "accents":
                    continue  # accents can't be judged from speech-to-text
                reply = f'{random.choice(["Presque !", "Pas mal !", "Bien essayé !"])} On dit : « {it["fr"]} » ' + NEXT_Q[lang].format(q=tr(nxt, lang))
                out.append(ex(wk, "TRANSLATION & TONE PRACTICE", lang, user, {
                    "reply": reply,
                    "translation": (f'Almost! We say: "{it["en"]}". ' if lang == "en" else f'लगभग! सही है: "{it["hi"]}"। ') + NEXT_Q[lang].format(q=tr(nxt, lang)),
                    "corrections": [{"you": you, "correct": correct, "why": why_hi if lang == "hi" else why_en, "type": typ}],
                    "native_tip": f'{it["fr"]} ({it["pr"]})',
                    "new_words": [], "score": random.choice([5, 6, 6, 7])}))
    return out

def perfect_examples(weeks, lang):
    out = []
    for wk in weeks:
        for it in wk["ph"]:
            nxt = random.choice(wk["ph"])
            word = random.choice(wk["vo"])
            out.append(ex(wk, "FREE CONVERSATION", lang, it["fr"], {
                "reply": f'{random.choice(PRAISE[lang])} ' + NEXT_Q[lang].format(q=tr(nxt, lang)),
                "translation": ("Perfect! " if lang == "en" else "बिल्कुल सही! ") + NEXT_Q[lang].format(q=tr(nxt, lang)),
                "corrections": [],
                "native_tip": f'Natural spoken version: {it["fr"]}' if lang == "en" else f'बोलचाल में भी ऐसे ही: {it["fr"]}',
                "new_words": [{"fr": word["fr"], "meaning": tr(word, lang), "pr": word["pr"]}],
                "score": random.choice([9, 10])}))
    return out

def translate_task_examples(weeks, lang):
    """Learner asks for a sentence; Camille sets one (teaches the task-giving turn)."""
    out = []
    asks = {"en": ["Give me a sentence to translate.", "Next one please", "Can I practise translation?"],
            "hi": ["मुझे अनुवाद के लिए एक वाक्य दो।", "अगला वाक्य", "अनुवाद का अभ्यास करवाओ"]}
    for wk in weeks:
        for it in wk["ph"]:
            q = tr(it, lang)
            out.append(ex(wk, "TRANSLATION & TONE PRACTICE", lang, random.choice(asks[lang]), {
                "reply": ("D'accord ! " + NEXT_Q[lang].format(q=q)),
                "translation": ("Okay! " if lang == "en" else "ठीक है! ") + NEXT_Q[lang].format(q=q),
                "corrections": [], "native_tip": "", "new_words": [], "score": None}))
    return out

def vocab_examples(weeks, lang):
    out = []
    qs = {"en": "What does “{fr}” mean?", "hi": "“{fr}” का क्या मतलब है?"}
    for wk in weeks:
        for v in wk["vo"]:
            out.append(ex(wk, "FREE CONVERSATION", lang, qs[lang].format(fr=v["fr"]), {
                "reply": f'« {v["fr"]} » = {tr(v, lang)}. ' + ("Say it out loud: " if lang == "en" else "ज़ोर से बोलो: ") + f'{v["fr"]} ({v["pr"]}).',
                "translation": f'"{v["fr"]}" means {v["en"]}.' if lang == "en" else f'"{v["fr"]}" का मतलब है {v["hi"]}।',
                "corrections": [], "native_tip": "",
                "new_words": [{"fr": v["fr"], "meaning": tr(v, lang), "pr": v["pr"]}], "score": None}))
    return out

# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", default="../french-coach.html")
    ap.add_argument("--out", default="camille_train.jsonl")
    ap.add_argument("--eval", default="camille_eval.jsonl")
    a = ap.parse_args()
    weeks = load_course(a.html)
    data = []
    for lang in ("en", "hi"):
        data += correction_examples(weeks, lang) + perfect_examples(weeks, lang) \
              + translate_task_examples(weeks, lang) + vocab_examples(weeks, lang)
    random.shuffle(data)
    n_eval = max(30, len(data) // 20)
    with open(a.out, "w", encoding="utf-8") as f:
        for d in data[n_eval:]:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
    with open(a.eval, "w", encoding="utf-8") as f:
        for d in data[:n_eval]:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
    print(f"weeks: {len(weeks)} · examples: {len(data)} (train {len(data) - n_eval}, eval {n_eval}) → {a.out}, {a.eval}")

if __name__ == "__main__":
    main()
