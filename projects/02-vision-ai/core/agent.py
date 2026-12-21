
from openai import OpenAI
from config.settings import settings


class VisionAgent:

    def __init__(self):
        if not settings.OPENROUTER_API_KEY:
            raise ValueError("OPENROUTER_API_KEY is missing.")

        self.client = OpenAI(
            api_key=settings.OPENROUTER_API_KEY,
            base_url=settings.OPENROUTER_BASE_URL
        )

        self.model = settings.OPENROUTER_MODEL

    def generate_response(self, prompt, max_tokens=4096):

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are VISION AI, a professional cinematic "
                        "story creator and AI engineering assistant. "
                        "Create original, detailed and structured content."
                    )
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.8,
            max_tokens=max_tokens
        )

        return response.choices[0].message.content


if __name__ == "__main__":

    agent = VisionAgent()

    result = agent.generate_response(
        "Create a short cinematic story idea about a mysterious "
        "power discovered in an ancient city. Give the title "
        "in English and Urdu.",
        max_tokens=2000
    )

    print("\nVISION AI RESPONSE:\n")
    print(result)

from openai import OpenAI
from config.settings import settings


class VisionAgent:

    def __init__(self):
        if not settings.OPENROUTER_API_KEY:
            raise ValueError("OPENROUTER_API_KEY is missing.")

        self.client = OpenAI(
            api_key=settings.OPENROUTER_API_KEY,
            base_url=settings.OPENROUTER_BASE_URL
        )

        self.model = settings.OPENROUTER_MODEL

    def generate_response(self, prompt, max_tokens=4096):

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are VISION AI, a professional cinematic "
                        "story creator and AI engineering assistant. "
                        "Create original, detailed and structured content."
                    )
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.8,
            max_tokens=max_tokens
        )

        return response.choices[0].message.content


if __name__ == "__main__":

    agent = VisionAgent()

    result = agent.generate_response(
        "Create a short cinematic story idea about a mysterious "
        "power discovered in an ancient city. Give the title "
        "in English and Urdu.",
        max_tokens=2000
    )

    print("\nVISION AI RESPONSE:\n")
    print(result)
