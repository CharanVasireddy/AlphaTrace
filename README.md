# Alpha-Beta Tutor Platform

Production-style rewrite of the original numerical alpha-beta demo into a modern teaching platform with:

- FastAPI backend
- Google ADK-oriented tutor agent
- Markdown-driven heuristics and explanations
- Replayable alpha-beta search traces
- React/Tailwind frontend with graph visualization

## Structure

```text
agent/
  alpha_beta.py
  adk_agent.py
  evaluation.py
  knowledge_loader.py
  schemas.py
  service.py
  web_app.py
  game/
app/
  routes/
  components/
  lib/
  styles/
```

## Backend setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m agent.web_app --reload
```

Backend runs on `http://127.0.0.1:8000`.

## Frontend setup

```bash
npm install
npm run dev
```

Frontend runs on `http://127.0.0.1:3000`.

You can also run frontend commands from the repo root now:

```bash
npm install
npm run dev
```

To point the frontend at another backend host, set:

```bash
VITE_API_BASE_URL=http://127.0.0.1:8000
```

## API surface

- `GET /api/state`
- `POST /api/reset`
- `POST /api/move`
- `POST /api/agent-move`
- `POST /api/auto`
- `POST /api/pruning-tree`
- `POST /api/explanation`
- `GET /api/knowledge`

## Highlights

- Iterative deepening
- Optional alpha-beta or minimax mode
- Transposition table support
- Killer move ordering
- Search metrics and replay steps
- Human-readable pruning explanations
- Knowledge-aware evaluation from `agent/knowledge/game_rules.md`
