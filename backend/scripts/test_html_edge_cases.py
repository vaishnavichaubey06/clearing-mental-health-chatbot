
from app.services.doctor_sources.html_adapter import HTMLDoctorAdapter

HTML_SAMPLE = """
<div class="doctor-card">
    <h2 class="doctor-name">Dr. Asha Mehta</h2>
    <p class="speciality">Clinical Psychologist</p>
    <p class="hospital_name">Mental Health Centre</p>
    <p class="country">India</p>
    <a class="profile" href="/doctors/asha">Profile</a>
</div>

<div class="doctor-card">
    <h2 class="doctor-name">Dr. Rahul Verma</h2>
    <p class="hospital_name">Mental Health Centre</p>
    <p class="country">India</p>
    <a class="profile" href="/doctors/rahul">Profile</a>
</div>

<div class="doctor-card">
    <h2 class="doctor-name">Dr. Neha Singh</h2>
    <p class="speciality">Psychiatrist</p>
    <p class="hospital_name">Mental Health Centre</p>
    <p class="country">India</p>
    <a class="profile" href="javascript:alert(1)">Profile</a>
</div>
"""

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
    }
)

parsed = adapter.parse(HTML_SAMPLE)
normalized = adapter.normalize(parsed)

print("\n========== EDGE CASE TEST ==========")
print("Total HTML cards:", len(parsed))
print("Normalized records:", len(normalized))
print("Rejected or skipped:", len(parsed) - len(normalized))

for record in normalized:
    print(
        record["name"],
        "|",
        record["speciality"],
        "|",
        record["profile_url"]
    )

print("====================================")
