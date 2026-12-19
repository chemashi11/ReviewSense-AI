"""Review-grounded audience feedback signals for movies and TV shows."""

from __future__ import annotations

from collections import defaultdict
import re


TOPICS: dict[str, tuple[str, ...]] = {
    "Story and plot": (r"\b(story|storyline|plot|narrative|script|writing|ending|twist|premise)\b",),
    "Pacing": (r"\b(pacing|paced|slow|dragged|rushed|boring|too long|too short)\b",),
    "Acting and performance": (r"\b(acting|actors?|actresses?|cast|performances?|performed|portrayal)\b",),
    "Characters": (r"\b(character|characters|protagonist|villain|hero|development|relatable)\b",),
    "Dialogue": (r"\b(dialogue|dialog|lines|script|conversation|jokes|humou?r)\b",),
    "Visuals and cinematography": (r"\b(visuals?|cinematography|cinematic|camera|animation|effects|cgi|color|colour|scenery)\b",),
    "Sound and music": (r"\b(soundtrack|sound|music|score|audio|mixing|soundtrack|songs?)\b",),
    "Editing and direction": (r"\b(editing|edited|director|direction|transitions|cutting)\b",),
    "Emotional impact": (r"\b(emotional|moving|touching|heartbreaking|funny|thrilling|scary|tense|impact)\b",),
    "Expectations and originality": (r"\b(expectations?|original|originality|predictable|cliche|clich[eé]|formulaic|fresh|unique)\b",),
}

POSITIVE_CUES = re.compile(
    r"\b(good|great|excellent|love|loved|enjoyed|enjoyable|brilliant|amazing|wonderful|"
    r"beautiful|funny|moving|compelling|engaging|gripping|strong|perfect|impressive|"
    r"recommend|favorite|favourite|best|entertaining|clever|original|powerful)\b", re.I
)
NEGATIVE_CUES = re.compile(
    r"\b(bad|poor|terrible|awful|hate|boring|slow|rushed|weak|flat|confusing|predictable|"
    r"disappoint(?:ed|ing)?|forgettable|unconvincing|uninteresting|worst|waste|dragged|"
    r"cringe|inconsistent|annoying|messy|bland|stale|shallow)\b", re.I
)
CLAUSE_SPLIT = re.compile(r"\b(?:but|however|although|though|yet|except|while|whereas)\b|[,;\n]+", re.I)
WORD = re.compile(r"[a-z][a-z'-]{2,}", re.I)
STOPWORDS = {
    "the", "and", "that", "this", "with", "from", "was", "were", "are", "for", "but",
    "not", "very", "really", "have", "has", "had", "they", "them", "their", "you", "your",
    "all", "too", "when", "what", "which", "would", "could", "should", "after", "before",
    "because", "about", "there", "here", "into", "just", "movie", "show", "film", "series",
}

ACTION_TEXT = {
    ("Story and plot", "negative"): "Review the story beats called out here and strengthen their clarity, payoff, and connection to the central plot.",
    ("Story and plot", "positive"): "Preserve the story choices and payoffs viewers responded to, and carry that narrative care into future episodes or projects.",
    ("Pacing", "negative"): "Revisit the pacing in sections described as slow or rushed and adjust scene length and transitions to keep the story moving naturally.",
    ("Pacing", "positive"): "Maintain the rhythm viewers enjoyed and check that future episodes preserve the same momentum.",
    ("Acting and performance", "negative"): "Review the performances mentioned and consider whether direction, casting, or character motivation can make those moments feel more convincing.",
    ("Acting and performance", "positive"): "Recognize the performances viewers praised and preserve the preparation and direction behind them.",
    ("Characters", "negative"): "Revisit the character motivation and development identified here so key choices feel coherent and earned.",
    ("Characters", "positive"): "Build on the character qualities viewers connected with while keeping their development consistent.",
    ("Dialogue", "negative"): "Review the dialogue called out in this review for natural delivery, clarity, and fit with each character.",
    ("Dialogue", "positive"): "Preserve the voice and dialogue viewers enjoyed, including the moments that made the characters memorable.",
    ("Visuals and cinematography", "negative"): "Review the visual choices mentioned and check whether effects, framing, or animation support the story in those scenes.",
    ("Visuals and cinematography", "positive"): "Maintain the visual craft viewers noticed and use it to strengthen the story without losing that style.",
    ("Sound and music", "negative"): "Check the sound or music moments described for balance, clarity, and whether they support the scene.",
    ("Sound and music", "positive"): "Preserve the sound and music choices viewers valued and keep them aligned with the tone of each scene.",
    ("Editing and direction", "negative"): "Review the direction or edits mentioned and improve continuity so key moments land clearly.",
    ("Editing and direction", "positive"): "Maintain the directorial and editing choices viewers responded to, especially around the praised moments.",
    ("Emotional impact", "negative"): "Revisit the setup and payoff of the moments described so the intended emotional effect feels earned.",
    ("Emotional impact", "positive"): "Preserve the emotional tone and scene choices that made a strong impression on viewers.",
    ("Expectations and originality", "negative"): "Review the specific expectations raised here and make the story's distinctive choices clearer and more consistent.",
    ("Expectations and originality", "positive"): "Continue the fresh or distinctive approach viewers appreciated while keeping its execution clear.",
}


