package infinitedomain.lostcitiescompat.diagnostic;
import infinitedomain.lostcitiescompat.diagnosticbridge.LiveConflictEvidence;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
@Mixin(targets="mcjty.lostcities.worldgen.LostCityFeature",remap=false)
abstract class NativeConflictLifecycleMixin {
    @Inject(method="cleanUpInternal",at=@At("HEAD"))
    private void infiniteDomain$invalidateNativeConflicts(CallbackInfo ci){
        LiveConflictEvidence.invalidateAll();
    }
}
