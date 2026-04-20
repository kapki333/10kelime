"""
LLM Provider Switcher - Groq, Ollama, OpenRouter, Gemini
Maliyet optimizasyonu için çoklu LLM desteği
"""
import logging
import time
from abc import ABC, abstractmethod
from typing import Optional

import requests
from config import config

logger = logging.getLogger(__name__)


# --------------------------------------------------------------------------- #
# Base Provider Interface                                                     #
# --------------------------------------------------------------------------- #

class LLMProvider(ABC):
    """LLM sağlayıcı arayüzü"""

    @abstractmethod
    def generate(self, prompt: str, max_retries: int = 3) -> str:
        """Prompt'a göre metin üretir"""
        pass

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider adı"""
        pass

    @property
    def cost_per_1m_tokens(self) -> float:
        """Milyon token başına maliyet (USD)"""
        return 0.0


# --------------------------------------------------------------------------- #
# Groq Provider (ÜCRETSİZ - 14.4K request/day)                                #
# --------------------------------------------------------------------------- #

class GroqProvider(LLMProvider):
    """
    Groq Cloud API - Llama 3.1 70B
    Ücretsiz tier: 14,400 request/day @ 6K tokens/min
    """

    def __init__(self):
        self.api_key = config.GROQ_API_KEY
        if not self.api_key:
            raise ValueError("GROQ_API_KEY eksik!")

        self.model = config.GROQ_MODEL or "llama-3.1-70b-versatile"
        self.base_url = "https://api.groq.com/openai/v1/chat/completions"

    @property
    def name(self) -> str:
        return f"Groq ({self.model})"

    @property
    def cost_per_1m_tokens(self) -> float:
        return 0.0  # Ücretsiz tier

    def generate(self, prompt: str, max_retries: int = 3) -> str:
        """Groq API çağrısı"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.7,
            "max_tokens": 500,
        }

        delay = 5
        last_error = None

        for attempt in range(max_retries):
            try:
                response = requests.post(
                    self.base_url,
                    headers=headers,
                    json=payload,
                    timeout=30,
                )
                response.raise_for_status()
                data = response.json()
                return data["choices"][0]["message"]["content"].strip()

            except requests.exceptions.HTTPError as exc:
                last_error = exc
                if exc.response.status_code in (429, 503) and attempt < max_retries - 1:
                    logger.warning(
                        "Groq %s, %ds bekleniyor (deneme %d/%d)...",
                        exc.response.status_code, delay, attempt + 1, max_retries,
                    )
                    time.sleep(delay)
                    delay *= 2
                else:
                    logger.error("Groq API hatasi: %s", exc)
                    raise
            except Exception as exc:
                logger.error("Beklenmeyen Groq hatasi: %s", exc)
                raise

        if last_error:
            raise last_error
        raise RuntimeError("Groq cagrisi basarisiz oldu")


# --------------------------------------------------------------------------- #
# Ollama Provider (ÜCRETSİZ - self-hosted)                                    #
# --------------------------------------------------------------------------- #

class OllamaProvider(LLMProvider):
    """
    Ollama - Local LLM
    Tamamen ücretsiz, internet gerektirmez
    """

    def __init__(self):
        self.base_url = config.OLLAMA_BASE_URL or "http://localhost:11434"
        self.model = config.OLLAMA_MODEL or "llama3.1:8b"

    @property
    def name(self) -> str:
        return f"Ollama ({self.model})"

    @property
    def cost_per_1m_tokens(self) -> float:
        return 0.0  # Self-hosted, ücretsiz

    def generate(self, prompt: str, max_retries: int = 3) -> str:
        """Ollama API çağrısı"""
        endpoint = f"{self.base_url}/api/generate"
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
        }

        delay = 3
        for attempt in range(max_retries):
            try:
                response = requests.post(endpoint, json=payload, timeout=60)
                response.raise_for_status()
                data = response.json()
                return data["response"].strip()

            except requests.exceptions.ConnectionError:
                if attempt < max_retries - 1:
                    logger.warning(
                        "Ollama baglanti hatasi, %ds bekleniyor (deneme %d/%d)...",
                        delay, attempt + 1, max_retries,
                    )
                    time.sleep(delay)
                    delay *= 2
                else:
                    logger.error("Ollama sunucusuna ulasilamiyor: %s", self.base_url)
                    raise
            except Exception as exc:
                logger.error("Ollama hatasi: %s", exc)
                raise

        raise RuntimeError("Ollama cagrisi basarisiz oldu")


# --------------------------------------------------------------------------- #
# OpenRouter Provider (Ucuz - $0.02/1M token)                                 #
# --------------------------------------------------------------------------- #

