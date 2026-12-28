# Estate Lead Agent

A local property concierge for Ashcombe & Rowe Estates. Visitors can look for a new-build or resale home, ask about a named listing, check whether the agency covers a sale, and interrupt any journey with a question. Qualified enquiries go to a local SQLite queue.

![Desktop web chat](docs/preview.png)

**No paid API, subscription or GPU is required.** Model downloads require internet access and local inference uses your hardware. Use fictional contact details. This demo does not actually schedule calls.

## Run locally

Install Python 3.12 and [Ollama](https://ollama.com/download). Start the Ollama app or run `ollama serve` in another terminal. From the repository root run:

```bash
ollama pull qwen3:1.7b
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
python -m uvicorn estate.api:app --port 7860
```

On Windows PowerShell, activate with `.\.venv\Scripts\Activate.ps1` and copy with `Copy-Item .env.example .env`. Open [the chat](http://127.0.0.1:7860) or [API docs](http://127.0.0.1:7860/docs). The first FAQ downloads MiniLM. The first free-form message can take a few seconds while Ollama loads the model.

Tested locally with **Ollama / Qwen3 1.7B**, FastEmbed / **sentence-transformers/all-MiniLM-L6-v2**, Python 3.12 and Chromium. The supported provider settings are `ollama` and `local`. No API key is used. See [.env.example](.env.example) for the model, server and database options.

### Try it

Select **Buy a home**, enter a name, choose **No**, then **New-build**. Ask “When does Chelsea open?” at the budget step, then try `£1.5m` and `SW3 3RB`. For resale try `950k` and `SW3 5WU`. For a seller use `GU1 3AD`. To open a listing directly, type its name or ID. The included demo has `DM-0001`. For contact validation try `020 7946 0123` and `visitor@example.org`.

### Data for reviewers

This public checkout ships **synthetic examples** in [sample/](sample/). To run the full assignment locally put the supplied CSVs in an untracked directory named `data/` with the following names, removing any download suffix like “ 1”. Restart the server after changing files.

| File | Full dataset | Use |
| --- | ---: | --- |
| properties_for_buyers.csv | 247 | Name, address, ID, price, status and category |
| seller_coverage.csv | 100 | Exact full postcode membership |
| faq.csv | 47 | Company and process questions |

Native Python prefers `data/` if present. Set `DATA_DIR` to override the directory. Do not commit the supplied files, transcripts based on private data, .env or SQLite databases.

### Docker Compose alternative

With Docker Engine and Compose v2 installed run `docker compose up --build`. The model service downloads Qwen, then the web app starts on localhost port 7860. Compose mounts the synthetic dataset by default. Set `DATA_DIR=./data` in .env for the private files. The named volumes retain models and leads across restarts. Stop with `docker compose down`.

## How a turn works

```mermaid
flowchart LR
    UI[Browser] --> API[FastAPI]
    API --> S[Session state]
    S --> P[LangGraph parse]
    P <--> Q[Ollama structured output]
    P --> R{Route}
    R -->|Side question| F[MiniLM FAQ or listing lookup]
    F --> Resume[Repeat current prompt]
    R -->|Main journey| J[Python qualification rules]
    J --> C[Read-only CSV tools]
    C --> J
    J -->|Qualified| V[Validate phone then email]
    V --> DB[(SQLite leads)]
    J -->|Ineligible| E[Office number and goodbye]
```

- [language.py](estate/language.py) sends free text to Qwen using a constrained schema. Short control replies, exact FAQs and structured fields take fast paths. Python parses money and normalises UK postcodes. A timeout or malformed response falls back to simple patterns with a warning. Verify model availability with `ollama list` when conversational understanding degrades.
- [flow.py](estate/flow.py) owns transitions. Each graph run processes one message. The graph invokes typed LangChain tools directly. The model has no SQL tool or authority to mark someone qualified. A new journey keeps the name and previously collected contact details. Switching sides clears property criteria.
- [catalog.py](estate/catalog.py) uses exact filters for structured fields, normalised name/address matching for listings, and a LangChain in-memory cosine vector store for FAQ paraphrases. MiniLM embeds questions and returns the stored answer verbatim. This extractive approach avoids fabricating facts. The 0.53 cutoff and branch checks favour abstention. At this scale rebuilding the index is simpler than operating a database server.
- [api.py](estate/api.py) accepts `POST /api/chat` with `{"text":"Buy"}`. Include the returned `session` in later JSON requests. An opaque random ID isolates each conversation and a per-session lock serialises turns. The response includes elapsed milliseconds. A completed lead writes its name, intent, category, budget, postcode, listing IDs and validated contact details to the `leads` table. For a local summary run `sqlite3 leads.sqlite "SELECT created,intent,postcode FROM leads;"`.
- [web/](web/) contains the responsive browser client and original SVG illustration. FastAPI serves the page and API together, so no Node build or cross-origin configuration is needed.

### Decisions and assumptions

New-build buyers need at least £1 million and an available listing at or below budget. Resale budget is recorded only. Buyer searches use the exact full postcode and category, with up to five available homes in source order. Only sellers use the coverage file. A direct enquiry about an available home qualifies immediately. Sold or under-offer listings redirect to the corresponding general search. After two unsuccessful lookups the visitor can choose a category. A missing category at the postcode is different from a listing that exists but is unavailable.

Already supplied details can skip redundant questions. The office fallback is used when a source has no answer. A local database row represents handoff to sales. No message leaves the system.

## Verification

```bash
python -m pytest -q
python evaluate.py
```

Pytest replaces the model classifier for reproducibility and runs real MiniLM retrieval. It checks catalogue filtering, every FAQ, interruptions, validation, routing, session handling and persistence. The [scripted evaluation](evaluate.py) checks seven step sequences and exits nonzero on failure. [Sample transcripts](docs/transcripts.md) include every lane and a mid-flow FAQ. The score measures those paths only. Test free-form understanding separately with Ollama running, for example “I would like a valuation of my flat”.

## Production hardening and limitations

- Single-worker demo. Sessions expire after 30 minutes of inactivity on the next request and disappear on restart. Use a shared TTL store, request limits, idempotent lead delivery and authenticated CRM access before scaling.
- Browser messages use text rendering, SQL uses bound parameters, and model output cannot change tool permissions. Intent errors, ambiguous addresses, compound requests and out-of-domain retrieval remain possible. Add adversarial and paraphrase evaluation, confidence calibration, clarification turns and human review.
- Phone and email checks validate format, not ownership. SQLite stores plaintext. Before processing real customer information add consent, encryption, retention and deletion policies, role-based access, redacted traces and an audited handoff. Recheck live inventory before promising availability.
- Monitor error rates, latency and retrieval quality. Pin model digests, keep a vetted offline model cache and run dependency scans. The local estimate of API charges is zero. Electricity and infrastructure costs depend on the host.

## License

MIT for the project code and synthetic examples. Models, dependencies and separately supplied datasets retain their own terms.
