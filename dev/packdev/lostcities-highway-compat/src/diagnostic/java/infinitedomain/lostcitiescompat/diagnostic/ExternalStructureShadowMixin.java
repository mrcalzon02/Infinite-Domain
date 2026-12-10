package infinitedomain.lostcitiescompat.diagnostic;

import infinitedomain.lostcitiescompat.diagnosticbridge.ExternalStructureEvidence;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.StructureManager;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.StructureStart;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Observe the actual native placement entry; never cancel or change the start. */
@Mixin(value=StructureStart.class,remap=false)
abstract class ExternalStructureShadowMixin {
    @Inject(method="placeInChunk",at=@At("HEAD"))
    private void infiniteDomain$shadowStructure(WorldGenLevel level,StructureManager manager,
        ChunkGenerator generator,RandomSource random,BoundingBox clip,ChunkPos chunk,CallbackInfo ci){
        ExternalStructureEvidence.observe((StructureStart)(Object)this,level,chunk);
    }
}
