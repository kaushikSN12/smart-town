# Smart Town: project context for Claude Code

A simulated smart town of 17 systems (roads, power, malls, water, waste, air...).
Each system simulates itself every minute, reads the others through the shared
town state, and makes decisions that either Claude or the rules provide.

## Layout
- `shared/events.py`: the Event format. Don't break it.
- `shared/llm.py`: Claude client factory and code-fence stripping.
- `town/world.py`: daily curves (footfall, homes, streetlights, cafés, cinema, EV need), clock, junction list.
- `town/base.py`: `Sector` base class, `Ctx` (what a sector can read), `decide_with` (Claude first, rules on any error).
- `town/sectors/<name>.py`: one module per system. `build_sectors()` in `town/sectors/__init__.py` sets the run order.
- `town/engine.py`: `TownEngine`. Runs every sector each minute, saves a reading, and logs decisions.
- `sectors/roads/` and `sectors/power/`: signal and shed brains plus prompts (rules first, Claude optional).
- `backend/`: FastAPI app (`main.py`) and SQLite store.
- `ml/forecast.py`: Phase 3 forecast. Trains on simulated town readings and must beat the persistence baseline. Run with `python -m ml.forecast`.
- `dashboard/index.html`: single-file dashboard (no build step).
- `tests/`: run with `pytest -q`.

## Rules for changes
- Claude output is untrusted. Validate it, and fall back to rules on any error (`decide_with` does this).
- Never call Claude every minute. Decisions run every N simulated minutes (`decide_every`).
- Keep the API key in environment variables only.
- Sectors share data through the town state (`ctx.metric`, `ctx.value`) and `shared/events.py`. Don't import one sector's module from another.
- A sector may import its own brain under `sectors/<name>/`.
- Dashboard uses `textContent`, never `innerHTML` with data.
- Every new system needs a unit test that checks its effect on another system, not only its own numbers.

## Commands
- Install: `python -m pip install -r requirements-dev.txt`
- Test: `python -m pytest -q`
- Run: `python -m uvicorn backend.main:create_default_app --factory --reload`
- Env: `CLAUDE_SECTORS` (default `power,air,emergency`, or `all`), `ANTHROPIC_API_KEY`, `DB_PATH`, `SIMULATE`, `TICK_SECONDS`.