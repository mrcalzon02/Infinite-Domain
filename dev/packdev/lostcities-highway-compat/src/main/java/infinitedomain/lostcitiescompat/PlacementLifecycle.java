package infinitedomain.lostcitiescompat;

import java.util.*;
import static infinitedomain.lostcitiescompat.PlacementAdmission.*;
import static infinitedomain.lostcitiescompat.PlacementBatch.*;

/** Adapter boundary for one world session and dimension. No Minecraft hooks or world writes.
 * The native caller must certify snapshot freshness, full membership and write envelopes.
 * Epochs are monotonic caller-issued identifiers, not proof of native freshness by themselves.
 */
public final class PlacementLifecycle {
    public record StampedRequest(long epoch, Request request) {
        public StampedRequest { Objects.requireNonNull(request); }
    }
    public record Submission(boolean ready, String reason, List<Outcome> outcomes) {
        public Submission { outcomes = List.copyOf(outcomes); }
    }
    public record Status(long lastEpoch, boolean active, int pending, int inFlight, int retained) {}
    /** Opaque identity token; only the issuing coordinator can finish it. */
    public static final class Permit {
        private Permit() {}
    }
    private final PlacementReservations reservations;
    private final Map<String, Candidate> pending = new HashMap<>();
    private final Set<Permit> inFlight = new HashSet<>();
    private long lastEpoch = -1;
    private boolean active;

    public PlacementLifecycle(String world, String dimension) {
        reservations = new PlacementReservations(world, dimension);
    }
    public synchronized Submission submit(long epoch, boolean membershipComplete, List<StampedRequest> stamped) {
        if (active) return deferred("epoch_active");
        if (epoch <= lastEpoch) return deferred("stale_epoch");
        if (!membershipComplete) return deferred("incomplete_membership");
        List<StampedRequest> input = List.copyOf(stamped);
        if (input.stream().anyMatch(s -> s.epoch() != epoch)) return deferred("mixed_snapshot_epoch");
        List<Request> requests = input.stream().map(StampedRequest::request).toList();
        PlacementGroups.Report report = reservations.reserveDiscovered(true, requests);
        Plan plan = report.plan();
        if (!plan.ready()) return deferred(plan.reason());
        Map<String, Candidate> candidates = new HashMap<>();
        requests.forEach(r -> candidates.put(r.id(), r.candidate()));
        for (Outcome o : plan.outcomes()) {
            if (o.result().decision() == Decision.ALLOW) pending.put(o.id(), candidates.get(o.id()));
        }
        lastEpoch = epoch;
        active = true;
        return new Submission(true, plan.reason(), plan.outcomes());
    }
    /** Consume an exact admitted candidate once, immediately before its native write. */
    public synchronized Optional<Permit> beginWrite(long epoch, String id, Candidate actual) {
        if (!active || epoch != lastEpoch || actual == null || !actual.equals(pending.get(id))) return Optional.empty();
        pending.remove(id);
        Permit permit = new Permit();
        inFlight.add(permit);
        return Optional.of(permit);
    }
    /** Call in a native try/finally. Failure never releases the protected reservation. */
    public synchronized boolean finishWrite(Permit permit) {
        return inFlight.remove(permit);
    }
    /** Explicitly abandon unused permits; do not close while native writes are in flight. */
    public synchronized boolean closeEpoch(long epoch) {
        if (!active || epoch != lastEpoch || !inFlight.isEmpty()) return false;
        pending.clear();
        active = false;
        return true;
    }
    public synchronized Status status() {
        return new Status(lastEpoch, active, pending.size(), inFlight.size(), reservations.size());
    }
    private static Submission deferred(String reason) { return new Submission(false, reason, List.of()); }
}
