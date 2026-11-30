package infinitedomain.lostcitiescompat;

import mcjty.lostcities.config.LostCityProfile;
import mcjty.lostcities.varia.ChunkCoord;
import net.minecraft.world.level.Level;

public record InnerRingFrontage(int lotX, int lotZ, int width, int depth, int doorX, int doorZ) {
    // These are the buildable lots and north-facing thresholds in the two
    // spawn_ring predefined city assets. Coordinates in the lot are in blocks.
    private static final InnerRingFrontage NORTHEAST = new InnerRingFrontage(6, 6, 2, 2, 6, 5);
    private static final InnerRingFrontage SOUTHWEST = new InnerRingFrontage(-10, -10, 3, 3, 18, 4);

    public static InnerRingFrontage at(ChunkCoord chunk, LostCityProfile profile) {
        if (!Level.OVERWORLD.equals(chunk.dimension()) || !"infinite_domain".equals(profile.getName())) {
            return null;
        }
        if (NORTHEAST.contains(chunk)) {
            return NORTHEAST;
        }
        return SOUTHWEST.contains(chunk) ? SOUTHWEST : null;
    }

    private boolean contains(ChunkCoord chunk) {
        return isStreet(chunk) || (chunk.chunkX() >= lotX && chunk.chunkX() < lotX + width
            && chunk.chunkZ() >= lotZ && chunk.chunkZ() < lotZ + depth);
    }

    public boolean isStreet(ChunkCoord chunk) {
        return chunk.chunkZ() == lotZ - 1 && chunk.chunkX() >= lotX - 1 && chunk.chunkX() <= lotX + width;
    }
}
