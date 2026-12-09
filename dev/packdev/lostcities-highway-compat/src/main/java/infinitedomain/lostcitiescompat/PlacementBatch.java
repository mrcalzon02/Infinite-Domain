package infinitedomain.lostcitiescompat;

import java.util.*;
import static infinitedomain.lostcitiescompat.PlacementAdmission.*;

/** Pure deterministic arbitration for one complete, overlapping candidate group.
 * This does not reserve live space. Caller must establish complete membership,
 * immutable native snapshots from the same planning epoch, and atomic publication.
 */
public final class PlacementBatch {
    private PlacementBatch() {}
    public record Request(String id, int priority, Snapshot snapshot, Candidate candidate) {
        public Request {
            if (id == null || id.isBlank()) throw new IllegalArgumentException("missing stable ID");
            Objects.requireNonNull(snapshot);
            Objects.requireNonNull(candidate);
        }
    }
    public record Outcome(String id, Result result) {}
    public record Plan(boolean ready, String reason, List<Outcome> outcomes) {
        public Plan { outcomes = List.copyOf(outcomes); }
    }
    /** Larger priority wins; equal priority uses ascending canonical ID.
     * Existing reservations and native claims always outrank batch candidates.
     */
    public static Plan plan(String world, String dimension, boolean membershipComplete,
                            List<Claim> existing, List<Request> requests) {
        new Context(world, dimension, "validation");
        List<Request> ordered = new ArrayList<>(List.copyOf(requests));
        List<Claim> claims = new ArrayList<>(List.copyOf(existing));
        ordered.sort(Comparator.comparingInt(Request::priority).reversed().thenComparing(Request::id));
        Set<String> ids = new HashSet<>();
        for (Request r : ordered) {
            if (!ids.add(r.id())) throw new IllegalArgumentException("duplicate stable ID: " + r.id());
        }
        if (!membershipComplete) return new Plan(false, "incomplete_membership", List.of());
        for (Request r : ordered) {
            Context c = r.candidate().context();
            Snapshot s = r.snapshot();
            if (!world.equals(c.world()) || !dimension.equals(c.dimension()) || !c.equals(s.context()))
                return new Plan(false, "context_mismatch:" + r.id(), List.of());
            if (!r.candidate().envelopeVerified() || r.candidate().writeEnvelope() == null)
                return new Plan(false, "unverified_write_envelope:" + r.id(), List.of());
            if (!s.complete() || !s.coverage().contains(r.candidate().writeEnvelope()))
                return new Plan(false, "incomplete_coverage:" + r.id(), List.of());
            claims.addAll(s.claims());
        }
        Set<String> existingIds = new HashSet<>();
        existing.forEach(c -> existingIds.add(c.owner()));
        List<Outcome> outcomes = new ArrayList<>();
        for (Request r : ordered) {
            Snapshot s = r.snapshot();
            Result result = existingIds.contains(r.id())
                ? new Result(Decision.CONFLICT, "reservation_id_already_used", List.of(r.id()))
                : evaluate(new Snapshot(s.context(), s.coverage(), true, claims), r.candidate());
            outcomes.add(new Outcome(r.id(), result));
            if (result.decision() == Decision.ALLOW)
                claims.add(new Claim(r.id(), r.candidate().writeEnvelope()));
        }
        return new Plan(true, "complete_batch", outcomes);
    }
}
