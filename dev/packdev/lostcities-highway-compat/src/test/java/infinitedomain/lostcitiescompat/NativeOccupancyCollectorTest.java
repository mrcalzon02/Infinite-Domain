package infinitedomain.lostcitiescompat;

import java.util.*;
import static infinitedomain.lostcitiescompat.PlacementAdmission.*;
import static infinitedomain.lostcitiescompat.NativeOccupancy.*;
import static infinitedomain.lostcitiescompat.NativeOccupancyCollector.*;

public final class NativeOccupancyCollectorTest {
    static final Context C=new Context("world","overworld","border");
    static final Box B=new Box(-1,0,0,16,20,0);
    static final Claim ROAD=new Claim("road",new Box(-30,0,0,30,2,2));
    static int checks;
    static void check(boolean b,String m){if(!b)throw new AssertionError(m);checks++;}
    static class Fixture implements Source {
        long rev=7; int indexes,owners; String fault="";
        public long revision(){return rev;}
        public Optional<Index> index(Context c,Chunk chunk,int low,int high){
            indexes++;
            if(fault.equals("missing") && chunk.x()==0)return Optional.empty();
            if(fault.equals("mutate"))rev=8;
            return Optional.of(new Index(c,fault.equals("stale")?6:7,chunk,low,
                fault.equals("height")?high-1:high,!fault.equals("partial"),
                (fault.equals("clear") || fault.equals("omit_first")&&chunk.x()==-1
                    || fault.equals("omit_middle")&&chunk.x()==0 || fault.equals("omit_last")&&chunk.x()==1
                    || fault.equals("short_owner")&&chunk.x()!=0 || fault.equals("high_owner")&&chunk.x()!=0)
                    ?List.of():fault.equals("limit")?Collections.nCopies(MAX_REFERENCES+1,"road"):
                fault.equals("blank")?List.of(""):List.of("road","road")));
        }
        public Optional<Owner> owner(Context c,String id){
            owners++;
            if(fault.equals("unresolved"))return Optional.empty();
            return Optional.of(new Owner(c,fault.equals("owner_stale")?6:7,
                fault.equals("wrong_owner")?new Claim("other",ROAD.envelope()):
                fault.equals("short_owner")?new Claim("road",new Box(0,0,0,15,2,2)):
                fault.equals("high_owner")?new Claim("road",new Box(-30,21,0,30,30,2)):ROAD,!fault.equals("unverified")));
        }
    }
    static CollectionResult run(Fixture f){return collect(C,7,B,f);}
    static void deny(String fault,String reason){Fixture f=new Fixture();f.fault=fault;var r=run(f);
        check(!r.assembly().snapshot().complete()&&r.assembly().reason().equals(reason),fault);
        check(evaluate(r.assembly().snapshot(),new Candidate(C,List.of(B),B,true)).decision()==Decision.UNKNOWN,"not authorized: "+fault);}
    public static void main(String[] args){
        Fixture f=new Fixture();var r=run(f);
        check(r.assembly().snapshot().complete(),"complete index");
        check(r.indexesRead()==3 && f.indexes==3,"negative and positive boundaries");
        check(r.ownersResolved()==1 && f.owners==1,"owner lookup deduplicated");
        check(r.assembly().snapshot().claims().equals(List.of(ROAD)),"full owner envelope preserved");
        check(evaluate(r.assembly().snapshot(),new Candidate(C,List.of(B),B,true)).decision()==Decision.CONFLICT,"road protected");
        f=new Fixture();f.fault="clear";check(evaluate(run(f).assembly().snapshot(),new Candidate(C,List.of(B),B,true)).decision()==Decision.ALLOW,"clear domain");
        deny("missing","index_unavailable");deny("stale","index_identity_mismatch");deny("height","index_incomplete");
        deny("partial","index_incomplete");deny("unresolved","owner_unavailable");deny("owner_stale","owner_identity_mismatch");
        deny("wrong_owner","owner_identity_mismatch");deny("unverified","owner_envelope_unverified");deny("mutate","source_changed_during_collection");
        deny("limit","reference_limit");deny("blank","invalid_owner_id");
        deny("omit_first","owner_reference_incomplete");deny("omit_middle","owner_reference_incomplete");
        deny("omit_last","owner_reference_incomplete");
        f=new Fixture();f.fault="short_owner";check(run(f).assembly().snapshot().complete(),"owner only needs intersected chunks");
        f=new Fixture();f.fault="high_owner";check(run(f).assembly().snapshot().complete()&&run(f).assembly().snapshot().claims().isEmpty(),"out-of-height owner does not require other references");
        f=new Fixture();f.rev=8;check(run(f).assembly().reason().equals("source_revision_mismatch")&&f.indexes==0,"stale before lookup");
        f=new Fixture();check(collect(C,7,new Box(Integer.MIN_VALUE,0,Integer.MIN_VALUE,Integer.MAX_VALUE,20,Integer.MAX_VALUE),f).assembly().reason().equals("coverage_limit")&&f.indexes==0,"no lookup for oversized domain");
        System.out.println("NativeOccupancyCollectorTest: "+checks+" assertions passed");
    }
}
