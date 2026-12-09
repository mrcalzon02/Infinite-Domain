package infinitedomain.lostcitiescompat;

import java.util.List;
import static infinitedomain.lostcitiescompat.PlacementAdmission.*;

public final class PlacementAdmissionTest {
    private static final Context CONTEXT = new Context("seed:42/session:a", "minecraft:overworld", "0,0");
    private static Box box(int x, int y, int z, int X, int Y, int Z) { return new Box(x,y,z,X,Y,Z); }
    private static Snapshot snapshot(boolean complete, List<Claim> claims) {
        return new Snapshot(CONTEXT, box(-128,-64,-128,127,319,127), complete, claims);
    }
    private static Candidate candidate(Box piece, Box write, boolean verified) {
        return new Candidate(CONTEXT, List.of(piece), write, verified);
    }
    private static int tests;
    private static void check(boolean value, String label) {
        if (!value) throw new AssertionError(label);
        tests++;
    }
    public static void main(String[] args) {
        Box surface = box(0,64,0,15,80,15), rail = box(0,20,0,15,30,15);
        Snapshot city = snapshot(true, List.of(new Claim("rail",rail), new Claim("house",box(16,64,0,31,80,15))));
        check(evaluate(city,candidate(surface,surface,true)).decision()==Decision.ALLOW,"vertical separation and adjacent face");
        check(evaluate(city,candidate(surface,box(0,25,0,15,80,15),true)).conflicts().equals(List.of("rail")),"foundation overlap");
        check(evaluate(city,candidate(surface,box(0,64,0,16,80,15),true)).decision()==Decision.CONFLICT,"inclusive edge");
        check(evaluate(city,candidate(surface,surface,false)).decision()==Decision.UNKNOWN,"unverified envelope");
        check(evaluate(city,candidate(surface,null,false)).decision()==Decision.UNKNOWN,"missing envelope");
        check(evaluate(snapshot(false,List.of()),candidate(surface,surface,true)).decision()==Decision.UNKNOWN,"partial snapshot");
        Box outside=box(127,64,0,128,80,15);
        check(evaluate(city,candidate(outside,outside,true)).decision()==Decision.UNKNOWN,"coverage boundary");
        check(evaluate(city,new Candidate(new Context("seed:43/session:b","minecraft:overworld","0,0"),List.of(surface),surface,true)).decision()==Decision.UNKNOWN,"different world");
        check(evaluate(city,new Candidate(new Context(CONTEXT.world(),"minecraft:the_nether","0,0"),List.of(surface),surface,true)).decision()==Decision.UNKNOWN,"different dimension");
        check(evaluate(snapshot(false,List.of(new Claim("rail",rail))),candidate(rail,rail,true)).decision()==Decision.CONFLICT,"known collision in partial snapshot");
        Snapshot shuffled=snapshot(true,List.of(new Claim("z",surface),new Claim("a",surface),new Claim("z",surface)));
        check(evaluate(shuffled,candidate(surface,surface,true)).conflicts().equals(List.of("a","z")),"stable distinct conflict owners");
        boolean bad=false;
        try { new Candidate(CONTEXT,List.of(surface,box(32,64,0,47,80,15)),surface,true); } catch(IllegalArgumentException e) { bad=true; }
        check(bad,"all pieces inside write envelope");
        System.out.println("PlacementAdmission: "+tests+" assertions passed");
    }
}
