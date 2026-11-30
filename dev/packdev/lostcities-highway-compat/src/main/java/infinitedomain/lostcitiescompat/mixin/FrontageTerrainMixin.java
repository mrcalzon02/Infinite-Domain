package infinitedomain.lostcitiescompat.mixin;

import infinitedomain.lostcitiescompat.InnerRingFrontage;
import mcjty.lostcities.varia.ChunkCoord;
import mcjty.lostcities.worldgen.ChunkDriver;
import mcjty.lostcities.worldgen.ChunkHeightmap;
import mcjty.lostcities.worldgen.lost.BuildingInfo;
import net.minecraft.core.Direction;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.StairBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.ChunkAccess;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(targets = "mcjty.lostcities.worldgen.LostCityTerrainFeature", remap = false)
abstract class FrontageTerrainMixin {
    @Shadow
    public abstract ChunkDriver getDriver();

    @Inject(method = "doCityChunk", at = @At("RETURN"))
    private void infiniteDomain$connectDoorToStreet(
        BuildingInfo info, ChunkHeightmap heightmap, ChunkAccess chunk, CallbackInfo callback
    ) {
        ChunkCoord coord = info.coord;
        InnerRingFrontage frontage = InnerRingFrontage.at(coord, info.profile);
        if (frontage == null) {
            return;
        }

        ChunkDriver driver = getDriver();
        int grade = info.getCityGroundLevel();
        int bottom = chunk.getMinBuildHeight();
        boolean street = frontage.isStreet(coord);
        if (street) {
            // The predefined street cells are reserved from the procedural road
            // grid. Make an east-west carriageway with sidewalks on both sides.
            for (int x = 0; x < 16; x++) {
                for (int z = 4; z <= 11; z++) {
                    BlockState surface = (z == 4 || z == 11 ? Blocks.ANDESITE : Blocks.COBBLED_DEEPSLATE)
                        .defaultBlockState();
                    pave(driver, x, grade, z, bottom, surface);
                }
            }
        }

        int entranceChunkX = frontage.lotX() + frontage.doorX() / 16;
        if (coord.chunkX() != entranceChunkX || (!street && coord.chunkZ() != frontage.lotZ())) {
            return;
        }
        BlockState sidewalk = Blocks.ANDESITE.defaultBlockState();
        BlockState ramp = Blocks.STONE_BRICK_STAIRS.defaultBlockState()
            .setValue(StairBlock.FACING, Direction.SOUTH);
        int doorX = frontage.doorX() % 16;
        for (int x = doorX; x <= doorX + 1; x++) {
            if (street) {
                pave(driver, x, grade + 1, 12, bottom, ramp);
                for (int z = 13; z < 16; z++) {
                    pave(driver, x, grade + 1, z, bottom, sidewalk);
                }
            } else if (info.hasBuilding) {
                for (int z = 0; z < frontage.doorZ(); z++) {
                    pave(driver, x, grade + 1, z, bottom, sidewalk);
                }
            }
        }
    }

    @Unique
    private static void pave(ChunkDriver driver, int x, int y, int z, int bottom, BlockState surface) {
        driver.current(x, y, z).block(surface);
        BlockState air = Blocks.AIR.defaultBlockState();
        driver.current(x, y + 1, z).block(air);
        driver.current(x, y + 2, z).block(air);
        for (int supportY = y - 1; supportY > bottom; supportY--) {
            driver.current(x, supportY, z);
            if (driver.getBlock().isSolid()) {
                break;
            }
            driver.block(Blocks.STONE_BRICKS.defaultBlockState());
        }
    }
}
