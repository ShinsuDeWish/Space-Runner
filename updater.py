"""
Mise à jour du jeu depuis GitHub (bibliothèque standard uniquement).

Principe : on compare le dernier commit de la branche GitHub avec celui
enregistré localement (local_version.json). S'ils diffèrent, on télécharge
le dépôt en .zip et on copie les fichiers dans le dossier du jeu.
"""

import json
import shutil
import tempfile
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent

DEFAULT_CONFIG = {
    "owner": "TON_PSEUDO_GITHUB",
    "repo": "NOM_DU_DEPOT",
    # Laisse vide pour utiliser la branche par défaut du dépôt (main / master)
    "branch": "",
    # Seulement pour un dépôt privé : un "Personal access token" (lecture seule)
    "token": "",
    # Par sécurité, on ne met pas à jour un dossier qui est un clone git
    # (tu y utilises git pull). Mets true pour forcer.
    "update_even_if_git_repo": False,
}

# Fichiers / dossiers jamais écrasés par une mise à jour
PRESERVE = {
    "launcher_config.json",
    "local_version.json",
    "highscore.txt",
    "settings.json",
    ".git",
}


class UpdateError(Exception):
    """Erreur lisible par l'utilisateur."""


# --- Configuration --------------------------------------------------------

def config_path():
    return GAME_DIR / "launcher_config.json"


def version_path():
    return GAME_DIR / "local_version.json"


def load_config():
    path = config_path()
    config = dict(DEFAULT_CONFIG)

    if path.exists():
        try:
            config.update(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            raise UpdateError("launcher_config.json est illisible (JSON invalide).")
    else:
        path.write_text(
            json.dumps(DEFAULT_CONFIG, indent=4, ensure_ascii=False),
            encoding="utf-8",
        )

    return config


def is_configured(config):
    return (
        config["owner"] not in ("", DEFAULT_CONFIG["owner"])
        and config["repo"] not in ("", DEFAULT_CONFIG["repo"])
    )


# --- Réseau ---------------------------------------------------------------

def _open(url, config):
    headers = {
        "User-Agent": "mars-runner-launcher",
        "Accept": "application/vnd.github+json",
    }

    if config.get("token"):
        headers["Authorization"] = f"Bearer {config['token']}"

    request = urllib.request.Request(url, headers=headers)

    try:
        return urllib.request.urlopen(request, timeout=20)

    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise UpdateError(
                "Dépôt ou branche introuvable. Vérifie launcher_config.json "
                "(et le token si le dépôt est privé)."
            )
        if e.code in (401, 403):
            raise UpdateError(
                "Accès refusé par GitHub (limite de requêtes ou token invalide)."
            )
        raise UpdateError(f"Erreur GitHub ({e.code}).")

    except (urllib.error.URLError, TimeoutError, OSError):
        raise UpdateError("Impossible de joindre GitHub (hors ligne ?).")


def _get_json(url, config):
    with _open(url, config) as response:
        return json.loads(response.read().decode("utf-8"))


def get_branch(config):
    if config.get("branch"):
        return config["branch"]

    info = _get_json(
        f"https://api.github.com/repos/{config['owner']}/{config['repo']}",
        config,
    )
    return info["default_branch"]


def get_remote_sha(config):
    branch = get_branch(config)
    data = _get_json(
        f"https://api.github.com/repos/{config['owner']}/{config['repo']}"
        f"/commits/{branch}",
        config,
    )
    return data["sha"]


def get_local_sha():
    try:
        return json.loads(version_path().read_text(encoding="utf-8")).get("sha")
    except (OSError, ValueError):
        return None


# --- Installation ---------------------------------------------------------

def download_and_install(config, sha):
    url = (
        f"https://api.github.com/repos/{config['owner']}/{config['repo']}"
        f"/zipball/{sha}"
    )

    with tempfile.TemporaryDirectory() as tmp:

        tmp = Path(tmp)
        zip_path = tmp / "update.zip"
        extract_dir = tmp / "extract"
        extract_dir.mkdir()

        # Téléchargement
        with _open(url, config) as response, open(zip_path, "wb") as f:
            shutil.copyfileobj(response, f)

        # Extraction (en refusant les chemins qui sortent du dossier)
        try:
            with zipfile.ZipFile(zip_path) as archive:

                base = extract_dir.resolve()

                for member in archive.infolist():
                    target = (extract_dir / member.filename).resolve()
                    if not target.is_relative_to(base):
                        raise UpdateError("Archive invalide (chemin suspect).")

                archive.extractall(extract_dir)

        except zipfile.BadZipFile:
            raise UpdateError("Le fichier téléchargé est corrompu.")

        # GitHub place tout dans un dossier racine "owner-repo-sha/"
        entries = list(extract_dir.iterdir())
        root = entries[0] if len(entries) == 1 and entries[0].is_dir() else extract_dir

        # Copie dans le dossier du jeu
        for src in root.rglob("*"):

            rel = src.relative_to(root)

            if rel.parts[0] in PRESERVE or "__pycache__" in rel.parts:
                continue

            dst = GAME_DIR / rel

            if src.is_dir():
                dst.mkdir(parents=True, exist_ok=True)
            else:
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)

    version_path().write_text(json.dumps({"sha": sha}), encoding="utf-8")


def check_and_update(config, log=print):
    """Vérifie et installe une éventuelle mise à jour. Renvoie True si installée."""

    if not is_configured(config):
        raise UpdateError(
            "Configure ton dépôt dans launcher_config.json (owner et repo)."
        )

    if (GAME_DIR / ".git").exists() and not config.get("update_even_if_git_repo"):
        log("Dossier git détecté : mise à jour automatique désactivée.")
        return False

    log("Recherche de mises à jour…")
    remote = get_remote_sha(config)

    if remote == get_local_sha():
        log("Le jeu est à jour ✔")
        return False

    log("Téléchargement de la mise à jour…")
    download_and_install(config, remote)

    log("Mise à jour installée ✔")
    return True
