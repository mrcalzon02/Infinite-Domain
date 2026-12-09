package infinitedomain.lostcitiescompat;

import java.util.List;
import java.util.Objects;

/** Pure pre-placement decision. No chunk access, mutable cache, or world writes. */
public final class PlacementAdmission {
    private PlacementAdmission() {}

    public enum Decision { ALLOW, CONFLICT, UNKNOWN }

    public record Box(int minX, int minY, int minZ, int maxX, int maxY, int maxZ) {
        public Box {
            if (minX > maxX || minY > maxY || minZ > maxZ) {
                throw new IllegalArgumentException("inverted inclusive bounds");
            }
        }
        public boolean contains(Box b) {
            return minX <= b.minX && minY <= b.minY && minZ <= b.minZ
                && maxX >= b.maxX && maxY >= b.maxY && maxZ >= b.maxZ;
        }
        public boolean intersects(Box b) {
            return minX <= b.maxX && maxX >= b.minX && minY <= b.maxY
                && maxY >= b.minY && minZ <= b.maxZ && maxZ >= b.minZ;
        }
    }

    /** Identity includes the world session/seed and canonical planning region. */
    public record Context(String world, String dimension, String region) {
        public Context {
            if (world == null || world.isBlank() || dimension == null || dimension.isBlank()
                    || region == null || region.isBlank()) throw new IllegalArgumentException("missing context");
        }
    }

    /** Bounds are complete protected write envelopes, not just visible geometry. */
    public record Claim(String owner, Box envelope) {
        public Claim {
            if (owner == null || owner.isBlank()) throw new IllegalArgumentException("missing owner");
            Objects.requireNonNull(envelope);
        }
    }

    public record Snapshot(Context context, Box coverage, boolean complete, List<Claim> claims) {
        public Snapshot {
            Objects.requireNonNull(context);
            Objects.requireNonNull(coverage);
            claims = List.copyOf(claims);
        }
    }

    public record Candidate(Context context, List<Box> pieces, Box writeEnvelope, boolean envelopeVerified) {
        public Candidate {
            Objects.requireNonNull(context);
            pieces = List.copyOf(pieces);
            if (pieces.isEmpty()) throw new IllegalArgumentException("missing pieces");
            if (writeEnvelope != null && pieces.stream().anyMatch(p -> !writeEnvelope.contains(p))) {
                throw new IllegalArgumentException("write envelope omits a piece");
            }
        }
    }

    public record Result(Decision decision, String reason, List<String> conflicts) {}

    /** UNKNOWN is never permission. The caller must reserve accepted lots atomically. */
    public static Result evaluate(Snapshot snapshot, Candidate candidate) {
        Objects.requireNonNull(snapshot);
        Objects.requireNonNull(candidate);
        if (!snapshot.context.equals(candidate.context)) return unknown("context_mismatch");
        if (!candidate.envelopeVerified || candidate.writeEnvelope == null) return unknown("unverified_write_envelope");
        Box envelope = candidate.writeEnvelope;
        List<String> conflicts = snapshot.claims.stream()
            .filter(c -> c.envelope.intersects(envelope)).map(Claim::owner).distinct().sorted().toList();
        if (!conflicts.isEmpty()) return new Result(Decision.CONFLICT, "protected_write_overlap", conflicts);
        if (!snapshot.complete || !snapshot.coverage.contains(envelope)) return unknown("incomplete_coverage");
        return new Result(Decision.ALLOW, "complete_clear_envelope", List.of());
    }

    private static Result unknown(String reason) {
        return new Result(Decision.UNKNOWN, reason, List.of());
    }
}
