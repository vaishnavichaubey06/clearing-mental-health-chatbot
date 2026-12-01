
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db

from app.models.wellbeing_assessment import WellbeingAssessment
from app.models.risk_analysis import RiskAnalysis

from app.services.wellbeing_assessment_service import (
    collect_assessment_data,
)

from app.services.risk_analysis_service import (
    analyse_assessment,
)


router = APIRouter(
    prefix="/assessments",
    tags=["Wellbeing Assessments"],
)


# ==========================================================================
# ASSESSMENT RESPONSE SERIALIZER
# ==========================================================================


def _assessment_response(assessment, risk, analysis_data=None):
    """
    Convert assessment and risk analysis database records
    into a consistent API response.
    """

    analysis_data = analysis_data or {}

    return {
        "id": assessment.id,

        "period": {
            "start_date": assessment.start_date,
            "end_date": assessment.end_date,
        },

        "status": assessment.status,

        "summary": assessment.summary,

        "findings": assessment.findings,

        "recommendations": assessment.recommendations,

        "visual_breakdown": (
            assessment.visual_breakdown or {}
        ),

        "source_coverage": (
            assessment.source_coverage or {}
        ),

        "signals": analysis_data.get("signals", {}),

        "detected_signals": analysis_data.get(
            "detected_signals", []
        ),

        "risk_analysis": {
            "id": risk.id,
            "risk_level": risk.risk_level,
            "contributing_factors": risk.contributing_factors,
            "safety_flags": risk.safety_flags,
            "detected_signals": analysis_data.get(
                "detected_signals", []
            ),
            "source_coverage": (
                assessment.source_coverage or {}
            ),
            "explanation": risk.explanation,
            "created_at": risk.created_at,
        },

        "created_at": assessment.created_at,

        "is_diagnostic": False,
    }



# ==========================================================================
# CREATE WELLBEING ASSESSMENT
# ==========================================================================

@router.post("")
def create_assessment(
    start_date: date | None = Query(
        default=None,
        description="Assessment start date (YYYY-MM-DD)",
    ),

    end_date: date | None = Query(
        default=None,
        description="Assessment end date (YYYY-MM-DD)",
    ),

    user=Depends(get_current_user),

    db: Session = Depends(get_db),
):
    try:

        # Validate the selected assessment period.

        if start_date and end_date and end_date < start_date:
            raise HTTPException(
                status_code=400,
                detail="End date cannot be earlier than start date.",
            )

        # --------------------------------------------------------------
        # STEP 1: COLLECT USER WELLBEING DATA
        # --------------------------------------------------------------

        assessment_data = collect_assessment_data(
            db=db,
            user_id=user.id,
            start_date=start_date,
            end_date=end_date,
        )

        # --------------------------------------------------------------
        # STEP 2: PERFORM RISK ANALYSIS
        # --------------------------------------------------------------

        analysis = analyse_assessment(assessment_data)

        period = assessment_data["period"]

        # --------------------------------------------------------------
        # STEP 3: SAVE WELLBEING ASSESSMENT
        # --------------------------------------------------------------

        assessment = WellbeingAssessment(
            user_id=user.id,

            start_date=period["start_date"],

            end_date=period["end_date"],

            status="completed",

            source_coverage=assessment_data["source_coverage"],

            findings=analysis["contributing_factors"],

            recommendations=analysis["recommendations"],

            summary=analysis["explanation"],

            # Save the actual chart data for historical assessments.
            visual_breakdown=assessment_data.get(
                "visual_breakdown",
                {},
            ),
        )

        db.add(assessment)

        # Generate assessment ID before creating its risk record.
        db.flush()

        # --------------------------------------------------------------
        # STEP 4: SAVE RISK ANALYSIS
        # --------------------------------------------------------------

        risk = RiskAnalysis(
            user_id=user.id,

            assessment_id=assessment.id,

            risk_level=analysis["risk_level"],

            contributing_factors=analysis["contributing_factors"],

            safety_flags=analysis["safety_flags"],

            explanation=analysis["explanation"],
        )

        db.add(risk)

        # --------------------------------------------------------------
        # STEP 5: COMMIT BOTH RECORDS
        # --------------------------------------------------------------

        db.commit()

        db.refresh(assessment)
        db.refresh(risk)

        # --------------------------------------------------------------
        # STEP 6: RETURN RESULT
        # --------------------------------------------------------------

        return _assessment_response(
    assessment,
    risk,
    analysis_data={
        **analysis,
        "signals": assessment_data.get("signals", {}),
    },
)
    except HTTPException:
        db.rollback()
        raise

    except ValueError as exc:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to generate the wellbeing assessment.",
        )


# ==========================================================================
# GET USER ASSESSMENT HISTORY
# ==========================================================================

@router.get("")
def get_assessment_history(
    user=Depends(get_current_user),

    db: Session = Depends(get_db),
):
    """
    Retrieve all wellbeing assessments belonging
    to the currently authenticated user.
    """

    assessments = (
        db.query(WellbeingAssessment)

        .filter(
            WellbeingAssessment.user_id == user.id
        )

        .order_by(
            WellbeingAssessment.created_at.desc()
        )

        .all()
    )

    results = []

    for assessment in assessments:

        risk = (
            db.query(RiskAnalysis)

            .filter(
                RiskAnalysis.assessment_id == assessment.id,

                RiskAnalysis.user_id == user.id,
            )

            .first()
        )

        if risk is not None:

            results.append(
                _assessment_response(
                    assessment,
                    risk,
                )
            )

    return {
        "total": len(results),

        "assessments": results,
    }


# ==========================================================================
# GET INDIVIDUAL ASSESSMENT
# ==========================================================================

@router.get("/{assessment_id}")
def get_assessment(
    assessment_id: str,

    user=Depends(get_current_user),

    db: Session = Depends(get_db),
):
    """
    Retrieve one assessment belonging to the
    currently authenticated user.
    """

    assessment = (
        db.query(WellbeingAssessment)

        .filter(
            WellbeingAssessment.id == assessment_id,

            WellbeingAssessment.user_id == user.id,
        )

        .first()
    )

    if assessment is None:

        raise HTTPException(
            status_code=404,
            detail="Assessment not found.",
        )

    risk = (
        db.query(RiskAnalysis)

        .filter(
            RiskAnalysis.assessment_id == assessment.id,

            RiskAnalysis.user_id == user.id,
        )

        .first()
    )

    if risk is None:

        raise HTTPException(
            status_code=404,
            detail="Risk analysis not found.",
        )

    return _assessment_response(
        assessment,
        risk,
    )
