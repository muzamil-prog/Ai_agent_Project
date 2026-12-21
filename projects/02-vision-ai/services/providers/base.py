from abc import ABC, abstractmethod


class ImageProvider(ABC):
    """Common interface for interchangeable image providers."""

    @abstractmethod
    def submit(self, prompt, filename, **options):
        pass

    @abstractmethod
    def poll(self, request_id, output_dir=None):
        pass
