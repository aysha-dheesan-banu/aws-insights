"""
Flask REST API — serves pipeline output to the React frontend.
Includes file-based auth (signup/login), protected data routes,
upload endpoint that runs the pandas pipeline (no PySpark needed).
"""
import json
import uuid
import hashlib
import threading
import logging
from functools import wraps
from pathlib import Path
from datetime import datetime, timezone
from typing import Any, Iterable, Dict, List, Optional, cast

import pandas as pd # type: ignore
from flask import Flask, jsonify, request, send_file, abort # type: ignore
from flask_cors import CORS # type: ignore

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": ["http://localhost:3000", "http://127.0.0.1:3000"]}})

ROOT        = Path(__file__).parent.parent
REPORTS_DIR = ROOT / "output" / "reports"
UPLOAD_DIR  = ROOT / "data"   / "uploads"
USERS_FILE  = ROOT / "data"   / "users.json"

REPORTS_DIR.mkdir(parents=True, exist_ok=True)
UPLOAD_DIR.mkdir(parents=True,  exist_ok=True)

_JOBS: dict[str, dict] = {}


# ── user store ────────────────────────────────────────────────────────────────

def _load_users() -> dict:
    if not USERS_FILE.exists():
        return {}
    return json.loads(USERS_FILE.read_text(encoding="utf-8"))

def _save_users(users: dict):
    USERS_FILE.write_text(json.dumps(users, indent=2), encoding="utf-8")

def _hash(pw: str) -> str:
    return hashlib.sha256(pw.encode()).hexdigest()


# ── auth helpers ──────────────────────────────────────────────────────────────

def _get_token() -> str | None:
    auth = request.headers.get("Authorization", "")
    token = auth.removeprefix("Bearer ").strip()
    if not token:
        token = request.args.get("token", "").strip()
    return token or None

def _token_user(token: Optional[str]) -> Optional[Dict[str, Any]]:
    if not token:
        return None
    users = cast(Dict[str, Any], _load_users())
    for u in users.values():
        if isinstance(u, dict) and u.get("token") == token:
            return cast(Dict[str, Any], u)
    return None

