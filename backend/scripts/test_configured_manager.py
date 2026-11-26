
from app.services.doctor_sources.source_manager import DoctorSourceManager

manager = DoctorSourceManager()

config = manager.load_configured_source("SRC003")

adapter = manager.get_adapter("SRC003")

print("\n========== CONFIGURED MANAGER TEST ==========")
print("Source:", config.source_name)
print("Country:", config.country)
print("Extraction method:", config.extraction.method)
print("Adapter:", type(adapter).__name__)
print("Registered adapters:", list(manager.adapters.keys()))
print("=============================================")
