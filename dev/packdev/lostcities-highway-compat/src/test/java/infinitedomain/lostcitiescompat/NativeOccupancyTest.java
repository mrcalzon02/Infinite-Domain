package infinitedomain.lostcitiescompat;

import java.util.*;
import static infinitedomain.lostcitiescompat.PlacementAdmission.*;
import static infinitedomain.lostcitiescompat.NativeOccupancy.*;

public final class NativeOccupancyTest {
    private static final Context CTX = new Context("session", "overworld", "border");
    private static final Box DOMAIN = new Box(-1, 0, -1, 16, 20, 0);
    private static int checks;
    private static void check(boolean v, String m) { if (!v) throw new AssertionError(m); checks++; }
    private static Observation tile(int x, int z, List<Claim> claims) {
        return new Observation(CTX, 7, new Chunk(x,z), -10, 30, true, claims);
    }
    private static Assembly run(List<Observation> input) { return assemble(CTX, 7, DOMAIN, input); }
    private static void denied(List<Observation> input, String reason) {
        Assembly a = run(input);
        check(!a.snapshot().complete() && a.reason().equals(reason), reason);
        check(evaluate(a.snapshot(), new Candidate(CTX,List.of(DOMAIN),DOMAIN,true)).decision() == Decision.UNKNOWN, "deferred admission");
    }
    public static void main(String[] args) {
        Claim bridge = new Claim("native-bridge", new Box(-30,5,-1,20,8,0));
        List<Observation> all = new ArrayList<>();
        for (int x=-1;x<=1;x++) for (int z=-1;z<=0;z++) all.add(tile(x,z,List.of(bridge)));
        Assembly a = run(all);
        check(a.requiredChunks()==6 && a.observedChunks()==6 && a.snapshot().complete(), "negative and positive chunk boundaries");
        check(a.snapshot().claims().equals(List.of(bridge)), "deduplicate without clipping native owner");
        check(evaluate(a.snapshot(),new Candidate(CTX,List.of(DOMAIN),DOMAIN,true)).decision()==Decision.CONFLICT,"cross-chunk owner blocks writes");
        List<Observation> shuffled = new ArrayList<>(all); Collections.reverse(shuffled);
        check(run(shuffled).snapshot().equals(a.snapshot()),"order independent");
        List<Observation> clear = all.stream().map(o -> tile(o.chunk().x(),o.chunk().z(),List.of())).toList();
        check(evaluate(run(clear).snapshot(),new Candidate(CTX,List.of(DOMAIN),DOMAIN,true)).decision()==Decision.ALLOW,"complete clear domain");
        denied(all.subList(1,all.size()),"missing_chunks");
        List<Observation> bad = new ArrayList<>(all); bad.set(0,all.get(1)); denied(bad,"duplicate_chunk");
        bad = new ArrayList<>(all); bad.set(0,tile(-2,-1,List.of())); denied(bad,"observation_outside_domain");
        bad = new ArrayList<>(all); bad.set(0,new Observation(CTX,6,new Chunk(-1,-1),-10,30,true,List.of())); denied(bad,"observation_context_or_epoch_mismatch");
        bad = new ArrayList<>(all); bad.set(0,new Observation(new Context("session","nether","border"),7,new Chunk(-1,-1),-10,30,true,List.of())); denied(bad,"observation_context_or_epoch_mismatch");
        bad = new ArrayList<>(all); bad.set(0,new Observation(CTX,7,new Chunk(-1,-1),0,19,true,List.of())); denied(bad,"incomplete_chunk_coverage");
        bad = new ArrayList<>(all); bad.set(0,new Observation(CTX,7,new Chunk(-1,-1),-10,30,false,List.of())); denied(bad,"incomplete_chunk_coverage");
        bad = new ArrayList<>(all); bad.set(0,tile(-1,-1,List.of(new Claim("unrelated",new Box(40,0,40,41,1,41))))); denied(bad,"claim_outside_observation");
        check(assemble(CTX,7,new Box(Integer.MIN_VALUE,0,Integer.MIN_VALUE,Integer.MAX_VALUE,20,Integer.MAX_VALUE),List.of()).reason().equals("coverage_limit"),"bounded huge domain");
        check(assemble(CTX,-1,DOMAIN,all).reason().equals("invalid_epoch"),"invalid epoch");
        check(run(clear).snapshot().coverage().equals(DOMAIN),"no coverage inflation");
        System.out.println("NativeOccupancyTest: "+checks+" assertions passed");
    }
}
