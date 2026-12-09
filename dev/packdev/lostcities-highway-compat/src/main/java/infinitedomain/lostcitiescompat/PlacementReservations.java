package infinitedomain.lostcitiescompat;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import static infinitedomain.lostcitiescompat.PlacementAdmission.*;

/** One coordinator per world session and dimension, shared across ALL planning regions.
 * The caller supplies authoritative, immutable native snapshots; this class cannot prove
 * their freshness or completeness. Reservations are retained after generation, until the
 * coordinator is discarded with the world session. No world writes or chunk loads here.
 */
public final class PlacementReservations {
    private final String world, dimension;
    private final Map<String, Candidate> accepted = new LinkedHashMap<>();
    public PlacementReservations(String world, String dimension) {
        this.world = new Context(world, dimension, "validation").world();
        this.dimension = dimension;
    }
    /** A repeated ID is not permission to perform another write. Check and insert
     * under the same monitor, including reservations originating in adjacent regions.
     */
    public synchronized Result reserve(String id, Snapshot nativeSnapshot, Candidate candidate) {
        if (id == null || id.isBlank()) throw new IllegalArgumentException("missing reservation identity");
        Objects.requireNonNull(nativeSnapshot);
        Objects.requireNonNull(candidate);
        Context ctx = candidate.context();
        if (!world.equals(ctx.world()) || !dimension.equals(ctx.dimension())
                || !ctx.equals(nativeSnapshot.context())) {
            return new Result(Decision.UNKNOWN, "context_mismatch", List.of());
        }
        if (accepted.containsKey(id)) {
            return new Result(Decision.CONFLICT, "reservation_id_already_used", List.of(id));
        }
        List<Claim> claims = new ArrayList<>(nativeSnapshot.claims());
        accepted.forEach((owner, reserved) -> claims.add(new Claim(owner, reserved.writeEnvelope())));
        Result result = evaluate(new Snapshot(ctx, nativeSnapshot.coverage(), nativeSnapshot.complete(), claims), candidate);
        if (result.decision() == Decision.ALLOW) accepted.put(id, candidate);
        return result;
    }
    /** Plan and publish a complete candidate group under the same reservation lock.
     * Determinism is scoped to the supplied group; callers must not split competing
     * candidates across independently scheduled batches or mix batch and single admission.
     */
    public synchronized PlacementBatch.Plan reserveBatch(boolean membershipComplete,
            List<PlacementBatch.Request> requests) {
        List<PlacementBatch.Request> input = List.copyOf(requests);
        List<Claim> existing = new ArrayList<>();
        accepted.forEach((id, candidate) -> existing.add(new Claim(id, candidate.writeEnvelope())));
        PlacementBatch.Plan plan = PlacementBatch.plan(world, dimension, membershipComplete, existing, input);
        if (plan.ready()) {
            Map<String, Candidate> byId = new LinkedHashMap<>();
            input.forEach(r -> byId.put(r.id(), r.candidate()));
            for (PlacementBatch.Outcome outcome : plan.outcomes()) {
                if (outcome.result().decision() == Decision.ALLOW)
                    accepted.put(outcome.id(), byId.get(outcome.id()));
            }
        }
        return plan;
    }
    /** Atomic discovery diagnostics plus publication; no independent component commits. */
    public synchronized PlacementGroups.Report reserveDiscovered(boolean membershipComplete,
            List<PlacementBatch.Request> requests) {
        List<PlacementBatch.Request> input = List.copyOf(requests);
        PlacementGroups.Discovery discovery = PlacementGroups.discover(world, dimension, membershipComplete, input);
        PlacementBatch.Plan plan = discovery.ready() ? reserveBatch(true, input)
            : new PlacementBatch.Plan(false, discovery.reason(), List.of());
        return new PlacementGroups.Report(discovery, plan);
    }
    public synchronized int size() { return accepted.size(); }
}
