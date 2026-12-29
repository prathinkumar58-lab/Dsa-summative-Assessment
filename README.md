# CampusFind — DSA-Based Campus Lost & Found Management System

> **Chanakya University, Bangalore · School of Engineering**  
> **V Semester, B.Tech. (2026–27) · Summative Assessment: Mini-Project | Data Structures and Algorithms**

CampusFind brings scattered campus lost-and-found records into a unified web application powered by **from-scratch Python implementations** of fundamental data structures and algorithms: **Singly Linked Lists, Separate-Chaining Hash Tables, Linear Search, Bubble Sort, Insertion Sort, Category-Indexed Rule-Based Matching, FIFO Queues, and LIFO Stacks**.

- **Live URL:** `https://<your-service-name>.onrender.com` *(replace after deploying to Render using the included `render.yaml`)*
- **Technical Report:** [`docs/TECHNICAL_REPORT.md`](docs/TECHNICAL_REPORT.md) and print-ready [`docs/TECHNICAL_REPORT.html`](docs/TECHNICAL_REPORT.html)

---

## Features (F1–F7)

| Module | Feature | From-Scratch DSA | Complexity (Avg / Worst) |
| :--- | :--- | :--- | :--- |
| **F1** | Report, view, edit & delete lost/found items | Singly Linked List (`dsa/linked_list.py`) | Append `O(1)`, Search/Edit/Delete `O(n)` |
| **F2** | Search by name/category & exact ID/name lookup | Linear Search (`dsa/search.py`) + Separate-Chaining Hash Table (`dsa/hash_table.py`) | Linear `O(n)`, Hash `O(1 + α)` avg / `O(n)` worst |
| **F3** | Sort records by item name or date & compare | Bubble Sort (early exit) & Insertion Sort (`dsa/sorting.py`) | `O(n²)` avg/worst, `O(n)` best, `O(1)` aux |
| **F4** | Potential match suggestions with explanations | Category Hash Table + Rule-based scorer (`dsa/matching.py`) | `O(1)` avg bucket + `O(k)` candidate scan |
| **F5** | Submit claims & private reviewer verification | FIFO Linked Queue (`dsa/queue.py`) | Enqueue / Dequeue / Peek `O(1)` |
| **F6** | Undo recently deleted records & re-index | LIFO Linked Stack (`dsa/stack.py`) | Push / Pop / Peek `O(1)` |
| **F7** | Performance comparison (`n = 50, 100, 500`) | Benchmark suite (`dsa/benchmarks.py`) + live charts | Compares measured time/cmp vs Big-O |

---

## Architecture Overview

SQLite (`data/database.py`) is used **only for durable persistence** across server restarts. Every runtime operation executes through our custom in-memory DSA engine (`dsa/engine.py`), which rebuilds all structures from SQLite on startup and synchronizes every mutation:

- `ItemLinkedList` (F1): Head/tail linked nodes storing active item records.
- `HashTable` — `id_table` (capacity `31`): Exact item ID lookup with polynomial rolling hash and separate chaining.
- `HashTable` — `name_table` (capacity `31`): Normalized item name lookup preserving **duplicate names** in per-key value lists.
- `CategoryMatcher` (`category_table`, capacity `11`): Indexes active **found** items by normalized category and ranks candidates using name similarity (Jaccard + Levenshtein DP), location overlap, date proximity, and description tokens. Always displays: *"A match suggestion is NOT proof of ownership."*
- `ClaimQueue` (F5): Linked-node FIFO queue ensuring pending claims are reviewed strictly in submission order.
- `UndoStack` (F6): Linked-node LIFO stack storing full snapshots of deleted records and restoring them into SQLite, `ItemLinkedList`, and all hash tables.

---

## Synthetic Dataset & Privacy

