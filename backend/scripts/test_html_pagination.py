
from pathlib import Path

from app.services.doctor_sources.html_adapter import HTMLDoctorAdapter

fixture_dir = Path("tests/fixtures")

page_1 = (fixture_dir / "page_1.html").read_text(encoding="utf-8")
page_2 = (fixture_dir / "page_2.html").read_text(encoding="utf-8")

adapter = HTMLDoctorAdapter(
    source_id="SRC003",
    directory_url="https://example.org/doctors",
    selectors={
        "card": ".doctor-card",
        "name": ".doctor-name",
        "speciality": ".speciality",
        "hospital_name": ".hospital_name",
        "country": ".country",
        "profile_url": ".profile",
    },
    max_pages=2
)

# Simulate two pages without making external HTTP requests.
parsed_records = adapter.parse([page_1, page_2])
normalized_records = adapter.normalize(parsed_records)

print("\n========== PAGINATION TEST ==========")
print("Pages tested:", 2)
print("Records extracted:", len(parsed_records))
print("Records normalized:", len(normalized_records))

for record in normalized_records:
    print(
        record["name"],
        "|",
        record["speciality"]
    )

print("=====================================")
