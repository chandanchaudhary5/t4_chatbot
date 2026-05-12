# t4_chatbot — RAG chatbot for `job_position`

A self-contained Drupal 10 module that adds a React chat widget answering
questions about `job_position` content, using a local FastAPI sidecar that
talks to Ollama (LLM + embeddings) and Chroma (vector DB).

## Layout

```
t4_chatbot/
├── src/                  # PHP (controllers, services, queue worker, drush)
├── js/                   # React source + built bundle (committed)
├── infra/                # docker-compose + Python sidecar
│   ├── docker-compose.yml
│   ├── .env.example
│   └── rag-service/      # FastAPI app + tests + Dockerfile
└── tests/                # PHP Kernel + Functional tests
```

## Local install (zero-config)

1. Bring up the supporting services:
   ```sh
   cd drupal/web/modules/custom/t4_chatbot/infra
   cp .env.example .env
   docker compose up -d --build
   ```
   First start pulls the LLM (`llama3.2:3b`) and embedding model (`bge-m3`)
   into Ollama; this can take ~10 minutes. Subsequent starts are <30 s.

2. Add `T4_CHATBOT_RAG_SERVICE_URL=http://localhost:8001` to the project's
   `.env` file (the one read by `load.environment.php`).

3. Enable the module and seed the index:
   ```sh
   ddev drush en t4_chatbot -y
   ddev drush t4cb:reindex
   ddev drush cron
   ```

4. Place the **T4 Chatbot** block (`/admin/structure/block`) into any region.
   Grant the `use t4 chatbot` permission to the role(s) that should be able
   to ask questions.

## AWS / remote service swap

Set `OLLAMA_URL` and `CHROMA_URL` in `infra/.env` to your hosted endpoints
and remove (or comment out) the `ollama` and `chroma` services from
`docker-compose.yml`. The sidecar can also be deployed standalone; the only
thing Drupal needs is `T4_CHATBOT_RAG_SERVICE_URL` pointing at it.

## Drush commands

- `drush t4cb:reindex` — index changed nodes only.
- `drush t4cb:reindex --force` — re-index everything regardless of hash.
- `drush t4cb:purge` — remove every (nid, lang) the module has tracked.

## Tests

- PHP (Kernel + Functional):
  ```sh
  ddev exec phpunit -c drupal/web/core/phpunit.xml.dist drupal/web/modules/custom/t4_chatbot/tests/
  ```
- Python sidecar:
  ```sh
  cd drupal/web/modules/custom/t4_chatbot/infra/rag-service
  .venv/bin/pytest tests/ -v
  ```

## Non-goals (POC)

Streaming responses, multi-turn history, rate limiting, PII redaction in logs,
content types other than `job_position`, an admin UI for tuning chunk size or
threshold, Search API integration. See the design spec at
`docs/superpowers/specs/2026-05-11-rag-poc-job-position-design.md` for the full
list.

## Architecture

```
React widget (js/dist/chat-widget.js)
   │  POST /api/t4cb/chat
   ▼
Drupal ChatController → RagClient (PHP)
   │  HTTP
   ▼
FastAPI sidecar (infra/rag-service/)
   │            │
   │ Ollama URL │ Chroma URL
   ▼            ▼
Ollama       Chroma
(LLM +       (1 collection,
embeddings)   metadata-filtered)
```

PHP never knows about Chroma or Ollama; only the sidecar does. AWS swap =
change two env vars. See the design spec for the full architecture details.
