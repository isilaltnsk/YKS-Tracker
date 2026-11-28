"""YKS sınav yapısı: testler, dersler ve soru sayıları (ÖSYM güncel formatı).

Net = Doğru - Yanlış / 4
"""

WRONG_PENALTY = 0.25  # 4 yanlış 1 doğruyu götürür

# Her ders: (anahtar, görünen ad, test grubu, soru sayısı)
TYT_SUBJECTS = [
    ("tyt_turkce", "Türkçe", "Türkçe", 40),
    ("tyt_tarih", "Tarih", "Sosyal Bilimler", 5),
    ("tyt_cografya", "Coğrafya", "Sosyal Bilimler", 5),
    ("tyt_felsefe", "Felsefe", "Sosyal Bilimler", 5),
    ("tyt_din", "Din Kültürü", "Sosyal Bilimler", 5),
    ("tyt_matematik", "Matematik", "Temel Matematik", 40),
    ("tyt_fizik", "Fizik", "Fen Bilimleri", 7),
    ("tyt_kimya", "Kimya", "Fen Bilimleri", 7),
    ("tyt_biyoloji", "Biyoloji", "Fen Bilimleri", 6),
]

AYT_SUBJECTS = [
    ("ayt_matematik", "Matematik", "Matematik", 40),
    ("ayt_fizik", "Fizik", "Fen Bilimleri", 14),
    ("ayt_kimya", "Kimya", "Fen Bilimleri", 13),
    ("ayt_biyoloji", "Biyoloji", "Fen Bilimleri", 13),
    ("ayt_edebiyat", "Edebiyat", "Türk Dili ve Edb.-Sosyal 1", 24),
    ("ayt_tarih1", "Tarih-1", "Türk Dili ve Edb.-Sosyal 1", 10),
    ("ayt_cografya1", "Coğrafya-1", "Türk Dili ve Edb.-Sosyal 1", 6),
    ("ayt_tarih2", "Tarih-2", "Sosyal Bilimler 2", 11),
    ("ayt_cografya2", "Coğrafya-2", "Sosyal Bilimler 2", 11),
    ("ayt_felsefe", "Felsefe Grubu", "Sosyal Bilimler 2", 12),
    ("ayt_din", "Din Kültürü", "Sosyal Bilimler 2", 6),
    ("ayt_dil", "Yabancı Dil", "Yabancı Dil", 80),
]

SUBJECTS = {"TYT": TYT_SUBJECTS, "AYT": AYT_SUBJECTS}

SUBJECT_INFO = {
    key: {"name": name, "group": group, "questions": q, "exam": exam}
    for exam, items in SUBJECTS.items()
    for key, name, group, q in items
}

# Puan türüne göre öğrencinin AYT'de çözdüğü dersler
ALANLAR = {
    "SAY": "Sayısal",
    "EA": "Eşit Ağırlık",
    "SÖZ": "Sözel",
    "DİL": "Dil",
}

ALAN_AYT_SUBJECTS = {
    "SAY": ["ayt_matematik", "ayt_fizik", "ayt_kimya", "ayt_biyoloji"],
    "EA": ["ayt_matematik", "ayt_edebiyat", "ayt_tarih1", "ayt_cografya1"],
    "SÖZ": [
        "ayt_edebiyat", "ayt_tarih1", "ayt_cografya1",
        "ayt_tarih2", "ayt_cografya2", "ayt_felsefe", "ayt_din",
    ],
    "DİL": ["ayt_dil"],
}


def exam_question_total(exam_type: str, subject_keys=None) -> int:
    keys = subject_keys or [k for k, *_ in SUBJECTS[exam_type]]
    return sum(SUBJECT_INFO[k]["questions"] for k in keys)


def net(correct: float, wrong: float) -> float:
    return correct - wrong * WRONG_PENALTY


# Pastel renk paleti (eski sitenin tailwind renkleri + tamamlayıcılar)
COLORS = {
    "lav": "#A78BFA",
    "sky": "#93C5FD",
    "mint": "#86DCC0",
    "rose": "#F9A8D4",
    "peach": "#FDBA74",
    "butter": "#FCD34D",
    "ink": "#334155",
    "mute": "#64748B",
}
PALETTE = [
    COLORS["lav"], COLORS["sky"], COLORS["mint"], COLORS["rose"],
    COLORS["peach"], COLORS["butter"], "#C4B5FD", "#7DD3FC",
    "#6EE7B7", "#F0ABFC", "#FCA5A5", "#A5B4FC",
]
