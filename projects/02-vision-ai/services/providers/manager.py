import os

from services.providers.aihorde import AIHordeProvider


class ProviderManager:
    """Selects the configured image provider."""

    def __init__(self, provider_name=None):
        self.provider_name = (
            provider_name or
            os.getenv("VISION_IMAGE_PROVIDER", "aihorde")
        ).strip().lower()

        self.providers = {
            "aihorde": AIHordeProvider,
        }

    def get_provider(self):
        provider_class = self.providers.get(self.provider_name)

        if provider_class is None:
            available = ", ".join(sorted(self.providers))
            raise ValueError(
                f"Unknown image provider: {self.provider_name}. "
                f"Available providers: {available}"
            )

        return provider_class()

    def available_providers(self):
        return list(self.providers.keys())
