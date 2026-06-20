#!/usr/bin/env python3
"""
╔══⟨ 🌐 ⟩══════════════════════════════════════════════╗
     WBOT — Dashboard v4.0  ·  CYBER EDITION
     • Comptes utilisateurs (login / register)
     • Limite de pairings : 2 (normaux) / illimité (admin)
     • Admin password : admin0769
     • Flocons de neige interactifs

     pip install flask
     python flask_dashboard.py
     → http://localhost:8502
╚══⟨ 🌐 ⟩══════════════════════════════════════════════╝
"""

from flask import (
    Flask, render_template, send_file, jsonify, redirect, url_for,
    request, make_response, session, abort
)
from pathlib import Path
from datetime import datetime
import json
import subprocess
import os
import time
import threading
import shutil
import signal
import hashlib
import secrets
import re
import functools

# ══════════════════════════════════════════════════════════════
#  CONFIG
# ══════════════════════════════════════════════════════════════

APP_DIR  = Path(__file__).parent
SESSIONS_DIR = APP_DIR / "SESSIONS"
LOGS_DIR = APP_DIR / "logs"
DATA_DIR = APP_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
LOGS_DIR.mkdir(parents=True, exist_ok=True)

ACCOUNTS_FILE      = DATA_DIR / "data_accounts.json"
SESSION_OWNERS_FILE = DATA_DIR / "data_session_owners.json"
ADMIN_PWD_PLAIN    = "admin0769"   # mot de passe admin
ADMIN_USERNAME     = "admin"
DEFAULT_PAIRING_LIMIT = 2
ADMIN_PAIRING_LIMIT   = 9999  # quasi-illimité

app = Flask(__name__, template_folder=str(APP_DIR / "templates"))
app.secret_key = secrets.token_hex(32)
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    PERMANENT_SESSION_LIFETIME=60 * 60 * 24 * 7,  # 7 jours
)

DATA_FILES = {
    "ban"    : "data/data_ban.json",
    "history": "data/data_history.json",
    "mod"    : "data/data_mod.json",
    "notes"  : "data/data_notes.json",
    "riddle" : "data/data_riddle.json",
    "rules"  : "data/data_rules.json",
    "trivia" : "data/data_trivia.json",
    "users"  : "data/data_users.json",
}

# Crée les fichiers de données s'ils n'existent pas
for p in DATA_FILES.values():
    fp = APP_DIR / p
    if not fp.exists():
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_text("{}", encoding="utf-8")

# ══════════════════════════════════════════════════════════════
#  HELPERS
# ══════════════════════════════════════════════════════════════

def safe_id(sid: str) -> bool:
    return bool(sid) and sid.replace("-", "").replace("_", "").isalnum()

