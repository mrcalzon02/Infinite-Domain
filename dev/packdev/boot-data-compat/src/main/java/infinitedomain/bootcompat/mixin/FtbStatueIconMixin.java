package infinitedomain.bootcompat.mixin;

import java.util.Optional;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.Resource;
import net.minecraft.server.packs.resources.ResourceManager;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

/** Replace the legacy marker only when the new-format statue icon exists. */
@Pseudo
@Mixin(targets = "dev.ftb.mods.ftblibrary.icon.EntityIconLoader", remap = false)
public abstract class FtbStatueIconMixin {
    @Redirect(method = "prepare(Lnet/minecraft/server/packs/resources/ResourceManager;Lnet/minecraft/util/profiling/ProfilerFiller;)Ljava/util/Map;",
        at = @At(value = "INVOKE", target = "Lnet/minecraft/server/packs/resources/ResourceManager;getResource(Lnet/minecraft/resources/ResourceLocation;)Ljava/util/Optional;", ordinal = 0), require = 1)
    private Optional<Resource> infiniteDomain$preferModernStatueIcon(ResourceManager manager, ResourceLocation id) {
        if ("ftblibrary:textures/faces/iceandfire/stone_statue.invisible".equals(id.toString())
                && manager.getResource(ResourceLocation.parse("ftblibrary:textures/faces/iceandfire/stone_statue.json")).isPresent()) {
            return Optional.empty();
        }
        return manager.getResource(id);
    }
}
