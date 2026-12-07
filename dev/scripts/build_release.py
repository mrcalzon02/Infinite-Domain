"""Build a CurseForge import ZIP for a committed Infinite Domain revision."""

import argparse
import hashlib
import io
import json
import re
import shutil
import subprocess
import tarfile
import zipfile
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[2]
RESOURCE_PACK_LOCK = "dev/last-days-release.json"
OVERRIDES = (
    "config", "datapacks", "defaultconfigs", "kubejs", "mods",
    "LICENSE", "DARKNET-ASSETS-LICENSE.md",
)
LOCAL_CONFIG = {
    "config/create_submarine_client_state.json",
    "config/forgeendertech/cached.dat",
    "config/roughlyenoughitems/favorites.json5",
    "config/roughlyenoughitems/hints.json",
    "config/sodium-fingerprint.json",
}


LOSTCITIES_COMPAT_JAR = "infinite-domain-lostcities-highway-compat-1.0.0.jar"
LOSTCITIES_MIXIN_CONFIG = "infinite_domain_lostcities_highway_compat.mixins.json"
LOSTCITIES_MIXIN_SOURCE = ("dev/packdev/lostcities-highway-compat/src/main/resources/"
                          + LOSTCITIES_MIXIN_CONFIG)


BOOT_COMPAT_JAR = "infinite-domain-boot-data-compat-1.0.0.jar"
BOOT_COMPAT_MIXIN_CONFIG = "infinite_domain_boot_data_compat.mixins.json"
BOOT_COMPAT_MIXIN_SOURCE = ("dev/packdev/boot-data-compat/src/main/resources/"
                            + BOOT_COMPAT_MIXIN_CONFIG)


def verify_companion(content, expected_config, jar_name, config_name):
    """Reject a committed companion JAR that omits the selected revision's mixins."""
    config = json.loads(expected_config)
    with zipfile.ZipFile(io.BytesIO(content)) as jar:
        entries = set(jar.namelist())
        if config_name not in entries or jar.read(config_name) != expected_config:
            raise ValueError(f"Stale {jar_name}: rebuild from selected revision (mixin config differs)")
        package = config["package"].replace(".", "/")
        for side in ("mixins", "client", "server"):
            for name in config.get(side, []):
                member = f"{package}/{name.replace('.', '/')}.class"
                if member not in entries:
                    raise ValueError(f"Stale {jar_name}: missing compiled mixin {member}")


def verify_lostcities_compat(content, expected_config):
    verify_companion(content, expected_config, LOSTCITIES_COMPAT_JAR, LOSTCITIES_MIXIN_CONFIG)


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def digest(path, algorithm):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, algorithm).hexdigest()


def dependencies(instance):
    pins = {}
    projects = set()
    for addon in instance["installedAddons"]:
        filename = addon["fileNameOnDisk"]
        if not addon["isEnabled"] or addon["packageType"] != 6:
            continue
        file = addon["installedFile"]
        project_id = addon["addonID"]
        file_id = file["id"]
        if (not filename.endswith(".jar") or not file["isAvailable"]
                or file["projectId"] != project_id or min(project_id, file_id) <= 0):
            raise ValueError(f"Invalid CurseForge file pin for {filename}")
        if filename.casefold() in pins or project_id in projects:
            raise ValueError(f"Duplicate CurseForge project or JAR: {filename}")
        projects.add(project_id)
        pins[filename.casefold()] = (filename, addon)
    if not pins:
        raise ValueError("The release requires CurseForge mod dependencies")
    return pins


def verify_install(pins, owned_mods):
    mods_dir = ROOT / "mods"
    expected = set(pins) | {name.casefold() for name in owned_mods}
    actual = {path.name.casefold() for path in mods_dir.glob("*.jar") if path.is_file()}
    if expected != actual:
        raise ValueError(f"Local mod inventory differs. Missing: {sorted(expected - actual)}. "
                         f"Extra: {sorted(actual - expected)}.")
    for filename, addon in pins.values():
        file = mods_dir / filename
        recorded = addon["installedFile"]
        sha1 = next(entry["value"] for entry in recorded["hashes"] if entry["type"] == 1)
        if file.stat().st_size != recorded["fileLength"] or digest(file, "sha1") != sha1:
            raise ValueError(f"Local CurseForge JAR differs from its file pin: {filename}")
    for name, sha256 in owned_mods.items():
        if digest(mods_dir / name, "sha256") != sha256:
            raise ValueError(f"Local project JAR differs from the committed JAR: {name}")


def zip_info(name):
    entry = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
    entry.compress_type = zipfile.ZIP_DEFLATED
    entry.create_system = 0
    entry.external_attr = 0o100644 << 16
    return entry


