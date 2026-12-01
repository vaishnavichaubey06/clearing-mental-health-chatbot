
"""
Clearing - Wellbeing Risk Analysis Service

Conservative, non-clinical wellbeing screening heuristics.

This service identifies potentially concerning patterns from:
1. Mood records
2. Emotion records
3. Sentiment analysis
4. Stored chat and journal distress-risk history

It does not diagnose mental health conditions or calculate
a clinically validated probability of mental health risk.
"""


# ==========================================================================
# CONFIGURATION AND THRESHOLDS
# ==========================================================================

MIN_MOOD_RECORDS = 3
MIN_EMOTION_RECORDS = 5
MIN_SENTIMENT_RECORDS = 5

HIGH_STRESS_THRESHOLD = 7
HIGH_ANXIETY_THRESHOLD = 7

LOW_ENERGY_THRESHOLD = 3
LOW_SLEEP_THRESHOLD = 3
LOW_MOTIVATION_THRESHOLD = 3

LOW_MOOD_IDS = {"low", "verylow"}

# High-distress labels (includes all acute distress labels in V4_25_Emotion_Model
# plus defensive aliases such as grief/despair for any external records).
HIGH_DISTRESS_EMOTIONS = {
    "sadness",
    "fear",
    "anger",
    "remorse",
    "nervousness",
    "grief",
    "despair",
}

MODERATE_DISTRESS_EMOTIONS = {
    "disappointment",
    "disgust",
    "embarrassment",
    "annoyance",
    "disapproval",
    "confusion",
}

DISTRESS_EMOTIONS = HIGH_DISTRESS_EMOTIONS | {
    "disappointment",
    "disgust",
}

HIGH_DISTRESS_CONFIDENCE_THRESHOLD = 0.70
FALLBACK_HIGH_DISTRESS_PROBABILITY = 0.45
MODERATE_DISTRESS_ESCALATION_THRESHOLD = 0.50

NEGATIVE_SENTIMENT_THRESHOLD = 60.0


# ==========================================================================
# HELPER FUNCTIONS
# ==========================================================================

def _number(value):
    """Safely convert a value into a float."""

    if value is None:
        return None

    try:
        return float(value)

    except (TypeError, ValueError):
        return None


def _ratio(numerator, denominator):
    """Calculate a ratio safely."""

    if denominator <= 0:
        return None

    return round(numerator / denominator, 2)


def _create_finding(factor, observation, source):
    """
    Create a consistent, user-readable finding.

    Every finding contains:
    - factor: Name of the observed area
    - observation: Explanation in simple language
    - source: Data source used
    """

    return {
        "factor": factor,
        "observation": observation,
        "source": source,
    }


# ==========================================================================
# MOOD ANALYSIS
# ==========================================================================

