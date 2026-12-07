package infinitedomain.bootcompat.mixin;

import java.util.Collection;
import java.util.Set;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.ItemStack;
import org.slf4j.LoggerFactory;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Some optional integrations publish AIR or zero-count stacks in their
 * creative tabs. Remove only those non-items after the native generator
 * and mod events finish, before creative search or JEI consumes the result.
 */
@Mixin(value = CreativeModeTab.class, remap = false)
public abstract class CreativeTabContentsMixin {
    @Shadow private Collection<ItemStack> displayItems;
    @Shadow private Set<ItemStack> displayItemsSearchTab;

    @Inject(method = "buildContents", at = @At("RETURN"), require = 1)
    private void infiniteDomain$removeInvalidEntries(
            CreativeModeTab.ItemDisplayParameters parameters, CallbackInfo ci) {
        int removed = infiniteDomain$removeEmpty(displayItems);
        int searchRemoved = infiniteDomain$removeEmpty(displayItemsSearchTab);
        if (removed != 0 || searchRemoved != 0) {
            var tab = (CreativeModeTab) (Object) this;
            LoggerFactory.getLogger("InfiniteDomain/CreativeTabCompatibility").warn(
                "Removed invalid empty stacks from creative tab {}: display={}, search={}",
                BuiltInRegistries.CREATIVE_MODE_TAB.getKey(tab), removed, searchRemoved);
        }
    }

    @Unique
    private static int infiniteDomain$removeEmpty(Collection<ItemStack> entries) {
        // Do not call mutating operations on immutable, empty collections.
        int before = entries.size();
        if (entries.stream().anyMatch(ItemStack::isEmpty)) {
            entries.removeIf(ItemStack::isEmpty);
        }
        return before - entries.size();
    }
}
