package infinitedomain.lostcitiescompat;

import java.util.*;
import static infinitedomain.lostcitiescompat.PlacementAdmission.*;
import static infinitedomain.lostcitiescompat.NativeOccupancy.*;
import static infinitedomain.lostcitiescompat.NativeOccupancyCollector.*;
import static infinitedomain.lostcitiescompat.NativePlacementGate.*;

public final class NativeOccupancyIndexTest {
    static int checks;
    static void check(boolean v,String m){if(!v)throw new AssertionError(m);checks++;}
    static final Context C=new Context("session","overworld","west");
    static final Box DOMAIN=new Box(-16,-64,-16,31,319,15);
    static final Claim ROAD=new Claim("road",new Box(-50,0,0,19,2,3));
    static final Claim RAIL=new Claim("rail",new Box(0,-20,-16,15,-10,15));
    static Candidate candidate(Context c,Box b){return new Candidate(c,List.of(b),b,true);}
    public static void main(String[] args){
        var source=new NativeOccupancyIndex("session","overworld");
        check(source.revision()==-1 && source.index(C,new Chunk(0,0),0,10).isEmpty(),"unpublished");
        var p=source.publish(DOMAIN,true,List.of(ROAD,RAIL));
        check(p.published()&&p.revision()==0&&p.chunks()==6&&p.references()==5,"complete bounded index");
        check(source.index(C,new Chunk(-1,0),0,10).orElseThrow().owners().equals(List.of("road")),"external origin indexed");
        check(source.index(C,new Chunk(0,0),-20,-10).orElseThrow().owners().equals(List.of("rail")),"height filtering");
        check(source.index(C,new Chunk(1,-1),0,10).orElseThrow().owners().isEmpty(),"certified empty tile");
        check(source.index(C,new Chunk(2,0),0,10).isEmpty(),"outside domain unknown");
        check(source.index(C,new Chunk(0,0),-65,10).isEmpty(),"outside height unknown");
        check(source.index(C,new Chunk(0,0),10,0).isEmpty(),"inverted height rejected");
        check(source.index(new Context("other","overworld","west"),new Chunk(0,0),0,10).isEmpty(),"world isolation");
        check(source.index(new Context("session","nether","west"),new Chunk(0,0),0,10).isEmpty(),"dimension isolation");
        var east=new Context("session","overworld","east");
        check(source.owner(east,"road").orElseThrow().claim().equals(ROAD),"unclipped shared owner");
        Box cross=new Box(-1,0,0,16,3,3);
        var snap=collect(C,0,cross,source).assembly();
        check(snap.snapshot().complete()&&snap.snapshot().claims().equals(List.of(ROAD)),"cross chunk complete");
        check(evaluate(snap.snapshot(),candidate(C,cross)).decision()==Decision.CONFLICT,"native road protected");
        var gate=new NativePlacementGate("session","overworld",source);
        Box clear=new Box(20,0,4,23,4,7);
        Candidate a=candidate(east,clear);
        var submission=gate.submit(0,true,List.of(new Proposed("road-overlap",9,candidate(C,cross)),new Proposed("adjacent",1,a)));
        check(submission.ready()&&submission.outcomes().getFirst().result().decision()==Decision.CONFLICT,"native collision denied");
        check(gate.status().pending()==1,"adjacent structure accepted");
        int[] writes={0};
        check(gate.write(0,"adjacent",a,()->writes[0]++).written()&&writes[0]==1,"guarded adjacent write");
        check(gate.closeEpoch(0),"close");
        source.invalidate();
        check(source.revision()==1&&source.owner(C,"road").isEmpty(),"invalidate clears old owners");
        check(!collect(C,0,cross,source).assembly().snapshot().complete(),"old epoch rejected");
        p=source.publish(DOMAIN,true,List.of());
        check(p.published()&&p.revision()==2&&collect(C,2,cross,source).assembly().snapshot().claims().isEmpty(),"replacement empty catalog");
        check(!source.publish(DOMAIN,false,List.of()).published()&&source.index(C,new Chunk(0,0),0,10).isEmpty(),"partial publication fails closed");
        check(source.publish(new Box(-1,0,0,15,5,15),true,List.of()).reason().equals("unaligned_coverage"),"partial tile not certified");
        check(source.publish(new Box(0,0,0,65551,5,15),true,List.of()).reason().equals("coverage_limit"),"bounded domain");
        check(source.publish(DOMAIN,true,List.of(ROAD,ROAD)).reason().equals("duplicate_owner"),"duplicate owner rejected");
        check(source.publish(DOMAIN,true,Collections.nCopies(MAX_OWNERS+1,ROAD)).reason().equals("owner_limit"),"bounded owner count");
        List<Claim> dense=new ArrayList<>();
        Box huge=new Box(0,0,0,1023,5,1023);
        for(int i=0;i<17;i++)dense.add(new Claim("owner-"+i,huge));
        check(source.publish(huge,true,dense).reason().equals("reference_limit"),"bounded references");
        check(source.owner(C,"owner-0").isEmpty(),"failed publication cannot leak partial state");
        p=source.publish(DOMAIN,true,List.of(new Claim("b",ROAD.envelope()),new Claim("a",ROAD.envelope())));
        check(p.published()&&source.index(C,new Chunk(0,0),0,2).orElseThrow().owners().equals(List.of("a","b")),"stable owner order");
        System.out.println("NativeOccupancyIndexTest: "+checks+" assertions passed");
    }
}
