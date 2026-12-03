"""Thin clients for the code generating models.

Supported providers:
  anthropic   needs ANTHROPIC_API_KEY
  openai      needs OPENAI_API_KEY
  local       any OpenAI compatible server (vLLM, Ollama, LM Studio) via
              --base-url, e.g. Qwen2.5 Coder on Colab. Local models also give
              us token log probabilities, a signal API models mostly hide.

A model is named "provider:model_name", e.g. "anthropic:claude-haiku-5-5".
"""
import os
import re

SYSTEM = ("You are an expert Python programmer. Complete the function the user gives you. "
          "Return the complete function (signature, body, and any imports it needs) "
          "in a single ```python code block and nothing else.")


def extract_code(text):
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", text, re.S)
    if blocks:
        return max(blocks, key=len).strip() + "\n"
    # opening fence without a closing one (the response ended early)
    m = re.search(r"```(?:python|py)?\s*\n(.*)", text, re.S)
    if m:
        return m.group(1).rstrip("`").strip() + "\n"
    return text.strip() + "\n"


class Model:
    def __init__(self, spec, base_url=None, temperature=0.8, max_tokens=4096):
        self.provider, self.name = spec.split(":", 1)
        self.spec, self.temperature, self.max_tokens = spec, temperature, max_tokens
        if self.provider == "anthropic":
            import anthropic
            self.client = anthropic.Anthropic()
        elif self.provider in ("openai", "local"):
            import openai
            kwargs = {"base_url": base_url} if base_url else {}
            if self.provider == "local":
                kwargs.setdefault("api_key", os.environ.get("LOCAL_API_KEY", "none"))
            self.client = openai.OpenAI(**kwargs)
        else:
            raise ValueError(f"unknown provider {self.provider}")

    def complete(self, prompt):
        """Return (code, raw_text, extra). extra holds logprobs when available."""
        user = f"Complete this function:\n\n```python\n{prompt}```"
        extra = {}
        if self.provider == "anthropic":
            # The current Claude API no longer accepts sampling settings such as
            # temperature; repeated calls still give varied samples.
            r = self.client.messages.create(
                model=self.name, system=SYSTEM, max_tokens=self.max_tokens,
                messages=[{"role": "user", "content": user}])
            raw = "".join(b.text for b in r.content if b.type == "text")
            extra["stop_reason"] = r.stop_reason
            usage = getattr(r, "usage", None)
            if usage is not None:
                extra["output_tokens"] = getattr(usage, "output_tokens", None)
        else:
            kwargs = dict(model=self.name, temperature=self.temperature,
                          max_tokens=self.max_tokens,
                          messages=[{"role": "system", "content": SYSTEM},
                                    {"role": "user", "content": user}])
            if self.provider == "local":
                kwargs["logprobs"] = True
            r = self.client.chat.completions.create(**kwargs)
            raw = r.choices[0].message.content
            lp = getattr(r.choices[0], "logprobs", None)
            if lp and lp.content:
                extra["token_logprobs"] = [(t.token, t.logprob) for t in lp.content]
        return extract_code(raw), raw, extra
