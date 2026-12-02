from typing import List
from rules import evalute_minecraft_manifest_rules
from os import pathsep
from config import MC_DIR, NATIVES_DIR, ASSETS_DIR, LAUNCHER_NAME, LAUNCHER_VERSION
import hashlib
# Because otherwise this would cause naming conflicts
import uuid as uid
import logging

logger = logging.getLogger(__name__)

def populate_jvm_placeholders(arg: str, classpath: str) -> str:
    arg = arg.replace("${natives_directory}", str(NATIVES_DIR))
    arg = arg.replace("${launcher_name}", str(LAUNCHER_NAME))
    arg = arg.replace("${launcher_version}", str(LAUNCHER_VERSION))
    arg = arg.replace("${classpath}", classpath)

    return arg

def populate_game_placeholders(arg: str, username: str, game_version: str, asset_index_name: str, uuid: str) -> str:
    arg = arg.replace("${auth_player_name}", username)
    arg = arg.replace("${version_name}", game_version)
    arg = arg.replace("${game_directory}", str(MC_DIR))
    arg = arg.replace("${assets_root}", str(ASSETS_DIR))
    arg = arg.replace("${assets_index_name}", asset_index_name)
    arg = arg.replace("${auth_uuid}", uuid)
    arg = arg.replace("${auth_access_token}", "0")
    arg = arg.replace("${xuid}", "")
    arg = arg.replace("${clientId}", "")
    arg = arg.replace("${version_type}", "release")

    return arg

def parse_jvm_arguments(data: dict, classpath: List) -> List:
    classpath_str = pathsep.join(classpath)

    try:
        args = data['arguments']['jvm']
    except KeyError:
        # Super old versions do not provide JVM argumentss
        logger.warning("Manifest does not provide JVM arguments, continuing with defaults")
        default_jvm_args = [
            '-Xmx2G',
            '-Xms512M',
            f'-Djava.library.path={NATIVES_DIR}',
            "-cp",
            classpath_str
        ]
        return default_jvm_args

    parsed_args = []
    classpath_str = pathsep.join(classpath)

    for arg in args:
        if isinstance(arg, str):
            arg = populate_jvm_placeholders(arg, classpath_str)
            parsed_args.append(arg)
            continue

        arg_rules = arg.get('rules')
        if arg_rules:
            allow = evalute_minecraft_manifest_rules(arg_rules)

            if not allow:
                continue

            value = arg['value']
            if isinstance(value, list):
                # <1.19 can have values as lists
                parsed_args.extend(populate_jvm_placeholders(item, classpath_str) for item in value)
            else:
                parsed_args.append(populate_jvm_placeholders(value, classpath_str))
            continue

    return parsed_args

def parse_game_arguments(data: dict, username: str, game_version: str, asset_index: str) -> List:
    # This is easier than doing a whole .get() and then if statements and all that
    try:
        args = data['arguments']['game']
    except KeyError:
        args = data['minecraftArguments']

    parsed_args = []

    raw_uuid = hashlib.md5(f"OfflinePlayer:{username}".encode("utf-8")).digest()
    uuid = uid.UUID(bytes=raw_uuid, version=3).hex

    for arg in args:
        # We currently don't need to focus on the feature arguments
        if isinstance(arg, str):
            parsed_args.append(populate_game_placeholders(arg, username=username, game_version=game_version, asset_index_name=asset_index, uuid=uuid))

    return parsed_args