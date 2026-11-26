
from app.services.doctor_sources.config_loader import load_source_config
from app.services.doctor_sources.adapter_factory import create_adapter

config = load_source_config("SRC003")

adapter = create_adapter(config)

print("\n========== ADAPTER FACTORY TEST ==========")
print("Source:", config.source_name)
print("Source ID:", config.source_id)
print("Configured method:", config.extraction.method)
print("Created adapter:", type(adapter).__name__)
print("Adapter source ID:", adapter.source_id)
print("==========================================")
