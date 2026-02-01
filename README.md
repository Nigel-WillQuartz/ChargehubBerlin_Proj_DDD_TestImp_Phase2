# ChargeHub Berlin (Project 2)

This project implements two use cases in **Streamlit** using **DDD + TDD**. The codebase is organised in a
GitHub-style *feature-folder* structure:

- `src/station/`  → UC1 (postal-code search + availability map)
- `src/rating/`   → UC2 (rate a station + stats + points/badges)
- `src/auth/`     → Shared kernel (login/signup + roles + admin approval)
- `src/shared/`   → shared infrastructure (paths + SQLite helper)

The two bounded contexts are integrated via a small **Anti-Corruption Layer (ACL)**:
`src/station/.../rating_summary_acl.py` reads only a *rating summary* (average rating) from the Rating context.

---

## Use cases

### UC1 — Charging Station Search by Postal Code
- Validate input postal code (5 digits) and ensure it belongs to Berlin.
- Load charging stations from `datasets/Ladesaeulenregister.csv`.
- Determine nearby stations within **5 km** of the postal code centroid.
  - Centroids are derived from `datasets/geodata_berlin_plz.csv`.
  - Geometry parsing is done with a small internal WKT parser (no `shapely` dependency).
- Compute an **availability proxy** (real-time occupancy is not present in the register dataset):
  - non-operational status → **GRAY**
  - operational → score based on charging points + peak-hour factor
- Sort results by: **availability → distance → average rating**.

### UC2 — Rate Charging Station
- One rating per **user per station** (invariant enforced by the `StationRatingAggregate`).
- Stars 1–5.
- **1-star requires a review** (min length configurable).
- Review max length: **500 chars**.
- Eligibility rule via UI attestation: “charged here within last 30 days”.
- Daily limit: **max 5 ratings per user per day**.
- Profanity filter flags reviews.
- Updates station stats (average rating), user points (+10, +5 bonus if review), and badges.

---

## Folder structure

```
.
├─ main.py
├─ config.py
├─ datasets/
├─ data/
├─ src/
│  ├─ station/
│  │  ├─ application/
│  │  ├─ domain/
│  │  └─ infrastructure/
│  ├─ rating/
│  │  ├─ application/
│  │  ├─ domain/
│  │  └─ infrastructure/
│  ├─ auth/
│  │  ├─ application/
│  │  ├─ domain/
│  │  └─ infrastructure/
│  └─ shared/
│     └─ persistence/
└─ tests/
   └─ src/
      ├─ station/
      ├─ rating/
      └─ shared/
```

---

## Run the app

```bash
pip install -r requirements.txt
streamlit run main.py
```

The app stores ratings/stats in SQLite at `data/chargehub.db`.

### Admin / Operator workflow

The UI supports three roles:
- **Resident**: search stations + submit ratings
- **Operator**: view-only access (ratings dashboard)
- **Admin**: view-only + approve/reject operator signups

Default demo admin (auto-seeded by the schema):
- Email: `admin@berlin.de`
- Password: `123`

To (re)create an admin explicitly:

```bash
python create_admin.py --email admin@berlin.de --password 123
```

---

## Run tests

```bash
pip install -r requirements-dev.txt

# run all tests
pytest

# run tests per feature (mirrors the original GitHub repo style)
pytest tests/src/station -v
pytest tests/src/rating -v
```

Tests live under `tests/src/`.
