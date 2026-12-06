# type: ignore
from versions import get_version, download_version_jar, download_version_manifest
from assets import download_asset_index, download_assets
from libraries import download_libraries
from java import download_java, get_java_exe, launch_minecraft
from arguments import parse_game_arguments, parse_jvm_arguments
from optifine import download_optifine, install_optifine, patch_optifine, merge_manifests
from config import LAUNCHER_LOG, MC_DIR
import json
import requests
import logging

# Setup launcher logger
logging.basicConfig(level=logging.INFO, 
                    format="[%(asctime)s] [%(name)s] %(levelname)s: %(message)s",
                    handlers=[
                        logging.FileHandler(LAUNCHER_LOG),
                        logging.StreamHandler()
                    ])

logger = logging.getLogger(__name__)

# Target version (can be both a release and a snapshot)
target = input("Please select your minecraft version (default: 26.3): ") or "26.3"
username = input("Please enter your username (3-16 chars): ") or "TestPlayer"

# Optifine Check
use_optifine = input("Would you like to use/download Optifine (You need to have a Minecraft version already installed), (y/n): ").strip().lower()

if use_optifine not in ['y', 'n', 'yes', 'no']:
    logger.warning("User did not give a valid reply for Optifine Usage, defaulting to no")
    use_optifine = False
else:
    use_optifine = use_optifine in ('y', 'yes')

# Get version
version = get_version(target_version=target)
if not version:
    logger.error("User did not enter a valid version, exiting")
    raise SystemExit

target_version = version['id']

# Response is used by download_version_manifest but it's only needed when manifest doesn't exist
response = None

manifest_dir = MC_DIR / "versions" / target_version / f"{target_version}.json"
optifine_install = False

if manifest_dir.is_file():
    if use_optifine:
        # TODO: cache the optifine directories in a negative manifest so we don't need to loop everytime optifine is used
        optifine_manifest_path = None
        for item in (MC_DIR / "versions").iterdir():
            # Ignore files
            if not item.is_dir():
                continue

            # Get optifine folder
            if target_version in item.name and "optifine" in item.name.lower():
                optifine_manifest_path = item.resolve() / f"{item.name}.json"

        if optifine_manifest_path:
            data = merge_manifests(manifest_dir, optifine_manifest_path)
        else:
            logger.warning("Optifine was not installed, start auto-install, please restart Negative after installation")
            optifine_install = True
    else:
        # Manifest already exists
        with open(manifest_dir, "r") as f:
            data = json.load(f)
else:
    # Manifest has not been written yet
    try:
        # Open version manifest
        response = requests.get(version["url"])
        response.raise_for_status()

        # Load manifest
        data = json.loads(response.text)
    except requests.RequestException as e:
        logger.exception("Something happened when fetching/loading version-specific manifest")
        raise

# Try getting the Java version, if it fails, default to Java 8 (because it usually only happens with older versions)
try:
    java_version = str(data['javaVersion']['majorVersion'])
except KeyError:
    logger.warning("Manifest does not provide javaVersion, defaulting to Java 8")
    java_version = "8"

# Get Java executable
java_path = get_java_exe(version=java_version, javaw=True)

if optifine_install:
    optifine_path = download_optifine(target_version)
    # Make optifine happy like the loyal pet dog it is to microsoft 
    patch_optifine()
    # Run optifine installer
    install_optifine(optifine_jar=optifine_path, java_exe=java_path)

# Get the client JAR
jar_path = download_version_jar(target_version, data)

# Get the version manifest
download_version_manifest(target_version, response if response else None)

# Download asset index and get 
asset_index_id, asset_index_dir = download_asset_index(data)

# Get the classpath and add the client JAR to it
classpath = download_libraries(data)
classpath.append(str(jar_path))

# Download assets from asset index
with open(asset_index_dir, "r") as f:
    download_assets(f.read())

# Download Java
download_java(java_version)

main_class = data['mainClass']

# Get the arguments for JVM and minecraft
game_arguments = parse_game_arguments(data=data, username=username, game_version=target, asset_index=asset_index_id)
jvm_arguments = parse_jvm_arguments(data=data, classpath=classpath)

command = [
    str(java_path),
    *jvm_arguments,
    main_class,
    *game_arguments
]

# Launch
exit_code = launch_minecraft(command=command)
