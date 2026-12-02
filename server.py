#!/usr/bin/env python3
"""
CB Demo Generator — Local Server
Flask backend that proxies OpenAI + Codebeamer API calls (solves CORS).
Reads credentials from environment variables.

Usage:
  set CB_URL=https://pp-260127042638.portal.ptc.io:9443
  set CB_USER=admin
  set CB_PASS=yourpassword
  set OPENAI_API_KEY=sk-...
  pip install flask requests --break-system-packages
  python server.py
"""

import os, json, re, sys, logging, threading
from datetime import datetime
from flask import Flask, request, jsonify, send_from_directory, Response
import requests
from requests.auth import HTTPBasicAuth


# ── .env loader ──────────────────────────────────────────────────────────────
# Load key=value pairs from a sibling .env file into os.environ, BEFORE the
# config lambdas read them. Shell env vars take precedence — values already
# set are not overridden, so a developer can `set CB_URL=...` for a one-off
# session without editing the file.
def _load_env_file():
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if not os.path.isfile(env_path):
        return
    try:
        with open(env_path, encoding="utf-8") as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                if k and k not in os.environ:
                    os.environ[k] = v
    except OSError:
        pass  # silent — server starts without .env if it can't be read


_load_env_file()


app = Flask(__name__, static_folder=".", static_url_path="")

# ── Logging setup ───────────────────────────────────────────────────────────
LOG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")
os.makedirs(LOG_DIR, exist_ok=True)

# Start with a server-start log
_current_log_file = None
_current_file_handler = None

logger = logging.getLogger("cb_demo")
logger.setLevel(logging.DEBUG)

# Console handler — always active
console_handler = logging.StreamHandler(sys.stdout)
console_handler.setLevel(logging.INFO)
console_handler.setFormatter(logging.Formatter("%(asctime)s | %(message)s", datefmt="%H:%M:%S"))
logger.addHandler(console_handler)

LOG_FORMAT = logging.Formatter("%(asctime)s | %(message)s", datefmt="%Y-%m-%d %H:%M:%S")

def _rotate_log_file(session_label="server"):
    """Create a new timestamped log file and switch the file handler to it."""
    global _current_log_file, _current_file_handler

    # Close previous handler
    if _current_file_handler:
        logger.removeHandler(_current_file_handler)
        _current_file_handler.close()

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"cb_demo_{session_label}_{timestamp}.log"
    filepath = os.path.join(LOG_DIR, filename)

    _current_file_handler = logging.FileHandler(filepath, mode="w", encoding="utf-8")
    _current_file_handler.setLevel(logging.DEBUG)
    _current_file_handler.setFormatter(LOG_FORMAT)
    logger.addHandler(_current_file_handler)
    _current_log_file = filepath

    logger.info(f"Log session started: {filename}")
    return filename

# Create initial log on server start
_rotate_log_file("startup")

def log_request(api_type, method, url, body=None):
    """Log outgoing request to CB/OpenAI."""
    msg = f">>> {api_type} {method} {url}"
    logger.info(msg)
    if _current_file_handler:
        _current_file_handler.flush()
    if body:
        try:
            logger.debug(f"    REQUEST BODY: {json.dumps(body, indent=2)}")
        except:
            logger.debug(f"    REQUEST BODY: {body}")
        if _current_file_handler:
            _current_file_handler.flush()

def log_response(api_type, method, url, status, body_text=""):
    """Log incoming response from CB/OpenAI."""
    logger.info(f"<<< {api_type} {method} {url} => {status}")
    if body_text:
        # OpenAI responses can be 30-50KB; CB responses are smaller.
        # Cap at 60KB so we capture full responses for diagnostics without bloating logs.
        cap = 60000
        truncated = body_text[:cap] + (f"... (truncated, full {len(body_text)} bytes)" if len(body_text) > cap else "")
        logger.debug(f"    RESPONSE BODY: {truncated}")
    if _current_file_handler:
        _current_file_handler.flush()

