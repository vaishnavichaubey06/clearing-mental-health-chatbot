
from datetime import date
from io import BytesIO

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.services.reports_service import get_wellbeing_report
from app.services.report_pdf_service import generate_wellbeing_pdf


router = APIRouter(
    prefix="/reports",
    tags=["Wellbeing Reports"],
)


def validate_report_dates(start_date: date, end_date: date):
    if end_date < start_date:
        raise HTTPException(
            status_code=400,
            detail="End date cannot be earlier than start date.",
        )

    if (end_date - start_date).days > 365:
        raise HTTPException(
            status_code=400,
            detail="Date range cannot exceed 365 days.",
        )


@router.get("/wellbeing")
def wellbeing_report(
    start_date: date = Query(...),
    end_date: date = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    validate_report_dates(start_date, end_date)

    report = get_wellbeing_report(
        db=db,
        user_id=current_user.id,
        start_date=start_date,
        end_date=end_date,
    )

    if report is None:
        raise HTTPException(
            status_code=404,
            detail="User profile not found.",
        )

    return report


@router.get("/wellbeing/pdf")
def download_wellbeing_pdf(
    start_date: date = Query(...),
    end_date: date = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    validate_report_dates(start_date, end_date)

    report = get_wellbeing_report(
        db=db,
        user_id=current_user.id,
        start_date=start_date,
        end_date=end_date,
    )

    if report is None:
        raise HTTPException(
            status_code=404,
            detail="User profile not found.",
        )

    pdf_bytes = generate_wellbeing_pdf(report)

    filename = (
        f"clearing_wellbeing_report_"
        f"{start_date.isoformat()}_to_{end_date.isoformat()}.pdf"
    )

    return StreamingResponse(
        BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"'
        },
    )
