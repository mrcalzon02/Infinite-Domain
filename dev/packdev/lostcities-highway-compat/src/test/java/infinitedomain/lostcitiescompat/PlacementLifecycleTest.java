package infinitedomain.lostcitiescompat;

import java.util.*;
import java.util.concurrent.*;
import static infinitedomain.lostcitiescompat.PlacementAdmission.*;
import static infinitedomain.lostcitiescompat.PlacementBatch.*;
import static infinitedomain.lostcitiescompat.PlacementLifecycle.*;

public final class PlacementLifecycleTest {
    private static int checks;
    private static void check(boolean value, String message) {
        if (!value) throw new AssertionError(message);
        checks++;
    }
    private static Candidate candidate(String region, int x) {
        Box b = new Box(x, 0, 0, x + 3, 5, 3);
        return new Candidate(new Context("session", "overworld", region), List.of(b), b, true);
    }
    private static StampedRequest stamped(long epoch, String id, int priority, Candidate c, boolean complete, List<Claim> claims) {
        return new StampedRequest(epoch, new Request(id, priority,
            new Snapshot(c.context(), new Box(-100, -20, -100, 100, 100, 100), complete, claims), c));
    }
    public static void main(String[] args) throws Exception {
        PlacementLifecycle l = new PlacementLifecycle("session", "overworld");
        Candidate a = candidate("west", 0), b = candidate("east", 3), c = candidate("east", 8);
        var sa = stamped(1, "a", 2, a, true, List.of());
        var sb = stamped(1, "b", 1, b, true, List.of());
        var sc = stamped(1, "c", 1, c, true, List.of(new Claim("native-road", c.writeEnvelope())));
        check(!l.submit(1, false, List.of(sa)).ready(), "incomplete membership");
        check(!l.submit(2, true, List.of(sa)).ready(), "mixed epoch");
        check(!l.submit(1, true, List.of(stamped(1, "a", 2, a, false, List.of()))).ready(), "incomplete coverage");
        check(l.status().lastEpoch() == -1 && l.status().retained() == 0, "no mutation on deferral");
        var plan = l.submit(1, true, List.of(sc, sb, sa));
        check(plan.ready() && plan.outcomes().size() == 3, "sealed group");
        check(plan.outcomes().get(0).result().decision() == Decision.ALLOW, "priority winner");
        check(plan.outcomes().get(1).result().decision() == Decision.CONFLICT, "cross-region collision");
        check(plan.outcomes().get(2).result().conflicts().equals(List.of("native-road")), "native protection");
        check(!l.submit(2, true, List.of()).ready(), "active epoch exclusion");
        check(l.beginWrite(0, "a", a).isEmpty(), "stale writer");
        check(l.beginWrite(1, "b", b).isEmpty(), "loser denied");
        check(l.beginWrite(1, "a", b).isEmpty(), "changed geometry denied");
        check(l.status().pending() == 1, "invalid attempt does not consume");
        try (var pool = Executors.newFixedThreadPool(8)) {
            List<Callable<Optional<Permit>>> tasks = new ArrayList<>();
            for (int i = 0; i < 32; i++) tasks.add(() -> l.beginWrite(1, "a", a));
            List<Permit> granted = new ArrayList<>();
            for (var f : pool.invokeAll(tasks)) f.get().ifPresent(granted::add);
            check(granted.size() == 1, "exactly one concurrent permit");
            check(!l.closeEpoch(1), "in-flight close denied");
            check(l.finishWrite(granted.getFirst()), "finish permit");
            check(!l.finishWrite(granted.getFirst()), "finish replay denied");
        }
        check(l.closeEpoch(1), "close after finish");
        check(!l.submit(1, true, List.of(sa)).ready(), "epoch replay denied");
        var next = l.submit(2, true, List.of(stamped(2, "new", 9, b, true, List.of()), stamped(2, "c", 1, c, true, List.of())));
        check(next.ready() && next.outcomes().getFirst().result().decision() == Decision.CONFLICT, "prior envelope retained");
        check(l.status().pending() == 1 && l.closeEpoch(2), "abandon unused permit");
        check(l.beginWrite(2, "c", c).isEmpty() && l.status().retained() == 2, "abandoned reservation retained");
        System.out.println("PlacementLifecycleTest: " + checks + " assertions passed");
    }
}
