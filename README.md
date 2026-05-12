# t4_chatbot — Drupal RAG chat widget

A self-contained Drupal 10 module that adds a chat widget to your site,
answering questions about your content using a Retrieval-Augmented Generation
(RAG) pipeline. Out of the box it indexes nodes of type `job_position`; the
ingestion code is a single class you can adapt to any content type.

The module bundles **everything** needed to run:

- A **React widget** built and committed to `js/dist/` (no Node toolchain
  needed at deploy time).
- A **PHP orchestrator** — controller, services, queue worker, drush commands,
  Drupal block plugin.
- A **Python FastAPI sidecar** in `infra/rag-service/` that talks to your
  embedding + LLM providers.
- A **docker-compose stack** in `infra/` that brings up the sidecar plus
  optional local Ollama + Chroma containers.

Drop the folder into `drupal/web/modules/custom/`, run two commands, and
you have a working chatbot.

> 👉 **For step-by-step installation see [INSTALL.md](INSTALL.md).**

---

## Architecture

```
React widget (js/dist/chat-widget.js)
   │  POST /api/t4cb/chat        ← Drupal route, permission-gated
   ▼
Drupal ChatController → RagClient (PHP)
   │  HTTP                       ← T4_CHATBOT_RAG_SERVICE_URL
   ▼
FastAPI sidecar (infra/rag-service/)
   │                 │
   │ OLLAMA_URL      │ CHROMA_URL
   ▼                 ▼
Ollama            Chroma
(embeddings       (vector DB,
 + optional LLM)   one collection,
                   metadata-filtered)
```

**Hard boundary:** the Drupal module never talks to Ollama or Chroma directly.
Only the sidecar does. Swap Ollama/Chroma for managed endpoints by changing
two env vars — no PHP/JS code change.

---

## Two operating modes

Set `RAG_MODE` in `infra/.env`:

| Mode | What it does | Latency on CPU |
|---|---|---|
| `retrieval` *(default)* | Embeds the query, finds the top matching nodes, returns the source list with a static localised header. **No LLM call.** | 1-3 s |
| `llm` | Same retrieval, plus an LLM pass that synthesizes an English/French sentence over the retrieved chunks. | 30-180 s |

Most chatbots over a known catalogue (jobs, products, FAQs) work fine in
`retrieval` mode — users click the source links. Flip to `llm` when you have
a GPU-backed Ollama or want full paragraph answers.

---

## Drush commands

| Command | What it does |
|---|---|
| `drush t4cb:reindex` | Index changed published nodes only (uses a per-node content hash to skip unchanged content) |
| `drush t4cb:reindex --force` | Re-index everything regardless of hash |
| `drush t4cb:purge` | Remove every (nid, lang) currently tracked from the index |

The module also installs entity hooks: any save/update/delete on a
`job_position` node automatically enqueues an ingest task processed on the
next cron run.

---

## Configuration

All knobs live in two `.env` files:

### `infra/.env` — read by docker-compose and the sidecar

```env
OLLAMA_URL=http://ollama:11434
CHROMA_URL=http://chroma:8000
LLM_MODEL=llama3.2:1b              # only used in RAG_MODE=llm
EMBEDDING_MODEL=bge-m3             # multilingual EN/FR
CHROMA_COLLECTION=job_positions
CHUNK_SIZE=800
CHUNK_OVERLAP=100
RETRIEVAL_TOP_K=5
SIMILARITY_THRESHOLD=0.45          # off-topic queries below this go to support
RAG_MODE=retrieval                 # or "llm"
RETRIEVAL_HEADER_EN=Here are some job postings that might match:
RETRIEVAL_HEADER_FR=Voici quelques offres qui pourraient correspondre :
SUPPORT_FALLBACK_MESSAGE_EN=Please contact support@gov.nu.ca
SUPPORT_FALLBACK_MESSAGE_FR=Veuillez contacter support@gov.nu.ca
MAX_ATTACHMENT_MB=10
LOG_LEVEL=INFO
LOG_QUESTIONS=false
```

### `drupal/.env` — read by Drupal's `load.environment.php`

```env
T4_CHATBOT_RAG_SERVICE_URL=http://localhost:8001   # or your hosted sidecar
T4_CHATBOT_QUERY_TIMEOUT=300                        # seconds; 300 covers cold LLM
T4_CHATBOT_INGEST_TIMEOUT=300
```