def build_tracked_resource_pack(commit, source_tree, destination):
    """Package exactly the committed resource tree; no dependency on a stale local ZIP."""
    prefix = PurePosixPath(source_tree)
    if prefix.is_absolute() or ".." in prefix.parts or prefix.parts[0] != "resourcepacks":
        raise ValueError("Unexpected tracked resource pack source")
    names = set()
    with TemporaryDirectory() as temp:
        tar_path = Path(temp) / "pack.tar"
        with tar_path.open("wb") as stream:
            subprocess.run(["git", "-C", str(ROOT), "archive", "--format=tar",
                            commit, "--", source_tree], stdout=stream, check=True)
        with tarfile.open(tar_path, "r|") as source, zipfile.ZipFile(destination, "w") as pack:
            for member in source:
                if member.isdir():
                    continue
                rel = PurePosixPath(member.name).relative_to(prefix)
                name = rel.as_posix()
                if not member.isfile() or rel.is_absolute() or ".." in rel.parts:
                    raise ValueError(f"Unexpected resource pack entry: {member.name}")
                if name.casefold() in names:
                    raise ValueError(f"Case-insensitive resource path collision: {name}")
                if name.startswith("assets/") and "/optifine/" not in name:
                    if not re.fullmatch(r"assets/[a-z0-9_.-]+/[a-z0-9_./-]+", name):
                        raise ValueError(f"Invalid runtime resource path: {name}")
                names.add(name.casefold())
                with source.extractfile(member) as stream, pack.open(zip_info(name), "w") as out:
                    shutil.copyfileobj(stream, out)
    return destination


def write_resource_pack(archive, commit, resource_pack):
    if not git("ls-tree", "--name-only", commit, "--", RESOURCE_PACK_LOCK):
        if resource_pack is not None:
            raise ValueError("The selected revision does not pin a Last Days archive")
        return set()

    lock = json.loads(git("show", f"{commit}:{RESOURCE_PACK_LOCK}"))
    filename = lock["file"]
    with TemporaryDirectory() as temporary:
        if "sourceTree" in lock:
            if resource_pack is not None:
                raise ValueError("This revision builds Last Days from its committed source; external ZIP overrides are not accepted")
            source = build_tracked_resource_pack(commit, lock["sourceTree"], Path(temporary) / filename)
        else:
            source = resource_pack or ROOT / "resourcepacks" / filename
            if not source.is_file():
                raise ValueError(f"Missing the pinned Last Days resource pack: {source}")
            if digest(source, "sha256") != lock["sha256"]:
                raise ValueError(f"Last Days resource pack does not match its release checksum: {source}")
        with zipfile.ZipFile(source) as pack:
            for name in ("pack.mcmeta", "LICENSE.txt", "credits.txt"):
                pack.getinfo(name)
            invalid = pack.testzip()
            if invalid is not None:
                raise ValueError(f"Last Days resource pack integrity check failed: {invalid}")
        path = f"resourcepacks/{filename}"
        entry = zip_info(f"overrides/{path}")
        entry.compress_type = zipfile.ZIP_STORED
        entry.file_size = source.stat().st_size
        with source.open("rb") as contents, archive.open(entry, "w") as destination:
            shutil.copyfileobj(contents, destination)

    selected = [*lock["basePacks"], f"file/{filename}"]
    archive.writestr(
        zip_info("overrides/options.txt"),
        f"version:{lock['optionsDataVersion']}\n"
        f"resourcePacks:{json.dumps(selected, separators=(',', ':'))}\n"
        "incompatibleResourcePacks:[]\n",
    )
    return {path.casefold(), "options.txt"}


