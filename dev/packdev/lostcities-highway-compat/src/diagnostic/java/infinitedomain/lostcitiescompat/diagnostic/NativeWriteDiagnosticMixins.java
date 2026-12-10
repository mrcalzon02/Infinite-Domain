package infinitedomain.lostcitiescompat.diagnostic;

import java.util.concurrent.atomic.AtomicInteger;
import com.llamalad7.mixinextras.injector.wrapmethod.WrapMethod;
import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import com.llamalad7.mixinextras.injector.wrapoperation.WrapOperation;
import com.llamalad7.mixinextras.sugar.Share;
import com.llamalad7.mixinextras.sugar.ref.LocalRef;
import infinitedomain.lostcitiescompat.NativeWriteTrace;
import infinitedomain.lostcitiescompat.NativeWriteTrace.Kind;
import infinitedomain.lostcitiescompat.NativeWriteTrace.Phase;
import infinitedomain.lostcitiescompat.NativeOccupancy.Chunk;
import infinitedomain.lostcitiescompat.PlacementAdmission.Context;
import mcjty.lostcities.worldgen.IDimensionInfo;
import mcjty.lostcities.varia.ChunkCoord;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.WorldGenRegion;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.BulkSectionAccess;
import net.minecraft.world.level.chunk.ChunkAccess;
import net.minecraft.world.level.chunk.LevelChunkSection;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

/** Staged diagnostic source only. Not part of the production build or mixin configuration. */
final class TraceSession {
    private static final boolean ENABLED = Boolean.getBoolean("infinitedomain.lostcities.writeTrace");
    private static final AtomicInteger REMAINING = new AtomicInteger(128);
    private static final System.Logger LOG = System.getLogger("InfiniteDomain.NativeWriteTrace");

    private TraceSession() {}

    static NativeWriteTrace.Scope open(WorldGenRegion region, ChunkAccess chunk) {
        if (!ENABLED || REMAINING.getAndUpdate(n -> n > 0 ? n-1 : 0) <= 0) return null;
        // Diagnostic identity only, never an authoritative reservation context.
        var level=region.getLevel();
        var context=new Context("diagnostic-"+Integer.toUnsignedString(System.identityHashCode(level)),
            level.dimension().location().toString(),"generation");
        return NativeWriteTrace.open(context,new Chunk(chunk.getPos().x,chunk.getPos().z),16);
    }

    static void direct(boolean accepted, int x, int y, int z) {
        NativeWriteTrace.record(accepted?Kind.DIRECT_ACCEPTED:Kind.DIRECT_REJECTED,x,y,z);
    }

    static void finish(NativeWriteTrace.Scope scope) {
        scope.close();
        LOG.log(System.Logger.Level.INFO,"ID_NATIVE_WRITE_TRACE {0}",scope.summary());
    }
}

@Mixin(targets="mcjty.lostcities.worldgen.LostCityTerrainFeature",remap=false)
abstract class GenerationWriteTraceMixin {
    @WrapMethod(method="generate")
    private void infiniteDomain$traceGeneration(WorldGenRegion region, ChunkAccess chunk, Operation<Void> original) {
        NativeWriteTrace.Scope scope=TraceSession.open(region,chunk);
        if(scope==null){original.call(region,chunk);return;}
        try {
            original.call(region,chunk);
            scope.returnedNormally();
        } finally {
            try { TraceSession.finish(scope); }
            catch(RuntimeException diagnosticFailure) {
                // Diagnostics must not replace an original native exception.
                System.getLogger("InfiniteDomain.NativeWriteTrace").log(System.Logger.Level.WARNING,
                    "Write trace finalization failed",diagnosticFailure);
            }
        }
    }
}

