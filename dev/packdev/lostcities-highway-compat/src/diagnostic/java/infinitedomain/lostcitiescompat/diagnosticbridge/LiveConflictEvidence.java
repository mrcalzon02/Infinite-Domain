package infinitedomain.lostcitiescompat.diagnosticbridge;

import java.util.*;
import java.util.concurrent.atomic.AtomicInteger;
import infinitedomain.lostcitiescompat.NativeConflictProvider;
import static infinitedomain.lostcitiescompat.PlacementAdmission.*;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.WorldGenRegion;
import mcjty.lostcities.worldgen.lost.BuildingInfo;
import mcjty.lostcities.worldgen.lost.Railway;

/** Live diagnostic conflict hints, not authoritative placement clearance.
 * Native lifecycle cleanup closes all providers. Weak world keys avoid retaining worlds.
 */
public final class LiveConflictEvidence {
    private static final boolean ENABLED=Boolean.getBoolean("infinitedomain.lostcities.plannerEvidence");
    private static final int MAX_WORLDS=16;
    private static final Map<ServerLevel,Session> SESSIONS=new WeakHashMap<>();
    private static final AtomicInteger LOG_BUDGET=new AtomicInteger(128);
    private static final System.Logger LOG=System.getLogger("InfiniteDomain.LiveConflicts");
    private record Session(String world,String dimension,NativeConflictProvider provider){}
    private LiveConflictEvidence(){}
    private static synchronized Session session(ServerLevel level){
        Session s=SESSIONS.get(level);
        if(s!=null)return s;
        if(SESSIONS.size()>=MAX_WORLDS)return null;
        String id=UUID.randomUUID().toString(),dim=level.dimension().location().toString();
        s=new Session(id,dim,new NativeConflictProvider(id,dim,level.getMinBuildHeight(),level.getMaxBuildHeight()-1,16384));
        SESSIONS.put(level,s);
        return s;
    }
    public static synchronized void invalidateAll(){
        if(!ENABLED)return;
        int n=SESSIONS.size();
        for(Session s:SESSIONS.values())s.provider().close();
        SESSIONS.clear();
        LOG.log(System.Logger.Level.INFO,"ID_LIVE_CONFLICT_RESET sessions="+n);
    }
    public static void lot(WorldGenRegion region,BuildingInfo i){
        if(!ENABLED)return;
        try{
            int x=i.coord.chunkX(),z=i.coord.chunkZ();
            if(i.multiBuilding!=null){
                int a=Math.subtractExact(x,i.multiBuildingPos.x()),b=Math.subtractExact(z,i.multiBuildingPos.z());
                int w=i.multiBuilding.getDimX(),d=i.multiBuilding.getDimZ();
                if(w<1||d<1)throw new IllegalArgumentException("invalid multi dimensions");
                record(region.getLevel(),a,b,Math.addExact(a,w-1),Math.addExact(b,d-1),"multi");
            }
            if(i.hasBuilding||i.isStreetOrParkSection()||i.isPlannedRoad()||i.highwayXLevel>=0||i.highwayZLevel>=0
                ||i.xBridge||i.zBridge||i.xRailCorridor||i.zRailCorridor||i.railDungeon!=null)
                record(region.getLevel(),x,z,x,z,"lot_or_transport");
        }catch(RuntimeException failure){LOG.log(System.Logger.Level.WARNING,"Live conflict evidence failed",failure);}
    }
    public static void rail(WorldGenRegion region,BuildingInfo i,Railway.RailChunkInfo r){
        if(!ENABLED)return;
        try{if(!r.getType().name().equals("NONE"))record(region.getLevel(),i.coord.chunkX(),i.coord.chunkZ(),i.coord.chunkX(),i.coord.chunkZ(),"rail");}
        catch(RuntimeException failure){LOG.log(System.Logger.Level.WARNING,"Live conflict evidence failed",failure);}
    }
    private static synchronized void record(ServerLevel level,int x,int z,int xx,int zz,String reason){
        Session s=session(level);
        if(s==null){LOG.log(System.Logger.Level.WARNING,"Live conflict evidence failed: world limit");return;}
        var p=s.provider();var token=p.token();
        boolean accepted=p.record(token,x,z,xx,zz,reason);
        if(!accepted)return;
        if(LOG_BUDGET.getAndUpdate(n->n>0?n-1:0)>0){
            int y=level.getMinBuildHeight();
            Box b=new Box(x*16,y,z*16,x*16,y,z*16);
            var result=p.probe(token,new Candidate(new Context(s.world(),s.dimension(),"native-diagnostic"),List.of(b),b,true));
            LOG.log(System.Logger.Level.INFO,"ID_LIVE_CONFLICT_PROBE world="+s.world()+" dim="+s.dimension()
                +" chunk="+x+","+z+" columns="+p.state().columns()+" decision="+result.result().decision());
        }
    }
    /** A footprint intersection test only, not a verified write envelope or admission.
     * The synthetic candidate's envelope is the observed footprint itself.
     * Partial provider can only report CONFLICT or UNKNOWN.
     */
    public static synchronized Result probeFootprint(ServerLevel level,Box footprint){
        return probe(level,List.of(footprint),footprint,true);
    }
    /** Read-only preview. No session creation from a query and never ALLOW. */
    public static synchronized Result probe(ServerLevel level,List<Box> pieces,Box envelope,boolean verified){
        Session s=SESSIONS.get(level);
        if(s==null)return new Result(Decision.UNKNOWN,"no_live_session",List.of());
        return s.provider().probe(s.provider().token(),new Candidate(new Context(s.world(),s.dimension(),"native-preview"),pieces,envelope,verified)).result();
    }
}
