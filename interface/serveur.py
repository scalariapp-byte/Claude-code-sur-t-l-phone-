#!/usr/bin/env python3
"""Interface Claude Code sur téléphone (Termux).

Petit serveur local, sans module à installer : il sert la page index.html et lance
Claude Code, des commandes et l'Assistant IA pour toi.

  python serveur.py            démarre sur http://127.0.0.1:8765/
  CLAUDE_TEL_PORT=9000 ...     autre port

Sécurité : il n'écoute que le téléphone lui-même (127.0.0.1) et chaque demande doit
porter le jeton secret rangé dans ~/.claude-telephone/jeton (les autres applis du
téléphone ne le connaissent pas).
"""
import json
import os
import secrets
import shutil
import signal
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(ICI)
MAISON = os.path.expanduser("~")
DONNEES = os.path.join(MAISON, ".claude-telephone")
PROJETS = os.environ.get("CLAUDE_TEL_PROJETS") or os.path.join(MAISON, "projets")
ASSISTANT = os.environ.get("ASSISTANT_IA_DOSSIER_CODE") or os.path.join(MAISON, "assistant-ia")
PORT = int(os.environ.get("CLAUDE_TEL_PORT", "8765"))
PORT_ASSISTANT = 8090
REGLAGES = os.path.join(DONNEES, "reglages.json")
SESSIONS = os.path.join(DONNEES, "sessions.json")
JOURNAL_ASSISTANT = os.path.join(DONNEES, "assistant-ia.log")
PID_ASSISTANT = os.path.join(DONNEES, "assistant-ia.pid")
MODES = ("default", "acceptEdits", "plan", "bypassPermissions")
DEFAUT = {"mode": "acceptEdits", "modele": "", "cle_api": ""}

os.makedirs(DONNEES, exist_ok=True)
os.makedirs(PROJETS, exist_ok=True)


# ---------- petits outils ----------
def lire_json(chemin, defaut):
    try:
        with open(chemin, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return defaut


def ecrire_json(chemin, valeur, prive=False):
    tmp = chemin + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(valeur, f, ensure_ascii=False, indent=1)
    if prive:
        os.chmod(tmp, 0o600)
    os.replace(tmp, chemin)


def jeton():
    chemin = os.path.join(DONNEES, "jeton")
    try:
        with open(chemin) as f:
            j = f.read().strip()
        if j:
            return j
    except OSError:
        pass
    j = secrets.token_urlsafe(24)
    with open(chemin, "w") as f:
        f.write(j)
    os.chmod(chemin, 0o600)
    return j


JETON = jeton()


def reglages():
    r = dict(DEFAUT)
    r.update(lire_json(REGLAGES, {}))
    return r


def env_claude():
    """Variables pour Claude Code sur Termux."""
    e = dict(os.environ)
    e.setdefault("USE_BUILTIN_RIPGREP", "0")      # le ripgrep de Termux (pkg install ripgrep), celui du paquet ne tourne pas sur Android
    if os.environ.get("PREFIX"):
        e.setdefault("TMPDIR", os.path.join(os.environ["PREFIX"], "tmp"))
    cle = reglages().get("cle_api")
    if cle:
        e["ANTHROPIC_API_KEY"] = cle
    return e


def version(*cmd):
    if not shutil.which(cmd[0]):
        return None
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=20, env=env_claude())
        return (r.stdout or r.stderr).strip().splitlines()[0] if (r.stdout or r.stderr).strip() else "?"
    except (OSError, subprocess.SubprocessError):
        return "?"


def nom_sur(nom):
    nom = "".join(c for c in (nom or "") if c.isalnum() or c in "-_ .").strip(" .")
    return nom[:60]


def dossier_projet(nom):
    if not nom:
        return PROJETS
    chemin = os.path.realpath(os.path.join(PROJETS, nom_sur(nom)))
    if not chemin.startswith(os.path.realpath(PROJETS)) or not os.path.isdir(chemin):
        raise ValueError("Projet introuvable")
    return chemin


# ---------- tâches en arrière-plan (Claude, commandes, installations) ----------
TACHES = {}
VERROU = threading.Lock()


