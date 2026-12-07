package infinitedomain.bootcompat.mixin;

import net.minecraft.core.HolderLookup;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** Fluid-only recipes have no item output; the Recipe API uses EMPTY, never null. */
@Pseudo
@Mixin(targets = {
    "com.st0x0ef.stellaris.common.data.recipes.FuelRefineryRecipe",
    "com.st0x0ef.stellaris.common.data.recipes.WaterSeparatorRecipe"
}, remap = false)
public abstract class StellarisFluidRecipeMixin {
    @Inject(method = "getResultItem", at = @At("RETURN"), cancellable = true, require = 1)
    private void infiniteDomain$nonNullItemResult(HolderLookup.Provider registries,
            CallbackInfoReturnable<ItemStack> cir) {
        if (cir.getReturnValue() == null) cir.setReturnValue(ItemStack.EMPTY);
    }
}