def _analyse_mood(mood_data):
    """
    Identify repeated patterns in mood and wellbeing scores.
    """

    findings = []
    signals = []

    total = mood_data.get("total_checkins", 0) or 0

    distribution = mood_data.get(
        "mood_distribution", {}
    )

    averages = mood_data.get(
        "average_scores", {}
    )

    if total < MIN_MOOD_RECORDS:
        return {
            "adequate_data": False,
            "signals": signals,
            "findings": findings,
        }

    # ------------------------------------------------------
    # REPEATED LOW MOOD
    # ------------------------------------------------------

    low_mood_count = sum(
        distribution.get(mood, 0)
        for mood in LOW_MOOD_IDS
    )

    low_mood_ratio = _ratio(
        low_mood_count,
        total,
    )

    if (
        low_mood_ratio is not None
        and low_mood_ratio >= 0.5
    ):
        signals.append("repeated_low_mood")

        findings.append(
            _create_finding(
                "Mood pattern",
                (
                    f"You recorded a low or very low mood "
                    f"in {low_mood_count} out of {total} "
                    f"mood check-ins."
                ),
                "mood",
            )
        )

    # ------------------------------------------------------
    # STRESS
    # ------------------------------------------------------

    stress = _number(
        averages.get("stress")
    )

    if (
        stress is not None
        and stress >= HIGH_STRESS_THRESHOLD
    ):
        signals.append("high_stress")

        findings.append(
            _create_finding(
                "Stress",
                (
                    f"Your average reported stress score "
                    f"was {stress:.1f}/10, indicating "
                    f"elevated reported stress."
                ),
                "mood",
            )
        )

    # ------------------------------------------------------
    # ANXIETY
    # ------------------------------------------------------

    anxiety = _number(
        averages.get("anxiety")
    )

    if (
        anxiety is not None
        and anxiety >= HIGH_ANXIETY_THRESHOLD
    ):
        signals.append("high_anxiety")

        findings.append(
            _create_finding(
                "Anxiety",
                (
                    f"Your average reported anxiety score "
                    f"was {anxiety:.1f}/10, indicating "
                    f"elevated reported anxiety."
                ),
                "mood",
            )
        )

    # ------------------------------------------------------
    # ENERGY
    # ------------------------------------------------------

    energy = _number(
        averages.get("energy")
    )

    if (
        energy is not None
        and energy <= LOW_ENERGY_THRESHOLD
    ):
        signals.append("low_energy")

        findings.append(
            _create_finding(
                "Energy",
                (
                    f"Your average reported energy score "
                    f"was {energy:.1f}/10, indicating "
                    f"lower reported energy."
                ),
                "mood",
            )
        )

    # ------------------------------------------------------
    # SLEEP
    # ------------------------------------------------------

    sleep = _number(
        averages.get("sleep")
    )

    if (
        sleep is not None
        and sleep <= LOW_SLEEP_THRESHOLD
    ):
        signals.append("low_sleep")

        findings.append(
            _create_finding(
                "Sleep",
                (
                    f"Your average reported sleep score "
                    f"was {sleep:.1f}/10, indicating "
                    f"lower reported sleep quality."
                ),
                "mood",
            )
        )

    # ------------------------------------------------------
    # MOTIVATION
    # ------------------------------------------------------

    motivation = _number(
        averages.get("motivation")
    )

    if (
        motivation is not None
        and motivation <= LOW_MOTIVATION_THRESHOLD
    ):
        signals.append("low_motivation")

        findings.append(
            _create_finding(
                "Motivation",
                (
                    f"Your average reported motivation "
                    f"score was {motivation:.1f}/10."
                ),
                "mood",
            )
        )

    return {
        "adequate_data": True,
        "signals": signals,
        "findings": findings,
    }


# ==========================================================================
# EMOTION ANALYSIS
# ==========================================================================

def _analyse_emotions(emotion_data):
    """
    Identify frequently detected distress-related emotions.

    Automated emotion predictions are estimates and may be inaccurate.
    """

    findings = []
    signals = []

    total = emotion_data.get(
        "total_records", 0
    ) or 0

    distribution = emotion_data.get(
        "emotion_distribution", {}
    )

    if total < MIN_EMOTION_RECORDS:
        return {
            "adequate_data": False,
            "signals": signals,
            "findings": findings,
        }

    distress_count = sum(
        distribution.get(emotion, 0)
        for emotion in DISTRESS_EMOTIONS
    )

    high_distress_count = sum(
        distribution.get(emotion, 0)
        for emotion in HIGH_DISTRESS_EMOTIONS
    )

    distress_ratio = _ratio(
        distress_count,
        total,
    )

    high_distress_ratio = _ratio(
        high_distress_count,
        total,
    )

    safety_flags = []

    if (
        (distress_ratio is not None and distress_ratio >= 0.6)
        or (high_distress_ratio is not None and high_distress_ratio >= 0.4)
    ):
        signals.append(
            "distress_emotions_frequently_detected"
        )

        if high_distress_ratio is not None and high_distress_ratio >= 0.4:
            safety_flags.append("elevated_distress_emotion_pattern")

        for emotion_name in sorted(HIGH_DISTRESS_EMOTIONS):
            count = distribution.get(emotion_name, 0)
            if count >= 2 and (_ratio(count, total) or 0) >= 0.25:
                safety_flags.append(
                    f"frequent_high_distress_emotion:{emotion_name}"
                )

        observed_distress = [
            emotion_name
            for emotion_name, count in sorted(
                distribution.items(),
                key=lambda item: -item[1],
            )
            if emotion_name in DISTRESS_EMOTIONS and count > 0
        ][:3]
        emotion_list = ", ".join(observed_distress) or "distress-related emotions"

        effective_ratio = max(
            distress_ratio or 0.0,
            high_distress_ratio or 0.0,
        )
        percentage = round(effective_ratio * 100)

        findings.append(
            _create_finding(
                "Detected emotion pattern",
                (
                    f"Distress-related emotions ({emotion_list}) appeared "
                    f"in approximately {percentage}% "
                    f"of your stored emotion records."
                ),
                "emotion",
            )
        )

    return {
        "adequate_data": True,
        "signals": signals,
        "findings": findings,
        "safety_flags": safety_flags,
    }



