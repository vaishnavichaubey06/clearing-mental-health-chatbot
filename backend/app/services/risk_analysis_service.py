
"""
Clearing - Wellbeing Risk Analysis Service

Conservative, non-clinical wellbeing screening heuristics.

This service identifies potentially concerning patterns from:
1. Mood records
2. Emotion records
3. Sentiment analysis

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

DISTRESS_EMOTIONS = {
    "sadness",
    "fear",
    "anger",
}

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

    distress_ratio = _ratio(
        distress_count,
        total,
    )

    if (
        distress_ratio is not None
        and distress_ratio >= 0.6
    ):
        signals.append(
            "distress_emotions_frequently_detected"
        )

        percentage = round(
            distress_ratio * 100
        )

        findings.append(
            _create_finding(
                "Detected emotion pattern",
                (
                    f"Sadness, fear or anger appeared "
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

    # ------------------------------------------------------
    # COMBINE DETECTED SIGNALS
    # ------------------------------------------------------

    all_signals = (
        mood_result["signals"]
        + emotion_result["signals"]
        + sentiment_result["signals"]
    )

    # ------------------------------------------------------
    # COMBINE FINDINGS
    # ------------------------------------------------------

    findings = (
        mood_result["findings"]
        + emotion_result["findings"]
        + sentiment_result["findings"]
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
        if finding["source"] in {"emotion", "sentiment"}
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

        # No dedicated safety assessment is implemented.

        "safety_flags": [],

        "safety_note": (
            "This assessment does not perform a dedicated "
            "self-harm or emergency safety assessment. "
            "An empty safety_flags list must not be "
            "interpreted as confirmation of safety."
        ),

        "limitations": assessment_data.get(
            "limitations", []
        ),

        "is_diagnostic": False,
    }
