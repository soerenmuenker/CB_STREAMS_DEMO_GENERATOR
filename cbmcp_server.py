#!/usr/bin/env python3
"""
CB Demo Generator — MCP bridge (no OpenAI key needed)

Lets an MCP client (Claude Code, Claude Desktop, VS Code Copilot agent mode)
act as the "AI" of the generator: the client's own model fetches the
generation prompt, writes the JSON demo plan, and submits it to the local
Flask app. The browser wizard (AI source = "AI assistant (MCP)") picks the
plan up and does all Codebeamer work exactly as before.

Requires: Python 3.10+, `pip install mcp requests`, and server.py running.
Run:      python cbmcp_server.py      (stdio transport — launched by the client)
Env:      CB_DEMO_URL  (default http://127.0.0.1:${PORT:-5000})
"""

import json
import logging
import os
import sys

import requests
from mcp.server.fastmcp import FastMCP

# stdout carries the JSON-RPC stream — log to stderr only.
logging.basicConfig(stream=sys.stderr, level=logging.INFO, format="%(asctime)s cbmcp | %(message)s")
log = logging.getLogger("cbmcp")

HERE = os.path.dirname(os.path.abspath(__file__))
APP_URL = os.environ.get("CB_DEMO_URL", f"http://127.0.0.1:{os.environ.get('PORT', '5000')}").rstrip("/")

mcp = FastMCP("cb-demo")


def _app_down(e: Exception) -> str:
    return (f"Could not reach the CB Demo Generator at {APP_URL} ({e}). "
            "Start it with `python server.py` in the repo folder, then try again.")


@mcp.tool()
def list_domain_templates() -> list[dict]:
    """List the preset demo domains (id, label, domain, industry). Use the exact
    `domain` and `industry` strings from a template when the user picks a preset."""
    with open(os.path.join(HERE, "prompts", "templates.json"), encoding="utf-8") as f:
        return json.load(f)


@mcp.tool()
def get_plan_prompt(domain: str, industry: str) -> str:
    """Get the instructions for generating a Codebeamer demo plan for a domain.

    Follow the returned instructions yourself: produce ONE raw JSON object that
    matches the structure and STRICT QUANTITIES exactly (6 library projects,
    2 PL projects, 3 release projects; every project has 3-5 parameters and
    all quantitative values are ${PARAM_ID} references, never literal; PL/release
    projects carry 5 customer requirements (release ones refine a PL one);
    library projects carry 5 system requirements (derived_from customer reqs,
    depends_on other components), 4 software + 4 hardware requirements
    (derived_from 1-2 system reqs, SW uses_hardware), sw/hw test cases;
    3 library / 2 product-line / 3 transform / 3 release streams). Then call
    `submit_plan` with that JSON and the same domain and industry.
    """
    try:
        r = requests.get(f"{APP_URL}/api/prompt", params={"domain": domain, "industry": industry}, timeout=10)
        r.raise_for_status()
    except requests.RequestException as e:
        return _app_down(e)
    p = r.json()
    return f"SYSTEM INSTRUCTIONS:\n{p['system']}\n\nTASK:\n{p['user']}"


@mcp.tool()
def submit_plan(domain: str, industry: str, plan_json: str = "", plan_path: str = "") -> dict:
    """Send a generated demo plan to the CB Demo Generator's browser wizard.

    Pass the plan either inline as `plan_json` (a JSON string) or, for large
    plans, write it to a file and pass its absolute path as `plan_path`.
    The response lists warnings (wrong counts, bad keys, unknown references).
    If there are warnings, fix the plan and submit again; a later submission
    replaces the earlier one. Nothing is written to Codebeamer by this tool.
    """
    if plan_path:
        try:
            with open(plan_path, encoding="utf-8") as f:
                plan_json = f.read()
        except OSError as e:
            return {"accepted": False, "errors": [f"Could not read plan_path: {e}"]}
    if not plan_json.strip():
        return {"accepted": False, "errors": ["Provide plan_json or plan_path"]}
    try:
        r = requests.post(f"{APP_URL}/api/plan/inbox", timeout=15, json={
            "plan": plan_json, "domain": domain, "industry": industry, "source": "mcp",
        })
    except requests.RequestException as e:
        return {"accepted": False, "errors": [_app_down(e)]}
    try:
        result = r.json()
    except ValueError:
        return {"accepted": False, "errors": [f"Unexpected response {r.status_code}: {r.text[:300]}"]}
    if result.get("accepted"):
        result["next_step"] = (f"Tell the user to open {APP_URL}, select the domain '{domain}', "
                               "choose AI source 'AI assistant (MCP)' and click 'Load plan'.")
        log.info(f"plan submitted for '{domain}' with {len(result.get('warnings', []))} warning(s)")
    return result


@mcp.prompt()
def build_cb_demo(domain: str, industry: str = "") -> str:
    """Generate a Codebeamer demo plan for a domain and hand it to the browser wizard."""
    return f"""Create a Codebeamer demo plan for the domain "{domain}" (industry: "{industry or 'infer a fitting one'}").

1. If the domain matches a preset from `list_domain_templates`, use that template's exact domain and industry strings.
2. Call `get_plan_prompt` with the domain and industry and follow its instructions exactly.
3. Produce the full JSON plan. If your client can write files, write it to a .json file and use `plan_path`; otherwise pass it as `plan_json`.
4. Call `submit_plan`. If it returns errors or warnings, fix the plan and submit again until it is clean (minor warnings are acceptable if a fix isn't possible).
5. Tell the user to open the wizard, choose "AI assistant (MCP)" and click "Load plan". Codebeamer writes happen in the browser, not here."""


if __name__ == "__main__":
    log.info(f"starting (app at {APP_URL})")
    mcp.run()