class Tache:
    def __init__(self, genre, cmd, cwd, env=None, titre=""):
        self.id = secrets.token_hex(6)
        self.genre, self.titre, self.lignes, self.code = genre, titre, [], None
        self.debut = time.time()
        self.proc = subprocess.Popen(cmd, cwd=cwd, env=env or os.environ.copy(), stdin=subprocess.DEVNULL,
                                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1,
                                     errors="replace", start_new_session=True)
        threading.Thread(target=self._lire, daemon=True).start()
        with VERROU:
            TACHES[self.id] = self
            vieilles = sorted(TACHES.values(), key=lambda t: t.debut)[:-30]   # on garde les 30 dernières
            for t in vieilles:
                if t.code is not None:
                    TACHES.pop(t.id, None)

    def _lire(self):
        for ligne in self.proc.stdout:
            self.lignes.append(ligne.rstrip("\n"))
            if self.genre == "claude":
                self._noter_session(ligne)
        self.code = self.proc.wait()

    def _noter_session(self, ligne):
        try:
            ev = json.loads(ligne)
        except ValueError:
            return
        if isinstance(ev, dict) and ev.get("session_id") and ev.get("type") in ("system", "result"):
            s = lire_json(SESSIONS, {})
            s[self.titre or "_"] = ev["session_id"]
            ecrire_json(SESSIONS, s)

    def arreter(self):
        if self.code is None:
            try:
                os.killpg(self.proc.pid, signal.SIGTERM)
            except OSError:
                pass

    def etat(self, depuis=0):
        return {"id": self.id, "genre": self.genre, "titre": self.titre, "fini": self.code is not None,
                "code": self.code, "lignes": self.lignes[depuis:], "total": len(self.lignes)}


def claude_cmd():
    c = shutil.which("claude")
    if not c:
        raise ValueError("Claude Code n'est pas installé : touche « Installer / mettre à jour Claude Code » dans Réglages.")
    return c


def lancer_claude(corps):
    message = (corps.get("message") or "").strip()
    if not message:
        raise ValueError("Message vide")
    projet = nom_sur(corps.get("projet"))
    cwd = dossier_projet(projet)
    r = reglages()
    mode = corps.get("mode") if corps.get("mode") in MODES else r["mode"]
    cmd = [claude_cmd(), "-p", message, "--output-format", "stream-json", "--verbose", "--permission-mode", mode]
    if r.get("modele"):
        cmd += ["--model", r["modele"]]
    session = None if corps.get("nouvelle") else lire_json(SESSIONS, {}).get(projet or "_")
    if session:
        cmd += ["--resume", session]
    return Tache("claude", cmd, cwd, env_claude(), titre=projet)


def lancer_commande(corps):
    cmd = (corps.get("commande") or "").strip()
    if not cmd:
        raise ValueError("Commande vide")
    cwd = dossier_projet(nom_sur(corps.get("projet")))
    return Tache("terminal", ["bash", "-lc", cmd], cwd, env_claude(), titre=cmd[:80])


def script(nom, *args):
    return ["bash", os.path.join(RACINE, "scripts", nom), *args]


ACTIONS = {
    "maj-claude": ("Installer / mettre à jour Claude Code", lambda: script("installer-claude.sh")),
    "installer-assistant": ("Installer / mettre à jour Assistant IA", lambda: script("installer-assistant-ia.sh")),
    "maj-interface": ("Mettre à jour cette interface", lambda: ["git", "-C", RACINE, "pull", "--ff-only"]),
    "verifier": ("Vérifier l'installation", lambda: script("verifier.sh")),
}


# ---------- Assistant IA ----------
def assistant_pid():
    try:
        pid = int(open(PID_ASSISTANT).read())
        os.kill(pid, 0)
        return pid
    except (OSError, ValueError):
        return None


def assistant_etat():
    return {"installe": os.path.isfile(os.path.join(ASSISTANT, "lancer.py")), "pid": assistant_pid(),
            "url": f"http://127.0.0.1:{PORT_ASSISTANT}/"}


