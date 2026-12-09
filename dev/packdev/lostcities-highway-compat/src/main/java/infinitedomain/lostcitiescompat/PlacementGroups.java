package infinitedomain.lostcitiescompat;

import java.util.*;
import static infinitedomain.lostcitiescompat.PlacementAdmission.*;
import static infinitedomain.lostcitiescompat.PlacementBatch.*;

/** Connected components of full write envelopes, never of chunk origins or visible pieces. */
public final class PlacementGroups {
    private PlacementGroups() {}
    public record Group(String id, List<String> members) {
        public Group { members = List.copyOf(members); }
    }
    public record Discovery(boolean ready, String reason, List<Group> groups) {
        public Discovery { groups = List.copyOf(groups); }
    }
    public record Report(Discovery discovery, Plan plan) {}

    /** Completeness must be certified by the caller for the entire discovery domain.
     * Components are diagnostic only; native claims from every snapshot still enter
     * the single atomic batch. Do not independently publish these groups.
     */
    public static Discovery discover(String world, String dimension, boolean complete, List<Request> requests) {
        new Context(world, dimension, "validation");
        List<Request> ordered = new ArrayList<>(List.copyOf(requests));
        ordered.sort(Comparator.comparing(Request::id));
        Set<String> ids = new HashSet<>();
        for (Request r : ordered) if (!ids.add(r.id())) throw new IllegalArgumentException("duplicate stable ID: " + r.id());
        if (!complete) return deferred("incomplete_membership");
        for (Request r : ordered) {
            Candidate c = r.candidate();
            Snapshot s = r.snapshot();
            if (!world.equals(c.context().world()) || !dimension.equals(c.context().dimension()) || !c.context().equals(s.context()))
                return deferred("context_mismatch:" + r.id());
            if (!c.envelopeVerified() || c.writeEnvelope() == null) return deferred("unverified_write_envelope:" + r.id());
            if (!s.complete() || !s.coverage().contains(c.writeEnvelope())) return deferred("incomplete_coverage:" + r.id());
        }
        ordered.sort(Comparator.comparingInt((Request r) -> r.candidate().writeEnvelope().minX()).thenComparing(Request::id));
        int n = ordered.size();
        int[] parent = new int[n], size = new int[n];
        for (int i = 0; i < n; i++) { parent[i] = i; size[i] = 1; }
        List<Integer> active = new ArrayList<>();
        for (int i = 0; i < n; i++) {
            Box box = ordered.get(i).candidate().writeEnvelope();
            for (Iterator<Integer> it = active.iterator(); it.hasNext();) {
                int j = it.next();
                Box other = ordered.get(j).candidate().writeEnvelope();
                if (other.maxX() < box.minX()) it.remove();
                else if (box.intersects(other)) {
                    int a = root(parent, i), b = root(parent, j);
                    if (a != b) {
                        if (size[a] < size[b]) { int swap = a; a = b; b = swap; }
                        parent[b] = a; size[a] += size[b];
                    }
                }
            }
            active.add(i);
        }
        Map<Integer, List<String>> components = new HashMap<>();
        for (int i = 0; i < n; i++) components.computeIfAbsent(root(parent, i), k -> new ArrayList<>()).add(ordered.get(i).id());
        List<Group> groups = new ArrayList<>();
        for (List<String> members : components.values()) {
            members.sort(Comparator.naturalOrder());
            groups.add(new Group(members.get(0), members));
        }
        groups.sort(Comparator.comparing(Group::id));
        return new Discovery(true, "complete_discovery", groups);
    }
    private static int root(int[] parent, int i) {
        while (parent[i] != i) { parent[i] = parent[parent[i]]; i = parent[i]; }
        return i;
    }
    private static Discovery deferred(String reason) { return new Discovery(false, reason, List.of()); }
}
