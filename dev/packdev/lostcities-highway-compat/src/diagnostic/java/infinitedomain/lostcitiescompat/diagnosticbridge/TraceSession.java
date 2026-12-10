package infinitedomain.lostcitiescompat.diagnosticbridge;

import java.util.concurrent.atomic.AtomicInteger;
import java.util.*;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.block.state.BlockState;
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
    private static final ThreadLocal<Ticket> CURRENT=new ThreadLocal<>();
    private static final int SAMPLE_LIMIT=24;
    private static final boolean SNAPSHOTS=Boolean.getBoolean("infinitedomain.lostcities.sectionSnapshots");
    private static final int DIRECT_LIMIT=256;
    private static final boolean VOXELS=Boolean.getBoolean("infinitedomain.lostcities.voxelEvidence");
    private record Band(int x,int y,int z) {}
    private record DirectSample(String path,int x,int y,int z,boolean accepted,
                                BlockState before,BlockState requested,BlockState after) {}
    private static final class DirectEvidence {
        final List<DirectSample> samples=new ArrayList<>();
        int dropped,readFailures;
    }
    private record Sample(int x,int y,int z,BlockState before,BlockState after) {}
    public record Ticket(NativeWriteTrace.Scope scope, boolean log, Ticket previous,
                         Map<Band,Sample> samples, OriginSectionSnapshot snapshot, DirectEvidence directEvidence) {}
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
        OriginSectionSnapshot snapshot=log&&SNAPSHOTS?OriginSectionSnapshot.capture(chunk):null;
        var ticket=new Ticket(NativeWriteTrace.open(context,new Chunk(chunk.getPos().x,chunk.getPos().z),16),
            log,CURRENT.get(),new LinkedHashMap<>(),snapshot,new DirectEvidence());
        CURRENT.set(ticket);
        return ticket;
    }

    public static void direct(boolean accepted,int x,int y,int z) {
        NativeWriteTrace.record(accepted?Kind.DIRECT_ACCEPTED:Kind.DIRECT_REJECTED,x,y,z);
        Ticket t=CURRENT.get();
        if(accepted&&t!=null&&t.snapshot()!=null)t.snapshot().observe(x,y,z);
    }

    // Only inspect positions the native path has already read or resolved.
    // No chunk enumeration or forced loading is introduced.
    public static BlockState directBefore(LevelAccessor level,BlockPos pos) {
        Ticket t=CURRENT.get();
        if(t==null||!t.log()||!SNAPSHOTS)return null;
        try {return level.getBlockState(pos);}
        catch(RuntimeException failure){t.directEvidence().readFailures++;return null;}
    }

    public static void directAfter(String path,LevelAccessor level,BlockPos pos,
                                   BlockState before,BlockState requested,boolean accepted) {
        direct(accepted,pos.getX(),pos.getY(),pos.getZ());
        Ticket t=CURRENT.get();
        if(t==null||!t.log()||!SNAPSHOTS)return;
        DirectEvidence e=t.directEvidence();
        if(e.samples.size()>=DIRECT_LIMIT){e.dropped++;return;}
        BlockState after=null;
        try {after=level.getBlockState(pos);}
        catch(RuntimeException failure){e.readFailures++;}
        e.samples.add(new DirectSample(path,pos.getX(),pos.getY(),pos.getZ(),accepted,before,requested,after));
    }

    public static void section(int x,int y,int z,BlockState before,BlockState after) {
        NativeWriteTrace.record(before==after?Kind.SECTION_UNCHANGED:Kind.SECTION_CHANGED,x,y,z);
        Ticket ticket=CURRENT.get();
        if(ticket==null || !ticket.log() || before==null || after==null) return;
        if(ticket.snapshot()!=null&&before!=after)ticket.snapshot().observe(x,y,z);
        // One sampled changed block per destination vertical section, bounded globally per scope.
        Band band=new Band(Math.floorDiv(x,16),Math.floorDiv(y,16),Math.floorDiv(z,16));
        Sample sample=ticket.samples().get(band);
        if(sample!=null) {
            if(sample.x()==x && sample.y()==y && sample.z()==z)
                ticket.samples().put(band,new Sample(x,y,z,sample.before(),after));
        } else if(ticket.samples().size()<SAMPLE_LIMIT && before.getBlock()!=after.getBlock()) {
            ticket.samples().put(band,new Sample(x,y,z,before,after));
        }
    }

    public static void finish(Ticket ticket) {
        try {
            ticket.scope().close();
            if(!ticket.log()) return;
            var summary=ticket.scope().summary();
            LOG.log(System.Logger.Level.INFO,"ID_NATIVE_WRITE_TRACE {0}",summary);
            if(!summary.returnedNormally()) return;
            if(ticket.snapshot()!=null) {
                var evidence=ticket.snapshot().finish(VOXELS);
                LOG.log(System.Logger.Level.INFO,"ID_NATIVE_SECTION_DELTA "+evidence.summary());
                if(evidence.mask()!=null)LOG.log(System.Logger.Level.INFO,"ID_NATIVE_VOXEL_MASK "+evidence.mask());
                DirectEvidence e=ticket.directEvidence();
                LOG.log(System.Logger.Level.INFO,"ID_NATIVE_DIRECT_SUMMARY origin="+summary.origin().x()+","+summary.origin().z()
                    +" recorded="+e.samples.size()+" dropped="+e.dropped+" readFailures="+e.readFailures);
                for(var s:e.samples) {
                    boolean outside=Math.floorDiv(s.x(),16)!=summary.origin().x()||Math.floorDiv(s.z(),16)!=summary.origin().z();
                    boolean readable=s.before()!=null&&s.after()!=null;
                    LOG.log(System.Logger.Level.INFO,"ID_NATIVE_DIRECT_SAMPLE origin="+summary.origin().x()+","+summary.origin().z()
                        +" pos="+s.x()+","+s.y()+","+s.z()+" path="+s.path()+" accepted="+s.accepted()
                        +" outside="+outside+" readable="+readable
                        +" changed="+(readable&&!s.before().equals(s.after()))
                        +" requestedMatch="+(s.after()!=null&&s.after().equals(s.requested())));
                }
            }
            for(var sample:ticket.samples().values()) {
                String before=BuiltInRegistries.BLOCK.getKey(sample.before().getBlock()).toString();
                String after=BuiltInRegistries.BLOCK.getKey(sample.after().getBlock()).toString();
                if(before.equals(after)) continue;
                LOG.log(System.Logger.Level.INFO,
                    "ID_NATIVE_WRITE_SAMPLE dim="+summary.context().dimension()+" origin="+summary.origin().x()+","+summary.origin().z()
                    +" pos="+sample.x()+","+sample.y()+","+sample.z()+" before="+before+" after="+after);
            }
        } finally {
            if(ticket.previous()==null) CURRENT.remove(); else CURRENT.set(ticket.previous());
        }
    }
}
