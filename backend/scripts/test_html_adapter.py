
from pathlib import Path

from app.services.doctor_sources.html_adapter import HTMLDoctorAdapter

fixture_path = Path("tests/fixtures/sample_doctors.html")

html_content = fixture_path.read_text(encoding="utf-8")

adapter = HTMLDoctorAdapter(
    source_id="SRC003",
    directory_url="https://example.org/doctors",
    selectors={
        "card": ".doctor-card",
        "name": ".doctor-name",
        "speciality": ".speciality",
        "designation": ".designation",
        "qualifications": ".qualifications",
        "areas_of_expertise": ".areas_of_expertise",
        "hospital_name": ".hospital_name",
        "country": ".country",
        "profile_url": ".profile",
    }
)

parsed_records = adapter.parse(html_content)
normalized_records = adapter.normalize(parsed_records)

print("\n========== HTML ADAPTER TEST ==========")
print("HTML cards found:", len(parsed_records))
print("Normalized records:", len(normalized_records))

for record in normalized_records:
    for key, value in record.items():
        print(f"{key}: {value}")

print("======================================")
code scripts\test_api_adapter.py