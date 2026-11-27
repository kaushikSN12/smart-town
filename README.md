# Smart Town

A simulated smart city where every system is its own small model, the systems
affect each other, and an AI City Manager reads the whole town.

It is a working model, not a slideshow: when the mall fills up in the evening, cars
pile onto junction 4, the power hub goes over capacity, and streetlights and the
mall get dimmed. Those are real consequences inside one shared simulation.

![CI](https://github.com/kaushikSN12/smart-town/actions/workflows/ci.yml/badge.svg)

## The 17 systems

| Group | Systems |
|---|---|
| Energy | Power hub, streetlights, EV charging |
| Mobility | Roads & signals (4 junctions), buses, parking |
| Places | Homes, Town Mall, cafés, cinema (PVR-style), shops |
| Utilities | Water tank & pumps, waste bins |
| Public | Air quality, hospital & ambulances, citizen services |
| Brain | City Manager (reads every system and writes the status report) |

## How the feedback works

Time runs at 1 real second = 1 simulated minute, starting 06:00 on Day 1.
Sectors run in a fixed order every minute, and each one reads what the others produced.cd C:\Users\USER\smart-town
powershell -ExecutionPolicy Bypass -File .\install-phase3.ps1

Every sector emits the same `Event` (`shared/events.py`), and each one has:
1. a **simulator** (a daily curve plus a little random noise),
2. a **decision** every N simulated minutes (Claude if enabled, otherwise rules),
3. a **dashboard card** showing the headline, the decision, and who made it.

## Quick start (Windows PowerShell)

```powershell
cd C:\Users\USER\smart-town
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m uvicorn backend.main:create_default_app --factory --reload
```

Open http://127.0.0.1:8000. The town runs on rules out of the box, so you don't need a key.

**Mac/Linux:** `source .venv/bin/activate`, then the same commands without `python -m`.

## Turning Claude on

1. Copy `.env.example` to `.env` and add your `ANTHROPIC_API_KEY`.
2. Load the variables into your terminal before starting the server.
3. Choose which sectors ask Claude with `CLAUDE_SECTORS`:
   - default `power,air,emergency`: a small, cheap set
   - `all`: every sector with a prompt (roads, malls, cafés, cinema, vehicles, parking, water, waste, air, emergency, citizens, power, city manager)

Claude output is always checked. If a reply is invalid, or the API fails, that sector falls back to rules and the dashboard says so.

**Cost:** each Claude-enabled sector decides every 30 simulated minutes, which is about every 30 real seconds at the default speed. Three sectors make roughly 360 short calls an hour. Setting `CLAUDE_SECTORS=all` multiplies that.

## Design decisions

- **One shared event format** (`shared/events.py`). Sectors never import each other's data; they read the shared town state.
- **Claude is a decision-maker, not a simulator.** Physics and demand are plain code, so the model stays testable and free to run.
- **Every AI decision has a rules fallback.** The town never stops because a model is down or returns nonsense.
- **Dimming is the safety valve.** It only ever cuts discretionary load (malls, streetlights). Homes are never dimmed.
- **Decisions are rate-limited** so the cost stays predictable.

## Honest limits

- The sector models are curves and rules, not trained machine learning. The ML phase below is where that changes.
- Numbers are invented for a simulation; they are not calibrated to a real city.
- The town is single-process. It is fine for a demo, not a production city.

## Roadmap

| Phase | Work | Status |
|---|---|---|
| 1 | Roads, shared events, live dashboard | Done |
| 2 | All 17 systems and feedback loops, City Manager, live map | Done |
| 3 | Learned power-load forecast from the town's own readings, compared with a baseline | Done |
| 4 | Dockerfile, GitHub Actions deploy, demo video | Next |

### Phase 3 result

`python -m ml.forecast` trains a gradient-boosted model on five simulated towns and tests it on a sixth it never saw.

| Forecast of next-minute power load | Average error |
|---|---|
| Persistence ("next minute = this minute") | 3.72 kW |
| Learned model | 3.00 kW (about 19% better) |

The gain is modest, and that is the honest result. Most of the load follows a daily pattern that the baseline already tracks well. The model helps most when the load changes quickly, for example at the evening peak.