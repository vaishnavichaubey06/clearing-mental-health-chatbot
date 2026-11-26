
from datetime import date
from pydantic import BaseModel, Field


class WellbeingReportRequest(BaseModel):
    start_date: date
    end_date: date

    def validate_date_range(self):
        if self.end_date < self.start_date:
            raise ValueError("End date cannot be before start date.")

        if (self.end_date - self.start_date).days > 365:
            raise ValueError("Report range cannot exceed 366 days.")
