package infinitedomain.lostcitiescompat;

import java.util.*;
import static infinitedomain.lostcitiescompat.PlacementAdmission.*;
import static infinitedomain.lostcitiescompat.PlacementBatch.*;

public final class PlacementBatchTest {
    private static final Context A = new Context("w", "d", "a");
    private static final Context B = new Context("w", "d", "b");
    private static final Box AREA = new Box(-100,-64,-100,100,319,100);
    private static final Box LOT = new Box(12,64,0,20,80,15);
    private static final Box ADJ = new Box(21,64,0,30,80,15);
    private static int tests;
    private static void check(boolean v, String label) { if (!v) throw new AssertionError(label); tests++; }
    private static Request req(String id, int p, Context c, Box b, Claim... claims) {
        return new Request(id,p,new Snapshot(c,AREA,true,List.of(claims)),new Candidate(c,List.of(b),b,true));
    }
    private static Plan run(Request... requests) { return plan("w","d",true,List.of(),List.of(requests)); }
    private static Decision decision(Plan p, String id) {
        return p.outcomes().stream().filter(o->o.id().equals(id)).findFirst().orElseThrow().result().decision();
    }
    public static void main(String[] args) {
        Request low=req("a",0,A,LOT), high=req("z",1,B,LOT), adj=req("adj",0,B,ADJ);
        Plan expected=run(low,high,adj);
        check(expected.ready() && decision(expected,"z")==Decision.ALLOW,"higher priority wins");
        check(decision(expected,"a")==Decision.CONFLICT,"lower priority loses");
        check(decision(expected,"adj")==Decision.ALLOW,"adjacent retained");
        check(decision(run(low,req("z",0,B,LOT)),"a")==Decision.ALLOW,"stable ID tie break");
        check(decision(run(low,req("other",0,B,ADJ,new Claim("native",LOT))),"a")==Decision.CONFLICT,"cross-region native claim outranks all");
        check(decision(plan("w","d",true,List.of(new Claim("old",LOT)),List.of(high)),"z")==Decision.CONFLICT,"existing reservation wins");
        check(decision(plan("w","d",true,List.of(new Claim("z",ADJ)),List.of(high)),"z")==Decision.CONFLICT,"existing ID cannot replay");
        check(!plan("w","d",false,List.of(),List.of(low)).ready(),"incomplete group");
        check(!run(low,req("bad",0,new Context("other","d","a"),ADJ)).ready(),"foreign world");
        Request partial=new Request("partial",2,new Snapshot(B,AREA,false,List.of()),high.candidate());
        check(!run(low,partial).ready() && run(low,partial).outcomes().isEmpty(),"no partial approval");
        Request unverified=new Request("unverified",2,high.snapshot(),new Candidate(B,List.of(LOT),LOT,false));
        check(!run(low,unverified).ready(),"unverified terrain");
        boolean duplicate=false; try { run(low,low); } catch(IllegalArgumentException e) { duplicate=true; }
        check(duplicate,"duplicate ID fails entire batch");
        check(run().ready() && run().outcomes().isEmpty(),"empty group");
        PlacementReservations ledger = new PlacementReservations("w","d");
        check(!ledger.reserveBatch(false,List.of(low,high)).ready() && ledger.size()==0,"incomplete batch leaves ledger unchanged");
        check(ledger.reserveBatch(true,List.of(low,high,adj)).equals(expected) && ledger.size()==2,"batch published atomically");
        check(ledger.reserve("late",low.snapshot(),low.candidate()).decision()==Decision.CONFLICT,"single admission sees batch claims");
        check(decision(ledger.reserveBatch(true,List.of(high)),"z")==Decision.CONFLICT && ledger.size()==2,"batch replay denied");
        Random random=new Random(42);
        List<Request> input=new ArrayList<>(List.of(low,high,adj));
        for(int i=0;i<1000;i++) { Collections.shuffle(input,random); check(plan("w","d",true,List.of(),input).equals(expected),"permutation "+i); }
        System.out.println("PlacementBatch: "+tests+" assertions passed");
    }
}
