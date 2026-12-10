package infinitedomain.lostcitiescompat;

import java.util.*;
import static infinitedomain.lostcitiescompat.PlacementAdmission.*;
import static infinitedomain.lostcitiescompat.NativeOccupancy.*;
import static infinitedomain.lostcitiescompat.NativeOccupancyCollector.*;

/** Bounded, atomic index of already-known native write owners.
 * A native provider must certify the ENTIRE supplied domain, including external
 * origins and terrain adaptation. No chunk loading or inference of completeness.
 * One instance per world session/dimension. Synchronize native mutations on
 * this instance and invalidate before changing occupancy.
 */
public final class NativeOccupancyIndex implements Source {
    public record Publication(boolean published, String reason, long revision, int chunks, int references) {}
    private final String world, dimension;
    private long revision = -1;
    private Box coverage;
    private Map<String, Claim> owners = Map.of();
    private Map<Chunk, List<String>> indexes = Map.of();

    public NativeOccupancyIndex(String world, String dimension) {
        Context c = new Context(world, dimension, "validation");
        this.world = c.world();
        this.dimension = c.dimension();
    }

    /** Invalidate before native occupancy changes. Stale data is never served. */
    public synchronized void invalidate() {
        revision = Math.incrementExact(revision);
        clear();
    }

    /** Replace the snapshot, or invalidate it on any rejected publication.
     * The coverage must be whole chunks horizontally. Native owners may extend
     * beyond it; their complete, unclipped envelopes are retained.
     */
    public synchronized Publication publish(Box domain, boolean complete, List<Claim> catalog) {
        invalidate();
        if (!complete || domain == null || catalog == null) return reject("incomplete_native_catalog");
        if (Math.floorMod(domain.minX(),16)!=0 || Math.floorMod(domain.minZ(),16)!=0
                || Math.floorMod(domain.maxX(),16)!=15 || Math.floorMod(domain.maxZ(),16)!=15)
            return reject("unaligned_coverage");
        int x0=Math.floorDiv(domain.minX(),16), x1=Math.floorDiv(domain.maxX(),16);
        int z0=Math.floorDiv(domain.minZ(),16), z1=Math.floorDiv(domain.maxZ(),16);
        long count=((long)x1-x0+1)*((long)z1-z0+1);
        if (count>MAX_CHUNKS) return reject("coverage_limit");
        if (catalog.size()>MAX_OWNERS) return reject("owner_limit");
        Map<String,Claim> byId=new HashMap<>();
        Map<Chunk,List<String>> tiles=new HashMap<>();
        int refs=0;
        for (Claim claim:catalog) {
            if (claim==null) return reject("invalid_owner");
            if (byId.putIfAbsent(claim.owner(),claim)!=null) return reject("duplicate_owner");
            Box b=claim.envelope();
            if (!domain.intersects(b)) continue;
            int ax=Math.max(x0,Math.floorDiv(b.minX(),16)), bx=Math.min(x1,Math.floorDiv(b.maxX(),16));
            int az=Math.max(z0,Math.floorDiv(b.minZ(),16)), bz=Math.min(z1,Math.floorDiv(b.maxZ(),16));
            long n=((long)bx-ax+1)*((long)bz-az+1);
            if (n>MAX_REFERENCES-refs) return reject("reference_limit");
            refs+=(int)n;
            for(int x=ax;x<=bx;x++) for(int z=az;z<=bz;z++)
                tiles.computeIfAbsent(new Chunk(x,z),ignored->new ArrayList<>()).add(claim.owner());
        }
        tiles.replaceAll((chunk, ids)->ids.stream().sorted().toList());
        owners=Map.copyOf(byId);
        indexes=Map.copyOf(tiles);
        coverage=domain;
        return new Publication(true,"complete_native_catalog",revision,(int)count,refs);
    }

    @Override public synchronized long revision() { return revision; }
    @Override public synchronized Optional<Index> index(Context context,Chunk chunk,int minY,int maxY) {
        if (!matches(context) || coverage==null || chunk==null || minY>maxY
                || minY<coverage.minY() || maxY>coverage.maxY()
                || chunk.x()<Math.floorDiv(coverage.minX(),16) || chunk.x()>Math.floorDiv(coverage.maxX(),16)
                || chunk.z()<Math.floorDiv(coverage.minZ(),16) || chunk.z()>Math.floorDiv(coverage.maxZ(),16))
            return Optional.empty();
        List<String> ids=indexes.getOrDefault(chunk,List.of()).stream().filter(id->{
            Box b=owners.get(id).envelope();
            return b.minY()<=maxY && b.maxY()>=minY;
        }).toList();
        return Optional.of(new Index(context,revision,chunk,minY,maxY,true,ids));
    }

    @Override public synchronized Optional<Owner> owner(Context context,String id) {
        if (!matches(context) || coverage==null || id==null) return Optional.empty();
        Claim c=owners.get(id);
        return c==null?Optional.empty():Optional.of(new Owner(context,revision,c,true));
    }
    private boolean matches(Context c) { return c!=null && world.equals(c.world()) && dimension.equals(c.dimension()); }
    private void clear() { coverage=null; owners=Map.of(); indexes=Map.of(); }
    private Publication reject(String reason) { return new Publication(false,reason,revision,0,0); }
}