# ── Config from env ──────────────────────────────────────────────────────────
CB_URL       = lambda: os.environ.get("CB_URL", "").rstrip("/")
CB_USER      = lambda: os.environ.get("CB_USER", "")
CB_PASS      = lambda: os.environ.get("CB_PASS", "")
OPENAI_KEY   = lambda: os.environ.get("OPENAI_API_KEY", "")
CB_VERIFY    = lambda: os.environ.get("CB_VERIFY_SSL", "false").lower() in ("true", "1", "yes")


def _cb_creds_from_request():
    """Resolve (base, user, pwd) for the current request.

    Per-request override headers (X-CB-Url / X-CB-User / X-CB-Pass) take
    precedence when non-empty; otherwise we fall back to the env-driven
    helpers. The override URL is sanitised the same way the env value is
    (trailing slash stripped, http(s):// scheme required). When any header
    is in play we emit a single masked log line — silent otherwise.

    No SSRF host-allowlist exists today; we intentionally do not introduce
    one here to match the current security posture (localhost-bound demo).
    """
    hdr_url  = (request.headers.get("X-CB-Url")  or "").strip()
    hdr_user = (request.headers.get("X-CB-User") or "").strip()
    hdr_pass = (request.headers.get("X-CB-Pass") or "")  # don't strip — passwords can have edge whitespace

    base = CB_URL()
    user = CB_USER()
    pwd  = CB_PASS()
    overridden = False

    if hdr_url:
        candidate = hdr_url.rstrip("/")
        if candidate.startswith(("http://", "https://")):
            base = candidate
            overridden = True
        else:
            logger.warning(f"[cb-creds] ignoring X-CB-Url (bad scheme): {candidate[:80]}")
    if hdr_user:
        user = hdr_user
        overridden = True
    if hdr_pass:
        pwd = hdr_pass
        overridden = True

    if overridden:
        try:
            host = base.split("://", 1)[1].split("/", 1)[0] if "://" in base else base
        except Exception:
            host = base
        logger.info(f"[cb-creds] override base={host} user={user} pass=***")

    return base, user, pwd

# ── Allowed OpenAI models and limits ─────────────────────────────────────────
ALLOWED_MODELS = {"gpt-4o", "gpt-4o-mini", "gpt-4-turbo"}
MAX_TOKENS_LIMIT = 16384

# ── Path allowlists for CB proxy (SSRF protection) ──────────────────────────
# Only these path patterns are forwarded to the CB instance
CB_V3_ALLOWED = [
    re.compile(r"^projects/category$"),
    re.compile(r"^projects/\d+/trackers$"),
    re.compile(r"^trackers/\d+/items$"),
    re.compile(r"^trackers/\d+/schema$"),
    re.compile(r"^trackers/\d+$"),
    re.compile(r"^trackers/types$"),
    re.compile(r"^tracker/\d+/configuration$"),
    re.compile(r"^tracker/configuration$"),
    re.compile(r"^associations$"),
    re.compile(r"^associations/types$"),
    re.compile(r"^items/\d+$"),
    re.compile(r"^items/\d+/fields$"),
    re.compile(r"^streams/initial$"),
    re.compile(r"^streams/stream$"),
    re.compile(r"^streams/\d+$"),
    re.compile(r"^streams/\d+/projects$"),
    re.compile(r"^streams/\d+/descendants$"),
]

CB_V1_ALLOWED = [
    re.compile(r"^project$"),
    re.compile(r"^project/\d+$"),
    re.compile(r"^project/category$"),
    re.compile(r"^project/category/\d+$"),
    re.compile(r"^projects/page/\d+$"),
]


def _is_path_allowed(path, allowlist):
    """Check if the requested path matches any allowed pattern."""
    clean = path.strip("/")
    return any(pattern.match(clean) for pattern in allowlist)


# ── Serve frontend ───────────────────────────────────────────────────────────
@app.route("/")
def index():
    return send_from_directory(".", "cb_demo.html")


# ── Config endpoint (tells frontend what's configured) ───────────────────────
@app.route("/api/config")
def config():
    return jsonify({
        "cbUrl": CB_URL(),
        "cbUser": CB_USER(),
        "hasOpenaiKey": bool(OPENAI_KEY()),
        "hasCbPass": bool(CB_PASS()),
        "hasPendingPlan": _plan_inbox is not None,
    })


