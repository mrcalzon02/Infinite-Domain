package infinitedomain.lostcitiescompat;

import java.util.*;
import static infinitedomain.lostcitiescompat.PlacementAdmission.*;
import static infinitedomain.lostcitiescompat.NativeOccupancy.*;

/** Read-only collection boundary. Source must use already available native data, never load chunks. */
public final class NativeOccupancyCollector {
    private NativeOccupancyCollector() {}
    public static final int MAX_OWNERS = 16384, MAX_REFERENCES = 65536;
    public record Index(Context context, long epoch, Chunk chunk, int minY, int maxY,
                        boolean complete, List<String> owners) {
        public Index { owners = List.copyOf(owners); }
    }
    public record Owner(Context context, long epoch, Claim claim, boolean envelopeVerified) {}
    public interface Source {
        /** Monotonic revision of native occupancy; must change when any relevant data changes. */
        long revision();
        /** Include ALL intersecting native write owners, not just vanilla structure references. */
        Optional<Index> index(Context context, Chunk chunk, int minY, int maxY);
        /** Resolve complete write bounds, including terrain adaptation, by stable owner identity. */
        Optional<Owner> owner(Context context, String id);
    }
    public record CollectionResult(Assembly assembly, int indexesRead, int ownersResolved) {}

    public static CollectionResult collect(Context context, long epoch, Box coverage, Source source) {
        Objects.requireNonNull(context); Objects.requireNonNull(coverage); Objects.requireNonNull(source);
        int x0=Math.floorDiv(coverage.minX(),16), x1=Math.floorDiv(coverage.maxX(),16);
        int z0=Math.floorDiv(coverage.minZ(),16), z1=Math.floorDiv(coverage.maxZ(),16);
        long required=((long)x1-x0+1)*((long)z1-z0+1);
        int reads=0, references=0;
        Map<String,Claim> resolved=new HashMap<>();
        Map<String,Integer> intersectingReferences=new HashMap<>();
        List<Observation> observations=new ArrayList<>();
        if(epoch<0 || required>MAX_CHUNKS) return defer(context,coverage,epoch<0?"invalid_epoch":"coverage_limit",required,0,0);
        if(source.revision()!=epoch) return defer(context,coverage,"source_revision_mismatch",required,0,0);
        for(int x=x0;x<=x1;x++) for(int z=z0;z<=z1;z++) {
            Chunk chunk=new Chunk(x,z);
            Optional<Index> value=source.index(context,chunk,coverage.minY(),coverage.maxY());
            reads++;
            if(value.isEmpty()) return defer(context,coverage,"index_unavailable",required,reads,resolved.size());
            Index i=value.get();
            if(!context.equals(i.context()) || i.epoch()!=epoch || !chunk.equals(i.chunk()))
                return defer(context,coverage,"index_identity_mismatch",required,reads,resolved.size());
            if(!i.complete() || i.minY()>coverage.minY() || i.maxY()<coverage.maxY())
                return defer(context,coverage,"index_incomplete",required,reads,resolved.size());
            if(i.owners().size()>MAX_REFERENCES-references)
                return defer(context,coverage,"reference_limit",required,reads,resolved.size());
            references+=i.owners().size();
            Box tile=new Box(x*16,coverage.minY(),z*16,x*16+15,coverage.maxY(),z*16+15);
            List<Claim> claims=new ArrayList<>();
            for(String id:new TreeSet<>(i.owners())) {
                if(id.isBlank()) return defer(context,coverage,"invalid_owner_id",required,reads,resolved.size());
                Claim claim=resolved.get(id);
                if(claim==null) {
                    if(resolved.size()>=MAX_OWNERS) return defer(context,coverage,"owner_limit",required,reads,resolved.size());
                    Optional<Owner> found=source.owner(context,id);
                    if(found.isEmpty()) return defer(context,coverage,"owner_unavailable",required,reads,resolved.size());
                    Owner o=found.get();
                    if(!context.equals(o.context()) || o.epoch()!=epoch || o.claim()==null || !id.equals(o.claim().owner()))
                        return defer(context,coverage,"owner_identity_mismatch",required,reads,resolved.size());
                    if(!o.envelopeVerified()) return defer(context,coverage,"owner_envelope_unverified",required,reads,resolved.size());
                    claim=o.claim(); resolved.put(id,claim);
                }
                if(tile.intersects(claim.envelope())) {
                    claims.add(claim);
                    intersectingReferences.merge(id,1,Integer::sum);
                }
            }
            observations.add(new Observation(context,epoch,chunk,coverage.minY(),coverage.maxY(),true,claims));
        }
        if(source.revision()!=epoch) return defer(context,coverage,"source_changed_during_collection",required,reads,resolved.size());
        // A complete index must name every known owner intersecting its chunk and requested height.
        // Count unique intersecting references, so duplicates and irrelevant extra IDs cannot mask omissions.
        for(Claim claim:resolved.values()) {
            Box b=claim.envelope();
            if(b.maxY()<coverage.minY() || b.minY()>coverage.maxY()) continue;
            long nx=Math.max(0L,(long)Math.min(x1,Math.floorDiv(b.maxX(),16))-Math.max(x0,Math.floorDiv(b.minX(),16))+1);
            long nz=Math.max(0L,(long)Math.min(z1,Math.floorDiv(b.maxZ(),16))-Math.max(z0,Math.floorDiv(b.minZ(),16))+1);
            if(nx*nz!=intersectingReferences.getOrDefault(claim.owner(),0))
                return defer(context,coverage,"owner_reference_incomplete",required,reads,resolved.size());
        }
        return new CollectionResult(assemble(context,epoch,coverage,observations),reads,resolved.size());
    }
    private static CollectionResult defer(Context c,Box b,String reason,long required,int reads,int owners) {
        return new CollectionResult(new Assembly(new Snapshot(c,b,false,List.of()),reason,required,0),reads,owners);
    }
}
