package infinitedomain.lostcitiescompat;

import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicInteger;
import static infinitedomain.lostcitiescompat.PlacementAdmission.*;
import static infinitedomain.lostcitiescompat.NativeOccupancy.*;
import static infinitedomain.lostcitiescompat.NativeOccupancyCollector.*;
import static infinitedomain.lostcitiescompat.NativePlacementGate.*;

public final class NativePlacementGateTest {
    private static int checks;
    private static void check(boolean value, String message) {
        if (!value) throw new AssertionError(message);
        checks++;
    }
    private static Candidate candidate(String region, int x) {
        Box b = new Box(x, 0, 0, x + 3, 5, 3);
        return new Candidate(new Context("session", "overworld", region), List.of(b), b, true);
    }
    private static class Fixture implements Source {
        long rev = 7;
        boolean missing, road;
        int reads;
        final Claim claim = new Claim("road", new Box(-32, 0, 0, 32, 2, 3));
        public long revision() {
            if (!Thread.holdsLock(this)) throw new AssertionError("revision outside shared lock");
            return rev;
        }
        public Optional<Index> index(Context c, Chunk ch, int lo, int hi) {
            if (!Thread.holdsLock(this)) throw new AssertionError("index outside shared lock");
            reads++;
            if (missing) return Optional.empty();
            Box tile = new Box(ch.x()*16, lo, ch.z()*16, ch.x()*16+15, hi, ch.z()*16+15);
            return Optional.of(new Index(c, rev, ch, lo, hi, true,
                road && tile.intersects(claim.envelope()) ? List.of("road") : List.of()));
        }
        public Optional<Owner> owner(Context c, String id) {
            if (!Thread.holdsLock(this)) throw new AssertionError("owner outside shared lock");
            return Optional.of(new Owner(c, rev, claim, true));
        }
    }
    public static void main(String[] args) throws Exception {
        Fixture f = new Fixture();
        var g = new NativePlacementGate("session", "overworld", f);
        Candidate a = candidate("west", -1), b = candidate("east", 2), c = candidate("east", 8);
        var pa = new Proposed("a", 9, a);
        var pb = new Proposed("b", 1, b);
        var pc = new Proposed("c", 1, c);
        AtomicInteger writes = new AtomicInteger();
        check(!g.submit(7, false, List.of(pa)).ready() && f.reads == 0, "no reads for incomplete membership");
        check(!g.submit(6, true, List.of(pa)).ready() && f.reads == 0, "stale native revision");
        check(!g.submit(7, true, List.of(pa, pa)).ready() && f.reads == 0, "duplicate ID rejected");
        f.missing = true;
        check(!g.submit(7, true, List.of(pa)).ready() && g.status().retained() == 0, "missing native index");
        f.missing = false;
        var plan = g.submit(7, true, List.of(pb, pc, pa));
        check(plan.ready() && g.status().pending() == 2, "atomic batch");
        check(plan.outcomes().getFirst().id().equals("a") && plan.outcomes().getFirst().result().decision() == Decision.ALLOW, "priority winner");
        check(plan.outcomes().get(1).result().decision() == Decision.CONFLICT, "cross-region loser");
        check(!g.write(7, "b", b, writes::incrementAndGet).written(), "loser cannot write");
        check(!g.write(7, "a", b, writes::incrementAndGet).written(), "changed geometry cannot write");
        check(!g.write(6, "a", a, writes::incrementAndGet).written(), "wrong epoch");
        f.missing = true;
        check(!g.write(7, "a", a, writes::incrementAndGet).written(), "unavailable at write time");
        f.missing = false;
        f.road = true; // deliberately inconsistent same-epoch source; recollection still detects conflict
        var blocked = g.write(7, "a", a, writes::incrementAndGet);
        check(!blocked.written() && blocked.conflicts().equals(List.of("road")), "newly observed road protected");
        f.road = false;
        check(g.status().pending() == 2 && writes.get() == 0, "denials do not consume permits");
        try (var pool = Executors.newFixedThreadPool(8)) {
            List<Callable<WriteResult>> calls = new ArrayList<>();
            for (int i = 0; i < 32; i++) calls.add(() -> g.write(7, "a", a, () -> {
                if (!Thread.holdsLock(f)) throw new AssertionError("write outside shared lock");
                if (g.closeEpoch(7)) throw new AssertionError("reentrant close");
                if (g.write(7, "c", c, writes::incrementAndGet).written()) throw new AssertionError("reentrant write");
                writes.incrementAndGet();
            }));
            int accepted = 0;
            for (var result : pool.invokeAll(calls)) if (result.get().written()) accepted++;
            check(accepted == 1 && writes.get() == 1, "single concurrent write");
        }
        synchronized (f) { f.rev++; }
        check(g.write(7, "c", c, writes::incrementAndGet).reason().equals("source_revision_mismatch"), "stale before write");
        check(g.closeEpoch(7) && g.status().retained() == 2, "abandoned envelope remains protected");
        Candidate d = candidate("east", 20);
        check(g.submit(8, true, List.of(new Proposed("d", 1, d))).ready(), "next native epoch");
        try {
            g.write(8, "d", d, () -> { throw new IllegalStateException("partial write"); });
            throw new AssertionError("failure swallowed");
        } catch (IllegalStateException expected) {
            check(expected.getMessage().equals("partial write"), "native error propagates");
        }
        check(g.status().inFlight() == 0 && g.status().retained() == 3, "failed write reservation retained");
        check(!g.write(8, "d", d, writes::incrementAndGet).written(), "partial write cannot replay");
        check(g.closeEpoch(8), "close after exception");
        System.out.println("NativePlacementGateTest: " + checks + " assertions passed");
    }
}
