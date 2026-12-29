"""CampusFind Flask Web Application.

Routes map cleanly to functional requirements F1–F7.
All core DSA logic resides in `dsa/` and is invoked via `CampusFindEngine`.
"""

from __future__ import annotations

import hmac
from datetime import datetime
from typing import Any, Dict, Tuple

from flask import (
    Flask,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from config import Config
from data.seed_data import CAMPUS_LOCATIONS, CATEGORIES
from dsa.benchmarks import COMPLEXITY_REFERENCE, run_benchmark_suite
from dsa.engine import CampusFindEngine


def _validate_date(date_str: str) -> bool:
    try:
        datetime.strptime(date_str.strip(), "%Y-%m-%d")
        return True
    except ValueError:
        return False


def _validate_item_payload(data: Dict[str, Any]) -> Tuple[bool, str]:
    name = str(data.get("item_name", "")).strip()
    category = str(data.get("category", "")).strip()
    location = str(data.get("location", "")).strip()
    date_str = str(data.get("date", "")).strip()
    report_type = str(data.get("report_type", "")).strip().lower()

    if len(name) < 2 or len(name) > 100:
        return False, "Item name must be between 2 and 100 characters."
    if not category:
        return False, "Category is required."
    if not location:
        return False, "Location is required."
    if not _validate_date(date_str):
        return False, "Date must be a valid YYYY-MM-DD value."
    if report_type not in ("lost", "found"):
        return False, "Report type must be 'lost' or 'found'."
    return True, ""


def create_app(test_config: Dict[str, Any] | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    engine = CampusFindEngine(db_path=app.config["DB_PATH"], auto_seed=True)
    app.extensions["campusfind_engine"] = engine

    def is_reviewer() -> bool:
        return bool(session.get("is_reviewer", False))

    def reviewer_configured() -> bool:
        return bool(app.config.get("REVIEWER_PASSWORD", "").strip())

    # ---------------- HTML Pages ----------------

    @app.route("/")
    def dashboard():
        stats = engine.get_dashboard_stats()
        return render_template(
            "index.html",
            active_page="dashboard",
            stats=stats,
            is_reviewer=is_reviewer(),
        )

    @app.route("/items")
    def items_page():
        items = engine.list_items()
        undo_items = engine.get_undo_stack()
        return render_template(
            "items.html",
            active_page="items",
            items=items,
            undo_items=undo_items,
            categories=CATEGORIES,
            locations=CAMPUS_LOCATIONS,
            today=datetime.now().strftime("%Y-%m-%d"),
            ll_preview=engine.items_list.preview_chain(limit=8),
            is_reviewer=is_reviewer(),
        )

    @app.route("/search")
    def search_page():
        hash_stats = engine.get_hash_stats()
        return render_template(
            "search.html",
            active_page="search",
            categories=CATEGORIES,
            hash_stats=hash_stats,
            total_records=len(engine.items_list),
            is_reviewer=is_reviewer(),
        )

    @app.route("/sort")
    def sort_page():
        comparison = engine.compare_sorting(sort_by="name", order="asc")
        return render_template(
            "sort.html",
            active_page="sort",
            comparison=comparison,
            is_reviewer=is_reviewer(),
        )

    @app.route("/matches")
    def matches_page():
        lost_items = engine.list_lost_items()
        selected_id = request.args.get("item_id", "").strip()
        match_result = None
        if selected_id:
            match_result = engine.find_matches_for_item(selected_id)
        elif lost_items:
            selected_id = lost_items[0]["id"]
            match_result = engine.find_matches_for_item(selected_id)
        cat_stats = engine.matcher.category_table.get_stats()
        return render_template(
            "matches.html",
            active_page="matches",
            lost_items=lost_items,
            selected_id=selected_id,
            match_result=match_result,
            cat_stats=cat_stats,
            is_reviewer=is_reviewer(),
        )

    @app.route("/claims")
    def claims_page():
        found_items = engine.list_found_items(active_only=True)
        claims_view = engine.get_claims_view(is_reviewer=is_reviewer())
        return render_template(
            "claims.html",
            active_page="claims",
            found_items=found_items,
            claims_view=claims_view,
            is_reviewer=is_reviewer(),
            reviewer_configured=reviewer_configured(),
        )

    @app.route("/performance")
    def performance_page():
        bench = run_benchmark_suite(sizes=[50, 100, 500], seed=42)
        return render_template(
            "performance.html",
            active_page="performance",
            bench=bench,
            complexity_reference=COMPLEXITY_REFERENCE,
            is_reviewer=is_reviewer(),
        )

    # ---------------- Reviewer Auth ----------------

    @app.route("/api/reviewer/login", methods=["POST"])
    def reviewer_login():
        expected = app.config.get("REVIEWER_PASSWORD", "")
        if not expected:
            return (
                jsonify(
                    {
                        "ok": False,
                        "error": (
                            "REVIEWER_PASSWORD is not configured. "
                            "Set it as an environment variable to enable private claim verification."
                        ),
                    }
                ),
                503,
            )
        payload = request.get_json(silent=True) or {}
        provided = str(payload.get("password", ""))
        if hmac.compare_digest(provided, expected):
            session["is_reviewer"] = True
            return jsonify({"ok": True, "message": "Reviewer mode unlocked."})
        return jsonify({"ok": False, "error": "Incorrect reviewer passcode."}), 401

    @app.route("/api/reviewer/logout", methods=["POST"])
    def reviewer_logout():
        session.pop("is_reviewer", None)
        return jsonify({"ok": True, "message": "Signed out of reviewer mode."})

    # ---------------- Health Check ----------------

    @app.route("/health")
    def health():
        return jsonify({"status": "ok", "records": len(engine.items_list)})

    # ---------------- F1 & F6: Items + Undo API ----------------

    @app.route("/api/items", methods=["GET"])
    def api_list_items():
        return jsonify(
            {
                "ok": True,
                "count": len(engine.items_list),
                "items": engine.list_items(),
                "linked_list_preview": engine.items_list.preview_chain(limit=8),
            }
        )

    @app.route("/api/items", methods=["POST"])
    def api_create_item():
        payload = request.get_json(silent=True) or {}
        valid, err = _validate_item_payload(payload)
        if not valid:
            return jsonify({"ok": False, "error": err}), 400
        record = engine.add_item(payload)
        suggested_matches = None
        if record["report_type"] == "lost":
            suggested_matches = engine.find_matches_for_item(record["id"])
        return jsonify(
            {
                "ok": True,
                "item": record,
                "suggested_matches": suggested_matches,
                "message": f"Added {record['id']} to the Linked List and Hash Indexes.",
            }
        ), 201

    @app.route("/api/items/<item_id>", methods=["GET"])
    def api_get_item(item_id: str):
        record, comparisons = engine.get_item(item_id)
        if record is None:
            return jsonify({"ok": False, "error": f"Item '{item_id}' not found."}), 404
        return jsonify({"ok": True, "item": record, "linked_list_comparisons": comparisons})

    @app.route("/api/items/<item_id>", methods=["PUT"])
    def api_update_item(item_id: str):
        existing, _ = engine.get_item(item_id)
        if existing is None:
            return jsonify({"ok": False, "error": f"Item '{item_id}' not found."}), 404
        payload = request.get_json(silent=True) or {}
        merged = dict(existing)
        merged.update(payload)
        valid, err = _validate_item_payload(merged)
        if not valid:
            return jsonify({"ok": False, "error": err}), 400
        updated = engine.edit_item(item_id, payload)
        return jsonify({"ok": True, "item": updated, "message": f"Updated {item_id} and rebuilt indexes."})

    @app.route("/api/items/<item_id>", methods=["DELETE"])
    def api_delete_item(item_id: str):
        deleted = engine.delete_item(item_id)
        if deleted is None:
            return jsonify({"ok": False, "error": f"Item '{item_id}' not found."}), 404
        return jsonify(
            {
                "ok": True,
                "deleted": deleted,
                "undo_stack_size": engine.undo_stack.size(),
                "message": f"Deleted {deleted['id']} and pushed snapshot onto the Undo Stack (LIFO).",
            }
        )

    @app.route("/api/undo", methods=["GET"])
    def api_get_undo_stack():
        return jsonify(
            {
                "ok": True,
                "size": engine.undo_stack.size(),
                "items": engine.get_undo_stack(),
            }
        )

    @app.route("/api/undo", methods=["POST"])
    def api_undo_delete():
        restored = engine.undo_last_delete()
        if restored is None:
            return (
                jsonify(
                    {
                        "ok": False,
                        "empty": True,
                        "error": "Undo stack is empty — no deleted records to restore.",
                    }
                ),
                200,
            )
        return jsonify(
            {
                "ok": True,
                "restored": restored,
                "undo_stack_size": engine.undo_stack.size(),
                "message": (
                    f"Restored {restored['id']} ({restored['item_name']}) from Undo Stack "
                    "and re-indexed all hash tables."
                ),
            }
        )

    # ---------------- F2: Search API ----------------

    @app.route("/api/search", methods=["GET"])
    def api_search():
        mode = request.args.get("mode", "linear").strip().lower()
        query = request.args.get("q", "").strip()
        field = request.args.get("field", "all").strip().lower()
        report_type = request.args.get("report_type", "").strip().lower()

        if mode == "hash_id":
            result = engine.search_hash_id(query)
        elif mode == "hash_name":
            result = engine.search_hash_name(query)
        else:
            result = engine.search_linear(query, field=field, report_type=report_type)

        return jsonify({"ok": True, "result": result})

    @app.route("/api/hash-stats", methods=["GET"])
    def api_hash_stats():
        return jsonify({"ok": True, "stats": engine.get_hash_stats()})

    # ---------------- F3: Sort API ----------------

    @app.route("/api/sort", methods=["GET"])
    def api_sort():
        sort_by = request.args.get("sort_by", "name").strip().lower()
        order = request.args.get("order", "asc").strip().lower()
        report_type = request.args.get("report_type", "").strip().lower()
        if sort_by not in ("name", "date"):
            sort_by = "name"
        if order not in ("asc", "desc"):
            order = "asc"
        comparison = engine.compare_sorting(sort_by=sort_by, order=order, report_type=report_type)
        return jsonify({"ok": True, "comparison": comparison})

    # ---------------- F4: Matches API ----------------

    @app.route("/api/matches/<item_id>", methods=["GET"])
    def api_matches(item_id: str):
        min_score = request.args.get("min_score", default=35, type=int)
        result = engine.find_matches_for_item(item_id, min_score=min_score)
        if result is None:
            return jsonify({"ok": False, "error": f"Item '{item_id}' not found."}), 404
        return jsonify({"ok": True, "result": result})

    # ---------------- F5: Claims Queue API ----------------

    @app.route("/api/claims", methods=["GET"])
    def api_list_claims():
        return jsonify({"ok": True, "claims": engine.get_claims_view(is_reviewer=is_reviewer())})

    @app.route("/api/claims", methods=["POST"])
    def api_submit_claim():
        payload = request.get_json(silent=True) or {}
        item_id = str(payload.get("item_id", "")).strip()
        claimant_alias = str(payload.get("claimant_alias", "")).strip()
        proof_note = str(payload.get("proof_note", "")).strip()

        if not item_id:
            return jsonify({"ok": False, "error": "Please select a found item."}), 400
        if len(claimant_alias) < 2 or len(claimant_alias) > 60:
            return jsonify({"ok": False, "error": "Claimant alias must be 2–60 characters."}), 400
        if len(proof_note) < 8 or len(proof_note) > 500:
            return jsonify(
                {"ok": False, "error": "Please provide identifying proof details (8–500 chars)."}
            ), 400

        claim, err = engine.submit_claim(item_id, claimant_alias, proof_note)
        if claim is None:
            return jsonify({"ok": False, "error": err}), 400
        return jsonify(
            {
                "ok": True,
                "claim": {
                    "claim_id": claim["claim_id"],
                    "item_id": claim["item_id"],
                    "item_name": claim["item_name"],
                    "status": claim["status"],
                },
                "queue_size": engine.claim_queue.size(),
                "message": (
                    f"Claim {claim['claim_id']} enqueued at position #{engine.claim_queue.size()} "
                    "in the FIFO verification queue."
                ),
            }
        ), 201

    @app.route("/api/claims/process", methods=["POST"])
    def api_process_claim():
        if not is_reviewer():
            return jsonify({"ok": False, "error": "Reviewer authentication required."}), 403
        payload = request.get_json(silent=True) or {}
        decision = str(payload.get("decision", "")).strip().lower()
        reviewer_note = str(payload.get("reviewer_note", "")).strip()
        processed, err = engine.process_next_claim(decision, reviewer_note=reviewer_note)
        if processed is None:
            return jsonify({"ok": False, "error": err}), 400
        return jsonify(
            {
                "ok": True,
                "claim": processed,
                "queue_size": engine.claim_queue.size(),
                "message": (
                    f"Dequeued {processed['claim_id']} (FIFO) and marked {processed['status'].upper()}."
                ),
            }
        )

    # ---------------- F7: Benchmarks API ----------------

    @app.route("/api/benchmarks", methods=["GET"])
    def api_benchmarks():
        seed = request.args.get("seed", default=42, type=int)
        data = run_benchmark_suite(sizes=[50, 100, 500], seed=seed)
        return jsonify({"ok": True, "benchmarks": data})

    # Optional legacy redirect for convenience
    @app.route("/index")
    def index_redirect():
        return redirect(url_for("dashboard"))

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=False, host="127.0.0.1", port=5000)