class OpenRouterProvider(LLMProvider):
    """
    OpenRouter - Mistral 7B
    Çok ucuz: ~$0.02 / 1M token
    """

    def __init__(self):
        self.api_key = config.OPENROUTER_API_KEY
        if not self.api_key:
            raise ValueError("OPENROUTER_API_KEY eksik!")

        self.model = config.OPENROUTER_MODEL or "mistralai/mistral-7b-instruct"
        self.base_url = "https://openrouter.ai/api/v1/chat/completions"

    @property
    def name(self) -> str:
        return f"OpenRouter ({self.model})"

    @property
    def cost_per_1m_tokens(self) -> float:
        return 0.02

    def generate(self, prompt: str, max_retries: int = 3) -> str:
        """OpenRouter API çağrısı"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://10kelime.app",  # Optional
            "X-Title": "10kelime",  # Optional
        }

        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.7,
            "max_tokens": 500,
        }

        delay = 5
        for attempt in range(max_retries):
            try:
                response = requests.post(
                    self.base_url,
                    headers=headers,
                    json=payload,
                    timeout=30,
                )
                response.raise_for_status()
                data = response.json()
                return data["choices"][0]["message"]["content"].strip()

            except requests.exceptions.HTTPError as exc:
                if exc.response.status_code in (429, 503) and attempt < max_retries - 1:
                    logger.warning(
                        "OpenRouter %s, %ds bekleniyor...",
                        exc.response.status_code, delay,
                    )
                    time.sleep(delay)
                    delay *= 2
                else:
                    logger.error("OpenRouter API hatasi: %s", exc)
                    raise
            except Exception as exc:
                logger.error("Beklenmeyen OpenRouter hatasi: %s", exc)
                raise

        raise RuntimeError("OpenRouter cagrisi basarisiz oldu")


# --------------------------------------------------------------------------- #
# Gemini Provider (Ücretli - fallback)                                        #
# --------------------------------------------------------------------------- #

class GeminiProvider(LLMProvider):
    """
    Google Gemini 2.5 Flash (Mevcut sistem)
    Ücretli ama güvenilir fallback
    """

    def __init__(self):
        from google import genai
        self.api_key = config.GEMINI_API_KEY
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY eksik!")

        self.client = genai.Client(api_key=self.api_key)
        self.model = config.GEMINI_MODEL or "gemini-2.5-flash"

    @property
    def name(self) -> str:
        return f"Gemini ({self.model})"

    @property
    def cost_per_1m_tokens(self) -> float:
        return 0.075  # Flash model yaklaşık fiyat

    def generate(self, prompt: str, max_retries: int = 3) -> str:
        """Gemini API çağrısı (mevcut kod)"""
        from google.genai import errors as genai_errors

        delay = 10
        for attempt in range(max_retries):
            try:
                response = self.client.models.generate_content(
                    model=self.model,
                    contents=prompt,
                )
                return response.text.strip()

            except (genai_errors.ClientError, genai_errors.ServerError) as exc:
                if exc.code in (429, 503) and attempt < max_retries - 1:
                    logger.warning(
                        "Gemini %s, %ds bekleniyor...",
                        exc.code, delay,
                    )
                    time.sleep(delay)
                    delay *= 2
                else:
                    logger.error("Gemini API hatasi: %s", exc)
                    raise
            except Exception as exc:
                logger.error("Beklenmeyen Gemini hatasi: %s", exc)
                raise

        raise RuntimeError("Gemini cagrisi basarisiz oldu")


# --------------------------------------------------------------------------- #
# Provider Factory                                                             #
# --------------------------------------------------------------------------- #

def get_llm_provider(provider_name: Optional[str] = None) -> LLMProvider:
    """
    LLM provider döndürür (fallback mekanizması ile)

    Args:
        provider_name: "groq", "ollama", "openrouter", "gemini" veya None (config'den alır)

    Returns:
        LLMProvider instance

    Raises:
        ValueError: Tüm provider'lar başarısız olursa
    """
    provider_name = provider_name or config.LLM_PROVIDER or "groq"
    provider_name = provider_name.lower().strip()

    # Fallback sırası: Groq → Ollama → OpenRouter → Gemini
    providers_to_try = []

    if provider_name == "groq":
        providers_to_try = ["groq", "ollama", "openrouter", "gemini"]
    elif provider_name == "ollama":
        providers_to_try = ["ollama", "groq", "openrouter", "gemini"]
    elif provider_name == "openrouter":
        providers_to_try = ["openrouter", "groq", "ollama", "gemini"]
    elif provider_name == "gemini":
        providers_to_try = ["gemini", "groq", "ollama", "openrouter"]
    else:
        logger.warning("Bilinmeyen provider '%s', groq deneniyor", provider_name)
        providers_to_try = ["groq", "ollama", "openrouter", "gemini"]

    last_error = None
    for prov in providers_to_try:
        try:
            if prov == "groq":
                provider = GroqProvider()
            elif prov == "ollama":
                provider = OllamaProvider()
            elif prov == "openrouter":
                provider = OpenRouterProvider()
            elif prov == "gemini":
                provider = GeminiProvider()
            else:
                continue

            logger.info("LLM Provider secildi: %s", provider.name)
            return provider

        except ValueError as exc:
            last_error = exc
            logger.debug("Provider '%s' kullanilamiyor: %s", prov, exc)
            continue

    # Hiçbiri çalışmadı
    raise ValueError(
        f"Hicbir LLM provider kullanilamadi! Son hata: {last_error}"
    )


# --------------------------------------------------------------------------- #
# Helper function (backward compatibility)                                    #
# --------------------------------------------------------------------------- #

def call_llm(prompt: str, provider_name: Optional[str] = None, max_retries: int = 3) -> str:
    """
    Basitleştirilmiş LLM çağrısı (backward compatibility için)

    Args:
        prompt: Üretilecek metin promptu
        provider_name: Provider adı (None ise config'den alır)
        max_retries: Maksimum deneme sayısı

    Returns:
        Üretilen metin
    """
    provider = get_llm_provider(provider_name)
    return provider.generate(prompt, max_retries)
