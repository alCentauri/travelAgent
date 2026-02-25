# CLAUDE.md — travelAgent

## Project Overview

A single-file Python CLI travel planning agent. It reads a trip request from `trip_request.json`, interactively prompts the user for any missing required fields, then generates a structured day-by-day itinerary saved to `trip_plan.json`.

No external dependencies. No framework. No tests. Standard library only.

---

## Repository Layout

```
travelAgent/
├── main.py              # Entire application (single file)
├── trip_request.json    # Input: trip parameters (edit this to configure a trip)
├── trip_plan.json       # Output: generated itinerary (gitignored)
└── .gitignore
```

---

## Running the Application

```bash
python main.py
```

Requires Python 3.10+ (uses `X | None` union syntax in type hints).

The script:
1. Loads `trip_request.json`
2. Validates all required fields; if any are missing, prompts the user interactively (up to `questions_allowed` per batch, default 3)
3. Re-saves updated `trip_request.json` after each interactive batch
4. Generates and writes `trip_plan.json` once all fields are present

---

## Input Schema — `trip_request.json`

| Field | Type | Required | Description |
|---|---|---|---|
| `country` | string | Yes | Destination country |
| `date_start` | `YYYY-MM-DD` | Yes | Start date (inclusive) |
| `date_end` | `YYYY-MM-DD` | Yes | End date (exclusive) |
| `cities` | `string[]` | Yes | One or more cities/regions |
| `style` | string | Yes | Trip style: `active`, `mixed`, or `chill` |
| `must_do` | `string[]` | Yes | Activities the user wants (e.g. `"ocean views"`, `"hike"`, `"local food"`) |
| `dont_want` | `string[]` | Yes | Things to avoid |
| `questions_allowed` | int | No | Max questions per interactive batch (default: `3`) |
| `constraints.anchor_activities_per_day_max` | int | No | Max anchor activities per day (default: `2`) |

---

## Output Schema — `trip_plan.json`

```json
{
  "title":    { "ru": "...", "en": "..." },
  "warnings": [ { "ru": "...", "en": "..." } ],
  "missing_info_questions": [],
  "assumptions": [ { "ru": "...", "en": "..." } ],
  "book_ahead": [ { "item": {}, "why": {}, "deadline_hint": {}, "links": [] } ],
  "days": [
    {
      "date":      "YYYY-MM-DD",
      "load":      "low | medium | high",
      "morning":   [ ...places... ],
      "afternoon": [ ...places... ],
      "evening":   [ ...places... ],
      "transit":   [ { "from": "...", "to": "...", "mode": "...", "duration_min": 80 } ],
      "plan_b":    [ ...places... ],
      "notes":     []
    }
  ]
}
```

A **place** object looks like:

```json
{
  "name":          { "ru": "...", "en": "..." },
  "why":           { "ru": "...", "en": "..." },
  "links":         [ { "title": { "ru": "...", "en": "..." }, "url": "..." } ],
  "image_queries": [ "search query string", ... ]
}
```

---

## Code Structure (`main.py`)

The file is divided into seven clearly labelled sections (comments in Russian):

| Section | Functions | Purpose |
|---|---|---|
| 1 — IO | `load_trip_request`, `save_plan`, `save_trip_request` | JSON read/write |
| 2 — Bilingual utils | `bi`, `link_bi` | Produce `{"ru": ..., "en": ...}` dicts |
| 3 — Validation | `validate_request` | Returns list of missing field codes |
| 4 — Interactive prompts | `prompt`, `parse_csv`, `ask_for_*`, `ask_user_questions` | CLI user input |
| 5 — Place factory | `create_place`, `reading_links_for_city` | Build structured place objects |
| 6 — Plan generation | `generate_plan` | Rule-based day-by-day itinerary builder |
| 7 — Entry point | `main` | Validation loop → plan generation |

---

## Key Conventions

### Bilingual output
All user-visible strings are stored as `{"ru": "...", "en": "..."}` dicts. Always use the `bi()` helper for new text and `link_bi()` for link titles. Never store a bare string where a bilingual dict is expected.

### Missing-field codes
`validate_request()` returns string codes, not error messages. Valid codes: `"country"`, `"dates"`, `"dates_invalid_format"`, `"dates_invalid_order"`, `"cities"`, `"style"`, `"must_do"`, `"dont_want"`. Keep code-to-handler mapping in `ask_user_questions()` in sync with any new codes.

### Day load calculation
Load is derived from anchor count per day:
- `"low"` — ≤ 1 anchor activity
- `"medium"` — exactly 2
- `"high"` — ≥ 3

### City indexing
`city_a = cities[0]`, `city_b = cities[1]` (falls back to `city_a` if only one city). Transit is added only when `city_b != city_a`.

### `must_do` keyword detection
`generate_plan` checks for keywords in the lowercase `must_do` list:
- ocean/coast/sea → `wants_ocean`
- hike/trail → `wants_hike`
- food/pintxos → `wants_food`

These flags gate which activities appear in the generated days.

### Naming
- Snake_case throughout
- All functions are module-level (no classes)
- Type hints use `List[...]` from `typing` and `X | None` union syntax (3.10+)

---

## What Is NOT Present

- No requirements file — zero external dependencies
- No virtual environment configuration (`.venv/` is gitignored via `venv/`)
- No tests
- No linter/formatter configuration
- No CI/CD pipeline
- No Docker or deployment setup
- No logging framework (uses `print()`)

---

## Development Notes for AI Assistants

- **Do not add external libraries** unless explicitly requested. This project intentionally uses only the standard library.
- **Preserve bilingualism** — every new user-visible string must go through `bi()` or `link_bi()`. Russian text comes first.
- **Keep the single-file structure** — `main.py` is intentionally monolithic. Do not split into modules unless asked.
- **Interactive prompts are part of the contract** — the CLI `input()` calls are intentional. Do not replace them with argument parsing without discussion.
- **`trip_plan.json` is always gitignored** — never commit it.
- **Python 3.10+ is assumed** — `X | None` union syntax is acceptable.
- **Comments in the source are in Russian** — preserve this style when adding new section comments.
