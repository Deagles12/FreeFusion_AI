# FreeFusion AI (Deagles AI)

Deagles AI is a FastAPI multi-model assistant that:

- runs several models in parallel;
- compares their answers with a judge step;
- returns one final answer with confidence;
- stores cache and logs in SQLite;
- supports `fast`, `balanced`, `deep`, and `local` modes.

## What is included

- FastAPI backend
- simple web UI
- bilingual web UI: English and Ukrainian
- three built-in palettes: black, coffee, green
- streaming API endpoint for progress events
- live progress bar and request-stage tracking
- request debug mode with live console
- recent request log history in the UI
- Telegram bot runner
- configurable model registry in `config/models.json`
- provider adapters for Ollama, OpenRouter, and Gemini
- judge stage with heuristic fallback and citations
- routing intelligence for query classification and dynamic model selection
- judge v2 with fragment synthesis, used facts, conflicts, and rejected parts
- retry, circuit breaker, token budgets, and automatic mode downgrade
- SQLite cache, request logs, and per-model daily usage counters
- runtime diagnostics endpoint
- slash-command control center in the UI

## Quick start

1. Create a virtual environment and install dependencies:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

2. Copy `.env.example` to `.env` (PowerShell: `Copy-Item .env.example .env`; Linux/macOS: `cp .env.example .env`). Fill in only the provider keys you intend to use. Never commit `.env`.

3. Review `config/models.json` and enable only the models that are actually available to you.

4. Start the server:

```bash
uvicorn app.main:app --reload
```

5. Open `http://127.0.0.1:8000`.

## Web UI

The web app now includes:

- `EN / UKR` interface switch
- theme switcher: `black`, `coffee`, `green`
- command center with slash commands
- runtime diagnostics panel
- configured model registry panel
- quick action chips
- debug slider for per-request tracing
- recent request history

## Orchestration core

The backend now adds three control layers before returning an answer:

- routing intelligence:
  classifies prompts as `reasoning`, `coding`, `factual`, or `creative`
  estimates task complexity as `simple`, `normal`, or `hard`
  scores models by quality, speed, cost, reliability, and specialty fit
  selects `1`, `2-3`, or `4+` workers depending on difficulty and mode cap

- judge v2:
  compares worker outputs at chunk level
  synthesizes a final answer from supported fragments
  returns `used_facts`, `conflicts`, and `rejected_parts`

- cost and reliability control:
  token budget per request
  retry policy
  circuit breaker for unstable models
  automatic downgrade chain `deep -> balanced -> fast -> local`

Supported slash commands in the UI:

- `/help`
- `/diag`
- `/models`
- `/mode fast|balanced|deep|local`
- `/theme black|coffee|green`
- `/lang en|uk`
- `/cache on|off`
- `/raw on|off`
- `/debug on|off`
- `/clear`
- `/ask your prompt`

## Modes

- `fast`: first 2 worker models
- `balanced`: first 3 worker models
- `deep`: up to 5 worker models
- `local`: only local models

## Notes

- Paid models are blocked by default. Set `ALLOW_PAID_MODELS=true` only if you explicitly want that behavior.
- If the judge model fails, the system falls back to a heuristic judge instead of failing the whole request.
- Ollama is the easiest way to run the stack fully locally.

## API

### `POST /api/chat`

Returns the final answer, confidence score, judge summary, citations, and optionally raw worker outputs.

### `POST /api/chat/stream`

Returns newline-delimited JSON events:

- `started`
- `worker_result`
- `judge`
- `final`

### `GET /api/diagnostics`

Shows whether:

- `ollama` executable exists
- `docker` executable exists
- Ollama HTTP API is reachable
- API keys and Telegram token are configured

## Telegram bot

Set `TELEGRAM_BOT_TOKEN` in `.env`, then run:

```bash
python -m app.telegram_bot
```

Supported commands:

- `/start`
- `/mode fast|balanced|deep|local`
- `/models`
- `/ask your prompt`

## Helper scripts

Windows PowerShell:

```powershell
.\scripts\setup.ps1
.\scripts\run-api.ps1
.\scripts\run-bot.ps1
```

## Security and deployment

This is a self-hosted development project. Keep the API and Ollama endpoints on loopback or a trusted private network unless you add authentication, TLS and appropriate rate limits. Prompts may be sent to configured cloud providers and request data may be stored in local SQLite or logs. Use the local mode and review provider configuration for sensitive workloads. The judge stage is a synthesis heuristic, not a guarantee of factual correctness.

## Docker

Run API only:

```bash
docker compose up --build
```

Run API plus bundled Ollama service:

```bash
docker compose --profile ollama up --build
```