# ── Generation prompt (single source of truth for OpenAI, MCP and paste mode) ─
PROMPT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "prompts")
SYSTEM_PROMPT = "You are a world-class ALM architect. Return ONLY raw valid JSON. No markdown, no code fences, no preamble."


def build_plan_prompt(domain, industry):
    """Render prompts/project_plan.md. Uses str.replace (not .format) because
    the template contains literal JSON braces."""
    with open(os.path.join(PROMPT_DIR, "project_plan.md"), encoding="utf-8") as f:
        text = f.read().rstrip("\n")
    return text.replace("{domain}", domain).replace("{industry}", industry)


@app.route("/api/prompt")
def get_prompt():
    domain = (request.args.get("domain") or "").strip()
    industry = (request.args.get("industry") or "").strip()
    if not domain:
        return jsonify({"error": "domain is required"}), 400
    return jsonify({"system": SYSTEM_PROMPT, "user": build_plan_prompt(domain, industry)})


# ── Plan inbox — lets an MCP client (Claude, Copilot) hand a plan to the UI ──
# Single in-memory slot; the browser polls it and loads the plan into the
# wizard exactly as if OpenAI had returned it. Localhost-only like the rest.
_plan_inbox = None
_plan_inbox_lock = threading.Lock()

PLAN_EXPECTED = {
    "projects": 6, "pl_projects": 2, "release_projects": 3,
    "library_streams": 3, "product_line_streams": 2, "release_streams": 3,
}


_PARAM_REF = re.compile(r"\$\{([A-Za-z0-9_]+)\}")
# Number + unit left literally in a title (standard designations like
# "IEC 60601-2-44" don't match because no unit follows).
_HARD_VALUE = re.compile(
    r"(?:^|[\s(=<>~/:,\-])\d+(?:[.,]\d+)?\s?"
    r"(?:ms|us|ns|min|h|s|mm|cm|m|um|nm|kg|g|Nm|N|kW|mW|W|kV|mV|V|mA|A|kHz|MHz|GHz|Hz|mT|T|dB|°C|°|deg|K|%|"
    r"bpm|mmHg|mGy|cGy|Gy|rpm|fps|MB|GB|ppm|keV|MeV|kVp|mAs|ml|L)(?![A-Za-z0-9])"
)


def _ids(items):
    return {str(x.get("id") or x.get("req_id")) for x in items if x.get("id") or x.get("req_id")}


