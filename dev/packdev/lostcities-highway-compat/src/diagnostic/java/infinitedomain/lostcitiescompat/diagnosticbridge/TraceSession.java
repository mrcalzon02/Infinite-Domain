package infinitedomain.lostcitiescompat.diagnosticbridge;

import java.util.concurrent.atomic.AtomicInteger;
import infinitedomain.lostcitiescompat.NativeWriteTrace;
import infinitedomain.lostcitiescompat.NativeWriteTrace.Kind;
import infinitedomain.lostcitiescompat.NativeOccupancy.Chunk;
import infinitedomain.lostcitiescompat.PlacementAdmission.Context;
import net.minecraft.server.level.WorldGenRegion;
import net.minecraft.world.level.chunk.ChunkAccess;

/** Public because merged mixin methods execute in the native target package. */
public final class TraceSession {
    private static final boolean ENABLED=Boolean.getBoolean("infinitedomain.lostcities.writeTrace");
    private static final AtomicInteger REMAINING=new AtomicInteger(128);
    private static final System.Logger LOG=System.getLogger("InfiniteDomain.NativeWriteTrace");
    public record Ticket(NativeWriteTrace.Scope scope, boolean log) {}
    private TraceSession() {}

    public static Ticket openSafely(WorldGenRegion region,ChunkAccess chunk) {
        try { return open(region,chunk); }
        catch (RuntimeException failure) {
            LOG.log(System.Logger.Level.WARNING,"Write trace setup failed",failure);
            return null;
        }
    }

    private static Ticket open(WorldGenRegion region,ChunkAccess chunk) {
        if(!ENABLED) return null;
        boolean log=REMAINING.getAndUpdate(n->n>0?n-1:0)>0;
        if(!log && !NativeWriteTrace.active()) return null;
        // Preserve nesting even after the log budget is exhausted.
        if(!log) NativeWriteTrace.warnUnknownPath();
        var level=region.getLevel();
        var context=new Context("diagnostic-"+Integer.toUnsignedString(System.identityHashCode(level)),
            level.dimension().location().toString(),"generation");
        return new Ticket(NativeWriteTrace.open(context,new Chunk(chunk.getPos().x,chunk.getPos().z),16),log);
    }

    public static void direct(boolean accepted,int x,int y,int z) {
        NativeWriteTrace.record(accepted?Kind.DIRECT_ACCEPTED:Kind.DIRECT_REJECTED,x,y,z);
    }

    public static void finish(Ticket ticket) {
        ticket.scope().close();
        if(ticket.log()) LOG.log(System.Logger.Level.INFO,"ID_NATIVE_WRITE_TRACE {0}",ticket.scope().summary());
    }
}