@Mixin(targets="mcjty.lostcities.worldgen.ChunkDriver$SectionCache",remap=false)
abstract class SectionWriteTraceMixin {
    @WrapOperation(method="generate",at=@At(value="INVOKE",
        target="Lnet/minecraft/world/level/chunk/BulkSectionAccess;getSection(Lnet/minecraft/core/BlockPos;)Lnet/minecraft/world/level/chunk/LevelChunkSection;"))
    private LevelChunkSection infiniteDomain$sectionOrigin(BulkSectionAccess bulk, BlockPos pos,
        Operation<LevelChunkSection> original,@Share("idTraceSection") LocalRef<BlockPos> origin) {
        LevelChunkSection section=original.call(bulk,pos);
        if(NativeWriteTrace.active()) origin.set(pos.immutable());
        return section;
    }

    @WrapOperation(method="generate",at=@At(value="INVOKE",
        target="Lnet/minecraft/world/level/chunk/LevelChunkSection;setBlockState(IIILnet/minecraft/world/level/block/state/BlockState;Z)Lnet/minecraft/world/level/block/state/BlockState;"))
    private BlockState infiniteDomain$sectionWrite(LevelChunkSection section,int x,int y,int z,
        BlockState state,boolean lock,Operation<BlockState> original,@Share("idTraceSection") LocalRef<BlockPos> origin) {
        BlockState old=original.call(section,x,y,z,state,lock);
        if(NativeWriteTrace.active()) {
            BlockPos base=origin.get();
            if(base==null) NativeWriteTrace.warnUnknownPath();
            else NativeWriteTrace.record(old==state?Kind.SECTION_UNCHANGED:Kind.SECTION_CHANGED,
                base.getX()+x,base.getY()+y,base.getZ()+z);
        }
        return old;
    }
}

@Mixin(targets="mcjty.lostcities.worldgen.ChunkDriver",remap=false)
abstract class AdjacentWriteTraceMixin {
    @WrapOperation(method="updateAdjacent",at=@At(value="INVOKE",
        target="Lnet/minecraft/world/level/LevelAccessor;setBlock(Lnet/minecraft/core/BlockPos;Lnet/minecraft/world/level/block/state/BlockState;I)Z"))
    private boolean infiniteDomain$neighborWrite(LevelAccessor level,BlockPos pos,BlockState state,int flags,
        Operation<Boolean> original) {
        if(!NativeWriteTrace.active()) return original.call(level,pos,state,flags);
        int x=pos.getX(),y=pos.getY(),z=pos.getZ();
        boolean accepted=original.call(level,pos,state,flags);
        TraceSession.direct(accepted,x,y,z);
        return accepted;
    }
}

@Mixin(targets="mcjty.lostcities.worldgen.ChunkFixer",remap=false)
abstract class PostFlushWriteTraceMixin {
    @WrapMethod(method="fix")
    private static void infiniteDomain$traceFix(IDimensionInfo info,ChunkCoord coord,Operation<Void> original) {
        NativeWriteTrace.phase(Phase.POST_FLUSH);
        original.call(info,coord);
    }

    @WrapMethod(method="executePostTodo")
    private static void infiniteDomain$traceTodo(ChunkCoord coord,IDimensionInfo info,Operation<Void> original) {
        NativeWriteTrace.phase(Phase.POST_TODO);
        // Deferred Runnable callbacks are not yet comprehensively instrumented.
        NativeWriteTrace.warnUnknownPath();
        original.call(coord,info);
    }

    @WrapOperation(method="createVineStrip",at=@At(value="INVOKE",
        target="Lnet/minecraft/world/level/LevelAccessor;setBlock(Lnet/minecraft/core/BlockPos;Lnet/minecraft/world/level/block/state/BlockState;I)Z"),require=2)
    private static boolean infiniteDomain$vineWrite(LevelAccessor level,BlockPos pos,BlockState state,int flags,
        Operation<Boolean> original) {
        if(!NativeWriteTrace.active()) return original.call(level,pos,state,flags);
        int x=pos.getX(),y=pos.getY(),z=pos.getZ();
        boolean accepted=original.call(level,pos,state,flags);
        TraceSession.direct(accepted,x,y,z);
        return accepted;
    }
}