def require_auth(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not _token_user(_get_token()):
            return jsonify({"error": "Unauthorized"}), 401
        return fn(*args, **kwargs)
    return wrapper


# ── report / CSV helpers ──────────────────────────────────────────────────────

def _user_reports(email: str) -> list[Path]:
    """All report files belonging to this user, newest first."""
    out = []
    for p in sorted(REPORTS_DIR.glob("report_*.json"),
                    key=lambda p: p.stat().st_mtime, reverse=True):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            if d.get("user_email") == email:
                out.append(p)
        except Exception:
            pass
    return out

def _latest_report(email: str) -> dict | None:
    paths = _user_reports(email)
    if not paths:
        return None
    return json.loads(paths[0].read_text(encoding="utf-8"))

def _all_reports(email: str) -> list[dict]:
    out = []
    for p in _user_reports(email):
        try:
            d  = json.loads(p.read_text(encoding="utf-8"))
            s  = d.get("insights", {}).get("summary", {})
            ad = d.get("insights", {}).get("anomaly_detection", {})
            out.append({
                "batch_id":      d.get("batch_id"),
                "generated_at":  d.get("generated_at"),
                "total_records": s.get("total_records"),
                "total_revenue": s.get("total_revenue"),
                "anomaly_count": ad.get("total", 0),
            })
        except Exception as e:
            logger.warning("Could not parse %s: %s", p, e)
    return out

def _latest_csv(email: str) -> pd.DataFrame:
    """Most recent upload CSV for this user."""
    uploads = sorted(UPLOAD_DIR.glob(f"upload_{email.replace('@','_').replace('.','_')}_*.csv"),
                     key=lambda p: p.stat().st_mtime, reverse=True)
    if not uploads:
        return pd.DataFrame()
    return pd.read_csv(uploads[0])


# ── auth routes ───────────────────────────────────────────────────────────────

@app.post("/api/auth/signup")
def signup():
    body     = request.get_json(force=True) or {}
    name     = str(body.get("name",     "")).strip()
    email    = str(body.get("email",    "")).strip().lower()
    password = str(body.get("password", "")).strip()
    if not name or not email or not password:
        return jsonify({"error": "Name, email and password are required."}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters."}), 400
    users = _load_users()
    if email in users:
        return jsonify({"error": "An account with this email already exists."}), 409
    token = str(uuid.uuid4())
    users[email] = {"name": name, "email": email,
                    "password": _hash(password), "token": token,
                    "created_at": datetime.now(timezone.utc).isoformat()}
    _save_users(users)
    return jsonify({"token": token, "name": name, "email": email}), 201

@app.post("/api/auth/login")
def login():
    body     = request.get_json(force=True) or {}
    email    = str(body.get("email",    "")).strip().lower()
    password = str(body.get("password", "")).strip()
    users = cast(Dict[str, Any], _load_users())
    user = users.get(email)
    if not isinstance(user, dict) or user.get("password") != _hash(password):
        return jsonify({"error": "Invalid email or password."}), 401
    
    # Cast to Dict[str, Any] to satisfy linter for item assignment
    user_dict = cast(Dict[str, Any], user)
    token = str(uuid.uuid4())
    user_dict["token"] = token
    _save_users(users)
    return jsonify({"token": token, "name": str(user_dict.get("name", "")), "email": email})

@app.get("/api/auth/me")
@require_auth
def me():
    token = _get_token()
    user = _token_user(token)
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    return jsonify({"name": user["name"], "email": user["email"]})


# ── protected data routes ─────────────────────────────────────────────────────

@app.get("/api/report/latest")
@require_auth
def get_latest_report():
    user = _token_user(_get_token())
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    email = str(user.get("email", ""))
    r = _latest_report(email)
    if not r:
        return jsonify({"error": "No reports yet. Upload a dataset to get started."}), 404
    # Ensure it's a dict to satisfy linter
    report_dict = cast(Dict[str, Any], r)
    report_dict.setdefault("sample_rows", [])
    return jsonify(report_dict)

@app.get("/api/summary")
@require_auth
def get_summary():
    user = _token_user(_get_token())
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    email = str(user.get("email", ""))
    r = _latest_report(email)
    if not r:
        return jsonify({}), 404
    ins = cast(Dict[str, Any], r.get("insights", {}))
    return jsonify(ins.get("summary", {}))

@app.get("/api/insights")
@require_auth
def get_insights():
    user = _token_user(_get_token())
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    email = str(user.get("email", ""))
    r = _latest_report(email)
    if not r:
        return jsonify({"auto_insights": [], "narrative": []}), 404
    report_dict = cast(Dict[str, Any], r)
    ins = cast(Dict[str, Any], report_dict.get("insights", {}))
    return jsonify({
        "auto_insights": ins.get("auto_insights", []),
        "narrative":     report_dict.get("narrative", []),
    })

@app.get("/api/anomalies")
@require_auth
def get_anomalies():
    user = _token_user(_get_token())
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    email = str(user.get("email", ""))
    r = _latest_report(email)
    if not r:
        return jsonify({}), 404
    ins = cast(Dict[str, Any], r.get("insights", {}))
    return jsonify(ins.get("anomaly_detection", {}))

@app.get("/api/products")
@require_auth
def get_products():
    user = _token_user(_get_token())
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    email = str(user.get("email", ""))
    r = _latest_report(email)
    if not r:
        return jsonify([]), 404
    report_dict = cast(Dict[str, Any], r)
    ins = cast(Dict[str, Any], report_dict.get("insights", {}))
    top = cast(List[Dict[str, Any]], ins.get("top_products", []))
    df  = _latest_csv(email)
    if not df.empty and "category" in df.columns:
        cat_map   = df.groupby("product")["category"].first().to_dict()
        units_map = df.groupby("product")["units_sold"].sum().to_dict()
        for p in top:
            prod_name = str(p.get("product", ""))
            p["category"] = cat_map.get(prod_name, "")
            p["units"]    = units_map.get(prod_name, p.get("units", 0))
    return jsonify(top)

@app.get("/api/regions")
@require_auth
def get_regions():
    user = _token_user(_get_token())
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    email = str(user.get("email", ""))
    r = _latest_report(email)
    if not r:
        return jsonify([]), 404
    ins = cast(Dict[str, Any], r.get("insights", {}))
    return jsonify(ins.get("region_trends", []))

@app.get("/api/timeseries")
@require_auth
def get_timeseries():
    user = _token_user(_get_token())
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    email = str(user.get("email", ""))
    r = _latest_report(email)
    if not r:
        return jsonify([])
    # build timeseries from sample_rows in the report
    report_dict = cast(Dict[str, Any], r)
    rows = cast(List[Dict[str, Any]], report_dict.get("sample_rows", []))
    if not rows:
        return jsonify([])
    df = pd.DataFrame(rows)
    if "sale_date" not in df.columns or "revenue" not in df.columns:
        return jsonify([])
    daily = (df.groupby("sale_date")["revenue"]
               .sum().reset_index().sort_values("sale_date"))
    daily["rolling_7d"] = daily["revenue"].rolling(7, min_periods=1).mean().round(2)
    return jsonify(daily.rename(columns={"sale_date": "date"}).to_dict(orient="records"))

@app.get("/api/reports")
@require_auth
def list_reports():
    user = _token_user(_get_token())
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    email = str(user.get("email", ""))
    return jsonify({"reports": _all_reports(email)})

@app.get("/api/reports/<batch_id>/html")
@require_auth
def get_report_html(batch_id: str):
    # Sanitize and limit length without using slices
    id_str = str(batch_id)
    safe_chars = "".join([c for c in id_str if c.isalnum() or c in "-_"])
    # Use join comprehension for truncation to appease linter
    safe = "".join([c for i, c in enumerate(safe_chars) if i < 32])
    path = REPORTS_DIR / f"report_{safe}.html"
    if not path.exists():
        abort(404)
    return send_file(path, mimetype="text/html", as_attachment=True, download_name=f"report_{safe}.html")

@app.get("/api/reports/<batch_id>/json")
@require_auth
def get_report_json(batch_id: str):
    id_str = str(batch_id)
    safe_chars = "".join([c for c in id_str if c.isalnum() or c in "-_"])
    safe = "".join([c for i, c in enumerate(safe_chars) if i < 32])
    path = REPORTS_DIR / f"report_{safe}.json"
    if not path.exists():
        abort(404)
    return send_file(path, mimetype="application/json")

@app.get("/api/explorer")
@require_auth
def get_explorer_rows():
    user = _token_user(_get_token())
    if not user:
        return jsonify({"rows": [], "total": 0}), 401
    email = str(user.get("email", ""))
    r = _latest_report(email)
    if not r:
        return jsonify({"rows": [], "total": 0})
    report_dict = cast(Dict[str, Any], r)
    rows = report_dict.get("sample_rows", [])
    return jsonify({"rows": rows, "total": len(rows)})


# ── upload + pipeline ─────────────────────────────────────────────────────────

@app.post("/api/upload")
@require_auth
def upload_csv():
    user  = _token_user(_get_token())
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    email = str(user.get("email", ""))
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400
    f = request.files["file"]
    if not f.filename.endswith(".csv"):
        return jsonify({"error": "Only CSV files accepted"}), 400
    job_id_str = str(uuid.uuid4())
    # Use split to get the first part of the UUID instead of slicing
    job_id_short = job_id_str.split("-")[0]
    safe_email = email.replace("@", "_").replace(".", "_")
    dest = UPLOAD_DIR / f"upload_{safe_email}_{job_id_short}.csv"
    f.save(str(dest))
    _JOBS[job_id_short] = {"status": "queued", "progress": 10}
    threading.Thread(target=_run_pipeline, args=(job_id_short, str(dest), email), daemon=True).start()
    return jsonify({"job_id": job_id_short, "status": "queued"})

def _run_pipeline(job_id: str, csv_path: str, user_email: str):
    try:
        _JOBS[job_id] = {"status": "processing", "progress": 30}
        import sys
        sys.path.insert(0, str(ROOT))
        from run_pipeline_pandas import run as run_pandas # type: ignore
        _JOBS[job_id]["progress"] = 55
        report_path = run_pandas(csv_path, user_email=user_email)
        report = json.loads(Path(report_path).read_text(encoding="utf-8"))
        s  = report.get("insights", {}).get("summary", {})
        ad = report.get("insights", {}).get("anomaly_detection", {})
        _JOBS[job_id] = {
            "status":    "done",   "progress":  100,
            "records":   s.get("total_records", 0),
            "revenue":   s.get("total_revenue", 0),
            "anomalies": ad.get("total", 0),
        }
    except Exception as e:
        logger.error("Pipeline failed for job %s: %s", job_id, e)
        _JOBS[job_id] = {"status": "error", "progress": 0, "message": str(e)}

@app.get("/api/job/<job_id>")
@require_auth
def get_job_status(job_id: str):
    id_str = str(job_id)
    safe_chars = "".join([c for c in id_str if c.isalnum() or c in "-_"])
    safe = "".join([c for i, c in enumerate(safe_chars) if i < 16])
    job = _JOBS.get(safe)
    if not job:
        return jsonify({"error": "Job not found"}), 404
    return jsonify(job)

@app.get("/api/stats")
def public_stats():
    """Returns stats for the logged-in user if authenticated, else zeros."""
    user = _token_user(_get_token())
    if not user:
        return jsonify({"records": 0, "anomalies": 0, "insights": 0, "reports": 0})
    email = user["email"]
    r = _latest_report(email)
    if not r:
        return jsonify({"records": 0, "anomalies": 0, "insights": 0, "reports": 0})
    s  = r.get("insights", {}).get("summary", {})
    ad = r.get("insights", {}).get("anomaly_detection", {})
    ai = r.get("insights", {}).get("auto_insights", [])
    return jsonify({
        "records":   s.get("total_records", 0),
        "anomalies": ad.get("total", 0),
        "insights":  len(ai),
        "reports":   len(_all_reports(email)),
    })


@app.get("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "time":   datetime.now(timezone.utc).isoformat(),
    })

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
