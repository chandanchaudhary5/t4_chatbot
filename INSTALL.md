# Installing `t4_chatbot` on any Drupal 10 site

This guide walks through installing the module on a Drupal 10 site from
scratch. Aimed at a developer who has never seen the module before.

## What you'll end up with

A working chatbot that answers questions about your `job_position` content,
backed by a Python sidecar talking to Ollama (embeddings) and ChromaDB.

```
[Browser] → [Drupal site] → [Python sidecar] → [Ollama + Chroma]
```

You can run everything on your laptop with Docker, or point the sidecar at
hosted Ollama/Chroma endpoints (e.g. on AWS) for production.

---

## 1. Prerequisites

| Need | Why |
|---|---|
| Drupal 10 site, with `node`, `file`, `language` modules enabled | Module requires them (declared in `t4_chatbot.info.yml`) |
| A content type called `job_position` *(or willing to adapt one class)* | Module ingests this bundle by default — see the **Adapting** section in README.md to rename or swap |
| Composer-managed Drupal install with `drupal/load.environment.php` autoloaded | Standard for `drupal/recommended-project` and `drupal/legacy-project`; lets the module read env vars from `drupal/.env` |
| Drush 11 or 12 | Module's `t4cb:reindex` / `t4cb:purge` commands are Drush-based |
| Docker + Docker Compose v2 | To run the Python sidecar + (optionally) Ollama + Chroma locally |
| ≥ 8 GB free RAM, ≥ 10 GB disk | Ollama LLM + embedding models are ~3 GB; Chroma stores ~1 KB per indexed chunk |
| Reachable network from the sidecar container to your Drupal site | Only needed if you want PDF attachments indexed — sidecar fetches files by URL |

You do **not** need Node.js / npm at deploy time — the React widget bundle
is pre-built and committed to `js/dist/`. You only need Node if you're
modifying the widget source and rebuilding.

---

## 2. Drop the module into your Drupal codebase

```sh
# from your Drupal project root (the one with composer.json)
cd web/modules/custom         # or wherever your custom modules live
git clone <this-repo> t4_chatbot
# OR copy the t4_chatbot/ folder directly
```

The module is fully self-contained — no Composer packages to add, no
patches.

Confirm Drupal can see it:

```sh
drush pm:list --type=module --filter=t4_chatbot
```

You should see `T4 Chatbot (RAG POC)` listed as *Not installed*.

---

## 3. Bring up the supporting services

The sidecar talks to two services: an **embedding model** (and optionally an
LLM) hosted by Ollama, and **Chroma** (vector DB). You have two paths.

### Path A — All-local with Docker Compose (zero-config)

Bring up Ollama, Chroma, and the sidecar with one command:

```sh
cd web/modules/custom/t4_chatbot/infra
cp .env.example .env
docker compose up -d --build
```

On first start, Ollama pulls the configured models (`bge-m3` for
embeddings, ~1.2 GB, and `llama3.2:1b` if you plan to use LLM mode,
~1.3 GB). This takes ~5-10 minutes the first time; subsequent restarts
are <30 seconds.

Verify everything is up:

```sh
curl http://localhost:8001/health
# expect: {"status":"ok","ollama":"ok","chroma":"ok"}
```

### Path B — Hosted Ollama + Chroma

If you already have Ollama and Chroma running somewhere (a GPU box, a
managed service, etc.), edit `infra/.env`:

```env
OLLAMA_URL=https://your-ollama-host.example.com
CHROMA_URL=https://your-chroma-host.example.com
```

Then start only the sidecar:

```sh
docker compose up -d --build rag-service
curl http://localhost:8001/health
```

Or, if you also want to skip the docker-compose layer entirely and run
the sidecar yourself, see the `Dockerfile` in `infra/rag-service/` —
it's a standard FastAPI app you can deploy anywhere.

---

## 4. Tell Drupal where the sidecar lives

The Drupal module reads three env vars via `drupal/load.environment.php`
(part of `drupal/recommended-project` etc.). Create or append to
`drupal/.env`:

