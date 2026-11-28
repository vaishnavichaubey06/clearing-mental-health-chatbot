
from io import BytesIO
from xml.sax.saxutils import escape


def safe_text(value):
    if value is None or value == "":
        return "Not available"
    return escape(str(value))


def format_duration(seconds):
    seconds = int(seconds or 0)
    minutes, remaining_seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)

    if hours:
        return f"{hours}h {minutes}m {remaining_seconds}s"
    if minutes:
        return f"{minutes}m {remaining_seconds}s"
    return f"{remaining_seconds}s"


def generate_wellbeing_pdf(report):
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        SimpleDocTemplate,
        Paragraph,
        Spacer,
        Table,
        TableStyle,
        HRFlowable,
    )

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
        title="Clearing - Wellbeing Report",
        author="Clearing",
    )

    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name="ReportTitle",
        parent=styles["Title"],
        fontSize=25,
        leading=30,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#285C58"),
        spaceAfter=8,
    ))

    styles.add(ParagraphStyle(
        name="ReportSubtitle",
        parent=styles["Normal"],
        fontSize=10,
        leading=15,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#64748B"),
        spaceAfter=15,
    ))

    styles.add(ParagraphStyle(
        name="SectionHeading",
        parent=styles["Heading2"],
        fontSize=14,
        leading=18,
        textColor=colors.HexColor("#285C58"),
        spaceBefore=12,
        spaceAfter=8,
    ))

    styles.add(ParagraphStyle(
        name="ReportBody",
        parent=styles["BodyText"],
        fontSize=9,
        leading=14,
        spaceAfter=6,
    ))

    styles.add(ParagraphStyle(
        name="SmallText",
        parent=styles["BodyText"],
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#64748B"),
    ))

    story = []

    def paragraph(value, style="ReportBody"):
        return Paragraph(safe_text(value), styles[style])

    def add_section(title):
        story.append(Paragraph(title, styles["SectionHeading"]))
        story.append(HRFlowable(
            width="100%",
            thickness=0.7,
            color=colors.HexColor("#DCE7E5"),
            spaceAfter=8,
        ))

    def add_table(rows, widths=None):
        table = Table(
            rows,
            colWidths=widths,
            repeatRows=1,
            hAlign="LEFT",
        )

        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0),
             colors.HexColor("#285C58")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("LEADING", (0, 0), (-1, -1), 11),
            ("BACKGROUND", (0, 1), (-1, -1),
             colors.HexColor("#F5F8F7")),
            ("GRID", (0, 0), (-1, -1), 0.4,
             colors.HexColor("#DCE7E5")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
            ("TOPPADDING", (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ]))

        story.append(table)
        story.append(Spacer(1, 8))

    profile = report.get("profile", {})
    period = report.get("period", {})
    summary = report.get("summary", {})
    wellbeing = report.get("wellbeing_summary", {})
    mood = report.get("mood", {})
    emotion = report.get("emotion", {})
    yoga = report.get("yoga", {})
    chatbot = report.get("chatbot", {})

    # --------------------------------------------------
    # COVER AND PROFILE
    # --------------------------------------------------

    story.append(Spacer(1, 22 * mm))
    story.append(Paragraph("CLEARING", styles["ReportTitle"]))
    story.append(Paragraph(
        "PERSONAL WELLBEING REPORT",
        styles["ReportSubtitle"],
    ))

    story.append(Spacer(1, 8 * mm))

    add_section("User Profile")

    add_table([
        ["Profile field", "Details"],
        ["Name", paragraph(profile.get("name"))],
        ["Email", paragraph(profile.get("email"))],
        ["Report start date", paragraph(period.get("start_date"))],
        ["Report end date", paragraph(period.get("end_date"))],
        ["Number of days", paragraph(period.get("total_days"))],
    ], [55 * mm, 110 * mm])

    add_section("Wellbeing Overview")

    story.append(paragraph(wellbeing.get("overview")))

    observations = wellbeing.get("observations", [])

    if observations:
        story.append(Spacer(1, 4))
        story.append(paragraph("Key observations:"))

        for observation in observations:
            story.append(paragraph(f"• {observation}"))

    story.append(Spacer(1, 8))

    # --------------------------------------------------
    # ACTIVITY SUMMARY
    # --------------------------------------------------

    add_section("Activity Summary")

    add_table([
        ["Metric", "Recorded value"],
        ["Mood check-ins", paragraph(summary.get("mood_checkins", 0))],
        ["Journal entries", paragraph(summary.get("journal_entries", 0))],
        ["Emotion records", paragraph(summary.get("emotion_records", 0))],
        ["Conversations", paragraph(summary.get("conversations", 0))],
        ["User messages", paragraph(summary.get("user_messages", 0))],
        ["Assistant messages", paragraph(summary.get("assistant_messages", 0))],
        ["Small Steps created", paragraph(summary.get("activities_created", 0))],
        ["Small Steps completed", paragraph(summary.get("activities_completed", 0))],
        ["Activity completion rate",
         paragraph(
             f"{summary['activity_completion_rate']}%"
             if summary.get("activity_completion_rate") is not None
             else "Not available"
         )],
        ["Yoga sessions", paragraph(summary.get("yoga_sessions", 0))],
        ["Yoga duration",
         paragraph(format_duration(summary.get("yoga_duration_seconds", 0)))],
    ], [85 * mm, 80 * mm])

    # --------------------------------------------------
    # MOOD ANALYSIS
    # --------------------------------------------------

    add_section("Mood Analysis")

    mood_rows = [["Mood", "Number of check-ins"]]

    for mood_name, count in mood.get("distribution", {}).items():
        mood_rows.append([
            paragraph(mood_name),
            paragraph(count),
        ])

    if len(mood_rows) == 1:
        mood_rows.append(["No mood records", "0"])

    add_table(mood_rows, [85 * mm, 80 * mm])

    add_table([
        ["Wellbeing measure", "Average score (out of 10)"],
        ["Stress", paragraph(mood.get("average_stress"))],
        ["Anxiety", paragraph(mood.get("average_anxiety"))],
        ["Energy", paragraph(mood.get("average_energy"))],
        ["Sleep quality", paragraph(mood.get("average_sleep"))],
        ["Motivation", paragraph(mood.get("average_motivation"))],
    ], [85 * mm, 80 * mm])

    # --------------------------------------------------
    # EMOTION ANALYSIS
    # --------------------------------------------------

    add_section("Emotion Analysis")

    emotion_rows = [["Detected emotion", "Number of records"]]

    for emotion_name, count in emotion.get("distribution", {}).items():
        emotion_rows.append([
            paragraph(emotion_name),
            paragraph(count),
        ])

    if len(emotion_rows) == 1:
        emotion_rows.append(["No emotion records", "0"])

    add_table(emotion_rows, [85 * mm, 80 * mm])

    # --------------------------------------------------
    # JOURNAL
    # --------------------------------------------------

    add_section("Journal Entries")

    journals = report.get("journal", [])

    if journals:
        for index, entry in enumerate(journals, start=1):
            story.append(paragraph(
                f"Entry {index} — {entry.get('date')}"
            ))
            story.append(paragraph(
                f"Mood: {entry.get('mood_id') or 'Not specified'}"
            ))
            story.append(paragraph(
                f"Category: {entry.get('category') or 'Not specified'}"
            ))
            story.append(paragraph(
                f"Tags: {', '.join(entry.get('tags') or []) or 'None'}"
            ))
            story.append(paragraph(entry.get("body") or ""))
            story.append(Spacer(1, 7))
    else:
        story.append(paragraph("No journal entries were recorded."))

    # --------------------------------------------------
    # SMALL STEPS
    # --------------------------------------------------

    add_section("Small Steps Activities")

    activities = report.get("activities", [])

    if activities:
        activity_rows = [["Activity", "Date", "Status"]]

        for item in activities:
            activity_rows.append([
                paragraph(item.get("label")),
                paragraph(item.get("date")),
                paragraph(
                    "Completed" if item.get("completed") else "Pending"
                ),
            ])

        add_table(activity_rows, [75 * mm, 40 * mm, 50 * mm])
    else:
        story.append(paragraph("No Small Steps activities were recorded."))

    # --------------------------------------------------
    # CHATBOT
    # --------------------------------------------------

    add_section("Chatbot Engagement")

    add_table([
        ["Metric", "Count"],
        ["Conversations", paragraph(chatbot.get("conversations", 0))],
        ["User messages", paragraph(chatbot.get("user_messages", 0))],
        ["Assistant messages", paragraph(chatbot.get("assistant_messages", 0))],
        ["Total messages", paragraph(chatbot.get("total_messages", 0))],
    ], [85 * mm, 80 * mm])

    # --------------------------------------------------
    # YOGA
    # --------------------------------------------------

    add_section("Yoga and Posture Practice")

    add_table([
        ["Metric", "Recorded value"],
        ["Yoga sessions", paragraph(len(yoga.get("sessions", [])))],
        ["Total duration",
         paragraph(format_duration(yoga.get("total_duration_seconds", 0)))],
        ["Average posture similarity",
         paragraph(
             f"{yoga['average_similarity_percentage']}%"
             if yoga.get("average_similarity_percentage") is not None
             else "Not available"
         )],
    ], [85 * mm, 80 * mm])

    yoga_sessions = yoga.get("sessions", [])

    if yoga_sessions:
        story.append(paragraph("Session details:"))

        yoga_rows = [["Pose", "Started", "Duration", "Status"]]

        for item in yoga_sessions:
            yoga_rows.append([
                paragraph(item.get("pose_type")),
                paragraph(item.get("started_at")),
                paragraph(format_duration(item.get("duration_seconds", 0))),
                paragraph(item.get("status")),
            ])

        add_table(
            yoga_rows,
            [38 * mm, 55 * mm, 35 * mm, 47 * mm],
        )

    # --------------------------------------------------
    # DISCLAIMER
    # --------------------------------------------------

    add_section("Important Note")

    story.append(paragraph(
        wellbeing.get(
            "disclaimer",
            "This report is informational and is not a clinical assessment.",
        )
    ))

    story.append(Spacer(1, 12))

    story.append(Paragraph(
        "Generated by Clearing — AI-Powered Mental Wellbeing Support",
        styles["SmallText"],
    ))

    def add_page_number(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#64748B"))
        canvas.drawString(
            18 * mm,
            10 * mm,
            "Clearing | Personal Wellbeing Report",
        )
        canvas.drawRightString(
            A4[0] - 18 * mm,
            10 * mm,
            f"Page {doc.page}",
        )
        canvas.restoreState()

    document.build(
        story,
        onFirstPage=add_page_number,
        onLaterPages=add_page_number,
    )

    pdf_bytes = buffer.getvalue()
    buffer.close()

    return pdf_bytes
