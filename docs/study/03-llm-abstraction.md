# 03 · Swappable LLM Provider Abstraction

## What it is
One function, `get_llm(provider, api_key, model, temperature)` in `app/llm.py`, returns a
LangChain chat model for whichever provider the user picks.

## Why we chose it
Avoids hard-coupling to one vendor. The user supplies their own key in the browser, picks a
provider, and the same node code works unchanged. Defaults to **OpenCode Zen** (DeepSeek V4 Flash,
free tier), which is OpenAI-API-compatible.

## Where it lives in code
- `app/llm.py`:
  - `opencode` → `ChatOpenAI(base_url=OPENCODE_BASE_URL, ...)` — reuses the OpenAI client against
    OpenCode's compatible endpoint.
  - `gemini` → `ChatGoogleGenerativeAI` (lazy import).
  - `anthropic` → `ChatAnthropic` (lazy import).
  - Raises `ValueError` on empty key or unknown provider.
- `app/config.py` — `OPENCODE_BASE_URL = "https://opencode.ai/zen/v1"`, `DEFAULT_PROVIDER`,
  `DEFAULT_MODEL`.
- Consumed in `app/nodes/tailor.py` and `app/nodes/write.py` (both call `get_llm(...)`).

## Why ChatOpenAI works for OpenCode
OpenCode Zen exposes an OpenAI-compatible API, so pointing `ChatOpenAI` at its `base_url` is all
it takes — no custom client.

## One-sentence explanation
"`get_llm` is a tiny factory: pass a provider name + key + model and get back a LangChain chat
model, so the rest of the code is vendor-agnostic."

## Likely questions
- **Q: How do you add a new provider?** Add one branch in `get_llm` returning that provider's
  LangChain chat class. Nodes don't change.
- **Q: Why lazy-import gemini/anthropic?** So the app runs even if those packages aren't installed,
  as long as you use the default provider.
- **Q: How are keys kept safe?** The key is entered in the browser, sent per-request, never
  committed. Tests inject a fake model and never call a real LLM.
