# Changelog

## Unreleased
- Route only to installed Ollama models; reuse tag checks and handle implicit latest tags.
- Avoid a redundant deep retry after a successful single-worker plan. Estimate judge input and skip unused judges.
- Scope response caches to registry and routing settings; suppress upstream errors and pass Gemini keys in headers.
- Compare only valid answers, reject unknown source IDs and announce status instead of every streaming update.
- Add a lean API image, opt-in Transformers dependencies, Compose networking and offline tests.
