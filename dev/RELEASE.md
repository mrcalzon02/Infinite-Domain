# Infinite Domain release package

Use the `Infinite-Domain-<version>-CurseForge.zip` asset with the CurseForge desktop app’s **Import** option. If the app asks which files to import, choose **All Files** to load the pack’s required Infinite Domain companion mods. The ZIP includes the NeoForge and Minecraft versions, the CurseForge dependency pins, and the pack’s runtime overrides.

The combined Last Days resource pack stays in the local authoring install pending redistribution clearance. New profiles use the mods’ default textures and Infinite Domain’s bundled KubeJS and companion-mod assets.

The release uses an Infinite Domain Cyberspace assembly diagram and original Space Industry and Darknet Anchor art. Darknet creatures and Cyberware items use textures supplied at runtime by Minecraft and the pinned mods, alongside Infinite Domain's own overlays.

Build and check a package from a committed revision with Git and Python 3.11 or later.

```powershell
python dev/scripts/build_release.py --ref HEAD --version 1.0.0
```

Add `--check-install` when building from the playable checkout to verify the installed dependency and companion JARs against the selected revision. The script writes the ZIP and its SHA-256 sidecar under `build/releases/`. The package is a desktop profile import for distribution through GitHub.