def assistant_demarrer():
    if not os.path.isfile(os.path.join(ASSISTANT, "lancer.py")):
        raise ValueError("Assistant IA n'est pas encore installé.")
    if assistant_pid():
        return assistant_etat()
    cmd = [sys.executable, "lancer.py", "--sans-navigateur"]
    if shutil.which("termux-chroot"):       # donne un vrai /tmp au code d'Assistant IA
        cmd = ["termux-chroot", *cmd]
    env = env_claude()
    env["ACCUEIL_PORT"] = str(PORT_ASSISTANT)
    log = open(JOURNAL_ASSISTANT, "a")
    p = subprocess.Popen(cmd, cwd=ASSISTANT, env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                         start_new_session=True)
    with open(PID_ASSISTANT, "w") as f:
        f.write(str(p.pid))
    time.sleep(1.5)
    return assistant_etat()


def assistant_arreter():
    pid = assistant_pid()
    if pid:
        try:
            os.killpg(pid, signal.SIGTERM)
        except OSError:
            os.kill(pid, signal.SIGTERM)
    try:
        os.remove(PID_ASSISTANT)
    except OSError:
        pass
    return assistant_etat()


# ---------- état général ----------
def projets():
    out = []
    for n in sorted(os.listdir(PROJETS), key=str.lower):
        p = os.path.join(PROJETS, n)
        if os.path.isdir(p) and not n.startswith("."):
            out.append({"nom": n, "git": os.path.isdir(os.path.join(p, ".git")),
                        "modifie": int(os.path.getmtime(p))})
    return out


def etat():
    connecte = bool(reglages().get("cle_api")) or os.path.isfile(os.path.join(MAISON, ".claude", ".credentials.json"))
    return {"claude": version("claude", "--version"), "node": version("node", "--version"),
            "git": version("git", "--version"), "gh": version("gh", "--version"),
            "python": sys.version.split()[0], "connecte": connecte,
            "termux": bool(os.environ.get("TERMUX_VERSION") or "com.termux" in os.environ.get("PREFIX", "")),
            "projets_dossier": PROJETS, "assistant": assistant_etat()}