```env
T4_CHATBOT_RAG_SERVICE_URL=http://localhost:8001
T4_CHATBOT_QUERY_TIMEOUT=300
T4_CHATBOT_INGEST_TIMEOUT=300
```

| Var | Meaning |
|---|---|
| `T4_CHATBOT_RAG_SERVICE_URL` | Where the sidecar is reachable **from PHP**. If your Drupal runs inside a container (DDEV, Lando) and the sidecar runs on your host, this is `http://host.docker.internal:8001`. Otherwise `http://localhost:8001`. |
| `T4_CHATBOT_QUERY_TIMEOUT` | Seconds. 300 is safe for CPU-only LLM; if you're in retrieval-only mode 30 is plenty. |
| `T4_CHATBOT_INGEST_TIMEOUT` | Seconds. Per-node ingest call. CPU-bound embedding of a large node can take 60+ seconds. |

> ⚠️ **Path matters.** `drupal/load.environment.php` reads `__DIR__ . '/.env'`,
> i.e. the `.env` file living **next to `composer.json`** in your `drupal/`
> directory. Not the project-root `.env`. Verify with:
> `drush php-eval 'echo getenv("T4_CHATBOT_RAG_SERVICE_URL");'`

---

## 5. Enable the module

```sh
drush en t4_chatbot -y
drush cr
```

The install creates:

- Route `POST /api/t4cb/chat` (permission-gated)
- Permission `use t4 chatbot` (assign to roles that should be able to ask)
- Block plugin `t4_chatbot_chat` (the chat widget)
- Queue `t4_chatbot_ingest` (drained by cron)
- Drush commands `t4cb:reindex`, `t4cb:purge`
- A library `t4_chatbot/widget` that the block auto-attaches

---

## 6. Index your existing content

```sh
drush t4cb:reindex
```

This walks every published `job_position` node + its `en`/`fr` translations,
flattens each into a text payload, sends it to the sidecar, which chunks,
embeds, and stores in Chroma. Progress logs to stdout.

Watch the sidecar work in another terminal:

```sh
docker logs -f t4cb-rag-service
```

Expected output during reindex: a stream of `POST /ingest HTTP/1.1 200 OK`
lines, ~2-5 nodes/minute on CPU (much faster with a GPU-backed Ollama).
First-run time is roughly **N_nodes × 5 s** on a typical laptop.

When done you'll see:

```
Reindex complete: ok=N failed=0 skipped=0
```

Subsequent edits to any `job_position` node are picked up automatically:
entity hooks enqueue a sync task, drained on the next `drush cron`.

---

## 7. Place the chat widget on a page

```sh
# Or do this in the UI: /admin/structure/block
drush php-eval "
\Drupal::entityTypeManager()->getStorage('block')->create([
  'id' => 't4_chatbot_widget',
  'plugin' => 't4_chatbot_chat',
  'region' => 'content',
  'theme' => \Drupal::config('system.theme')->get('default'),
  'settings' => ['label_display' => 'visible', 'label' => 'Ask about jobs'],
])->save();
"
drush cr
```

Then grant the `use t4 chatbot` permission to whoever should be able to use
the chat:

```sh
# Grant to anonymous (public chat)
drush role:perm:add anonymous 'use t4 chatbot'

# Or to authenticated only
drush role:perm:add authenticated 'use t4 chatbot'
```

---

## 8. Smoke test

```sh
# 1. Sidecar healthy
curl http://localhost:8001/health

# 2. Direct sidecar query (bypasses Drupal)
curl --max-time 60 -fsS -X POST http://localhost:8001/query \
  -H 'Content-Type: application/json' \
  -d '{"question":"What jobs are available?","lang":"en"}' \
  | python3 -m json.tool

# 3. Full Drupal stack (will 403 if anonymous lacks permission)
curl --max-time 60 -fsS -X POST http://your-site.example.com/api/t4cb/chat \
  -H 'Content-Type: application/json' \
  -d '{"question":"What jobs are available?","lang":"en"}' \
  | python3 -m json.tool

# 4. Open the page hosting the block in a browser. You should see:
#    - A chat input box
#    - When you type a question and submit: a pulsing dot "thinking" indicator
#    - Within 1-3 seconds: a list of clickable job postings (retrieval mode)
#      or a paragraph answer + sources (LLM mode)
```