- Seeds **60 synthetic, non-PII campus records** (`CF-1001` to `CF-1060`: 30 lost, 30 found) and **5 pending FIFO claims** (`CLM-2001` to `CLM-2005`, including two claims on `CF-1002`).
- Deliberately includes duplicate names (`Black Water Bottle`, `Student ID Card`, `Wireless Earbuds`, `Blue Notebook`, `Scientific Calculator`), high-confidence matched pairs, and guaranteed **no-match cases** (`CF-1058 Acoustic Guitar Capo`, `CF-1059 Violin Rosin Block`).
- **Privacy & Security:**
  - Zero real personal data (no real names, phone numbers, emails, or roll numbers).
  - Public visitors see masked claimant aliases and hidden proof notes.
  - Private claim verification (`POST /api/claims/process`) requires reviewer login backed by the `REVIEWER_PASSWORD` environment variable using constant-time comparison (`hmac.compare_digest`).
  - No passwords, API keys, or secrets are committed to Git.

---

## Local Setup

```bash
# 1. Clone and enter project directory
git clone <your-repo-url>
cd CampusFind

# 2. Create & activate virtual environment
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set environment variables (never commit real secrets!)
# Windows PowerShell:
$env:SECRET_KEY="dev-local-random-key"
$env:REVIEWER_PASSWORD="choose-a-local-passcode"
# macOS / Linux:
export SECRET_KEY="dev-local-random-key"
export REVIEWER_PASSWORD="choose-a-local-passcode"

# 5. Run the Flask server
python app.py
```

Open `http://127.0.0.1:5000` in your browser.

---

## Running Automated Tests & Benchmarks

```bash
# Run all 12 unit & integration tests (F1–F7 + Flask API + Privacy)
python -m unittest discover -s tests -v

# Regenerate benchmark JSON and matplotlib PNG charts (n = 50, 100, 500)
python scripts/run_benchmarks.py
```

*(Note: `matplotlib` and `numpy` are only required to regenerate the static report PNG charts; the web app itself runs with just `Flask` and `gunicorn`.)*

---

## Deploying Live to Render

1. Push this repository to GitHub (ensure `.env` and `instance/*.db` are ignored via `.gitignore`).
2. Go to [render.com](https://render.com) → **New** → **Blueprint** (or **Web Service**), connect your GitHub repo.
3. Render reads [`render.yaml`](render.yaml) automatically:
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn app:app --bind 0.0.0.0:$PORT --workers 1`
   - Health check path: `/health`
4. Set `REVIEWER_PASSWORD` in Render's **Environment** tab (`SECRET_KEY` auto-generates).
5. Copy the live URL into the top of this README and into your technical report!

> **Note:** Running with `--workers 1` ensures all requests share the single synchronized in-memory DSA engine instance cleanly.

---

## Project Structure

```text
CampusFind/
├── app.py                     # Flask routes, REST API, reviewer session auth
├── config.py                  # Environment-driven configuration
├── requirements.txt           # Flask + gunicorn
├── Procfile / render.yaml     # Deployment configs
├── .env.example / .gitignore  # Env template & safe Git exclusions
├── dsa/
│   ├── linked_list.py         # F1: Singly Linked List
│   ├── hash_table.py          # F2/F4: Separate-Chaining Hash Table
│   ├── search.py              # F2: Linear Search & Hash Lookup wrappers
│   ├── sorting.py             # F3: Bubble Sort & Insertion Sort
│   ├── matching.py            # F4: Category Hash Matcher + Rule Scorer
│   ├── queue.py               # F5: FIFO Linked Queue
│   ├── stack.py               # F6: LIFO Linked Stack
│   ├── benchmarks.py          # F7: n = 50, 100, 500 Benchmark Engine
│   └── engine.py              # Unified DSA + SQLite coordinator
├── data/
│   ├── database.py            # SQLite persistence layer
│   └── seed_data.py           # 60 synthetic records + 5 FIFO claims
├── templates/ & static/       # Responsive HTML/CSS/JS frontend + Canvas charts
├── scripts/run_benchmarks.py  # Static benchmark JSON & PNG chart generator
├── tests/test_campusfind.py   # 12 automated unit & end-to-end tests
└── docs/
    ├── TECHNICAL_REPORT.md    # Complete technical report
    ├── TECHNICAL_REPORT.html  # Print-ready HTML/PDF report
    ├── benchmark_results.json # Measured benchmark data
    └── charts/                # Matplotlib benchmark plots
```
