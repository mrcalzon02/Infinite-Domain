package infinitedomain.bootcompat.mixin;

import infinitedomain.bootcompat.ClientModelRepairs;
import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.TreeMap;
import java.util.function.Predicate;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.FallbackResourceManager;
import net.minecraft.server.packs.resources.Resource;
import org.slf4j.LoggerFactory;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * Fix the malformed installed resources at the resource boundary. Only exact
 * paths from the December 7 log and the affected mod's own resource pack match.
 * A valid higher-priority author or user resource is never rewritten.
 */
@Mixin(value = FallbackResourceManager.class, remap = false)
public abstract class ClientModelResourceMixin {
    @Unique private static final Map<String,String> infiniteDomain$modelPacks = Map.of(
        "tfmg:models/block/large_transformer/meow.json", "mod/tfmg",
        "trackwork:models/block/wheels.json", "mod/tracks",
        "mekanite_mobs:models/custom/mekaniteshield.json", "mod/mekanite_mobs",
        "mekanite_mobs:models/custom/mekaniteshieldblock.json", "mod/mekanite_mobs");
    @Unique private static final Set<String> infiniteDomain$radarOrphans = Set.of(
        "blockstates/radome.json", "blockstates/shield_jammer.json",
        "blockstates/siren.json", "blockstates/sky_radar.json",
        "blockstates/smart_mount.json", "blockstates/sonar_panel.json",
        "blockstates/sonar_bearing.json", "models/block/cannon_mount_radar.json",
        "models/block/shield_jammer.json", "models/block/sky_radar_mount.json",
        "models/block/smart_cannon_mount.json");

    @Unique private static Resource infiniteDomain$repair(ResourceLocation id, Resource source) {
        String key = id.toString();
        String pack = source.sourcePackId();
        boolean radar = "create_radar".equals(id.getNamespace()) && "mod/create_radar".equals(pack)
            && infiniteDomain$radarOrphans.contains(id.getPath());
        boolean model = pack.equals(infiniteDomain$modelPacks.get(key));
        if (!radar && !model) return source;
        try (var stream = source.open()) {
            byte[] raw = stream.readAllBytes();
            if (radar) {
                // These seven blockstate IDs do not exist in this release's
                // registry. Never discard a resource for a registered block.
                if (raw.length != 0) return source;
                if (id.getPath().startsWith("blockstates/")) {
                    String path = id.getPath().substring(12, id.getPath().length()-5);
                    if (BuiltInRegistries.BLOCK.containsKey(ResourceLocation.fromNamespaceAndPath("create_radar", path)))
                        return source;
                }
                return null;
            }
            String old = new String(raw, StandardCharsets.UTF_8);
            byte[] corrected = ClientModelRepairs.repair(key, old).getBytes(StandardCharsets.UTF_8);
            return new Resource(source.source(), () -> new ByteArrayInputStream(corrected), source::metadata);
        } catch (IOException | RuntimeException ex) {
            LoggerFactory.getLogger("InfiniteDomain/ClientModelCompatibility")
                .warn("Could not repair {} from {}; retaining original", id, pack, ex);
            return source;
        }
    }

    @Inject(method = "getResource", at = @At("RETURN"), cancellable = true, require = 1)
    private void infiniteDomain$repairSingle(ResourceLocation id,
            CallbackInfoReturnable<Optional<Resource>> cir) {
        var found = cir.getReturnValue();
        if (found.isPresent()) {
            var original = found.get();
            var repaired = infiniteDomain$repair(id, original);
            if (repaired != original) cir.setReturnValue(Optional.ofNullable(repaired));
        }
    }

    @Inject(method = "listResources", at = @At("RETURN"), cancellable = true, require = 1)
    private void infiniteDomain$repairListing(String path, Predicate<ResourceLocation> filter,
            CallbackInfoReturnable<Map<ResourceLocation,Resource>> cir) {
        var original = cir.getReturnValue();
        Map<ResourceLocation,Resource> updated = null;
        for (var entry : original.entrySet()) {
            var repaired = infiniteDomain$repair(entry.getKey(), entry.getValue());
            if (repaired == entry.getValue()) continue;
            if (updated == null) updated = new TreeMap<>(original);
            if (repaired == null) updated.remove(entry.getKey());
            else updated.put(entry.getKey(), repaired);
        }
        if (updated != null) cir.setReturnValue(updated);
    }

    @Inject(method = "listResourceStacks", at = @At("RETURN"), cancellable = true, require = 1)
    private void infiniteDomain$repairStacks(String path, Predicate<ResourceLocation> filter,
            CallbackInfoReturnable<Map<ResourceLocation,List<Resource>>> cir) {
        var original = cir.getReturnValue();
        Map<ResourceLocation,List<Resource>> updated = null;
        for (var entry : original.entrySet()) {
            List<Resource> replacement = new ArrayList<>();
            boolean changed = false;
            for (Resource resource : entry.getValue()) {
                Resource repaired = infiniteDomain$repair(entry.getKey(), resource);
                changed |= repaired != resource;
                if (repaired != null) replacement.add(repaired);
            }
            if (!changed) continue;
            if (updated == null) updated = new TreeMap<>(original);
            if (replacement.isEmpty()) updated.remove(entry.getKey());
            else updated.put(entry.getKey(), replacement);
        }
        if (updated != null) cir.setReturnValue(updated);
    }
}