# ---------- serveur web ----------
class Gestion(BaseHTTPRequestHandler):
    server_version = "ClaudeTel/1.0"

    def log_message(self, *a):
        pass

    def repondre(self, code, obj, type_="application/json"):
        corps = obj if isinstance(obj, bytes) else json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", type_ + ("; charset=utf-8" if "text" in type_ or "json" in type_ else ""))
        self.send_header("Content-Length", str(len(corps)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corps)

    def autorise(self):
        hote = (self.headers.get("Host") or "").split(":")[0]
        if hote not in ("127.0.0.1", "localhost"):
            return False
        return secrets.compare_digest(self.headers.get("X-Jeton", ""), JETON)

    def corps(self):
        n = int(self.headers.get("Content-Length") or 0)
        try:
            return json.loads(self.rfile.read(n) or b"{}") if n else {}
        except ValueError:
            return {}

    def do_GET(self):
        u = urlparse(self.path)
        if u.path in ("/", "/index.html"):
            with open(os.path.join(ICI, "index.html"), "rb") as f:
                return self.repondre(200, f.read(), "text/html")
        if u.path == "/manifest.json":
            with open(os.path.join(ICI, "manifest.json"), "rb") as f:
                return self.repondre(200, f.read(), "application/manifest+json")
        if u.path == "/icone.svg":
            with open(os.path.join(ICI, "icone.svg"), "rb") as f:
                return self.repondre(200, f.read(), "image/svg+xml")
        if not self.autorise():
            return self.repondre(403, {"erreur": "Jeton manquant : rouvre l'interface avec la commande « claude-tel »."})
        q = parse_qs(u.query)
        try:
            if u.path == "/api/etat":
                return self.repondre(200, etat())
            if u.path == "/api/projets":
                return self.repondre(200, projets())
            if u.path == "/api/reglages":
                r = reglages()
                r["cle_api"] = "••••" + r["cle_api"][-4:] if r.get("cle_api") else ""
                return self.repondre(200, r)
            if u.path == "/api/taches":
                with VERROU:
                    liste = [t.etat(len(t.lignes)) for t in sorted(TACHES.values(), key=lambda t: -t.debut)]
                return self.repondre(200, liste)
            if u.path.startswith("/api/tache/"):
                t = TACHES.get(u.path.rsplit("/", 1)[-1])
                if not t:
                    return self.repondre(404, {"erreur": "Tâche inconnue"})
                return self.repondre(200, t.etat(int(q.get("depuis", ["0"])[0])))
            if u.path == "/api/assistant/journal":
                try:
                    with open(JOURNAL_ASSISTANT, errors="replace") as f:
                        return self.repondre(200, {"texte": f.read()[-6000:]})
                except OSError:
                    return self.repondre(200, {"texte": ""})
        except ValueError as e:
            return self.repondre(400, {"erreur": str(e)})
        return self.repondre(404, {"erreur": "Inconnu"})

    def do_POST(self):
        if not self.autorise():
            return self.repondre(403, {"erreur": "Jeton manquant : rouvre l'interface avec la commande « claude-tel »."})
        u, c = urlparse(self.path), self.corps()
        try:
            if u.path == "/api/claude":
                return self.repondre(200, lancer_claude(c).etat())
            if u.path == "/api/terminal":
                return self.repondre(200, lancer_commande(c).etat())
            if u.path == "/api/action":
                a = ACTIONS.get(c.get("action"))
                if not a:
                    raise ValueError("Action inconnue")
                return self.repondre(200, Tache("action", a[1](), RACINE, env_claude(), titre=a[0]).etat())
            if u.path.startswith("/api/tache/") and u.path.endswith("/arreter"):
                t = TACHES.get(u.path.split("/")[3])
                if t:
                    t.arreter()
                return self.repondre(200, {"ok": True})
            if u.path == "/api/projets":
                nom = nom_sur(c.get("nom"))
                if not nom:
                    raise ValueError("Donne un nom au projet")
                p = os.path.join(PROJETS, nom)
                os.makedirs(p, exist_ok=True)
                if shutil.which("git") and not os.path.isdir(os.path.join(p, ".git")):
                    subprocess.run(["git", "init", "-q"], cwd=p)
                return self.repondre(200, projets())
            if u.path == "/api/projets/cloner":
                url = (c.get("url") or "").strip()
                if not url.startswith(("https://", "git@")):
                    raise ValueError("Adresse de dépôt invalide (https://… ou git@…)")
                return self.repondre(200, Tache("action", ["git", "clone", "--", url], PROJETS, titre="Cloner " + url).etat())
            if u.path == "/api/session/nouvelle":
                s = lire_json(SESSIONS, {})
                s.pop(nom_sur(c.get("projet")) or "_", None)
                ecrire_json(SESSIONS, s)
                return self.repondre(200, {"ok": True})
            if u.path == "/api/reglages":
                r = reglages()
                if c.get("mode") in MODES:
                    r["mode"] = c["mode"]
                if "modele" in c:
                    r["modele"] = "".join(ch for ch in str(c["modele"]) if ch.isalnum() or ch in "-._[]")[:80]
                if "cle_api" in c and not str(c["cle_api"]).startswith("••••"):
                    r["cle_api"] = str(c["cle_api"]).strip()
                ecrire_json(REGLAGES, r, prive=True)
                return self.repondre(200, {"ok": True})
            if u.path == "/api/assistant/demarrer":
                return self.repondre(200, assistant_demarrer())
            if u.path == "/api/assistant/arreter":
                return self.repondre(200, assistant_arreter())
        except ValueError as e:
            return self.repondre(400, {"erreur": str(e)})
        except OSError as e:
            return self.repondre(500, {"erreur": str(e)})
        return self.repondre(404, {"erreur": "Inconnu"})


if __name__ == "__main__":
    if "--jeton" in sys.argv:          # pour le lanceur : affiche le jeton et s'arrête
        print(JETON)
        sys.exit(0)
    httpd = ThreadingHTTPServer(("127.0.0.1", PORT), Gestion)
    print(f"Interface Claude Code : http://127.0.0.1:{PORT}/#jeton={JETON}")
    httpd.serve_forever()
