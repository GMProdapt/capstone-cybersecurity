import time
import logging
from typing import Any, Dict, Optional
from abc import ABC, abstractmethod
from backend.config import settings

logger = logging.getLogger(__name__)


class LLMBackend:
    def __init__(self):
        self.backend = settings.llm_backend
        self._local_model = None
        self._groq_client = None

    def _get_local_model(self):
        if self._local_model is None:
            from transformers import AutoModelForCausalLM, AutoTokenizer
            logger.info(f"Loading local model: {settings.local_llm_model_name}")
            self._tokenizer = AutoTokenizer.from_pretrained(settings.local_llm_model_name)
            self._local_model = AutoModelForCausalLM.from_pretrained(
                settings.local_llm_model_name,
                device_map="auto",
                torch_dtype="auto"
            )
        return self._local_model, self._tokenizer

    def _get_groq_client(self):
        if self._groq_client is None:
            from groq import Groq
            self._groq_client = Groq(api_key=settings.groq_api_key)
        return self._groq_client

    def generate(self, prompt: str, max_tokens: int = 512, temperature: float = 0.1) -> str:
        if self.backend == "groq" and settings.groq_api_key:
            return self._generate_groq(prompt, max_tokens, temperature)
        return self._generate_local(prompt, max_tokens, temperature)

    def _generate_local(self, prompt: str, max_tokens: int, temperature: float) -> str:
        model, tokenizer = self._get_local_model()
        inputs = tokenizer(prompt, return_tensors="pt", truncation=True, max_length=1024)
        outputs = model.generate(
            **inputs,
            max_new_tokens=max_tokens,
            temperature=temperature,
            do_sample=temperature > 0,
            pad_token_id=tokenizer.eos_token_id
        )
        response = tokenizer.decode(outputs[0], skip_special_tokens=True)
        if prompt in response:
            response = response[len(prompt):].strip()
        return response or "Unable to generate response."

    def _generate_groq(self, prompt: str, max_tokens: int, temperature: float) -> str:
        client = self._get_groq_client()
        completion = client.chat.completions.create(
            model=settings.groq_model,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
            max_tokens=max_tokens
        )
        return completion.choices[0].message.content or ""


llm = LLMBackend()


class BaseAgent(ABC):
    def __init__(self, name: str):
        self.name = name
        self.llm = llm

    @abstractmethod
    def run(self, input_data: Any) -> Dict:
        pass

    def execute(self, input_data: Any) -> Dict:
        start = time.time()
        try:
            result = self.run(input_data)
            elapsed = (time.time() - start) * 1000
            return {
                "status": "success",
                "agent_name": self.name,
                "data": result,
                "execution_time_ms": round(elapsed, 2)
            }
        except Exception as e:
            elapsed = (time.time() - start) * 1000
            logger.error(f"Agent {self.name} failed: {e}")
            return {
                "status": "error",
                "agent_name": self.name,
                "data": {"error": str(e)},
                "execution_time_ms": round(elapsed, 2)
            }
