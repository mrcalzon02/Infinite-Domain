package infinitedomain.lostcitiescompat.diagnosticbridge;

import java.util.concurrent.atomic.AtomicInteger;
import mcjty.lostcities.worldgen.lost.BuildingInfo;
import mcjty.lostcities.worldgen.lost.Railway;

/** Already-materialized native planning fields; no calls to lazy neighbor or height calculators. */
public final class LotEvidence {
    private static final boolean ENABLED=Boolean.getBoolean("infinitedomain.lostcities.plannerEvidence");
    private static final AtomicInteger REMAINING=new AtomicInteger(512);
    private static final System.Logger LOG=System.getLogger("InfiniteDomain.NativeLots");
    private LotEvidence(){}
    private static String prefix(BuildingInfo i){
        return "dim="+i.coord.dimension().location()+" chunk="+i.coord.chunkX()+","+i.coord.chunkZ();
    }
    public static void observe(BuildingInfo i){
        if(!ENABLED||REMAINING.getAndUpdate(n->n>0?n-1:0)<=0)return;
        try {
            var id=i.getBuildingId();
            String asset=id==null?"none":id.toString();
            String multi=i.multiBuilding==null?"none":i.multiBuilding.getId().toString();
            int mx=i.multiBuilding==null?0:i.multiBuildingPos.x();
            int mz=i.multiBuilding==null?0:i.multiBuildingPos.z();
            int mw=i.multiBuilding==null?0:i.multiBuilding.getDimX();
            int md=i.multiBuilding==null?0:i.multiBuilding.getDimZ();
            LOG.log(System.Logger.Level.INFO,"ID_NATIVE_LOT "+prefix(i)
                +" city="+i.isCity+" building="+i.hasBuilding+" asset="+asset
                +" multi="+multi+" offset="+mx+","+mz+" size="+mw+","+md
                +" ground="+i.getCityGroundLevel()+" floors="+i.getNumFloors()+" cellars="+i.getNumCellars()
                +" road="+i.plannedRoadType.name()+" street="+i.isStreetOrParkSection()
                +" highway="+i.highwayXLevel+","+i.highwayZLevel
                +" bridgeCandidate="+(i.xBridge||i.zBridge)+" corridorCandidate="+(i.xRailCorridor||i.zRailCorridor)
                +" railDungeonCandidate="+(i.railDungeon!=null));
        }catch(RuntimeException failure){LOG.log(System.Logger.Level.WARNING,"Native lot evidence failed",failure);}
    }
    public static void rail(BuildingInfo i,Railway.RailChunkInfo rail){
        if(!ENABLED||REMAINING.get()<1)return;
        try{
            LOG.log(System.Logger.Level.INFO,"ID_NATIVE_RAIL "+prefix(i)+" type="+rail.getType().name()+" level="+rail.getLevel());
        }catch(RuntimeException failure){LOG.log(System.Logger.Level.WARNING,"Native lot evidence failed",failure);}
    }
}
