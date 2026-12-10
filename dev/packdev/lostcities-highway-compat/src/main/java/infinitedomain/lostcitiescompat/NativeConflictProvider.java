package infinitedomain.lostcitiescompat;

import java.util.*;
import static infinitedomain.lostcitiescompat.PlacementAdmission.*;

/** Partial world-scoped protection. Can report conflicts, never grant clearance.
 * Callers retain a revision-stamped session token. Invalidated tokens cannot republish.
 * Column claims deliberately cover the whole build height, not just visible architecture.
 */
public final class NativeConflictProvider {
    public static final class Token {
        private Token() {}
    }
    public record State(long revision,int columns,boolean saturated,boolean closed) {}
    public record Probe(long revision,Result result) {}
    private record Column(int x,int z) {}
    private final String world,dimension;
    private final int minY,maxY,limit;
    private final Map<Column,SortedSet<String>> columns=new HashMap<>();
    private long revision;
    private Token epoch=new Token();
    private boolean saturated,closed;
    public NativeConflictProvider(String world,String dimension,int minY,int maxY,int limit){
        Context c=new Context(world,dimension,"native-conflicts");
        if(minY>maxY||limit<1||limit>65536)throw new IllegalArgumentException("invalid limits");
        this.world=c.world();this.dimension=c.dimension();this.minY=minY;this.maxY=maxY;this.limit=limit;
    }
    public synchronized Token token(){return epoch;}
    public synchronized State state(){return new State(revision,columns.size(),saturated,closed);}
    public synchronized boolean record(Token token,int x0,int z0,int x1,int z1,String reason){
        if(closed||token!=epoch)return false;
        if(reason==null||reason.isBlank()||reason.length()>128||x0>x1||z0>z1
                ||x0<Math.floorDiv(Integer.MIN_VALUE,16)||z0<Math.floorDiv(Integer.MIN_VALUE,16)
                ||x1>Math.floorDiv(Integer.MAX_VALUE,16)||z1>Math.floorDiv(Integer.MAX_VALUE,16))
            throw new IllegalArgumentException("invalid claim");
        long nx=(long)x1-x0+1,nz=(long)z1-z0+1;
        if(nx>limit||nz>limit||nx*nz>limit){saturated=true;return false;}
        int added=0;
        for(int x=x0;x<=x1;x++)for(int z=z0;z<=z1;z++)if(!columns.containsKey(new Column(x,z)))added++;
        if(added>limit-columns.size()){saturated=true;return false;}
        for(int x=x0;x<=x1;x++)for(int z=z0;z<=z1;z++){
            SortedSet<String> reasons=columns.computeIfAbsent(new Column(x,z),k->new TreeSet<>());
            if(reasons.size()<16||reasons.contains(reason))reasons.add(reason);
            else saturated=true;
        }
        return true;
    }
    public synchronized void invalidate(){revision=Math.incrementExact(revision);epoch=new Token();columns.clear();saturated=false;}
    public synchronized void close(){invalidate();closed=true;}
    public synchronized Probe probe(Token token,Candidate candidate){
        Objects.requireNonNull(candidate);
        if(closed||token!=epoch)return unknown("stale_or_closed_session");
        if(!world.equals(candidate.context().world())||!dimension.equals(candidate.context().dimension()))
            return unknown("context_mismatch");
        if(!candidate.envelopeVerified()||candidate.writeEnvelope()==null)return unknown("unverified_write_envelope");
        Box b=candidate.writeEnvelope();
        List<Claim> claims=new ArrayList<>();
        for(var entry:columns.entrySet()){
            Column k=entry.getKey();
            Box column=new Box(k.x()*16,minY,k.z()*16,k.x()*16+15,maxY,k.z()*16+15);
            if(column.intersects(b))claims.add(new Claim("native-column:"+k.x()+","+k.z(),column));
        }
        Result r=evaluate(new Snapshot(candidate.context(),b,false,claims),candidate);
        if(r.decision()==Decision.ALLOW)throw new IllegalStateException("partial catalog admitted placement");
        if(r.decision()==Decision.UNKNOWN&&saturated)return unknown("partial_catalog_saturated");
        return new Probe(revision,r);
    }
    private Probe unknown(String reason){return new Probe(revision,new Result(Decision.UNKNOWN,reason,List.of()));}
}
