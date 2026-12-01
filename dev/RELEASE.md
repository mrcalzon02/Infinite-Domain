# Infinite Domain release package

Use the `Infinite-Domain-<version>-CurseForge.zip` asset with the CurseForge desktop app’s **Import** option. If the app asks which files to import, choose **All Files** to load the pack’s required Infinite Domain companion mods. The ZIP includes the NeoForge and Minecraft versions, the CurseForge dependency pins, and the pack’s runtime overrides.

The import includes the combined `LAST_DAYS_INFINITE_DOMAIN_1.21.1.zip` and enables it by default. The release also includes the original Infinite Domain artwork and companion mods. The nested Last Days archive retains its license, credits, and porting notes.

Build and check a package from a committed revision with Git and Python 3.11 or later.

```powershell
python dev/scripts/build_release.py --ref HEAD --version 1.0.1
```

Add `--check-install` when building from the playable checkout to verify the installed dependency and companion JARs against the selected revision. The script writes the ZIP and its SHA-256 sidecar under `build/releases/`. The package is a desktop profile import for distribution through GitHub.

The builder uses the exact runtime ZIP from `resourcepacks/` and verifies it against `dev/last-days-release.json`. From a separate checkout, extract the nested resource pack from the GitHub release and pass its path with `--resource-pack`.