---

## Swapping in managed services

To run against AWS (or any) hosted Ollama + Chroma, change two URLs in
`infra/.env`:

```env
OLLAMA_URL=https://your-ollama-host.example.com
CHROMA_URL=https://your-chroma-host.example.com
```

…then either drop the `ollama` / `chroma` services from
`infra/docker-compose.yml`, or just bring up only the sidecar:

```sh
docker compose up -d rag-service
```

No PHP/JS rebuild needed.

---

## Adapting to other content types

The module is wired to `job_position` in two places:

1. **`src/Service/NodePayloadBuilder.php`** — has a `HEADER_FIELDS` constant
   listing the fields rendered as a "context header" before each node body
   (department, community, salary, closing date, etc.). Edit this list or
   replace the whole class to flatten a different content type.
2. **`t4_chatbot.module`** — the entity hooks check
   `$entity->bundle() === 'job_position'`. Update the bundle name.

Drush commands `t4cb:reindex` and `t4cb:purge` use the same bundle name and
will follow your change.

---

## Layout

```
t4_chatbot/
├── src/                  PHP: controller, services, queue worker, drush
│   ├── Controller/       ChatController (POST /api/t4cb/chat)
│   ├── Service/          RagClient, NodePayloadBuilder, IngestionService, SyncStateStore
│   ├── Plugin/Block/     ChatBlock — mounts the React widget
│   ├── Plugin/QueueWorker/ T4ChatbotIngestQueue — incremental sync
│   └── Commands/         T4ChatbotCommands — drush t4cb:reindex / t4cb:purge
├── js/                   React widget
│   ├── src/              ChatWidget.jsx, api.js, index.jsx, styles.css
│   ├── dist/             built bundle (committed; no Node at deploy)
│   ├── package.json
│   └── vite.config.js
├── infra/                Docker stack
│   ├── docker-compose.yml          ollama + chroma + rag-service
│   ├── .env.example
│   ├── ollama-init.sh              pulls configured models on first start
│   └── rag-service/                FastAPI app
│       ├── Dockerfile
│       ├── requirements.txt
│       └── app/                    main.py, retrieve.py, ingest.py, …
├── tests/                PHPUnit Kernel + Functional
└── INSTALL.md            step-by-step install
```

---

## Non-goals (POC scope)

The module deliberately ships **without**:

- Streaming responses (single JSON round-trip)
- Multi-turn conversation memory (each question is independent server-side)
- Rate limiting / abuse protection
- PII redaction in logs (the input placeholder warns users instead)
- Content types other than `job_position` (adapt `NodePayloadBuilder` to extend)
- An admin UI for tuning chunk size or threshold (all knobs in `.env`)
- Drupal Search API integration

These are intentional tradeoffs for a small, readable POC. Each is a
reasonable v1.1 addition.

---

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Every query returns the support email | Sidecar down, or PHP timeout shorter than sidecar latency | `docker compose ps` to check sidecar; verify `T4_CHATBOT_QUERY_TIMEOUT=300` in `drupal/.env` |
| Widget shows fallback but `/api/t4cb/chat` returns valid JSON | A PHP warning is being prepended to the response body, breaking `response.json()` | Look at raw response (curl) — if it starts with `<br/>Deprecated...`, silence the warning at its source or set `display_errors=Off` for HTTP |
| `<<<SUPPORT_FALLBACK>>>` leaks into the chat | LLM is being sloppy with the sentinel — only happens in `RAG_MODE=llm` with small models | Use `RAG_MODE=retrieval`, or upgrade to a bigger LLM |
| Reindex aborts mid-run with a 500 | One node failed and aborted the whole batch | Already mitigated — drush command catches per-node errors and continues; re-run drush to fill in any failures |
| Block renders but widget UI doesn't appear | Bundle loaded twice in some pages, or the mount div ended up empty | Hard-refresh, check console for `SyntaxError: Identifier already declared` — the IIFE wrap should prevent this |
| `iu` or other non-EN/FR translations 422 from sidecar | Sidecar's schema accepts only `en`/`fr` | Already handled — `IngestionService::SUPPORTED_LANGS` skips others. Bilingual is POC scope |

For a deep dive on architecture decisions and tradeoffs, see the design
spec in `docs/superpowers/specs/`.
