package infinitedomain.lostcitiescompat.diagnostic;

import java.util.*;
import com.llamalad7.mixinextras.injector.wrapmethod.WrapMethod;
import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import infinitedomain.lostcitiescompat.diagnosticbridge.NativePlannerCell;
import infinitedomain.lostcitiescompat.diagnosticbridge.PlannerEvidence;
import mcjty.lostcities.varia.ChunkCoord;
import mcjty.lostcities.worldgen.IDimensionInfo;
import mcjty.lostcities.worldgen.lost.MultiChunk;
import mcjty.lostcities.worldgen.lost.cityassets.MultiBuilding;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.gen.Accessor;

@Mixin(targets="mcjty.lostcities.worldgen.lost.MultiChunk$MB",remap=false)
interface PlannerCellMixin extends NativePlannerCell {
    @Override @Accessor("name") String infiniteDomain$asset();
    @Override @Accessor("offsetX") int infiniteDomain$offsetX();
    @Override @Accessor("offsetZ") int infiniteDomain$offsetZ();
}

@Mixin(value=MultiChunk.class,remap=false)
abstract class NativePlannerGridMixin {
    @Shadow @Final private ChunkCoord topleft;
    @Shadow @Final private int areasize;
    @WrapMethod(method="calculateBuildings")
    private MultiChunk infiniteDomain$observePlan(IDimensionInfo provider,Operation<MultiChunk> original) {
        MultiChunk self=(MultiChunk)(Object)this;
        var scope=PlannerEvidence.open(self,topleft,areasize);
        if(scope==null)return original.call(provider);
        try {
            MultiChunk result=original.call(provider);
            PlannerEvidence.finish(scope,result);
            return result;
        } finally {PlannerEvidence.close(scope);}
    }
    @WrapMethod(method="placeBuilding")
    private void infiniteDomain$observeLot(MultiBuilding building,int x,int z,Operation<Void> original) {
        original.call(building,x,z);
        PlannerEvidence.record((MultiChunk)(Object)this,building,x,z);
    }
}
