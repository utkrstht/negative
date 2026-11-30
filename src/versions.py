# type: ignore
from requests.exceptions import HTTPError
from config import MC_DIR, MANIFEST_URL
from utils import download_file
from pathlib import Path
import requests
import json
import logging

logger = logging.getLogger(__name__)

# TODO: cache the manifest
def fetch_versions(options: str = "latest_release") -> str | dict:
    try:
        # Open version manifests
        response = requests.get(MANIFEST_URL)
        response.raise_for_status() 
    except HTTPError as e:
        logger.error(f"Something happened while fetching version manifest: {e.response.text}") 
        return None

    data = json.loads(response.text)

    # I am very sure that this is not the way to go but I don't know what to do
    if options == "latest_release":
        return data["latest"]["release"]
    elif options == "latest_snapshot":
        return data["latest"]["snapshot"]
    elif options == "all":
        return data["versions"]

def get_version(target_version: str) -> dict | None:
    versions = fetch_versions(options="all")

    for version in versions:
        if version['id'] == target_version:
            return version

    # Version not found
    return None

def download_version_jar(version: str, data: dict) -> Path | None:
    logger.info("Downloading client JAR")
    jar_url = data["downloads"]["client"]["url"]
    jar_hash = data["downloads"]["client"]["sha1"]
    # C:\Users\User\AppData\Roaming\.minecraft\version\version.jar
    jar_dir = MC_DIR / "versions" / version / f"{version}.jar"

    try:
        download_file(jar_url, jar_dir, jar_hash)
    except requests.RequestException as e:
        logger.error(f"Something happened while downloading client jar: {e}")
        return None

    logger.info("Downloaded client JAR")
    return jar_dir

def download_version_manifest(version: str, response: requests.Response) -> None:
    logger.info("Downloading version manifest")
    jar_manifest_dir = MC_DIR / "versions" / version / f"{version}.json"

    if not jar_manifest_dir.is_file():
        # No checks on this one because this IS the source of truth
        with open(jar_manifest_dir, 'w') as f:
            manifest = json.loads(response.text)
            json.dump(manifest, f, indent=4)

    logger.info("Downloaded version manifest")