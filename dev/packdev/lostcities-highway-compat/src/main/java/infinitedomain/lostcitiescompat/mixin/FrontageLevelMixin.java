package infinitedomain.lostcitiescompat.mixin;

import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import com.llamalad7.mixinextras.injector.wrapoperation.WrapOperation;
import infinitedomain.lostcitiescompat.InnerRingFrontage;
import mcjty.lostcities.config.LostCityProfile;
import mcjty.lostcities.varia.ChunkCoord;
import mcjty.lostcities.worldgen.IDimensionInfo;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

@Mixin(targets = "mcjty.lostcities.worldgen.lost.BuildingInfo", remap = false)
abstract class FrontageLevelMixin {
    @WrapOperation(
        method = "getCityLevelLocked",
        at = @At(
            value = "INVOKE",
            target = "Lmcjty/lostcities/worldgen/lost/BuildingInfo;getCityLevelNormal("
                + "Lmcjty/lostcities/varia/ChunkCoord;Lmcjty/lostcities/worldgen/IDimensionInfo;"
                + "Lmcjty/lostcities/config/LostCityProfile;)I"
        )
    )
    private static int infiniteDomain$useOneFrontageGrade(
        ChunkCoord chunk, IDimensionInfo dimension, LostCityProfile profile, Operation<Integer> getLevel
    ) {
        InnerRingFrontage frontage = InnerRingFrontage.at(chunk, profile);
        if (frontage == null) {
            return getLevel.call(chunk, dimension, profile);
        }

        // Sample the native Lost Cities grade at the street beside the entrance.
        // Every cell of the lot and its reserved street use the same sample.
        ChunkCoord entranceStreet = new ChunkCoord(
            chunk.dimension(), frontage.lotX() + frontage.doorX() / 16, frontage.lotZ() - 1
        );
        return getLevel.call(entranceStreet, dimension, profile);
    }
}