def _analyse_stored_risk_history(risk_history):
    findings = []
    signals = []
    safety_flags = []

    total_records = risk_history.get("total_records", 0) or 0

    if total_records == 0:
        return {
            "adequate_data": False,
            "findings": findings,
            "signals": signals,
            "safety_flags": safety_flags,
        }

    risk_distribution = risk_history.get("risk_distribution", {})

    high_records = risk_distribution.get("high", 0)
    elevated_records = risk_history.get("elevated_records", 0)

    if high_records > 0:
        signals.append("stored_high_distress_risk")

        findings.append(
            _create_finding(
                "Stored distress-risk history",
                f"Stored message-level analysis identified {high_records} high-risk record(s) across chat and journal entries.",
                "message_risk",
            )
        )

    if elevated_records > 0:
        signals.append("stored_elevated_distress_risk")

        findings.append(
            _create_finding(
                "Stored elevated-risk history",
                f"{elevated_records} stored record(s) contained elevated distress indicators.",
                "message_risk",
            )
        )

    flag_distribution = risk_history.get(
        "risk_flag_distribution", {}
    )

    safety_flags = list(flag_distribution.keys())

    return {
        "adequate_data": True,
        "findings": findings,
        "signals": signals,
        "safety_flags": safety_flags,
    }




def assess_emotion_distress(emotion_result: dict) -> dict:
    """
    Map a single V4_25_Emotion_Model prediction (or compatible emotion dict)
    to per-message risk/distress escalation flags.
    """
    if not isinstance(emotion_result, dict):
        return {
            "risk_level": "low",
            "elevated": False,
            "risk_flags": [],
            "high_distress_emotions": [],
            "moderate_distress_emotions": [],
            "distress_score": 0.0,
            "is_diagnostic": False,
        }

    low_confidence = bool(emotion_result.get("low_confidence", False))
    probabilities = emotion_result.get("probabilities") or {}
    detected_items = emotion_result.get("detected")

    # Normalize detected list; support single-label mocks when "detected" is absent.
    if isinstance(detected_items, list) and detected_items:
        active_items = [
            {
                "emotion": item.get("emotion"),
                "probability": float(item.get("probability", 0.0)),
            }
            for item in detected_items
            if isinstance(item, dict) and isinstance(item.get("emotion"), str)
        ]
    else:
        primary_emotion = emotion_result.get("emotion")
        primary_conf = emotion_result.get("confidence", 0.0)
        active_items = (
            [
                {
                    "emotion": primary_emotion,
                    "probability": float(primary_conf),
                }
            ]
            if isinstance(primary_emotion, str)
            and isinstance(primary_conf, (int, float))
            else []
        )

    high_distress_found: dict[str, float] = {}
    moderate_distress_found: dict[str, float] = {}

    for item in active_items:
        label = item["emotion"]
        prob = item["probability"]
        if label in HIGH_DISTRESS_EMOTIONS:
            if not low_confidence or prob >= FALLBACK_HIGH_DISTRESS_PROBABILITY:
                high_distress_found[label] = max(
                    high_distress_found.get(label, 0.0), prob
                )
        elif label in MODERATE_DISTRESS_EMOTIONS and not low_confidence:
            moderate_distress_found[label] = max(
                moderate_distress_found.get(label, 0.0), prob
            )

    # Also check raw probabilities map for high-distress labels >= 0.50
    if isinstance(probabilities, dict):
        for label in HIGH_DISTRESS_EMOTIONS:
            raw_prob = _number(probabilities.get(label))
            if raw_prob is not None and raw_prob >= 0.50:
                high_distress_found[label] = max(
                    high_distress_found.get(label, 0.0), raw_prob
                )

    high_distress_emotions = sorted(
        high_distress_found,
        key=lambda k: -high_distress_found[k],
    )
    moderate_distress_emotions = sorted(
        moderate_distress_found,
        key=lambda k: -moderate_distress_found[k],
    )

    max_high_prob = max(high_distress_found.values(), default=0.0)
    max_mod_prob = max(moderate_distress_found.values(), default=0.0)
    max_distress_prob = max(max_high_prob, max_mod_prob)

    risk_flags = [
        f"high_distress_emotion:{label}"
        for label in high_distress_emotions
    ]

    if high_distress_emotions:
        risk_flags.append("elevated_distress_risk")

    if len(high_distress_emotions) + len(moderate_distress_emotions) >= 2:
        risk_flags.append("multiple_distress_emotions_detected")

    if max_high_prob >= HIGH_DISTRESS_CONFIDENCE_THRESHOLD:
        risk_flags.append("high_confidence_distress_signal")
    elif (
        not high_distress_emotions
        and max_mod_prob >= MODERATE_DISTRESS_ESCALATION_THRESHOLD
    ):
        risk_flags.append("moderate_distress_signal")

    if (
        len(high_distress_emotions) >= 2
        or max_high_prob >= HIGH_DISTRESS_CONFIDENCE_THRESHOLD
    ):
        risk_level = "high"
    elif (
        len(high_distress_emotions) >= 1
        or max_mod_prob >= 0.65
    ):
        risk_level = "elevated"
    elif moderate_distress_emotions:
        risk_level = "moderate"
    else:
        risk_level = "low"

    return {
        "risk_level": risk_level,
        "elevated": risk_level in {"elevated", "high"},
        "risk_flags": risk_flags,
        "high_distress_emotions": high_distress_emotions,
        "moderate_distress_emotions": moderate_distress_emotions,
        "distress_score": round(float(max_distress_prob), 4),
        "is_diagnostic": False,
    }