def build(revision, version, output, check_install, resource_pack):
    commit = git("rev-parse", "--verify", "--end-of-options", f"{revision}^{{commit}}").decode().strip()
    instance = json.loads(git("show", f"{commit}:minecraftinstance.json").decode("utf-8-sig"))
    pins = dependencies(instance)
    lostcities_config = (git("show", f"{commit}:{LOSTCITIES_MIXIN_SOURCE}")
                         if git("ls-tree", "--name-only", commit, "--", LOSTCITIES_MIXIN_SOURCE)
                         else None)
    boot_config = (git("show", f"{commit}:{BOOT_COMPAT_MIXIN_SOURCE}")
                   if git("ls-tree", "--name-only", commit, "--", BOOT_COMPAT_MIXIN_SOURCE)
                   else None)
    loader = instance["baseModLoader"]
    if (not loader["name"].startswith("neoforge-")
            or loader["minecraftVersion"] != instance["gameVersion"]):
        raise ValueError("The committed instance must pin Minecraft and NeoForge")
    manifest = {
        "minecraft": {
            "version": instance["gameVersion"],
            "modLoaders": [{"id": loader["name"], "primary": True}],
        },
        "manifestType": "minecraftModpack",
        "manifestVersion": 1,
        "name": "Infinite Domain",
        "version": version,
        "author": "Infinite Domain Project contributors",
        "files": sorted((
            {"projectID": addon["addonID"], "fileID": addon["installedFile"]["id"], "required": True}
            for _, addon in pins.values()
        ), key=lambda entry: entry["projectID"]),
        "overrides": "overrides",
    }

    output.mkdir(parents=True, exist_ok=True)
    filename = f"Infinite-Domain-{version}-CurseForge.zip"
    owned_mods = {}
    archive_names = set()
    with TemporaryDirectory(dir=output) as temporary:
        archive_path = Path(temporary) / filename
        with zipfile.ZipFile(archive_path, "w") as archive:
            archive.writestr(zip_info("manifest.json"), json.dumps(manifest, indent=2) + "\n")
            archive_names.update(write_resource_pack(archive, commit, resource_pack))
            source_path = Path(temporary) / "source.tar"
            with source_path.open("wb") as source:
                subprocess.run(["git", "-C", str(ROOT), "archive", "--format=tar", commit, "--", *OVERRIDES],
                               stdout=source, check=True)
            with tarfile.open(source_path, "r|") as source:
                for member in source:
                    path = PurePosixPath(member.name)
                    if member.isdir() or member.name in LOCAL_CONFIG or path.suffix == ".bak":
                        continue
                    if not member.isfile() or path.is_absolute() or ".." in path.parts:
                        raise ValueError(f"Unexpected release path: {member.name}")
                    if path.parts[0] == "mods":
                        if len(path.parts) != 2 or not path.match("mods/infinite-domain-*.jar"):
                            raise ValueError(f"Unexpected override mod: {member.name}")
                        with source.extractfile(member) as stream:
                            content = stream.read()
                        if path.name == LOSTCITIES_COMPAT_JAR and lostcities_config is not None:
                            verify_lostcities_compat(content, lostcities_config)
                        if path.name == BOOT_COMPAT_JAR and boot_config is not None:
                            verify_companion(content, boot_config, BOOT_COMPAT_JAR, BOOT_COMPAT_MIXIN_CONFIG)
                        owned_mods[path.name] = hashlib.sha256(content).hexdigest()
                        archive.writestr(zip_info(f"overrides/{path}"), content)
                    else:
                        with source.extractfile(member) as stream, archive.open(
                            zip_info(f"overrides/{path}"), "w"
                        ) as destination:
                            shutil.copyfileobj(stream, destination)
                    if member.name.casefold() in archive_names:
                        raise ValueError(f"Duplicate release path: {member.name}")
                    archive_names.add(member.name.casefold())
        if lostcities_config is not None and LOSTCITIES_COMPAT_JAR not in owned_mods:
            raise ValueError(f"Missing required companion JAR: {LOSTCITIES_COMPAT_JAR}")
        if boot_config is not None and BOOT_COMPAT_JAR not in owned_mods:
            raise ValueError(f"Missing required companion JAR: {BOOT_COMPAT_JAR}")
        if not owned_mods:
            raise ValueError("The release must contain the project-built JARs")
        if check_install:
            verify_install(pins, owned_mods)
        with zipfile.ZipFile(archive_path) as archive:
            invalid_member = archive.testzip()
            if invalid_member is not None:
                raise ValueError(f"ZIP integrity check failed: {invalid_member}")
        sha256 = digest(archive_path, "sha256")
        checksum_path = Path(temporary) / f"{filename}.sha256"
        checksum_path.write_text(f"{sha256}  {filename}\n", encoding="ascii", newline="\n")
        archive_path.replace(output / filename)
        checksum_path.replace(output / checksum_path.name)

    print(f"{commit}: {len(pins)} CurseForge mods, {len(owned_mods)} project mods, "
          f"{len(archive_names)} override files")
    print(f"{sha256}  {output / filename}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref", default="HEAD", help="Committed revision to package")
    parser.add_argument("--version", required=True, help="Version for the manifest and ZIP filename")
    parser.add_argument("--output", type=Path, default=ROOT / "build" / "releases")
    parser.add_argument("--resource-pack", type=Path, help="Path to the pinned Last Days runtime ZIP")
    parser.add_argument("--check-install", action="store_true", help="Check installed JARs against the release")
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.-]+)?", args.version):
        parser.error("--version must be a version such as 1.0.0 or 1.0.0-rc.1")
    build(args.ref, args.version, args.output.resolve(), args.check_install, args.resource_pack)


if __name__ == "__main__":
    main()
