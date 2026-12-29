"""Small, transparent RU/EN rules for educational sentiment analysis."""
import re

# Prefixes refer to Russian inflected adjectives and nouns; English words are exact.
_POS_RU = ("хорош", "отлич", "важн", "полез", "интерес", "убедител", "качествен",
           "достовер", "значим", "надежн", "надёжн", "воспроизводим", "впечатл",
           "тщатель", "прозрач", "обоснован", "эффектив", "перспектив",
           "удач", "сильн", "ценн", "заслужива", "понрав", "превосход", "похвал",
           "достоинств", "оригинальн", "корректн", "согласен", "согласна", "благодар")
_NEG_RU = ("плох", "слаб", "ошиб", "неверн", "непонят", "сомн", "недостат",
           "неубед", "некоррект", "проблем", "искаж", "противореч", "пропущ",
           "неудач", "неяс", "необоснован", "бесполез", "завыш", "ненадеж",
           "ненадёж", "неполно", "невалид", "отсутств", "разочар", "провал",
           "непровер", "недостовер", "бессмыс", "несправедлив", "неточн",
           "ущерб", "путаниц", "несоглас", "неприемлем")
_POS_EN = set("excellent good great important novel useful strong convincing reliable reproducible "
              "impressive thorough transparent justified effective promising valuable "
              "robust sound elegant helpful insightful thoughtful clear rigorous "
              "commendable appreciate praise merit solid reasonable careful meaningful "
              "credible valid well supported improvement".split())
_NEG_EN = set("bad poor weak wrong flawed unclear limited error errors dubious insufficient "
              "unconvincing incorrect problematic misleading inconsistent missing "
              "unreliable incomplete invalid disappointing failure unsupported "
              "unjustified inadequate confusing questionable inaccurate biased "
              "unacceptable overlooks fails fail misleading overstated".split())
_NEGATION = {"не", "нет", "без", "ни", "нельзя", "not", "no", "never", "without", "cannot", "neither"}
_CONTRAST = {"но", "однако", "зато", "хотя", "but", "however", "yet", "although"}
_INTENSIFIERS = {"очень", "крайне", "особенно", "совершенно", "действительно", "весьма",
                 "very", "extremely", "really", "especially", "highly", "quite"}
_DIMINISHERS = {"слегка", "немного", "частично", "отчасти", "somewhat", "slightly", "partly"}
_BOUNDARY = {".", "!", "?", ";", ":", ",", "—", "–"}
_TOKEN = re.compile(r"[a-zа-яё]+|[.!?;:,—–]")


def _polarity(word: str) -> int:
    if word in _NEG_EN or word.startswith(_NEG_RU):
        return -1
    if word in _POS_EN or word.startswith(_POS_RU):
        return 1
    return 0


def context_lexicon(
    text: str, *, window: int = 3, contrast: float = 0.5,
    boost: float = 1.5, diminish: float = 0.5, neutral_threshold: float = 0.75
) -> tuple[str, float]:
    """Bounded negation, inflections, intensity and contrast; not a parser."""
    text = text.casefold().replace("’", "'")
    # Keep common English contractions inside the scope of negation.
    text = re.sub(r"\b(can't|won't|don't|doesn't|didn't|isn't|aren't|wasn't|weren't|couldn't|wouldn't|shouldn't)\b",
                  lambda m: m.group(0).split("'")[0] + " not", text)
    tokens = _TOKEN.findall(text)
    recent: list[str] = []
    total = 0.0
    evidence = 0.0
    for i, word in enumerate(tokens):
        if word in _BOUNDARY or word in _CONTRAST:
            if word in _CONTRAST:
                total *= contrast
                evidence *= contrast
            recent.clear()
            continue
        if word in _NEGATION and i + 1 < len(tokens) and tokens[i + 1] in {"только", "only"}:
            recent.clear()
            continue
        val = float(_polarity(word))
        if val:
            if sum(w in _NEGATION for w in (recent[-window:] if window else ())) % 2:
                val *= -1
            if recent and recent[-1] in _INTENSIFIERS:
                val *= boost
            elif recent and recent[-1] in _DIMINISHERS:
                val *= diminish
            total += val
            evidence += abs(val)
        recent.append(word)
    if abs(total) < neutral_threshold or total == 0:
        return "neutral", 0.0
    # Directional consistency, not confidence: triangle inequality gives [0,1].
    return ("positive" if total > 0 else "negative", abs(total) / evidence if evidence else 0.0)
