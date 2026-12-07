package infinitedomain.lostcitiescompat.mixin;

import com.llamalad7.mixinextras.injector.wrapmethod.WrapMethod;
import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import com.llamalad7.mixinextras.injector.wrapoperation.WrapOperation;
import java.util.IdentityHashMap;
import java.util.LinkedHashMap;
import java.util.Map;
import mcjty.lostcities.worldgen.ChunkDriver;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.WorldGenRegion;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.chunk.ChunkAccess;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;

/**
 * Lost Cities 8.4.1 writes spawner NBT while block placement is still buffered.
 * Later parts, railways, damage and debris may replace that block with air.
 * Publish the spawner payload only after the final city terrain buffer is applied.
 */
@Mixin(targets = "mcjty.lostcities.worldgen.LostCityTerrainFeature", remap = false)
abstract class SpawnerPlacementMixin {
    @Unique
    private static final ThreadLocal<Map<ChunkAccess, Map<BlockPos, CompoundTag>>>
        infiniteDomain$pendingSpawners = new ThreadLocal<>();

    @WrapMethod(method = "generate")
    private void infiniteDomain$beginSpawnerPlacement(
        WorldGenRegion region, ChunkAccess chunk, Operation<Void> original
    ) {
        var previous = infiniteDomain$pendingSpawners.get();
        infiniteDomain$pendingSpawners.set(new IdentityHashMap<>());
        try {
            original.call(region, chunk);
        } finally {
            if (previous == null) {
                infiniteDomain$pendingSpawners.remove();
            } else {
                infiniteDomain$pendingSpawners.set(previous);
            }
        }
    }

    @WrapOperation(
        method = {"handleSpawner", "handleBlockEntity"},
        at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/level/chunk/ChunkAccess;setBlockEntityNbt(Lnet/minecraft/nbt/CompoundTag;)V")
    )
    private void infiniteDomain$stageSpawnerPayload(
        ChunkAccess chunk, CompoundTag tag, Operation<Void> original
    ) {
        var pending = infiniteDomain$pendingSpawners.get();
        if (pending == null) {
            original.call(chunk, tag);
            return;
        }
        BlockPos pos = new BlockPos(tag.getInt("x"), tag.getInt("y"), tag.getInt("z"));
        if ("minecraft:mob_spawner".equals(tag.getString("id"))) {
            pending.computeIfAbsent(chunk, ignored -> new LinkedHashMap<>()).put(pos, tag.copy());
        } else {
            // A later explicit block entity at this position supersedes a staged spawner.
            var entries = pending.get(chunk);
            if (entries != null) {
                entries.remove(pos);
            }
            original.call(chunk, tag);
        }
    }

    @WrapOperation(
        method = "generate",
        at = @At(value = "INVOKE",
            target = "Lmcjty/lostcities/worldgen/ChunkDriver;actuallyGenerate(Lnet/minecraft/world/level/chunk/ChunkAccess;)V")
    )
    private void infiniteDomain$finishSpawnerPlacement(
        ChunkDriver driver, ChunkAccess chunk, Operation<Void> original
    ) {
        original.call(driver, chunk);
        var pending = infiniteDomain$pendingSpawners.get();
        if (pending == null) {
            return;
        }
        // This is generate's final buffer flush, not the intermediate flush in
        // generateBuilding. Preserve intact spawners and their original SpawnData.
        for (var chunkEntry : pending.entrySet()) {
            ChunkAccess target = chunkEntry.getKey();
            for (var entry : chunkEntry.getValue().entrySet()) {
                if (BlockEntityType.MOB_SPAWNER.isValid(target.getBlockState(entry.getKey()))) {
                    target.setBlockEntityNbt(entry.getValue());
                }
            }
        }
        pending.clear();
    }
}
