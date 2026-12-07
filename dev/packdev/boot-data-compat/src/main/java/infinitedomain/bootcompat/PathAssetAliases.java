package infinitedomain.bootcompat;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Map;
import java.util.stream.Collectors;
import java.util.stream.StreamSupport;
import net.minecraft.resources.ResourceLocation;

/** Explicit aliases for malformed filenames found in the pinned December 7 mod set.
 * The original mod JAR and every asset byte remain unchanged.
 */
public final class PathAssetAliases {
    private PathAssetAliases() {}

    private static final Map<String,String> ALIASES = Map.ofEntries(
        Map.entry("createaeronauticscarworks:sounds/four_line_engine/maxRPM.ogg", "sounds/four_line_engine/maxrpm.ogg"),
        Map.entry("createaeronauticscarworks:models/block/steering_wheel/full model/Steering_Dashboard.json", "models/block/steering_wheel/full_model/steering_dashboard.json"),
        Map.entry("createaeronauticscarworks:models/block/four_line_engine/full model/four_line_engine.json", "models/block/four_line_engine/full_model/four_line_engine.json"),
        Map.entry("createpropulsion:sounds/thruster_loop_OLD.ogg", "sounds/thruster_loop_old.ogg"),
        Map.entry("createcybernetics:textures/gui/tablet - Copy.png", "textures/gui/tablet_-_copy.png"),
        Map.entry("createcybernetics:textures/gui/creativeExpansion.png", "textures/gui/creativeexpansion.png"),
        Map.entry("createcybernetics:textures/gui/componentBox.png", "textures/gui/componentbox.png"),
        Map.entry("createcybernetics:textures/gui/blueprintArchive.png", "textures/gui/blueprintarchive.png"),
        Map.entry("createcybernetics:textures/entity/trims/wayfinder _slim_full_body.png", "textures/entity/trims/wayfinder__slim_full_body.png"),
        Map.entry("stellaris:textures/gui/tablet/profile_page_hover .png", "textures/gui/tablet/profile_page_hover_.png"),
        Map.entry("create_submarine:textures/entity/mooring hook.png", "textures/entity/mooring_hook.png"),
        Map.entry("spore:textures/gui/icons/journal_gui_ripped_PREVIEW.png", "textures/gui/icons/journal_gui_ripped_preview.png")
    );
    private static final Map<String,String> ORIGINALS = ALIASES.entrySet().stream()
        .collect(Collectors.toUnmodifiableMap(e -> e.getKey().substring(0,e.getKey().indexOf(':')+1)+e.getValue(),
            e -> e.getKey().substring(e.getKey().indexOf(':')+1)));

    private static boolean isAssets(Path namespaceRoot, String namespace) {
        Path parent = namespaceRoot.getParent();
        return parent != null && parent.getFileName() != null
            && "assets".equals(parent.getFileName().toString())
            && namespaceRoot.getFileName() != null
            && namespace.equals(namespaceRoot.getFileName().toString());
    }

    public static ResourceLocation aliasFor(Path namespaceRoot, String namespace, Path file) {
        if (!isAssets(namespaceRoot, namespace)) return null;
        String raw = StreamSupport.stream(namespaceRoot.relativize(file).spliterator(), false)
            .map(Path::toString).collect(Collectors.joining("/"));
        String alias = ALIASES.get(namespace+":"+raw);
        return alias == null ? null : ResourceLocation.fromNamespaceAndPath(namespace, alias);
    }

    public static Path originalFor(ResourceLocation id, Path namespaceRoot) {
        if (!isAssets(namespaceRoot, id.getNamespace())) return null;
        String raw = ORIGINALS.get(id.toString());
        if (raw == null) return null;
        Path original = namespaceRoot.resolve(raw);
        return Files.isRegularFile(original) ? original : null;
    }

    /** A real valid resource wins if a future version ships both names. */
    public static boolean preferCanonical(Path namespaceRoot, ResourceLocation alias, Path original) {
        Path canonical = namespaceRoot.resolve(alias.getPath());
        if (!Files.isRegularFile(canonical)) return false;
        try { return !Files.isSameFile(canonical, original); }
        catch (java.io.IOException e) { return true; }
    }
}