def load_json(path: Path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None

def save_json(path: Path, data):
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return True
    except Exception:
        return False

def no_cache(resp):
    resp.headers.update({
        "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
        "Pragma": "no-cache", "Expires": "0",
    })
    return resp

# ───────── Auth helpers ─────────

def hash_password(pwd: str, salt: str = None) -> str:
    if not salt:
        salt = secrets.token_hex(8)
    h = hashlib.pbkdf2_hmac(
        "sha256", pwd.encode("utf-8"), salt.encode("utf-8"), 120_000
    ).hex()
    return f"pbkdf2${salt}${h}"

def verify_password(pwd: str, stored: str) -> bool:
    try:
        algo, salt, h = stored.split("$", 2)
        if algo != "pbkdf2":
            return False
        candidate = hashlib.pbkdf2_hmac(
            "sha256", pwd.encode("utf-8"), salt.encode("utf-8"), 120_000
        ).hex()
        return secrets.compare_digest(candidate, h)
    except Exception:
        return False

def load_accounts() -> dict:
    """Charge les comptes (username -> dict)."""
    if not ACCOUNTS_FILE.exists():
        return {}
    try:
        return json.loads(ACCOUNTS_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}

def save_accounts(accounts: dict) -> bool:
    return save_json(ACCOUNTS_FILE, accounts)

def ensure_admin_account():
    """Crée le compte admin par défaut s'il n'existe pas."""
    accounts = load_accounts()
    if ADMIN_USERNAME not in accounts:
        accounts[ADMIN_USERNAME] = {
            "username"        : ADMIN_USERNAME,
            "password_hash"   : hash_password(ADMIN_PWD_PLAIN),
            "is_admin"        : True,
            "max_pairings"    : ADMIN_PAIRING_LIMIT,
            "pairings_count"  : 0,
            "created_at"      : datetime.now().isoformat(timespec="seconds"),
        }
        save_accounts(accounts)

def login_required(view):
    @functools.wraps(view)
    def wrapper(*args, **kwargs):
        if "user" not in session:
            if request.path.startswith("/api/") or request.is_json:
                return jsonify({"ok": False, "msg": "Non authentifié"}), 401
            return redirect(url_for("login_page"))
        return view(*args, **kwargs)
    return wrapper

def current_user():
    if "user" not in session:
        return None
    username = session["user"]
    accounts = load_accounts()
    return accounts.get(username)

def refresh_user_session():
    """Recharge les infos du user depuis le fichier (pour MAJ des pairings)."""
    user = current_user()
    if user:
        # On stocke juste le username, le reste sera rechargé à la demande
        session.permanent = True

# ───────── Session-owner helpers ─────────

def load_session_owners() -> dict:
    """Charge le mapping session_id -> owner_username."""
    if not SESSION_OWNERS_FILE.exists():
        return {}
    try:
        return json.loads(SESSION_OWNERS_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}

def save_session_owners(owners: dict) -> bool:
    return save_json(SESSION_OWNERS_FILE, owners)

def claim_session(session_id: str, username: str):
    """Associe une session à un propriétaire."""
    owners = load_session_owners()
    if session_id not in owners:
        owners[session_id] = username
        save_session_owners(owners)

def release_session(session_id: str):
    """Dissocie une session de son propriétaire."""
    owners = load_session_owners()
    if session_id in owners:
        del owners[session_id]
        save_session_owners(owners)

def get_sessions_for_user(username: str, is_admin: bool) -> list:
    """Retourne les sessions visibles pour l'utilisateur."""
    owners = load_session_owners()
    all_ids = get_all_session_names()
    result = []
    for sid in all_ids:
        owner = owners.get(sid)
        # Admin: voit tout. User: voit ses sessions + sessions sans propriétaire (legacy → admin)
        if is_admin or owner == username:
            result.append(sid)
    return sorted(result)

def assign_legacy_sessions_to_admin():
    """Assigne les sessions existantes sans propriétaire à l'admin."""
    owners = load_session_owners()
    all_ids = get_all_session_names()
    changed = False
    for sid in all_ids:
        if sid not in owners:
            owners[sid] = ADMIN_USERNAME
            changed = True
    if changed:
        save_session_owners(owners)

def is_valid_username(u: str) -> bool:
    return bool(u) and 3 <= len(u) <= 32 and re.match(r"^[a-zA-Z0-9_.-]+$", u) is not None

def is_valid_password(p: str) -> bool:
    return bool(p) and 6 <= len(p) <= 128

# ───────── Session helpers (existants) ─────────

def get_sessions_from_config():
    cfg = APP_DIR / ".sessions.json"
    if not cfg.exists():
        return []
    try:
        with open(cfg, "r", encoding="utf-8") as f:
            return json.load(f).get("sessions", [])
    except Exception:
        return []

def get_all_session_names():
    """Return a sorted list of all session IDs, scanning the SESSIONS_DIR.
    """
    names = set()
    if SESSIONS_DIR.exists():
        for p in SESSIONS_DIR.iterdir():
            if p.is_dir() and p.name.startswith("wa_session_"):
                names.add(p.name.removeprefix("wa_session_"))
    for s in get_sessions_from_config():
        sid = s.get("id")
        if sid:
            names.add(sid)
    return sorted(names)

def get_session_info(session_id: str) -> dict:
    folder    = SESSIONS_DIR / f"wa_session_{session_id}"
    cfg_entry = next((s for s in get_sessions_from_config() if s.get("id") == session_id), {})
    info = {
        "id"           : session_id,
        "folder_exists": folder.exists(),
        "has_creds"    : False,
        "has_qr_png"   : False,
        "has_qr_txt"   : False,
        "files_count"  : 0,
        "created"      : "—",
        "enabled"      : cfg_entry.get("enabled", True),
        "phone"        : cfg_entry.get("phone", "—"),
    }
    if not folder.exists():
        return info
    try:
        files = list(folder.iterdir())
        info["files_count"] = len(files)
        info["created"]     = datetime.fromtimestamp(folder.stat().st_ctime).strftime("%d/%m/%Y %H:%M")
        info["has_creds"]   = (folder / "creds.json").exists()
        info["has_qr_png"]  = (folder / "qr.png").exists()
        info["has_qr_txt"]  = (folder / "qr.txt").exists()
    except Exception:
        pass
    return info

def get_log_lines(session_id: str, n: int = 400):
    log_file = LOGS_DIR / f"{session_id}.log"
    if not log_file.exists():
        return []
    try:
        lines = log_file.read_text(encoding="utf-8", errors="replace").splitlines()
        return lines[-n:]
    except Exception:
        return []

def run_manager(cmd: str, session_id: str) -> bool:
    try:
        args = ["node", "session-manager.js", cmd, session_id]
        if cmd in ("stop", "remove"):
            cp = subprocess.run(args, cwd=str(APP_DIR),
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
            return cp.returncode == 0
        subprocess.Popen(args, cwd=str(APP_DIR),
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception as e:
        print(f"[dashboard] run_manager {cmd} {session_id}: {e}")
        return False

PIDS_FILE = SESSIONS_DIR / ".sessions.pids.json"  # même fichier que session-manager.js (Node)

def _read_pids():
    try:
        return json.loads(PIDS_FILE.read_text(encoding="utf-8")) if PIDS_FILE.exists() else {}
    except Exception:
        return {}

def _write_pids(pids: dict):
    try:
        PIDS_FILE.parent.mkdir(parents=True, exist_ok=True)
        PIDS_FILE.write_text(json.dumps(pids, indent=2), encoding="utf-8")
    except Exception:
        pass

def is_pid_alive(pid) -> bool:
    try:
        pid = int(pid)
        if os.name == "nt":
            out = subprocess.check_output(
                ["tasklist", "/FI", f"PID eq {pid}"],
                stderr=subprocess.DEVNULL, universal_newlines=True)
            return str(pid) in out
        os.kill(pid, 0)
        return True
    except Exception:
        return False

def kill_pid(pid) -> bool:
    try:
        pid = int(pid)
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(pid), "/F"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            os.kill(pid, signal.SIGKILL)
        return not is_pid_alive(pid)
    except Exception:
        return False

def get_global_stats():
    stats = {"users": 0, "banned": 0, "mods": 0, "notes": 0,
             "sessions_ok": 0, "sessions_total": 0}
    for path, field in [("./data/data_users.json","users"),("./data/data_ban.json","banned"),("./data/data_mod.json","mods")]:
        d = load_json(APP_DIR / path)
        if isinstance(d, (dict, list)):
            stats[field] = len(d)
    notes = load_json(APP_DIR / "./data/data_notes.json")
    if isinstance(notes, dict):
        stats["notes"] = sum(len(v) if isinstance(v, (list, dict)) else 1 for v in notes.values())
    ids = get_all_session_names()
    stats["sessions_total"] = len(ids)
    stats["sessions_ok"]    = sum(1 for sid in ids if get_session_info(sid)["has_creds"])
    return stats

# ══════════════════════════════════════════════════════════════
#  AUTH ROUTES
# ══════════════════════════════════════════════════════════════

@app.route("/login", methods=["GET"])
def login_page():
    if "user" in session:
        return redirect(url_for("index"))
    return render_template("login.html")

@app.route("/register", methods=["GET"])
def register_page():
    if "user" in session:
        return redirect(url_for("index"))
    return render_template("register.html")

@app.route("/api/auth/login", methods=["POST"])
def api_login():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    if not username or not password:
        return jsonify({"ok": False, "msg": "Identifiants manquants"}), 400

    accounts = load_accounts()
    user = accounts.get(username)
    if not user or not verify_password(password, user.get("password_hash", "")):
        return jsonify({"ok": False, "msg": "Identifiants invalides"}), 401

    session["user"] = username
    session.permanent = True
    return jsonify({"ok": True, "msg": f"Bienvenue {username} !", "is_admin": user.get("is_admin", False)})

@app.route("/api/auth/register", methods=["POST"])
def api_register():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    confirm  = data.get("confirm")  or ""

    if not is_valid_username(username):
        return jsonify({"ok": False, "msg": "Username invalide (3-32 chars, alphanum + _ . -)"}), 400
    if not is_valid_password(password):
        return jsonify({"ok": False, "msg": "Mot de passe trop court (min 6 chars)"}), 400
    if password != confirm:
        return jsonify({"ok": False, "msg": "Les mots de passe ne correspondent pas"}), 400
    if username.lower() == ADMIN_USERNAME.lower():
        return jsonify({"ok": False, "msg": "Ce nom d'utilisateur est réservé"}), 400

    accounts = load_accounts()
    if username in accounts:
        return jsonify({"ok": False, "msg": "Nom d'utilisateur déjà pris"}), 409

    accounts[username] = {
        "username"        : username,
        "password_hash"   : hash_password(password),
        "is_admin"        : False,
        "max_pairings"    : DEFAULT_PAIRING_LIMIT,
        "pairings_count"  : 0,
        "created_at"      : datetime.now().isoformat(timespec="seconds"),
    }
    save_accounts(accounts)

    session["user"] = username
    session.permanent = True
    return jsonify({"ok": True, "msg": f"Compte '{username}' créé !"})

@app.route("/api/auth/logout", methods=["POST"])
def api_logout():
    session.clear()
    return jsonify({"ok": True, "msg": "Déconnecté"})

@app.route("/api/auth/me")
def api_me():
    user = current_user()
    if not user:
        return jsonify({"ok": False, "msg": "Non authentifié"}), 401
    return jsonify({
        "ok"              : True,
        "username"        : user.get("username"),
        "is_admin"        : user.get("is_admin", False),
        "max_pairings"    : user.get("max_pairings", DEFAULT_PAIRING_LIMIT),
        "pairings_count"  : user.get("pairings_count", 0),
        "created_at"      : user.get("created_at"),
    })


def admin_required(view):
    """Décorateur : endpoint réservé aux admins."""
    @functools.wraps(view)
    def wrapper(*args, **kwargs):
        user = current_user()
        if not user:
            return jsonify({"ok": False, "msg": "Non authentifié"}), 401
        if not user.get("is_admin", False):
            return jsonify({"ok": False, "msg": "⛔ Accès admin requis"}), 403
        return view(*args, **kwargs)
    return wrapper


@app.route("/api/auth/users", methods=["GET"])
@admin_required
def api_list_users():
    """Liste tous les comptes (admin uniquement)."""
    accounts = load_accounts()
    out = []
    for u, data in accounts.items():
        out.append({
            "username"       : data.get("username", u),
            "is_admin"       : bool(data.get("is_admin", False)),
            "max_pairings"   : data.get("max_pairings", DEFAULT_PAIRING_LIMIT),
            "pairings_count" : data.get("pairings_count", 0),
            "created_at"     : data.get("created_at", "—"),
        })
    out.sort(key=lambda x: (not x["is_admin"], x["username"]))
    return jsonify({"ok": True, "users": out, "count": len(out)})


@app.route("/api/auth/users/<username>", methods=["DELETE"])
@admin_required
def api_delete_user(username):
    """Supprime un compte (admin uniquement).
    Empêche la suppression de l'admin principal ou de soi-même.
    """
    if username == ADMIN_USERNAME:
        return jsonify({"ok": False, "msg": "Impossible de supprimer le compte admin principal"}), 400
    me = current_user()
    if me and username == me.get("username"):
        return jsonify({"ok": False, "msg": "Tu ne peux pas supprimer ton propre compte"}), 400

    accounts = load_accounts()
    if username not in accounts:
        return jsonify({"ok": False, "msg": "Compte introuvable"}), 404
    del accounts[username]
    save_accounts(accounts)
    return jsonify({"ok": True, "msg": f"Compte '{username}' supprimé"})


# ══════════════════════════════════════════════════════════════
#  MAIN APP ROUTES
# ══════════════════════════════════════════════════════════════

@app.route("/")
@login_required
def index():
    user     = current_user()
    is_admin = user.get("is_admin", False) if user else False
    username = user.get("username", "") if user else ""
    visible_ids = get_sessions_for_user(username, is_admin)
    sessions = [get_session_info(sid) for sid in visible_ids]
    # Attach owner info for each session
    owners = load_session_owners()
    for s in sessions:
        s["owner"] = owners.get(s["id"], ADMIN_USERNAME)
    stats    = get_global_stats()
    return render_template(
        "dashboard.html",
        sessions=sessions, stats=stats, data_files=DATA_FILES,
        now=datetime.now().strftime("%H:%M:%S"),
        user=user,
    )

# ───────── Sessions ─────────

@app.route("/start/<session_id>", methods=["GET", "POST"])
@login_required
def start_session(session_id):
    if not safe_id(session_id):
        return jsonify({"ok": False, "msg": "ID invalide"}), 400
    ok = run_manager("start", session_id)
    if request.method == "POST":
        return jsonify({"ok": ok, "msg": f"Session {session_id} démarrée" if ok else "Erreur"})
    return redirect(url_for("index"))

@app.route("/stop/<session_id>", methods=["GET", "POST"])
@login_required
def stop_session(session_id):
    if not safe_id(session_id):
        return jsonify({"ok": False, "msg": "ID invalide"}), 400
    ok = run_manager("stop", session_id)
    if request.method == "POST":
        return jsonify({"ok": ok, "msg": f"Session {session_id} arrêtée" if ok else "Erreur"})
    return redirect(url_for("index"))

@app.route("/api/create-session", methods=["POST"])
@login_required
def api_create_session():
    """
    Crée une session. Bloque si l'utilisateur a atteint sa limite de pairings.
    Une session = un 'pairing'.
    """
    body = request.get_json(silent=True) or {}
    sid  = (body.get("id") or "").strip()
    if not safe_id(sid):
        return jsonify({"ok": False, "msg": "ID invalide (alphanumérique, tiret, underscore)"}), 400

    accounts = load_accounts()
    username = session.get("user")
    user     = accounts.get(username)
    if not user:
        session.clear()
        return jsonify({"ok": False, "msg": "Session expirée, reconnecte-toi"}), 401

    is_admin = user.get("is_admin", False)
    max_p    = user.get("max_pairings", DEFAULT_PAIRING_LIMIT)
    cur_p    = user.get("pairings_count", 0)

    # Si la session existe déjà, on ne compte pas un nouveau pairing (idempotent)
    folder_already = (SESSIONS_DIR / f"wa_session_{sid}").exists()

    if not folder_already and not is_admin and cur_p >= max_p:
        return jsonify({
            "ok"  : False,
            "msg" : f"⛔ Limite atteinte : {cur_p}/{max_p} pairings. Demande à l'admin pour augmenter ta limite.",
            "limit_reached": True,
            "pairings_count": cur_p,
            "max_pairings": max_p,
        }), 403

    try:
        (SESSIONS_DIR / f"wa_session_{sid}").mkdir(parents=True, exist_ok=True)
    except Exception:
        pass
    ok = run_manager("add", sid)

    if not folder_already and ok:
        user["pairings_count"] = cur_p + 1
        accounts[username] = user
        save_accounts(accounts)
        # Claim ownership
        claim_session(sid, username)

    return jsonify({
        "ok"             : bool(ok),
        "msg"            : f"Session {sid} créée" if ok else "Erreur manager",
        "pairings_count" : user.get("pairings_count", 0),
        "max_pairings"   : user.get("max_pairings", 0),
        "is_admin"       : is_admin,
    })

@app.route("/api/delete-session/<session_id>", methods=["POST"])
@login_required
def api_delete_session(session_id):
    if not safe_id(session_id):
        return jsonify({"ok": False, "msg": "ID invalide"}), 400
    run_manager("remove", session_id)
    folder = SESSIONS_DIR / f"wa_session_{session_id}"
    existed = folder.exists()
    if folder.exists():
        try:
            shutil.rmtree(folder)
        except Exception as e:
            return jsonify({"ok": False, "msg": f"Dossier non supprimé: {e}"})

    # Release ownership
    release_session(session_id)

    # Décrémente le compteur de pairings (compte uniquement les sessions existantes)
    accounts = load_accounts()
    username = session.get("user")
    user     = accounts.get(username)
    if user and existed:
        user["pairings_count"] = max(0, user.get("pairings_count", 0) - 1)
        accounts[username] = user
        save_accounts(accounts)

    return jsonify({
        "ok" : True,
        "msg": f"Session {session_id} supprimée",
        "pairings_count": user.get("pairings_count", 0) if user else 0,
        "max_pairings"  : user.get("max_pairings", 0)   if user else 0,
    })

@app.route("/api/kill/<session_id>", methods=["POST"])
@login_required
def api_kill_session(session_id):
    if not safe_id(session_id):
        return jsonify({"ok": False, "msg": "ID invalide"}), 400

    pids = _read_pids()
    pid  = pids.get(session_id)
    stop_ok = run_manager("stop", session_id)

    if not pid:
        # Pas de PID connu : on ne peut pas garantir un vrai force-kill,
        # on a seulement demandé un arrêt normal (SIGTERM) au manager.
        msg = ("Arrêt demandé (PID inconnu — impossible de garantir le force-kill)"
               if stop_ok else
               "⚠ PID inconnu ET le manager (session-manager.js) a échoué — la session tourne probablement encore")
        return jsonify({"ok": stop_ok, "msg": msg})

    def _do_kill():
        time.sleep(2)
        if is_pid_alive(pid):
            kill_pid(pid)
        pids2 = _read_pids()
        if session_id in pids2:
            del pids2[session_id]
            _write_pids(pids2)

    threading.Thread(target=_do_kill, daemon=True).start()
    return jsonify({"ok": True, "msg": f"Kill {session_id} en cours… (PID {pid})"})

@app.route("/logs/<session_id>")
@login_required
def logs_route(session_id):
    return jsonify({"lines": get_log_lines(session_id), "session": session_id})

@app.route("/api/sessions")
@login_required
def api_sessions():
    user     = current_user()
    is_admin = user.get("is_admin", False) if user else False
    username = user.get("username", "") if user else ""
    visible_ids = get_sessions_for_user(username, is_admin)
    owners   = load_session_owners()
    sessions = []
    for sid in visible_ids:
        info = get_session_info(sid)
        info["owner"] = owners.get(sid, ADMIN_USERNAME)
        sessions.append(info)
    return jsonify(sessions)

@app.route("/api/session-owners")
@login_required
def api_session_owners():
    """Retourne le mapping complet session->owner (admin only pour tout, sinon ses sessions)."""
    user     = current_user()
    is_admin = user.get("is_admin", False) if user else False
    username = user.get("username", "") if user else ""
    owners   = load_session_owners()
    if is_admin:
        return jsonify({"ok": True, "owners": owners})
    # Filtre pour l'utilisateur courant
    my_owners = {k: v for k, v in owners.items() if v == username}
    return jsonify({"ok": True, "owners": my_owners})

@app.route("/api/qr-status/<session_id>")
@login_required
def api_qr_status(session_id):
    info   = get_session_info(session_id)
    result = {
        "connected": info["has_creds"],
        "has_qr"   : info["has_qr_png"] or info["has_qr_txt"],
        "qr_mtime" : None,
    }
    if info["has_qr_png"]:
        try: result["qr_mtime"] = (SESSIONS_DIR / f"wa_session_{session_id}" / "qr.png").stat().st_mtime
        except Exception: pass
    elif info["has_qr_txt"]:
        try: result["qr_mtime"] = (SESSIONS_DIR / f"wa_session_{session_id}" / "qr.txt").stat().st_mtime
        except Exception: pass
    return no_cache(make_response(jsonify(result)))

@app.route("/qr/<session_id>")
@login_required
def qr_image(session_id):
    folder = SESSIONS_DIR / f"wa_session_{session_id}"
    png    = folder / "qr.png"
    txt    = folder / "qr.txt"
    if png.exists():
        return no_cache(make_response(send_file(str(png), mimetype="image/png")))
    if txt.exists():
        c = txt.read_text(encoding="utf-8")
        return no_cache(make_response(
            f"<pre style='background:#000;color:#0f0;padding:2rem;font-family:monospace'>{c}</pre>"
        ))
    return ("QR non disponible", 404)

@app.route("/api/data/<key>")
@login_required
def api_data(key):
    if key not in DATA_FILES:
        return jsonify({"error": "Clé inconnue"}), 404
    raw   = load_json(APP_DIR / DATA_FILES[key])
    count = len(raw) if isinstance(raw, (dict, list)) else (1 if raw is not None else 0)
    return jsonify({"raw": raw, "count": count, "key": key})

@app.route("/status/<session_id>")
@login_required
def status(session_id):
    return jsonify(get_session_info(session_id))


@app.route("/api/stop/<session_id>", methods=["POST"])
@login_required
def api_stop_session(session_id):
    """Arrête une session via l’API JSON."""
    if not safe_id(session_id):
        return jsonify({"ok": False, "msg": "ID invalide"}), 400

    ok = run_manager("stop", session_id)
    return jsonify({
        "ok": ok,
        "msg": f"Session {session_id} arrêtée" if ok else "Erreur lors de l'arrêt"
    })
# ───────── Stats overview ─────────

import collections, re as _re

@app.route("/api/stats/overview")
@login_required
def api_stats_overview():
    def _count(path):
        d = load_json(APP_DIR / path)
        return len(d) if isinstance(d, (dict, list)) else 0

    users   = load_json(APP_DIR / DATA_FILES["users"])
    bans    = load_json(APP_DIR / DATA_FILES["ban"])
    mod     = load_json(APP_DIR / DATA_FILES["mod"])
    notes   = load_json(APP_DIR / DATA_FILES["notes"])
    trivia  = load_json(APP_DIR / DATA_FILES["trivia"])
    history = load_json(APP_DIR / DATA_FILES["history"])

    nb_users  = len(users)  if isinstance(users,  (dict,list)) else 0
    nb_bans   = len(bans)   if isinstance(bans,   (dict,list)) else 0
    nb_warns  = len(mod)    if isinstance(mod,    (dict,list)) else 0
    nb_notes  = len(notes)  if isinstance(notes,  (dict,list)) else 0
    nb_trivia = len(trivia) if isinstance(trivia, (dict,list)) else 0

    msgs = []
    if isinstance(history, dict):
        msgs = history.get("messages", [])
    elif isinstance(history, list):
        msgs = history
    nb_msgs = len(msgs)

    hourly = collections.defaultdict(int)
    for m in (msgs if isinstance(msgs, list) else []):
      ts_val = None
      if isinstance(m, dict):
        ts_val = m.get("ts") or m.get("timestamp")

      hour = None
      try:
        if isinstance(ts_val, (int, float)):
          tnum = int(ts_val)
          if tnum > 1_000_000_000_000:
            dt = datetime.fromtimestamp(tnum / 1000)
          else:
            dt = datetime.fromtimestamp(tnum)
          hour = dt.hour
        else:
          s = str(ts_val or "")
          if 'T' in s:
            try:
              s2 = s.rstrip('Z')
              dt = datetime.fromisoformat(s2)
              hour = dt.hour
            except Exception:
              pass
          if hour is None:
            m2 = _re.search(r"(\d{2}):\d{2}", s)
            if m2:
              hour = int(m2.group(1))
      except Exception:
        hour = None

      if hour is not None:
        hourly[int(hour)] += 1

    hourly_data = [hourly.get(h, 0) for h in range(24)]

    top_users = []
    if isinstance(users, dict):
      for jid, u in users.items():
        if isinstance(u, dict):
          cnt_raw = u.get("msgCount") or u.get("messages") or u.get("count") or 0
          try:
            cnt = int(cnt_raw)
          except Exception:
            try:
              cnt = int(float(cnt_raw))
            except Exception:
              cnt = 0
          name = u.get("name") or u.get("pushName") or jid.split("@")[0]
          top_users.append({"name": str(name)[:14], "count": cnt})
      top_users.sort(key=lambda x: x["count"], reverse=True)
      top_users = top_users[:8]

    ids = get_all_session_names()
    sessions_ok  = sum(1 for sid in ids if get_session_info(sid)["has_creds"])
    sessions_off = len(ids) - sessions_ok

    file_sizes = {}
    for k, p in DATA_FILES.items():
        try:
            file_sizes[k] = round((APP_DIR / p).stat().st_size / 1024, 1)
        except Exception:
            file_sizes[k] = 0

    return jsonify({
        "donut"    : {
            "labels": ["Users", "Bans", "Warns", "Notes", "Trivia"],
            "values": [nb_users, nb_bans, nb_warns, nb_notes, nb_trivia],
        },
        "messages" : nb_msgs,
        "hourly"   : hourly_data,
        "top_users": top_users,
        "sessions" : {"ok": sessions_ok, "off": sessions_off},
        "sizes"    : file_sizes,
        "ts"       : datetime.now().strftime("%H:%M:%S"),
    })

# ══════════════════════════════════════════════════════════════
#  MAIN
# ══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    ensure_admin_account()
    assign_legacy_sessions_to_admin()
    print(r"""
╔══⟨ 🌐 ⟩══════════════════════════════════════════════╗
     WBOT Dashboard v4.0 · CYBER EDITION
     → http://localhost:8502
     Admin: admin / admin123
╚══⟨ 🌐 ⟩══════════════════════════════════════════════╝
""")
    try:
        app.run(host="0.0.0.0", port=8502, debug=False, threaded=True)
    except OSError as e:
        print(f"[dashboard] Erreur socket : {e}")
        raise