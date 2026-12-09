package infinitedomain.lostcitiescompat;

import java.util.List;
import java.util.concurrent.*;
import static infinitedomain.lostcitiescompat.PlacementAdmission.*;

public final class PlacementReservationsTest {
    private static final Context A = new Context("world:a", "overworld", "0,0");
    private static final Context B = new Context("world:a", "overworld", "1,0");
    private static final Box AREA = new Box(-100,-64,-100,100,319,100);
    private static final Box LOT = new Box(12,64,0,20,80,15);
    private static final Box ADJ = new Box(21,64,0,30,80,15);
    private static int tests;
    private static void check(boolean v, String label) { if (!v) throw new AssertionError(label); tests++; }
    private static Snapshot snapshot(Context c, boolean complete, Claim... claims) {
        return new Snapshot(c, AREA, complete, List.of(claims));
    }
    private static Candidate candidate(Context c, Box b) { return new Candidate(c, List.of(b), b, true); }
    public static void main(String[] args) throws Exception {
        PlacementReservations r = new PlacementReservations(A.world(), A.dimension());
        check(r.reserve("a",snapshot(A,true),candidate(A,LOT)).decision()==Decision.ALLOW,"first admission");
        check(r.reserve("b",snapshot(B,true),candidate(B,LOT)).decision()==Decision.CONFLICT,"cross region overlap");
        check(r.reserve("a",snapshot(B,true),candidate(B,ADJ)).decision()==Decision.CONFLICT,"duplicate ID");
        check(r.reserve("b",snapshot(B,true),candidate(B,ADJ)).decision()==Decision.ALLOW,"adjacent lot and rejected ID reusable");
        check(r.size()==2,"only accepted candidates retained");
        PlacementReservations s = new PlacementReservations(A.world(), A.dimension());
        check(s.reserve("x",snapshot(A,false),candidate(A,LOT)).decision()==Decision.UNKNOWN,"incomplete coverage");
        check(s.reserve("x",snapshot(A,true,new Claim("city",LOT)),candidate(A,LOT)).decision()==Decision.CONFLICT,"native claim");
        check(s.reserve("x",snapshot(B,true),candidate(A,LOT)).decision()==Decision.UNKNOWN,"context mismatch");
        Context other = new Context("world:b",A.dimension(),A.region());
        check(s.reserve("x",snapshot(other,true),candidate(other,LOT)).decision()==Decision.UNKNOWN,"world isolation");
        check(s.size()==0,"rejections leave no claims");
        ExecutorService pool = Executors.newFixedThreadPool(8);
        try {
            for(int round=0;round<100;round++) {
                PlacementReservations race = new PlacementReservations(A.world(),A.dimension());
                CountDownLatch go=new CountDownLatch(1);
                var futures=new java.util.ArrayList<Future<Result>>();
                for(int i=0;i<8;i++) { final int n=i; futures.add(pool.submit(()->{go.await(); Context c=n%2==0?A:B; return race.reserve("r"+n,snapshot(c,true),candidate(c,LOT));})); }
                go.countDown(); int allows=0;
                for(var f:futures) if(f.get(5,TimeUnit.SECONDS).decision()==Decision.ALLOW) allows++;
                check(allows==1 && race.size()==1,"concurrent overlap round "+round);
            }
        } finally { pool.shutdownNow(); }
        System.out.println("PlacementReservations: "+tests+" assertions passed");
    }
}
