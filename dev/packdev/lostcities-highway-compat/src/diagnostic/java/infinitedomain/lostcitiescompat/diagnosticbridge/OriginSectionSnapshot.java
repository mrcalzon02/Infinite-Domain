package infinitedomain.lostcitiescompat.diagnosticbridge;

import java.util.BitSet;
import java.util.Base64;
import java.util.Objects;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.util.zip.DeflaterOutputStream;
import net.minecraft.world.level.block.Blocks;
import infinitedomain.lostcitiescompat.SectionDelta;
import net.minecraft.world.level.chunk.ChunkAccess;
import net.minecraft.world.level.chunk.LevelChunkSection;
import net.minecraft.world.level.block.state.BlockState;

/** Independent origin-section reads, no neighbor loading, no world mutation. */
public final class OriginSectionSnapshot {
    private static final int MAX_SECTIONS=64;
    private final ChunkAccess chunk;
    private final int x,z,minY;
    private final BlockState[] before;
    private final BitSet observed=new BitSet();
    private long outside;
    private OriginSectionSnapshot(ChunkAccess chunk) {
        this.chunk=chunk;
        x=chunk.getPos().x;z=chunk.getPos().z;minY=chunk.getMinBuildHeight();
        before=read(chunk);
    }
    public static OriginSectionSnapshot capture(ChunkAccess chunk){return new OriginSectionSnapshot(chunk);}
    private static BlockState[] read(ChunkAccess chunk) {
        LevelChunkSection[] sections=chunk.getSections();
        if(sections.length<1||sections.length>MAX_SECTIONS)throw new IllegalArgumentException("section limit");
        BlockState[] data=new BlockState[sections.length*4096];
        int i=0;
        for(LevelChunkSection section:sections) {
            if(section==null)throw new IllegalArgumentException("missing section");
            for(int y=0;y<16;y++)for(int z=0;z<16;z++)for(int x=0;x<16;x++)
                data[i++]=section.getBlockState(x,y,z);
        }
        return data;
    }
    public void observe(int bx,int by,int bz) {
        if(Math.floorDiv(bx,16)!=x||Math.floorDiv(bz,16)!=z||by<minY||(long)by-minY>=before.length/256){
            outside++;return;
        }
        observed.set(SectionDelta.index(Math.floorMod(bx,16),by-minY,Math.floorMod(bz,16),before.length));
    }
    public record Evidence(String summary,String mask) {}
    public Evidence finish(boolean captureMask) {
        BlockState[] after=read(chunk);
        var r=SectionDelta.compare(before,after,observed);
        String summary= "origin="+x+","+z+" minBuildY="+minY+" cells="+r.cells()+" changed="+r.changed()
            +" covered="+r.observedChanged()+" unobserved="+r.unobservedChanged()
            +" observedNoNetChange="+r.observedNoNetChange()+" outside="+outside
            +" localBounds="+r.minX()+","+r.minY()+","+r.minZ()+","+r.maxX()+","+r.maxY()+","+r.maxZ();
        if(!captureMask)return new Evidence(summary,null);
        BitSet changed=new BitSet(before.length);
        int removedMarkers=0,createdMarkers=0;
        for(int i=0;i<before.length;i++){
            if(!Objects.equals(before[i],after[i])){
                changed.set(i);
                boolean was=before[i].is(Blocks.MAGENTA_GLAZED_TERRACOTTA);
                boolean now=after[i].is(Blocks.MAGENTA_GLAZED_TERRACOTTA);
                if(was&&!now)removedMarkers++;
                if(!was&&now)createdMarkers++;
            }
        }
        if(changed.cardinality()!=r.changed())throw new IllegalStateException("delta mask count mismatch");
        var bytes=new ByteArrayOutputStream();
        try(var zip=new DeflaterOutputStream(bytes)){zip.write(changed.toByteArray());}
        catch(IOException failure){throw new UncheckedIOException(failure);}
        String mask="origin="+x+","+z+" minBuildY="+minY+" cells="+before.length
            +" changed="+r.changed()+" removedMarkers="+removedMarkers+" createdMarkers="+createdMarkers
            +" encoding=zlib-bitset-le data="+Base64.getEncoder().encodeToString(bytes.toByteArray());
        return new Evidence(summary,mask);
    }
}