def _check_traceability(plan):
    """Warnings for the requirement network and parameters. The UI normalizer
    repairs all of these, so they are never errors."""
    w = []
    tiers = [(t, p) for t in ("projects", "pl_projects", "release_projects") for p in plan.get(t) or []]
    cust_ids = set().union(*[_ids(p.get("requirements") or []) for t, p in tiers if t != "projects"] or [set()])
    pl_cust = set().union(*[_ids(p.get("requirements") or []) for p in plan.get("pl_projects") or []] or [set()])
    sys_by_proj = {p.get("project_key"): _ids(p.get("requirements") or []) for p in plan.get("projects") or []}
    params = {str(x.get("id")).upper() for _, p in tiers for x in p.get("parameters") or [] if x.get("id")}
    hard, undefined = 0, set()

    def bad_refs(name, field, refs, allowed):
        bad = sorted({str(x) for x in refs if str(x) not in allowed})
        if bad and allowed:
            w.append(f"'{name}': {field} references unknown ids: {', '.join(bad)}")

    for tier, p in tiers:
        name = p.get("project_name", p.get("project_key", "?"))
        reqs = p.get("requirements") or []
        items = list(reqs)
        if not p.get("parameters"):
            w.append(f"'{name}': no parameters defined")
        if tier == "release_projects":
            bad_refs(name, "refines", [x for r in reqs for x in r.get("refines") or []], pl_cust)
        if tier == "projects":
            own = sys_by_proj.get(p.get("project_key"), set())
            foreign = set().union(*[v for k, v in sys_by_proj.items() if k != p.get("project_key")] or [set()])
            # Legacy shape: nested "software"/"hardware" child per system req
            sw = p.get("software_requirements") or [r["software"] for r in reqs if isinstance(r.get("software"), dict)]
            hw = p.get("hardware_requirements") or [r["hardware"] for r in reqs if isinstance(r.get("hardware"), dict)]
            items += sw + hw
            if not sw or not hw:
                w.append(f"'{name}': {len(sw)} software / {len(hw)} hardware requirements (missing ones will be synthesized)")
            bad_refs(name, "derived_from", [x for r in reqs for x in r.get("derived_from") or []], cust_ids)
            bad_refs(name, "depends_on", [x for r in reqs for x in r.get("depends_on") or []], foreign)
            bad_refs(name, "SW/HW derived_from", [x for r in sw + hw for x in r.get("derived_from") or []], own)
            bad_refs(name, "uses_hardware", [x for r in sw for x in r.get("uses_hardware") or []], _ids(hw))
            if reqs and not any(r.get("derived_from") for r in reqs):
                w.append(f"'{name}': no derived_from links to customer requirements (will be linked automatically)")
            if reqs and not any(r.get("depends_on") for r in reqs):
                w.append(f"'{name}': no depends_on link to another component (one will be added)")
        tcs = [tc for r in reqs for tc in r.get("test_cases") or []] + [x for x in (p.get("sw_test_case"), p.get("hw_test_case")) if x]
        for text in [str(i.get("title", "")) for i in items] + [str(tc.get("expected_result", "")) for tc in tcs]:
            hard += len(_HARD_VALUE.findall(text))
            undefined |= {m.upper() for m in _PARAM_REF.findall(text)} - params
    if hard:
        w.append(f"{hard} literal value(s) with units in titles/expected results (will be moved into parameters)")
    if undefined:
        w.append(f"Undefined parameter references: {', '.join(sorted(undefined))} (stub parameters will be created)")
    return w


def _check_plan(raw):
    """Light structural check. Returns (errors, warnings). Errors = unusable."""
    try:
        plan = json.loads(raw)
    except ValueError as e:
        return [f"Not valid JSON: {e}"], []
    if not isinstance(plan, dict):
        return ["Top-level JSON value must be an object"], []
    errors, warnings = [], []
    if not plan.get("projects"):
        errors.append("'projects' is missing or empty")
    for key, n in PLAN_EXPECTED.items():
        got = plan.get(key)
        if not isinstance(got, list):
            warnings.append(f"'{key}' missing (expected {n} entries)")
        elif len(got) != n:
            warnings.append(f"'{key}' has {len(got)} entries (expected {n})")
    keys = []
    for tier in ("projects", "pl_projects", "release_projects"):
        for p in plan.get(tier) or []:
            k = str(p.get("project_key", ""))
            keys.append(k)
            if not re.fullmatch(r"[A-Za-z0-9_]{1,8}", k):
                warnings.append(f"project_key '{k}' ({p.get('project_name', '?')}) must be 1-8 alphanumeric/underscore chars")
            reqs = p.get("requirements") or []
            if len(reqs) != 5:
                warnings.append(f"'{p.get('project_name', k)}' has {len(reqs)} requirements (expected 5)")
    warnings.extend(_check_traceability(plan))
    dups = sorted({k for k in keys if keys.count(k) > 1})
    if dups:
        warnings.append(f"Duplicate project_key values: {', '.join(dups)}")
    known = set(keys)
    for tier in ("library_streams", "product_line_streams", "release_streams"):
        for st in plan.get(tier) or []:
            unknown = [k for k in (st.get("project_keys") or []) if k not in known]
            if unknown:
                warnings.append(f"Stream '{st.get('stream_key')}' references unknown project_keys: {', '.join(unknown)}")
    return errors, warnings