# ==========================================================================
# SENTIMENT ANALYSIS
# ==========================================================================

def _analyse_sentiment(sentiment_data):
    """
    Analyse negative sentiment patterns.

    Sentiment is a supporting text-polarity indicator.
    It is not a mental health diagnosis.
    """

    findings = []
    signals = []

    overall = sentiment_data.get(
        "overall", {}
    )

    total = overall.get(
        "total_analyzed", 0
    ) or 0

    percentages = overall.get(
        "sentiment_percentages", {}
    )

    negative_percentage = _number(
        percentages.get("negative")
    )

    if total < MIN_SENTIMENT_RECORDS:
        return {
            "adequate_data": False,
            "signals": signals,
            "findings": findings,
            "negative_percentage": negative_percentage,
            "records_analyzed": total,
        }

    if (
        negative_percentage is not None
        and negative_percentage >= NEGATIVE_SENTIMENT_THRESHOLD
    ):
        signals.append(
            "predominantly_negative_text_sentiment"
        )

        findings.append(
            _create_finding(
                "Text sentiment pattern",
                (
                    f"Approximately {negative_percentage:.1f}% "
                    f"of the analysed journal and chat text "
                    f"was classified as negative by the "
                    f"sentiment model."
                ),
                "sentiment",
            )
        )

    return {
        "adequate_data": True,
        "signals": signals,
        "findings": findings,
        "negative_percentage": negative_percentage,
        "records_analyzed": total,
    }


