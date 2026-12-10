package infinitedomain.lostcitiescompat.diagnostic;

import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import com.llamalad7.mixinextras.injector.wrapoperation.WrapOperation;
import infinitedomain.lostcitiescompat.diagnosticbridge.LotEvidence;
import infinitedomain.lostcitiescompat.diagnosticbridge.LiveConflictEvidence;
import com.llamalad7.mixinextras.sugar.Local;
import net.minecraft.server.level.WorldGenRegion;
import mcjty.lostcities.varia.ChunkCoord;
import mcjty.lostcities.worldgen.IDimensionInfo;
import mcjty.lostcities.worldgen.lost.BuildingInfo;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

/** Observe the native result already requested by generate; do not query the planner again. */
@Mixin(targets="mcjty.lostcities.worldgen.LostCityTerrainFeature",remap=false)
abstract class NativeLotEvidenceMixin {
    @WrapOperation(method="generate",at=@At(value="INVOKE",
        target="Lmcjty/lostcities/worldgen/lost/BuildingInfo;getBuildingInfo(Lmcjty/lostcities/varia/ChunkCoord;Lmcjty/lostcities/worldgen/IDimensionInfo;)Lmcjty/lostcities/worldgen/lost/BuildingInfo;"))
    private BuildingInfo infiniteDomain$observeLot(ChunkCoord coord,IDimensionInfo provider,Operation<BuildingInfo> original,@Local(argsOnly=true) WorldGenRegion region){
        BuildingInfo info=original.call(coord,provider);
        LotEvidence.observe(info);
        LiveConflictEvidence.lot(region,info);
        return info;
    }
    @WrapOperation(method="generate",at=@At(value="INVOKE",
        target="Lmcjty/lostcities/worldgen/lost/BuildingInfo;getRailInfo()Lmcjty/lostcities/worldgen/lost/Railway$RailChunkInfo;"))
    private mcjty.lostcities.worldgen.lost.Railway.RailChunkInfo infiniteDomain$observeRail(BuildingInfo info,
        Operation<mcjty.lostcities.worldgen.lost.Railway.RailChunkInfo> original,@Local(argsOnly=true) WorldGenRegion region){
        var rail=original.call(info);
        LotEvidence.rail(info,rail);
        LiveConflictEvidence.rail(region,info,rail);
        return rail;
    }
}