@app.route("/api/plan/inbox", methods=["GET", "POST", "DELETE"])
def plan_inbox():
    global _plan_inbox
    if request.method == "GET":
        with _plan_inbox_lock:
            if _plan_inbox is None:
                return ("", 204)
            return jsonify(_plan_inbox)
    if request.method == "DELETE":
        with _plan_inbox_lock:
            _plan_inbox = None
        return jsonify({"cleared": True})

    payload = request.get_json(silent=True) or {}
    plan = payload.get("plan")
    raw = plan if isinstance(plan, str) else json.dumps(plan) if plan is not None else ""
    if not raw.strip():
        return jsonify({"error": "plan is required"}), 400
    errors, warnings = _check_plan(raw)
    if errors:
        return jsonify({"accepted": False, "errors": errors, "warnings": warnings}), 422
    entry = {
        "raw": raw,
        "domain": (payload.get("domain") or "").strip(),
        "industry": (payload.get("industry") or "").strip(),
        "source": (payload.get("source") or "mcp").strip()[:40],
        "receivedAt": datetime.now().isoformat(timespec="seconds"),
        "warnings": warnings,
    }
    with _plan_inbox_lock:
        _plan_inbox = entry
    logger.info(f"PLAN-INBOX received from {entry['source']} domain='{entry['domain']}' "
                f"({len(raw)} bytes, {len(warnings)} warning(s))")
    return jsonify({"accepted": True, "warnings": warnings, "bytes": len(raw)})


# ── Log session management ──────────────────────────────────────────────────
@app.route("/api/log/new-session", methods=["POST"])
def new_log_session():
    """Start a new log file. Called by frontend on each Generate click."""
    payload = request.get_json(silent=True) or {}
    label = re.sub(r"[^a-zA-Z0-9_-]", "_", payload.get("label", "session"))[:50]
    filename = _rotate_log_file(label)
    logger.info(f"Domain: {payload.get('domain', 'N/A')}")
    logger.info(f"Mode: {payload.get('mode', 'N/A')}")
    logger.info(f"CB_URL: {CB_URL() or '(NOT SET)'}")
    logger.info(f"CB_USER: {CB_USER() or '(NOT SET)'}")
    return jsonify({"logFile": filename, "logDir": LOG_DIR})


# ── OpenAI proxy ─────────────────────────────────────────────────────────────
@app.route("/api/openai/generate", methods=["POST"])
def openai_generate():
    # Prefer user-supplied key from request header (X-OpenAI-Key) over env var.
    # This lets a consultant paste a personal key in the UI without restarting
    # the server. Header form keeps the key out of request bodies and CB logs.
    user_key = (request.headers.get("X-OpenAI-Key") or "").strip()
    key = user_key or OPENAI_KEY()
    if not key:
        return jsonify({"error": "OPENAI_API_KEY not set (no env var and no key supplied in UI)"}), 400

    payload = request.get_json(silent=True)
    if not payload or not isinstance(payload, dict):
        return jsonify({"error": "Invalid JSON payload"}), 400

    # Enforce model allowlist and token limits
    model = payload.get("model", "gpt-4o")
    if model not in ALLOWED_MODELS:
        return jsonify({"error": f"Model '{model}' not allowed. Use one of: {', '.join(sorted(ALLOWED_MODELS))}"}), 400

    max_tokens = min(int(payload.get("max_tokens", 8192)), MAX_TOKENS_LIMIT)

    safe_payload = {
        "model": model,
        "temperature": float(payload.get("temperature", 0.3)),
        "max_tokens": max_tokens,
        "messages": payload.get("messages", []),
    }

    try:
        openai_url = "https://api.openai.com/v1/chat/completions"
        log_request("OPENAI", "POST", openai_url, {"model": model, "max_tokens": max_tokens, "messages": f"[{len(safe_payload['messages'])} messages]"})
        resp = requests.post(
            openai_url,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {key}",
            },
            json=safe_payload,
            timeout=120,
        )
        log_response("OPENAI", "POST", openai_url, resp.status_code, resp.text)
        return Response(resp.content, status=resp.status_code,
                        content_type=resp.headers.get("Content-Type", "application/json"))
    except requests.RequestException as e:
        logger.error(f"OPENAI ERROR: {e}")
        return jsonify({"error": str(e)}), 502


