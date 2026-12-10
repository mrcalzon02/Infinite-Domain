package infinitedomain.lostcitiescompat;

import java.util.*;
import static infinitedomain.lostcitiescompat.PlacementAdmission.*;
import static infinitedomain.lostcitiescompat.PlacementLifecycle.*;
import static infinitedomain.lostcitiescompat.NativeOccupancyCollector.*;

/** Opt-in bridge from native collection to reservation and immediate placement.
 * The source is the shared monitor: ALL native occupancy mutations and revision
 * increments must hold it, and callbacks must finish synchronously under it.
 * Use one gate/source per world session and dimension. This class does not
 * install a Minecraft hook or prove that a particular source honors the contract.
 */
public final class NativePlacementGate {
    public record Proposed(String id, int priority, Candidate candidate) {
        public Proposed {
            if (id == null || id.isBlank()) throw new IllegalArgumentException("missing stable ID");
            Objects.requireNonNull(candidate);
        }
    }
    public record WriteResult(boolean written, String reason, List<String> conflicts) {
        public WriteResult { conflicts = List.copyOf(conflicts); }
    }

    private final Source source;
    private final PlacementLifecycle lifecycle;
    private final String world, dimension;
    private boolean busy;

    public NativePlacementGate(String world, String dimension, Source source) {
        Context scope = new Context(world, dimension, "validation");
        this.world = scope.world();
        this.dimension = scope.dimension();
        this.source = Objects.requireNonNull(source);
        lifecycle = new PlacementLifecycle(world, dimension);
    }

    /** Collect all candidate envelopes from the same revision before publishing reservations. */
    public Submission submit(long epoch, boolean membershipComplete, List<Proposed> proposed) {
        synchronized (source) {
            if (busy) return defer("gate_busy");
            busy = true;
            try {
                Status status = lifecycle.status();
                if (status.active()) return defer("epoch_active");
                if (epoch <= status.lastEpoch()) return defer("stale_epoch");
                if (!membershipComplete) return defer("incomplete_membership");
                if (source.revision() != epoch) return defer("source_revision_mismatch");
                List<Proposed> input = List.copyOf(proposed);
                Set<String> ids = new HashSet<>();
                for (Proposed p : input) {
                    if (!ids.add(p.id())) return defer("duplicate_candidate:" + p.id());
                    if (!valid(p.candidate())) return defer("invalid_candidate:" + p.id());
                }
                List<StampedRequest> requests = new ArrayList<>();
                for (Proposed p : input) {
                    Candidate c = p.candidate();
                    var a = collect(c.context(), epoch, c.writeEnvelope(), source).assembly();
                    if (!a.snapshot().complete()) return defer(a.reason() + ":" + p.id());
                    requests.add(new StampedRequest(epoch,
                        new PlacementBatch.Request(p.id(), p.priority(), a.snapshot(), c)));
                }
                if (source.revision() != epoch) return defer("source_changed_before_reservation");
                return lifecycle.submit(epoch, true, requests);
            } finally {
                busy = false;
            }
        }
    }

    /** Recollect immediately before consuming the exact permit, and perform the
     * synchronous native write without releasing the shared monitor. An exception
     * propagates; a potentially partially written envelope remains reserved.
     */
    public WriteResult write(long epoch, String id, Candidate actual, Runnable nativeWrite) {
        Objects.requireNonNull(nativeWrite);
        synchronized (source) {
            if (busy) return denied("gate_busy");
            busy = true;
            try {
                Status status = lifecycle.status();
                if (!status.active() || epoch != status.lastEpoch()) return denied("inactive_or_stale_epoch");
                if (!valid(actual)) return denied("invalid_candidate");
                if (source.revision() != epoch) return denied("source_revision_mismatch");
                var a = collect(actual.context(), epoch, actual.writeEnvelope(), source).assembly();
                if (!a.snapshot().complete()) return denied(a.reason());
                Result result = evaluate(a.snapshot(), actual);
                if (result.decision() != Decision.ALLOW)
                    return new WriteResult(false, result.reason(), result.conflicts());
                if (source.revision() != epoch) return denied("source_changed_before_write");
                var permit = lifecycle.beginWrite(epoch, id, actual);
                if (permit.isEmpty()) return denied("permit_unavailable");
                try {
                    nativeWrite.run();
                    return new WriteResult(true, "write_completed", List.of());
                } finally {
                    lifecycle.finishWrite(permit.get());
                }
            } finally {
                busy = false;
            }
        }
    }

    public boolean closeEpoch(long epoch) {
        synchronized (source) { return !busy && lifecycle.closeEpoch(epoch); }
    }
    public Status status() {
        synchronized (source) { return lifecycle.status(); }
    }
    private boolean valid(Candidate c) {
        return c != null && world.equals(c.context().world())
            && dimension.equals(c.context().dimension())
            && c.envelopeVerified() && c.writeEnvelope() != null;
    }
    private static Submission defer(String reason) { return new Submission(false, reason, List.of()); }
    private static WriteResult denied(String reason) { return new WriteResult(false, reason, List.of()); }
}
