package infinitedomain.lostcitiescompat;

import java.util.*;

/** Read-only reconstruction of native multibuilding ownership from successful planner placements.
 * A validated horizontal grid does not certify vertical write bounds or empty lots.
 */
public final class NativePlannerGrid {
    private NativePlannerGrid() {}
    public static final int MAX_SIDE=128;
    public record Lot(String asset,int x,int z,int width,int depth) {
        public Lot { Objects.requireNonNull(asset); }
    }
    public record Cell(String asset,int offsetX,int offsetZ) {}
    public record Result(boolean gridVerified,int side,int occupied,int owners,List<String> issues,List<Lot> lots) {
        public Result { issues=List.copyOf(issues);lots=List.copyOf(lots); }
        public boolean placementAuthorized(){return false;}
    }
    public static Result verify(int side,List<Lot> placements,Cell[] actual) {
        if(side<1||side>MAX_SIDE||actual==null||actual.length!=side*side||placements==null||placements.size()>side*side)
            return new Result(false,side,0,0,List.of("invalid_grid"),List.of());
        Cell[] projected=new Cell[actual.length];
        List<String> issues=new ArrayList<>();
        for(Lot lot:placements) {
            if(lot==null||lot.asset().isBlank()||lot.x()<0||lot.z()<0||lot.width()<1||lot.depth()<1||
                (long)lot.x()+lot.width()>side||(long)lot.z()+lot.depth()>side) {
                issues.add("invalid_lot");continue;
            }
            for(int x=0;x<lot.width();x++)for(int z=0;z<lot.depth();z++) {
                int i=(lot.x()+x)*side+lot.z()+z;
                if(projected[i]!=null){issues.add("overlap");continue;}
                projected[i]=new Cell(lot.asset(),x,z);
            }
        }
        int occupied=0;
        for(int i=0;i<actual.length;i++){
            if(actual[i]!=null)occupied++;
            if(!Objects.equals(projected[i],actual[i]))issues.add("cell_mismatch:"+i);
        }
        return new Result(issues.isEmpty(),side,occupied,placements.size(),issues,
            issues.isEmpty()?placements:List.of());
    }
}
