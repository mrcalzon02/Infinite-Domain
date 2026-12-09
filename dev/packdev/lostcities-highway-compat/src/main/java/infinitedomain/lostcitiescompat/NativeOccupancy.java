package infinitedomain.lostcitiescompat;

import java.util.*;
import static infinitedomain.lostcitiescompat.PlacementAdmission.*;

/** Pure adapter for native occupancy observations. Does not load chunks or certify native freshness. */
public final class NativeOccupancy {
    private NativeOccupancy() {}
    public static final int MAX_CHUNKS = 4096;
    public record Chunk(int x, int z) {}
    /** Complete means all native owners whose write envelopes intersect this chunk and height span,
     * including owners originating elsewhere, were observed at the stated epoch. */
    public record Observation(Context context, long epoch, Chunk chunk, int minY, int maxY,
                              boolean complete, List<Claim> claims) {
        public Observation {
            Objects.requireNonNull(context);
            Objects.requireNonNull(chunk);
            if (minY > maxY) throw new IllegalArgumentException("inverted height span");
            claims = List.copyOf(claims);
        }
    }
    public record Assembly(Snapshot snapshot, String reason, long requiredChunks, int observedChunks) {}

    /** Exactly one observation per intersected chunk. Missing, partial or mismatched inputs defer.
     * Uses floor division for negative coordinates and never expands requested coverage. */
    public static Assembly assemble(Context context, long epoch, Box coverage, List<Observation> observations) {
        Objects.requireNonNull(context);
        Objects.requireNonNull(coverage);
        List<Observation> input = List.copyOf(observations);
        int x0 = Math.floorDiv(coverage.minX(), 16), x1 = Math.floorDiv(coverage.maxX(), 16);
        int z0 = Math.floorDiv(coverage.minZ(), 16), z1 = Math.floorDiv(coverage.maxZ(), 16);
        long required = ((long)x1 - x0 + 1) * ((long)z1 - z0 + 1);
        if (epoch < 0) return defer(context, coverage, "invalid_epoch", required, 0);
        if (required > MAX_CHUNKS || input.size() > MAX_CHUNKS)
            return defer(context, coverage, "coverage_limit", required, 0);
        Set<Chunk> seen = new HashSet<>();
        Set<Claim> claims = new HashSet<>();
        for (Observation o : input) {
            Chunk c = o.chunk();
            if (!context.equals(o.context()) || o.epoch() != epoch)
                return defer(context, coverage, "observation_context_or_epoch_mismatch", required, seen.size());
            if (c.x() < x0 || c.x() > x1 || c.z() < z0 || c.z() > z1)
                return defer(context, coverage, "observation_outside_domain", required, seen.size());
            if (!seen.add(c)) return defer(context, coverage, "duplicate_chunk", required, seen.size());
            if (!o.complete() || o.minY() > coverage.minY() || o.maxY() < coverage.maxY())
                return defer(context, coverage, "incomplete_chunk_coverage", required, seen.size());
            Box tile = new Box(c.x()*16, o.minY(), c.z()*16, c.x()*16+15, o.maxY(), c.z()*16+15);
            for (Claim claim : o.claims()) {
                if (!tile.intersects(claim.envelope()))
                    return defer(context, coverage, "claim_outside_observation", required, seen.size());
                if (coverage.intersects(claim.envelope())) claims.add(claim);
            }
        }
        if (seen.size() != required) return defer(context, coverage, "missing_chunks", required, seen.size());
        List<Claim> ordered = claims.stream().sorted(Comparator.comparing(Claim::owner)
            .thenComparingInt(c -> c.envelope().minX()).thenComparingInt(c -> c.envelope().minY())
            .thenComparingInt(c -> c.envelope().minZ()).thenComparingInt(c -> c.envelope().maxX())
            .thenComparingInt(c -> c.envelope().maxY()).thenComparingInt(c -> c.envelope().maxZ())).toList();
        return new Assembly(new Snapshot(context, coverage, true, ordered), "complete_coverage", required, seen.size());
    }
    private static Assembly defer(Context context, Box coverage, String reason, long required, int seen) {
        return new Assembly(new Snapshot(context, coverage, false, List.of()), reason, required, seen);
    }
}
