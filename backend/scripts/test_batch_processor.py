
from app.services.doctor_sources.batch_processor import (
    DoctorSourceBatchProcessor
)

processor = DoctorSourceBatchProcessor()

# Replace network extraction with controlled test data.
def mock_run_configured_source(source_id):
    if source_id == "SRC003":
        return [
            {
                "name": "Dr. Test One",
                "speciality": "Psychiatrist"
            },
            {
                "name": "Dr. Test Two",
                "speciality": "Clinical Psychologist"
            }
        ]

    return []

processor.manager.run_configured_source = mock_run_configured_source

report = processor.process_all(
    db=None,
    dry_run=True
)

print("\n========== BATCH PROCESSOR TEST ==========")
print("Total sources:", report["total_sources"])
print("Successful sources:", report["successful_sources"])
print("Failed sources:", report["failed_sources"])
print("Total records:", report["total_records"])

for result in report["results"]:
    print("\nSource:", result["source_name"])
    print("Source ID:", result["source_id"])
    print("Status:", result["status"])
    print("Records:", result["records_received"])

print("\nStarted:", report["started_at"])
print("Completed:", report["completed_at"])
print("==========================================")
