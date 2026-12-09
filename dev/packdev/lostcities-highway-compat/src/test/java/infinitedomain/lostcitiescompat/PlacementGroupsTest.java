package infinitedomain.lostcitiescompat;

import java.util.*;
import static infinitedomain.lostcitiescompat.PlacementAdmission.*;
import static infinitedomain.lostcitiescompat.PlacementBatch.*;
import static infinitedomain.lostcitiescompat.PlacementGroups.*;

public final class PlacementGroupsTest {
    private static final Context A = new Context("w","d","a"), B = new Context("w","d","b");
    private static final Box AREA = new Box(-10000,-64,-10000,10000,319,10000);
    private static int tests;
    private static void check(boolean ok,String label) { if(!ok) throw new AssertionError(label); tests++; }
    private static Request req(String id,Context c,Box b,Claim... claims) {
        return new Request(id,0,new Snapshot(c,AREA,true,List.of(claims)),new Candidate(c,List.of(b),b,true));
    }
    private static Box b(int x,int y,int X,int Y) { return new Box(x,y,0,X,Y,15); }
    private static Discovery discover(List<Request> r) { return PlacementGroups.discover("w","d",true,r); }
    public static void main(String[] args) {
        Request a=req("a",A,b(-10,64,0,80)), c=req("c",B,b(10,64,20,80)), bridge=req("b",B,b(0,64,10,80));
        Request rail=req("rail",B,b(0,20,10,30)), adjacent=req("adj",B,b(21,64,30,80));
        List<Request> input=new ArrayList<>(List.of(a,c,bridge,rail,adjacent));
        Discovery expected=discover(input);
        check(expected.groups().equals(List.of(new Group("a",List.of("a","b","c")),new Group("adj",List.of("adj")),new Group("rail",List.of("rail")))),"transitive, inclusive, negative coordinates, vertical and adjacent separation");
        check(discover(List.of()).ready() && discover(List.of()).groups().isEmpty(),"empty discovery");
        check(!PlacementGroups.discover("w","d",false,input).ready(),"incomplete discovery");
        Request partial=new Request("partial",0,new Snapshot(B,AREA,false,List.of()),bridge.candidate());
        check(!discover(List.of(a,partial)).ready(),"partial snapshot");
        Request unknown=new Request("unknown",0,bridge.snapshot(),new Candidate(B,List.of(b(0,64,10,80)),null,false));
        check(!discover(List.of(a,unknown)).ready(),"unknown envelope");
        check(!discover(List.of(a,req("foreign",new Context("w","other","a"),b(100,64,110,80)))).ready(),"foreign dimension");
        boolean duplicate=false; try { discover(List.of(a,a)); } catch(IllegalArgumentException e) { duplicate=true; }
        check(duplicate,"duplicate identity");
        Random random=new Random(42);
        for(int i=0;i<1000;i++){ Collections.shuffle(input,random); check(discover(input).equals(expected),"order independence "+i); }
        PlacementReservations ledger=new PlacementReservations("w","d");
        check(!ledger.reserveDiscovered(false,input).plan().ready() && ledger.size()==0,"no partial publication");
        Request protectedElsewhere=req("outside",B,b(100,64,110,80),new Claim("city",a.candidate().writeEnvelope()));
        Report report=ledger.reserveDiscovered(true,List.of(a,protectedElsewhere));
        check(report.discovery().groups().size()==2 && report.plan().outcomes().get(0).result().decision()==Decision.CONFLICT && ledger.size()==1,"global native claims retained across components");
        List<Request> sparse=new ArrayList<>();
        for(int i=0;i<1000;i++) sparse.add(req("lot"+i,A,b(i*4,64,i*4+1,80)));
        check(discover(sparse).groups().size()==1000,"sparse sweep");
        System.out.println("PlacementGroups: "+tests+" assertions passed");
    }
}
