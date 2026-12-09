package infinitedomain.lostcitiescompat;

import java.util.*;
import net.minecraft.core.registries.Registries;
import net.minecraft.server.level.WorldGenRegion;
import net.minecraft.world.level.chunk.ChunkAccess;
import net.minecraft.world.level.chunk.status.ChunkStatus;
import net.minecraft.world.level.levelgen.structure.Structure;

/** Developer-only FEATURES-stage survey. Never authorizes placement or loads chunks. */
public final class NativeReferenceSurvey {
    private NativeReferenceSurvey() {}
    public record Cell(int x, int z) {}
    public record Box(int minX, int minY, int minZ, int maxX, int maxY, int maxZ) {}
    public record Start(String id, Cell origin, String status, List<Box> pieces) {
        public Start { pieces = List.copyOf(pieces); }
    }
    public record Reference(Cell cell, Start start) {}
    public record Report(long requestedCells, List<Cell> unavailable, List<Reference> references) {
        public Report { unavailable = List.copyOf(unavailable); references = List.copyOf(references); }
        public boolean placementAuthorized() { return false; }
    }
    private record Key(String id, Cell origin) {}

    public static Report survey(WorldGenRegion region, int minX, int minZ, int maxX, int maxZ) {
        Objects.requireNonNull(region);
        long width = (long)maxX-minX+1, depth = (long)maxZ-minZ+1;
        if (width < 1 || depth < 1 || width > 4096 || depth > 4096 || width*depth > 4096)
            throw new IllegalArgumentException("survey domain must contain 1..4096 cells");
        var center = region.getCenter();
        var registry = region.registryAccess().registryOrThrow(Registries.STRUCTURE);
        Map<Cell, Optional<ChunkAccess>> chunks = new HashMap<>();
        Map<Key, Start> starts = new HashMap<>();
        List<Cell> missing = new ArrayList<>();
        List<Reference> refs = new ArrayList<>();
        for (long x=minX; x<=maxX; x++) for (long z=minZ; z<=maxZ; z++) {
            Cell cell = new Cell((int)x,(int)z);
            ChunkAccess chunk = read(region, center.x, center.z, cell, chunks);
            if (chunk == null) { missing.add(cell); continue; }
            for (var entry : chunk.getAllReferences().entrySet()) {
                var key = registry.getResourceKey(entry.getKey());
                String id = key.map(k -> k.location().toString()).orElse("<unregistered>");
                for (long packed : entry.getValue().toLongArray()) {
                    Cell origin = new Cell((int)packed, (int)(packed >>> 32));
                    Start start = key.isEmpty() ? new Start(id,origin,"unregistered_structure",List.of())
                        : starts.computeIfAbsent(new Key(id,origin), k -> resolve(region,center.x,center.z,k,entry.getKey(),chunks));
                    refs.add(new Reference(cell,start));
                }
            }
        }
        refs.sort(Comparator.comparingInt((Reference r)->r.cell().x()).thenComparingInt(r->r.cell().z())
            .thenComparing(r->r.start().id()).thenComparingInt(r->r.start().origin().x()).thenComparingInt(r->r.start().origin().z()));
        return new Report(width*depth,missing,refs);
    }
    private static ChunkAccess read(WorldGenRegion region,int cx,int cz,Cell cell,Map<Cell,Optional<ChunkAccess>> cache) {
        if (Math.abs((long)cell.x()-cx)>1 || Math.abs((long)cell.z()-cz)>1) return null;
        return cache.computeIfAbsent(cell,c->Optional.ofNullable(region.getChunk(c.x(),c.z(),ChunkStatus.STRUCTURE_REFERENCES,false))).orElse(null);
    }
    private static Start resolve(WorldGenRegion region,int cx,int cz,Key key,Structure structure,Map<Cell,Optional<ChunkAccess>> cache) {
        ChunkAccess chunk=read(region,cx,cz,key.origin(),cache);
        if (chunk==null) return new Start(key.id(),key.origin(),"start_unavailable",List.of());
        var start=chunk.getStartForStructure(structure);
        if (start==null || !start.isValid() || start.getChunkPos().x!=key.origin().x() || start.getChunkPos().z!=key.origin().z())
            return new Start(key.id(),key.origin(),"start_missing_or_mismatched",List.of());
        List<Box> pieces=start.getPieces().stream().map(p->{var b=p.getBoundingBox();return new Box(b.minX(),b.minY(),b.minZ(),b.maxX(),b.maxY(),b.maxZ());}).toList();
        return new Start(key.id(),key.origin(),pieces.isEmpty()?"empty_start":"piece_bounds_only",pieces);
    }
}