A successful query response looks like:

```json
{
  "answer": "Here are some job postings that might match:",
  "fallback": false,
  "sources": [
    {"node_id": 54120, "title": "Nurse Practitioner",
     "url": "/en/jobs/nurse-practitioner/...", "score": 0.61},
    ...
  ]
}
```

---

## 9. Optional: switch to LLM-synthesis mode

By default the chatbot returns just the matching sources — fast, no
hallucination, but no paragraph answer. To get LLM-generated prose answers:

```sh
cd web/modules/custom/t4_chatbot/infra
sed -i.bak 's/^RAG_MODE=.*/RAG_MODE=llm/' .env && rm .env.bak
docker compose up -d --force-recreate rag-service
```

The widget and Drupal route are unchanged — the response's `answer` field
just becomes a real sentence instead of the static "Here are…" header.

On CPU expect 30-180 s/query. Recommend GPU-backed Ollama for production.

---

## 10. Optional: PHP and Python tests

The module ships PHPUnit kernel + functional tests and pytest sidecar
tests.

```sh
# PHP tests (require a Drupal SIMPLETEST_DB to be configured)
phpunit -c drupal/web/core/phpunit.xml.dist drupal/web/modules/custom/t4_chatbot/tests/

# Python sidecar tests
cd drupal/web/modules/custom/t4_chatbot/infra/rag-service
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/pytest tests/ -v
# expect: 44 passed
```

---

## Common installation issues

### "ReferenceError: process is not defined" / `SyntaxError: Identifier already declared` in browser console

Your browser is loading a stale/broken bundle. Bust the cache:

```sh
drush cr
```

Then hard-refresh (Cmd+Shift+R / Ctrl+Shift+R) in the browser.

### Widget always shows the support email

Most often: the **sidecar is unreachable** from the PHP container. Test:

```sh
# From inside your Drupal container (DDEV: ddev exec; Lando: lando ssh)
curl -fsS $T4_CHATBOT_RAG_SERVICE_URL/health
```

If that fails, your `T4_CHATBOT_RAG_SERVICE_URL` value is wrong for the
container's network — try `http://host.docker.internal:8001` instead of
`http://localhost:8001`.

### Reindex aborts with 422 about `lang`

Your site has translations in a language other than `en`/`fr` (Inuktitut,
etc.). The module already filters those silently in `IngestionService`;
make sure you're on the latest version of the module.

### "cURL error 7: Failed to connect to localhost port 8001"

Same as above — PHP can't reach the sidecar. Fix
`T4_CHATBOT_RAG_SERVICE_URL`.

### JSON response body starts with `<br/><b>Deprecated</b>...`

PHP is writing deprecation warnings directly into the HTTP response. Either
disable `display_errors` for HTTP requests in your `php.ini`, or upgrade the
offending package (the original was `vlucas/phpdotenv 2.x` calling
`auto_detect_line_endings`). The module documents a surgical workaround in
`drupal/load.environment.php`.

### Ollama container shows "unhealthy" forever

The `ollama/ollama` image doesn't ship `curl`, so the healthcheck must use
`ollama list` (the in-image CLI). This module's `infra/docker-compose.yml`
already does — verify you're on the latest version if you see this.

---

## Uninstalling

```sh
drush t4cb:purge          # remove all (nid, lang) entries from the index
drush pmu t4_chatbot -y   # uninstall the module
cd web/modules/custom/t4_chatbot/infra
docker compose down -v    # remove containers + model/index volumes
rm -rf ../../t4_chatbot   # delete the module
```

Done.
