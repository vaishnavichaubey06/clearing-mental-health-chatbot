
from app.services.doctor_sources.professional_validator import (
    validate_professional_record
)

test_records = [
    {
        "name": "Dr. Ananya Sharma",
        "speciality": "Psychiatry",
        "professional_category": "psychiatrist",
        "hospital_name": "Sample Mental Health Hospital",
        "country": "India",
        "registration_number": "TEST-MED-001",
        "registration_authority": "Sample State Medical Council",
        "registration_status": "unverified",
        "state": "Uttar Pradesh",
        "city": "Noida",
        "qualifications": "MBBS, MD Psychiatry",
        "source_url": "https://example.org/doctors/ananya"
    },
    {
        "name": "Dr. Meera Sharma",
        "speciality": "Clinical Psychology",
        "professional_category": "clinical_psychologist",
        "hospital_name": "Sample Psychology Centre",
        "country": "India",
        "registration_status": "unverified",
        "state": "Delhi",
        "city": "New Delhi",
        "qualifications": "M.Phil Clinical Psychology",
        "source_url": "https://example.org/doctors/meera"
    }
]

print("\n========== PROFESSIONAL VALIDATION ==========")

for record in test_records:
    result = validate_professional_record(record)

    print("\nProfessional:", record["name"])
    print("Valid:", result["valid"])
    print("Errors:", result["errors"])
    print("Warnings:", result["warnings"])

print("\n============================================")
