# type: ignore
from config import MC_DIR, MANIFEST_URL, VERSION_MANIFEST
from utils import download_file
from pathlib import Path
import requests
import json
import logging

logger = logging.getLogger(__name__)

def fetch_versions(options: str = "latest_release") -> str | dict:
    if VERSION_MANIFEST.is_file():
        # Manifest already exists
        with open(VERSION_MANIFEST, "r") as f:
            data = json.load(f)
    else:
        # Manifest does not exist
        try:
            # Open version manifests
            response = requests.get(MANIFEST_URL)
            response.raise_for_status() 

            data = json.loads(response.text)

            VERSION_MANIFEST.parent.mkdir(parents=True, exist_ok=True)

            # Save version manifest to cache
            with open(VERSION_MANIFEST, "r") as f:
                json.dump(data, f, indent=2)

        except requests.RequestException as e:
            logger.exception("Something happened while fetching version manifest") 
            raise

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
        logger.exception("Something happened while downloading client jar")
        raise

    logger.info("Downloaded client JAR")
    return jar_dir

def download_version_manifest(version: str, response: requests.Response | None) -> None:
    logger.info("Downloading version manifest")
    jar_manifest_dir = MC_DIR / "versions" / version / f"{version}.json"

    if not jar_manifest_dir.is_file():
        # No checks on this one because this IS the source of truth
        if not response:
            logger.error("Manifest response was not generated although manifest does not exist")
            raise RuntimeError
        
        with open(jar_manifest_dir, 'w') as f:
            manifest = json.loads(response.text)
            json.dump(manifest, f, indent=4)

    logger.info("Downloaded version manifest")