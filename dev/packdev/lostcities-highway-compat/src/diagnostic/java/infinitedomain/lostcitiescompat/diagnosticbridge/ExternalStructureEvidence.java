package infinitedomain.lostcitiescompat.diagnosticbridge;

import java.util.*;
import java.util.concurrent.atomic.AtomicInteger;
import net.minecraft.core.registries.Registries;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.levelgen.structure.StructureStart;
import net.minecraft.world.level.levelgen.structure.PoolElementStructurePiece;
import net.minecraft.world.level.levelgen.structure.pools.SinglePoolElement;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import static infinitedomain.lostcitiescompat.PlacementAdmission.*;

/** Real structure-piece footprint evidence. Never verifies the complete foreign write envelope. */
public final class ExternalStructureEvidence {
    private static final boolean ENABLED=Boolean.getBoolean("infinitedomain.lostcities.externalShadow");
    private static final AtomicInteger BUDGET=new AtomicInteger(512);
    private static final int MAX_PIECES=4096;
    private static final System.Logger LOG=System.getLogger("InfiniteDomain.ExternalShadow");
    private ExternalStructureEvidence(){}
    private static Box copy(BoundingBox b){return new Box(b.minX(),b.minY(),b.minZ(),b.maxX(),b.maxY(),b.maxZ());}
    private static Box union(Box a,Box b){
        return new Box(Math.min(a.minX(),b.minX()),Math.min(a.minY(),b.minY()),Math.min(a.minZ(),b.minZ()),
            Math.max(a.maxX(),b.maxX()),Math.max(a.maxY(),b.maxY()),Math.max(a.maxZ(),b.maxZ()));
    }
    public static void observe(StructureStart start,WorldGenLevel level,ChunkPos chunk){
        if(!ENABLED||BUDGET.getAndUpdate(n->n>0?n-1:0)<=0)return;
        try {
            if(!start.isValid())return;
            var pieces=start.getPieces();
            if(pieces.isEmpty()||pieces.size()>MAX_PIECES){
                LOG.log(System.Logger.Level.WARNING,"External shadow evidence incomplete: piece limit");
                return;
            }
            var registry=level.registryAccess().registryOrThrow(Registries.STRUCTURE);
            var key=registry.getKey(start.getStructure());
            if(key==null){LOG.log(System.Logger.Level.WARNING,"External shadow evidence incomplete: unregistered structure");return;}
            Box bounds=null;
            for(var piece:pieces){
                Box b=copy(piece.getBoundingBox());
                bounds=bounds==null?b:union(bounds,b);
            }
            var origin=start.getChunkPos();
            // Restrict the transform receipt to the two controlled single-template assets.
            // The union box alone cannot recover rotation for a square template.
            if(pieces.size()==1 && (key.toString().equals("id_fixture:marker_lot")
                || key.toString().equals("infinite_domain:wasteland/radio_mast"))
                && pieces.get(0) instanceof PoolElementStructurePiece pool
                && pool.getElement().getClass()==SinglePoolElement.class){
                var pos=pool.getPosition();
                LOG.log(System.Logger.Level.INFO,"ID_EXTERNAL_TEMPLATE_TRANSFORM dim="+level.getLevel().dimension().location()
                    +" asset="+key+" start="+origin.x+","+origin.z+" target="+chunk.x+","+chunk.z
                    +" origin="+pos.getX()+","+pos.getY()+","+pos.getZ()+" rotation="+pool.getRotation().name()
                    +" bounds="+bounds.minX()+","+bounds.minY()+","+bounds.minZ()+","
                    +bounds.maxX()+","+bounds.maxY()+","+bounds.maxZ()+" envelopeVerified=false");
            }
            Result r=LiveConflictEvidence.probeFootprint(level.getLevel(),bounds);
            LOG.log(System.Logger.Level.INFO,"ID_EXTERNAL_STRUCTURE_SHADOW dim="+level.getLevel().dimension().location()
                +" asset="+key+" start="+origin.x+","+origin.z+" target="+chunk.x+","+chunk.z
                +" pieces="+pieces.size()+" bounds="+bounds.minX()+","+bounds.minY()+","+bounds.minZ()+","
                +bounds.maxX()+","+bounds.maxY()+","+bounds.maxZ()+" decision="+r.decision()
                +" reason="+r.reason()+" conflicts="+r.conflicts().size()+" envelopeVerified=false");
        }catch(RuntimeException failure){
            LOG.log(System.Logger.Level.WARNING,"External shadow evidence failed",failure);
        }
    }
}