# ==========================================================================
# RECOMMENDATION GENERATION
# ==========================================================================

def _generate_recommendations(signals, risk_level):
    """
    Generate suggestions based on observed wellbeing patterns.

    These suggestions are supportive, not clinical treatment.
    """

    recommendations = []

    if "repeated_low_mood" in signals:
        recommendations.append(
            "You may find it helpful to review your recent "
            "mood patterns and talk with someone you trust."
        )

    if "high_stress" in signals:
        recommendations.append(
            "Consider a manageable stress-reduction activity "
            "and review possible sources of stress."
        )

    if "high_anxiety" in signals:
        recommendations.append(
            "Consider a grounding exercise. If anxiety is "
            "affecting your daily life, consider seeking "
            "professional support."
        )

    if (
        "low_energy" in signals
        or "low_sleep" in signals
    ):
        recommendations.append(
            "Pay attention to your rest, sleep quality "
            "and daily energy patterns."
        )

    if "low_motivation" in signals:
        recommendations.append(
            "Try choosing one small and achievable activity "
            "for your day."
        )

    if "distress_emotions_frequently_detected" in signals:
        recommendations.append(
            "Review the detected emotion patterns in context. "
            "Automated emotion detection can be inaccurate."
        )
    if (
        "stored_high_distress_risk" in signals
        or "stored_elevated_distress_risk" in signals
    ):
        recommendations.append(
            "Review the recorded distress indicators in context. "
            "Automated emotion and risk estimates can be inaccurate. "
            "Consider reaching out to someone you trust or a "
            "qualified professional if you need support."
        )    

    if "predominantly_negative_text_sentiment" in signals:
        recommendations.append(
            "Review your journal and chat reflections in context. "
            "Negative wording does not necessarily mean "
            "poor mental health."
        )

    if risk_level == "insufficient_data":
        recommendations.append(
            "Continue recording mood check-ins if comfortable. "
            "More records may help future assessments identify "
            "patterns."
        )

    if not recommendations:
        recommendations.append(
            "Continue using the wellbeing tools that feel "
            "helpful to you."
        )

    return recommendations


# ==========================================================================
# MAIN ASSESSMENT ANALYSIS
# ==========================================================================

