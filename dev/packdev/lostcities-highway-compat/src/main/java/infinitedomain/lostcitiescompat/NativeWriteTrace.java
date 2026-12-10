package infinitedomain.lostcitiescompat;

import java.util.*;
import static infinitedomain.lostcitiescompat.PlacementAdmission.*;
import static infinitedomain.lostcitiescompat.NativeOccupancy.Chunk;

/** Diagnostic-only per-generation write observations. Never certifies an occupancy envelope.
 * Callers record absolute destination positions, and distinguish attempted operations
 * from successful native calls and confirmed state changes. No world access here.
 */
public final class NativeWriteTrace {
    private NativeWriteTrace() {}
    public static final int MAX_DESTINATIONS = 64;
    public enum Kind { SECTION_CHANGED, SECTION_UNCHANGED, DIRECT_ACCEPTED, DIRECT_REJECTED, INTENT, BLOCK_ENTITY }
    public enum Phase { GENERATION, POST_FLUSH, POST_TODO }
    public record Destination(Chunk chunk, long observations, Box observedBounds) {}
    public record Summary(Context context, Chunk origin, boolean returnedNormally,
                          boolean truncated, long observations, long outsideOrigin,
                          long unscopedPathWarnings, Map<Kind,Long> kinds,
                          Map<Phase,Long> phases, List<Destination> destinations) {
        public Summary {
            kinds = Map.copyOf(kinds);
            phases = Map.copyOf(phases);
            destinations = List.copyOf(destinations);
        }
        public boolean placementAuthorized() { return false; }
    }
    private static final ThreadLocal<Scope> ACTIVE = new ThreadLocal<>();
    public static Scope open(Context context, Chunk origin, int destinationLimit) {
        if (destinationLimit < 1 || destinationLimit > MAX_DESTINATIONS)
            throw new IllegalArgumentException("invalid destination limit");
        Scope s = new Scope(Objects.requireNonNull(context), Objects.requireNonNull(origin),
            destinationLimit, ACTIVE.get());
        ACTIVE.set(s);
        return s;
    }
    public static boolean active() { return ACTIVE.get() != null; }
    public static void record(Kind kind, int x, int y, int z) {
        Scope s = ACTIVE.get();
        if (s != null) s.record(kind,x,y,z);
    }
    public static void phase(Phase phase) {
        Scope s = ACTIVE.get();
        if (s != null) s.phase = Objects.requireNonNull(phase);
    }
    /** Missing coordinates, uninstrumented callback or other known gap. */
    public static void warnUnknownPath() {
        Scope s = ACTIVE.get();
        if (s != null) s.warnings = increment(s.warnings);
    }
    private static long increment(long n) { return n == Long.MAX_VALUE ? n : n+1; }
    private static <E extends Enum<E>> void count(Map<E,Long> map, E key) {
        map.compute(key,(k,n)->n==null?1L:increment(n));
    }
    private static final class Accumulator {
        long count;
        Box bounds;
        void add(int x,int y,int z) {
            count=increment(count);
            Box b=bounds;
            bounds=b==null?new Box(x,y,z,x,y,z):new Box(
                Math.min(x,b.minX()),Math.min(y,b.minY()),Math.min(z,b.minZ()),
                Math.max(x,b.maxX()),Math.max(y,b.maxY()),Math.max(z,b.maxZ()));
        }
    }
    public static final class Scope implements AutoCloseable {
        private final Context context;
        private final Chunk origin;
        private final int limit;
        private final Scope previous;
        private final Thread owner = Thread.currentThread();
        private final Map<Chunk,Accumulator> destinations = new HashMap<>();
        private final EnumMap<Kind,Long> kinds = new EnumMap<>(Kind.class);
        private final EnumMap<Phase,Long> phases = new EnumMap<>(Phase.class);
        private Phase phase = Phase.GENERATION;
        private boolean truncated, normal, closed;
        private long observations,outside,warnings;
        private Summary summary;
        private Scope(Context context, Chunk origin, int limit, Scope previous) {
            this.context=context; this.origin=origin; this.limit=limit; this.previous=previous;
        }
        private void requireCurrent() {
            if (owner != Thread.currentThread() || closed || ACTIVE.get()!=this)
                throw new IllegalStateException("trace scope is not current");
        }
        private void record(Kind kind,int x,int y,int z) {
            requireCurrent();
            Objects.requireNonNull(kind);
            observations=increment(observations);
            count(kinds,kind); count(phases,phase);
            Chunk chunk=new Chunk(Math.floorDiv(x,16),Math.floorDiv(z,16));
            if (!origin.equals(chunk)) outside=increment(outside);
            Accumulator a=destinations.get(chunk);
            if(a==null) {
                if(destinations.size()>=limit) { truncated=true; return; }
                a=new Accumulator(); destinations.put(chunk,a);
            }
            a.add(x,y,z);
        }
        public void returnedNormally() { requireCurrent(); normal=true; }
        @Override public void close() {
            requireCurrent();
            try {
                List<Destination> rows=destinations.entrySet().stream()
                    .sorted(Comparator.comparingInt((Map.Entry<Chunk,Accumulator> e)->e.getKey().x())
                        .thenComparingInt(e->e.getKey().z()))
                    .map(e->new Destination(e.getKey(),e.getValue().count,e.getValue().bounds)).toList();
                summary=new Summary(context,origin,normal,truncated,observations,outside,warnings,kinds,phases,rows);
            } finally {
                closed=true;
                if(previous==null) ACTIVE.remove(); else ACTIVE.set(previous);
            }
        }
        public Summary summary() {
            if(owner!=Thread.currentThread() || !closed || summary==null)
                throw new IllegalStateException("trace summary unavailable");
            return summary;
        }
    }
}