# ── CB /api/ proxy (non-versioned endpoints like /projects/category) ────────
@app.route("/api/cb/api/<path:path>", methods=["GET", "POST", "PUT", "DELETE"])
def cb_api_proxy(path):
    base, user, pwd = _cb_creds_from_request()
    if not base:
        return jsonify({"error": "CB_URL not set"}), 400

    # Only allow specific paths
    if path.strip("/") not in ("projects/category",):
        return jsonify({"error": f"Path not allowed: {path}"}), 403

    url = f"{base}/cb/api/{path}"
    auth = HTTPBasicAuth(user, pwd)
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    verify = CB_VERIFY()

    try:
        body = request.get_json(silent=True) if request.method in ("POST", "PUT") else None
        log_request("CB-API", request.method, url, body)
        r = requests.request(
            method=request.method,
            url=url,
            auth=auth,
            headers=headers,
            json=body,
            timeout=30,
            verify=verify,
        )
        log_response("CB-API", request.method, url, r.status_code, r.text)
        return Response(r.content, status=r.status_code,
                        content_type=r.headers.get("Content-Type", "application/json"))
    except requests.RequestException as e:
        logger.error(f"CB-API ERROR: {e}")
        return jsonify({"error": str(e)}), 502


# ── CB v3 API proxy ──────────────────────────────────────────────────────────
@app.route("/api/cb/v3/<path:path>", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
def cb_v3_proxy(path):
    base, user, pwd = _cb_creds_from_request()
    if not base:
        return jsonify({"error": "CB_URL not set"}), 400

    if not _is_path_allowed(path, CB_V3_ALLOWED):
        return jsonify({"error": f"Path not allowed: {path}"}), 403

    url = f"{base}/cb/api/v3/{path}"
    auth = HTTPBasicAuth(user, pwd)
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    verify = CB_VERIFY()

    try:
        body = request.get_json(silent=True) if request.method in ("POST", "PUT", "PATCH") else None
        log_request("CB-V3", request.method, url, body)
        r = requests.request(
            method=request.method,
            url=url,
            auth=auth,
            headers=headers,
            json=body,
            timeout=30,
            verify=verify,
        )
        log_response("CB-V3", request.method, url, r.status_code, r.text)
        return Response(r.content, status=r.status_code,
                        content_type=r.headers.get("Content-Type", "application/json"))
    except requests.RequestException as e:
        logger.error(f"CB-V3 ERROR: {e}")
        return jsonify({"error": str(e)}), 502


# ── Cleanup endpoint — list / delete demo projects in a category ─────────────
@app.route("/api/cleanup/projects", methods=["POST"])
def cleanup_projects():
    """List and optionally delete all projects in a given category.

    Body: {"category": "<name>", "dry_run": true/false}
    Response: {"category": "...", "dry_run": ..., "projects": [{id, name, deleted, error}]}

    Always lists first. Only deletes if dry_run is explicitly false.
    Per-project failures are captured in the response, not raised.
    """
    base, user, pwd = _cb_creds_from_request()
    if not base:
        return jsonify({"error": "CB_URL not set"}), 400

    payload = request.get_json(silent=True) or {}
    category = (payload.get("category") or "").strip()
    dry_run = payload.get("dry_run", True)
    if not category:
        return jsonify({"error": "category is required"}), 400

    auth = HTTPBasicAuth(user, pwd)
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    verify = CB_VERIFY()

    # 1. Fetch ALL projects, then filter case-insensitively in Python.
    #    The CB v1 endpoint with ?category= is case-sensitive on string match,
    #    which previously caused empty results when the wizard's domain string
    #    drifted from CB's actual category casing (e.g. "TVS Motor Bikes" vs
    #    CB's "TVS Motor bikes"). Pulling everything and matching here is more
    #    forgiving and the project count is small enough that latency is fine.
    list_url = f"{base}/cb/rest/projects/page/1"
    try:
        log_request("CB-V1", "GET", f"{list_url}?pagesize=500")
        r = requests.get(
            list_url,
            auth=auth,
            headers=headers,
            params={"pagesize": 500},
            timeout=30,
            verify=verify,
        )
        log_response("CB-V1", "GET", list_url, r.status_code, r.text)
        r.raise_for_status()
        listing = r.json()
    except requests.RequestException as e:
        logger.error(f"CLEANUP list failed: {e}")
        return jsonify({"error": f"Failed to list projects: {e}"}), 502

    raw_projects = listing.get("projects") if isinstance(listing, dict) else listing
    raw_projects = raw_projects or []
    targets = []
    cat_lower = category.lower()
    for p in raw_projects:
        proj_cat = (p.get("category") or "").strip().lower()
        if proj_cat != cat_lower:
            continue
        pid = p.get("id")
        if not pid and p.get("uri"):
            try:
                pid = int(str(p["uri"]).rstrip("/").rsplit("/", 1)[-1])
            except (ValueError, AttributeError):
                pid = None
        if pid:
            targets.append({"id": pid, "name": p.get("name", "")})

    logger.info(f"CLEANUP category='{category}' (case-insensitive) found {len(targets)} project(s) of {len(raw_projects)} scanned, dry_run={dry_run}")

    # 2. Dry-run — return the list and stop
    if dry_run:
        return jsonify({
            "category": category,
            "dry_run": True,
            "count": len(targets),
            "projects": targets,
        })

    # 3. Live — delete each project, capture per-item failures
    results = []
    for t in targets:
        del_url = f"{base}/cb/rest/project/{t['id']}"
        try:
            log_request("CB-V1", "DELETE", del_url)
            dr = requests.delete(del_url, auth=auth, headers=headers, timeout=30, verify=verify)
            log_response("CB-V1", "DELETE", del_url, dr.status_code, dr.text)
            results.append({
                "id": t["id"],
                "name": t["name"],
                "deleted": 200 <= dr.status_code < 300,
                "status": dr.status_code,
                "error": None if dr.ok else dr.text[:500],
            })
        except requests.RequestException as e:
            logger.error(f"CLEANUP delete {t['id']} failed: {e}")
            results.append({"id": t["id"], "name": t["name"], "deleted": False, "error": str(e)})

    return jsonify({
        "category": category,
        "dry_run": False,
        "count": len(results),
        "projects": results,
    })


# ── List streams — read-only helper for residue cleanup ─────────────────────
@app.route("/api/cleanup/streams", methods=["GET"])
def cleanup_list_streams():
    """List streams in the CB instance, optionally filtered by name prefix.

    Query params:
      prefix - optional, filter streams whose name starts with "[<prefix>]"
               (matches the session-prefix convention emitted by the wizard)

    Read-only. CB v3 does not expose stream deletion, so this endpoint
    helps the consultant identify residue across runs for manual hide/cleanup.

    Response: {"count": N, "streams": [{id, name, sourceStreamId, color}]}
    """
    base, user, pwd = _cb_creds_from_request()
    if not base:
        return jsonify({"error": "CB_URL not set"}), 400

    prefix = (request.args.get("prefix") or "").strip()
    auth = HTTPBasicAuth(user, pwd)
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    verify = CB_VERIFY()

    # 1. Find the initial stream
    init_url = f"{base}/cb/api/v3/streams/initial"
    try:
        log_request("CB-V3", "GET", init_url)
        ir = requests.get(init_url, auth=auth, headers=headers, timeout=30, verify=verify)
        log_response("CB-V3", "GET", init_url, ir.status_code, ir.text)
        ir.raise_for_status()
        init_data = ir.json()
        init_id = init_data if isinstance(init_data, int) else (init_data.get("id") or init_data.get("streamId"))
        if not init_id:
            return jsonify({"error": "Could not resolve initial stream id"}), 502
    except requests.RequestException as e:
        logger.error(f"LIST-STREAMS init lookup failed: {e}")
        return jsonify({"error": str(e)}), 502

    # 2. Walk descendants of initial
    desc_url = f"{base}/cb/api/v3/streams/{init_id}/descendants"
    try:
        log_request("CB-V3", "GET", desc_url)
        dr = requests.get(desc_url, auth=auth, headers=headers, timeout=30, verify=verify)
        log_response("CB-V3", "GET", desc_url, dr.status_code, dr.text)
        dr.raise_for_status()
        body = dr.json()
    except requests.RequestException as e:
        logger.error(f"LIST-STREAMS descendants failed: {e}")
        return jsonify({"error": str(e)}), 502

    raw = body.get("descendants") if isinstance(body, dict) else body
    raw = raw or []
    streams = []
    pfx_match = f"[{prefix}]" if prefix else None
    for s in raw:
        name = s.get("name", "")
        if pfx_match and not name.startswith(pfx_match):
            continue
        streams.append({
            "id": s.get("id"),
            "name": name,
            "sourceStreamId": s.get("sourceStreamId"),
            "color": s.get("color"),
        })

    logger.info(f"LIST-STREAMS prefix='{prefix or '(none)'}' returned {len(streams)} of {len(raw)}")
    return jsonify({"count": len(streams), "totalScanned": len(raw), "prefix": prefix, "streams": streams})


# ── CB v1 REST API proxy ─────────────────────────────────────────────────────
@app.route("/api/cb/v1/<path:path>", methods=["GET", "POST", "PUT", "DELETE"])
def cb_v1_proxy(path):
    base, user, pwd = _cb_creds_from_request()
    if not base:
        return jsonify({"error": "CB_URL not set"}), 400

    if not _is_path_allowed(path, CB_V1_ALLOWED):
        return jsonify({"error": f"Path not allowed: {path}"}), 403

    url = f"{base}/cb/rest/{path}"
    auth = HTTPBasicAuth(user, pwd)
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    verify = CB_VERIFY()
    # Forward query parameters (e.g., ?pagesize=50&category=...)
    params = dict(request.args)

    try:
        body = request.get_json(silent=True) if request.method in ("POST", "PUT") else None
        log_request("CB-V1", request.method, url + (f"?{request.query_string.decode()}" if request.query_string else ""), body)
        r = requests.request(
            method=request.method,
            url=url,
            auth=auth,
            headers=headers,
            json=body,
            params=params,
            timeout=30,
            verify=verify,
        )
        log_response("CB-V1", request.method, url, r.status_code, r.text)
        return Response(r.content, status=r.status_code,
                        content_type=r.headers.get("Content-Type", "application/json"))
    except requests.RequestException as e:
        logger.error(f"CB-V1 ERROR: {e}")
        return jsonify({"error": str(e)}), 502


# ── Startup ──────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    # Suppress InsecureRequestWarning for self-signed CB certs
    if not CB_VERIFY():
        import urllib3
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    logger.info("=" * 60)
    logger.info(f"CB Demo Generator — Server starting")
    logger.info(f"Log dir: {LOG_DIR}")
    logger.info("=" * 60)

    port = int(os.environ.get("PORT", 5000))
    host = os.environ.get("HOST", "127.0.0.1")
    # Demo profile defaults to debug=False to avoid auto-reload mid-demo.
    # Set FLASK_DEBUG=true (or 1/yes) for local development.
    debug_mode = os.environ.get("FLASK_DEBUG", "false").lower() in ("true", "1", "yes")
    print(f"""
+--------------------------------------------------------------+
|  CB Demo Generator - Local Server                            |
+--------------------------------------------------------------+
|  Open: http://{host}:{port}                            |
+--------------------------------------------------------------+
|  CB_URL:         {CB_URL() or '(NOT SET)':42}|
|  CB_USER:        {CB_USER() or '(NOT SET)':42}|
|  CB_PASS:        {'set' if CB_PASS() else '(NOT SET)':42}|
|  OPENAI_KEY:     {'set' if OPENAI_KEY() else '(NOT SET)':42}|
|  CB_VERIFY_SSL:  {str(CB_VERIFY()):42}|
|  FLASK_DEBUG:    {str(debug_mode):42}|
|  LOG_DIR:        {LOG_DIR:42}|
+--------------------------------------------------------------+
""")
    if not CB_URL():
        print("  WARNING: CB_URL not set. Set it before using the app.")
    if not OPENAI_KEY():
        print("  NOTE: OPENAI_API_KEY not set. Use 'AI assistant (MCP)' or 'Paste JSON'")
        print("        as the AI source in the wizard (see README: MCP mode).")
    if debug_mode:
        print("  WARNING: FLASK_DEBUG=true — auto-reload is on. Disable for customer demos.")

    app.run(host=host, port=port, debug=debug_mode)