def analyse_assessment(assessment_data):
    """
    Analyse collected wellbeing information.

    Classifications:
    - insufficient_data
    - no_clear_concerning_pattern
    - signals_to_review
    - elevated_signals

    The classification is a non-clinical indicator.

    No numerical probability or clinical risk percentage
    is calculated.
    """

    if not isinstance(assessment_data, dict):
        raise ValueError(
            "assessment_data must be a dictionary"
        )

    signals_data = assessment_data.get(
        "signals", {}
    )

    # ------------------------------------------------------
    # RUN INDIVIDUAL ANALYSES
    # ------------------------------------------------------

    mood_result = _analyse_mood(
        signals_data.get("mood", {})
    )

    emotion_result = _analyse_emotions(
        signals_data.get("emotion", {})
    )

    sentiment_result = _analyse_sentiment(
        signals_data.get("sentiment", {})
    )

    risk_history_result = _analyse_stored_risk_history(
        signals_data.get("risk_history", {})
    )

    # ------------------------------------------------------
    # IDENTIFY ADEQUATE DATA DOMAINS
    # ------------------------------------------------------

    adequate_domains = []

    if mood_result["adequate_data"]:
        adequate_domains.append("mood")

    if emotion_result["adequate_data"]:
        adequate_domains.append("emotion")

    if sentiment_result["adequate_data"]:
        adequate_domains.append("sentiment")

    if risk_history_result["adequate_data"]:
        adequate_domains.append("message_risk")



    # ------------------------------------------------------
    # COMBINE DETECTED SIGNALS
    # ------------------------------------------------------
        all_signals = (
        mood_result["signals"]
        + emotion_result["signals"]
        + sentiment_result["signals"]
        + risk_history_result["signals"]
    )
    # ------------------------------------------------------
    # COMBINE FINDINGS
    # ------------------------------------------------------

        findings = (
        mood_result["findings"]
        + emotion_result["findings"]
        + sentiment_result["findings"]
        + risk_history_result["findings"]
    )

    # ------------------------------------------------------
    # CLASSIFICATION
    # ------------------------------------------------------

    if not adequate_domains:

        risk_level = "insufficient_data"

        explanation = (
            "There is not enough recorded wellbeing "
            "information to identify meaningful patterns. "
            "This does not mean that there is no concern."
        )

    elif not all_signals:

        risk_level = "no_clear_concerning_pattern"

        explanation = (
            "No clear repeated concerning pattern was "
            "identified in the available records for "
            "this assessment period. This does not "
            "guarantee safety or the absence of difficulties."
        )

    else:

        # Count the distinct sources that actually
        # contributed a finding.

        contributing_domains = {
    (
        "text"
        if finding["source"] in {"emotion", "sentiment", "message_risk"}
        else finding["source"]
    )
    for finding in findings
}

        if len(contributing_domains) >= 2:

            risk_level = "elevated_signals"

            explanation = (
                "Potentially concerning patterns were "
                "identified across multiple wellbeing "
                "data sources. Review the observations "
                "and consider appropriate support."
            )

        else:

            risk_level = "signals_to_review"

            explanation = (
                "Some potentially concerning patterns "
                "were identified in your recorded "
                "wellbeing information. Review these "
                "observations in context."
            )

    # ------------------------------------------------------
    # RECOMMENDATIONS
    # ------------------------------------------------------

    recommendations = _generate_recommendations(
        all_signals,
        risk_level,
    )

    # ------------------------------------------------------
    # SOURCE COVERAGE
    # ------------------------------------------------------

    source_coverage = assessment_data.get(
        "source_coverage", {}
    )

    # ------------------------------------------------------
    # FINAL RESPONSE
    # ------------------------------------------------------

    return {

        "risk_level": risk_level,

        "explanation": explanation,

        # IMPORTANT:
        # contributing_factors is now a LIST.
        # This fixes the frontend rendering issue.

        "contributing_factors": findings,

        # Keep technical signals separately.

        "detected_signals": all_signals,

        "analysed_domains": adequate_domains,

        "source_coverage": source_coverage,

        # Sentiment information is provided separately.

        "sentiment_analysis": {

            "adequate_data": (
                sentiment_result["adequate_data"]
            ),

            "negative_percentage": (
                sentiment_result["negative_percentage"]
            ),

            "records_analyzed": (
                sentiment_result["records_analyzed"]
            ),

            "minimum_records_required": (
                MIN_SENTIMENT_RECORDS
            ),

            "negative_threshold_percentage": (
                NEGATIVE_SENTIMENT_THRESHOLD
            ),
        },

        "recommendations": recommendations,

        # Supportive screening flags derived from distress-emotion patterns.
           "safety_flags": list(dict.fromkeys(
            emotion_result.get("safety_flags", [])
            + risk_history_result.get("safety_flags", [])
        )),

        "safety_note": (
            "This assessment does not perform a dedicated "
            "self-harm or emergency safety assessment. "
            "Safety flags reflect automated emotion-pattern indicators "
            "and must not be interpreted as a clinical assessment."
        ),

        "limitations": assessment_data.get(
            "limitations", []
        ),

        "is_diagnostic": False,
    }
