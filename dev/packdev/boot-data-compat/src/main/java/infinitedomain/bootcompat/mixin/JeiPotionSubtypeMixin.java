package infinitedomain.bootcompat.mixin;

import mezz.jei.api.ingredients.IIngredientTypeWithSubtypes;
import mezz.jei.api.ingredients.subtypes.ISubtypeInterpreter;
import mezz.jei.library.ingredients.subtypes.SubtypeInterpreters;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.level.material.Fluid;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Create and multiple integrations register identical potion interpreters.
 * Keep the first equivalent registration; do not discard different interpreters.
 */
@Pseudo
@Mixin(targets = "mezz.jei.library.load.registration.SubtypeRegistration", remap = false)
public abstract class JeiPotionSubtypeMixin {
    @Shadow @Final private SubtypeInterpreters interpreters;

    @Inject(method = "registerSubtypeInterpreter(Lmezz/jei/api/ingredients/IIngredientTypeWithSubtypes;Ljava/lang/Object;Lmezz/jei/api/ingredients/subtypes/ISubtypeInterpreter;)V",
        at = @At("HEAD"), cancellable = true, require = 1)
    private <B,I> void infiniteDomain$registerPotionOnce(IIngredientTypeWithSubtypes<B,I> type,
            B base, ISubtypeInterpreter<I> interpreter, CallbackInfo ci) {
        if (!(base instanceof Fluid fluid) || interpreter == null || type == null) return;
        var key = BuiltInRegistries.FLUID.getKey(fluid);
        if (key == null || !"create".equals(key.getNamespace())
                || !("potion".equals(key.getPath()) || "flowing_potion".equals(key.getPath()))) return;
        if (!"com.simibubi.create.compat.jei.PotionFluidSubtypeInterpreter".equals(interpreter.getClass().getName())) return;
        if (!type.getIngredientBaseClass().isInstance(base)) return;
        var existing = interpreters.getFromBase(type, base);
        if (existing != null && existing.getClass() == interpreter.getClass()) ci.cancel();
    }
}
