package infinitedomain.bootcompat.mixin;

import infinitedomain.bootcompat.PathAssetAliases;
import java.io.InputStream;
import java.nio.file.Path;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.PackResources;
import net.minecraft.server.packs.PathPackResources;
import net.minecraft.server.packs.resources.IoSupplier;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** Expose known misnamed assets using valid identifiers at both listing and lookup. */
@Mixin(value = PathPackResources.class, remap = false)
public abstract class PathAssetAliasesMixin {
    @Inject(method = "lambda$listPath$5(Ljava/nio/file/Path;Ljava/lang/String;Lnet/minecraft/server/packs/PackResources$ResourceOutput;Ljava/nio/file/Path;)V",
        at = @At("HEAD"), cancellable = true, require = 1)
    private static void infiniteDomain$listAlias(Path namespaceRoot, String namespace,
            PackResources.ResourceOutput output, Path file, CallbackInfo ci) {
        ResourceLocation alias = PathAssetAliases.aliasFor(namespaceRoot, namespace, file);
        if (alias == null) return;
        if (!PathAssetAliases.preferCanonical(namespaceRoot, alias, file)) {
            output.accept(alias, IoSupplier.create(file));
        }
        ci.cancel();
    }

    @Inject(method = "getResource(Lnet/minecraft/resources/ResourceLocation;Ljava/nio/file/Path;)Lnet/minecraft/server/packs/resources/IoSupplier;",
        at = @At("RETURN"), cancellable = true, require = 1)
    private static void infiniteDomain$lookupAlias(ResourceLocation id, Path namespaceRoot,
            CallbackInfoReturnable<IoSupplier<InputStream>> cir) {
        if (cir.getReturnValue() != null) return;
        Path original = PathAssetAliases.originalFor(id, namespaceRoot);
        if (original != null) cir.setReturnValue(IoSupplier.create(original));
    }
}
