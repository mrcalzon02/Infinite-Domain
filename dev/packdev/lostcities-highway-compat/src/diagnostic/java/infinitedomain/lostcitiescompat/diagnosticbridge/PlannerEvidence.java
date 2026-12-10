package infinitedomain.lostcitiescompat.diagnosticbridge;

import java.util.*;
import java.util.concurrent.atomic.AtomicInteger;
import infinitedomain.lostcitiescompat.NativePlannerGrid;
import infinitedomain.lostcitiescompat.NativePlannerGrid.*;
import mcjty.lostcities.varia.ChunkCoord;
import mcjty.lostcities.worldgen.lost.MultiChunk;
import mcjty.lostcities.worldgen.lost.cityassets.MultiBuilding;

/** Observes completed native grids only. Never invokes planner construction or writes chunks. */
public final class PlannerEvidence {
    private static final boolean ENABLED=Boolean.getBoolean("infinitedomain.lostcities.plannerEvidence");
    private static final AtomicInteger BUDGET=new AtomicInteger(128);
    private static final ThreadLocal<Scope> CURRENT=new ThreadLocal<>();
    private static final System.Logger LOG=System.getLogger("InfiniteDomain.NativePlanner");
    public record Scope(MultiChunk owner,ChunkCoord origin,int side,Scope previous,List<Lot> lots,boolean log) {}
    private PlannerEvidence(){}
    public static Scope open(MultiChunk owner,ChunkCoord origin,int side){
        if(!ENABLED)return null;
        boolean log=BUDGET.getAndUpdate(n->n>0?n-1:0)>0;
        if(!log&&CURRENT.get()==null)return null;
        Scope s=new Scope(owner,origin,side,CURRENT.get(),new ArrayList<>(),log);
        CURRENT.set(s);return s;
    }
    public static void record(MultiChunk owner,MultiBuilding building,int x,int z){
        Scope s=CURRENT.get();
        if(s==null||!s.log()||s.owner()!=owner)return;
        if(s.lots().size()<=NativePlannerGrid.MAX_SIDE*NativePlannerGrid.MAX_SIDE)
            s.lots().add(new Lot(building.getName(),x,z,building.getDimX(),building.getDimZ()));
    }
    public static void finish(Scope s,MultiChunk result){
        if(!s.log())return;
        try {
            if(result!=s.owner()||s.side()<1||s.side()>NativePlannerGrid.MAX_SIDE)
                throw new IllegalArgumentException("unexpected completed grid");
            Cell[] actual=new Cell[s.side()*s.side()];
            for(int x=0;x<s.side();x++)for(int z=0;z<s.side();z++){
                Object mb=result.getMultiBuilding(s.origin().offset(x,z));
                if(mb!=null){
                    NativePlannerCell cell=(NativePlannerCell)mb;
                    actual[x*s.side()+z]=new Cell(cell.infiniteDomain$asset(),cell.infiniteDomain$offsetX(),cell.infiniteDomain$offsetZ());
                }
            }
            Result r=NativePlannerGrid.verify(s.side(),s.lots(),actual);
            String prefix="dim="+s.origin().dimension().location()+" origin="+s.origin().chunkX()+","+s.origin().chunkZ();
            LOG.log(System.Logger.Level.INFO,"ID_NATIVE_PLANNER_GRID "+prefix+" side="+r.side()+" occupied="+r.occupied()
                +" owners="+r.owners()+" verified="+r.gridVerified()+" issues="+r.issues().size());
            if(r.gridVerified())for(Lot l:r.lots())
                LOG.log(System.Logger.Level.INFO,"ID_NATIVE_PLANNER_LOT "+prefix+" asset="+l.asset()+" local="+l.x()+","+l.z()
                    +" size="+l.width()+","+l.depth());
        }catch(RuntimeException failure){
            LOG.log(System.Logger.Level.WARNING,"Planner evidence failed",failure);
        }
    }
    public static void close(Scope s){if(s.previous()==null)CURRENT.remove();else CURRENT.set(s.previous());}
}