def _polarity(clause: str, overall: str) -> str:
    positive = bool(POSITIVE_CUES.search(clause))
    negative = bool(NEGATIVE_CUES.search(clause))
    if positive != negative:
        return "positive" if positive else "negative"
    return overall


def _topic_for(clause: str) -> str:
    for topic, patterns in TOPICS.items():
        if any(re.search(pattern, clause, flags=re.I) for pattern in patterns):
            return topic
    words = [word.lower() for word in WORD.findall(clause) if word.lower() not in STOPWORDS]
    cue_positions = [i for i, word in enumerate(words) if POSITIVE_CUES.fullmatch(word) or NEGATIVE_CUES.fullmatch(word)]
    if cue_positions:
        pos = cue_positions[0]
        neighbors = words[max(0, pos - 2):pos] + words[pos + 1:pos + 3]
        if neighbors:
            return "Audience feedback about " + " ".join(neighbors[:2])
    return "Review-specific feedback"


def _topics_for(clause: str) -> list[str]:
    """Keep multiple explicit aspects when a review mentions them in one clause."""
    matches = [
        topic for topic, patterns in TOPICS.items()
        if any(re.search(pattern, clause, flags=re.I) for pattern in patterns)
    ]
    return matches or [_topic_for(clause)]


def _recommendation(topic: str, sentiment: str, evidence: str) -> str:
    if (topic, sentiment) in ACTION_TEXT:
        return ACTION_TEXT[(topic, sentiment)]
    if sentiment == "negative":
        return f"Review the specific concern in “{evidence}” and validate its cause before deciding what to change."
    return f"Preserve the experience described in “{evidence}” and check that viewers continue to value it."


def analyze_review_feedback(review: str, predicted_sentiment: str) -> dict[str, object]:
    """Return mixed-polarity aspects, quoted evidence, and grounded next steps."""
    overall = predicted_sentiment.strip().lower()
    if overall not in {"positive", "negative"}:
        overall = "negative"
    signals: dict[tuple[str, str], list[str]] = defaultdict(list)
    for sentence in re.split(r"(?<=[.!?])\s+", review.strip()):
        for raw_clause in CLAUSE_SPLIT.split(sentence):
            clause = raw_clause.strip(" .!?:-\t")
            if len(WORD.findall(clause)) < 2:
                continue
            polarity = _polarity(clause, overall)
            for topic in _topics_for(clause):
                if clause not in signals[(topic, polarity)]:
                    signals[(topic, polarity)].append(clause)
    if not signals and review.strip():
        signals[("Review-specific feedback", overall)].append(review.strip())

    strengths, concerns, recommendations = [], [], []
    for (topic, polarity), evidence_list in signals.items():
        evidence = evidence_list[0]
        item = {"topic": topic, "evidence": evidence}
        (strengths if polarity == "positive" else concerns).append(item)
        recommendations.append({
            **item,
            "sentiment": polarity,
            "recommendation": _recommendation(topic, polarity, evidence),
            "support_count": 1,
        })
    return {"sentiment": overall, "strengths": strengths, "concerns": concerns, "recommendations": recommendations}


def aggregate_recommendations(rows: list[dict[str, object]], limit: int = 8) -> list[dict[str, object]]:
    """Prioritize recurring, review-grounded movie and TV feedback themes."""
    grouped: dict[tuple[str, str], dict[str, object]] = {}
    for row in rows:
        text = str(row.get("review") or "").strip()
        sentiment = str(row.get("sentiment") or "").strip().lower()
        if not text or sentiment not in {"positive", "negative"}:
            continue
        feedback = analyze_review_feedback(text, sentiment)
        seen: set[tuple[str, str]] = set()
        for item in feedback["recommendations"]:
            key = (str(item["topic"]), str(item["sentiment"]))
            if key in seen:
                continue
            seen.add(key)
            group = grouped.setdefault(key, {
                "topic": key[0], "sentiment": key[1],
                "recommendation": item["recommendation"], "support_count": 0, "evidence": [],
            })
            group["support_count"] += 1
            evidence = str(item["evidence"])
            if evidence not in group["evidence"] and len(group["evidence"]) < 3:
                group["evidence"].append(evidence)
    return sorted(grouped.values(), key=lambda item: (
        0 if item["sentiment"] == "negative" else 1,
        -int(item["support_count"]), str(item["topic"]),
    ))[:limit]
