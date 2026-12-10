package infinitedomain.lostcitiescompat;

import java.util.concurrent.*;
import static infinitedomain.lostcitiescompat.NativeWriteTrace.*;
import static infinitedomain.lostcitiescompat.PlacementAdmission.*;
import static infinitedomain.lostcitiescompat.NativeOccupancy.Chunk;

public final class NativeWriteTraceTest {
    static int checks;
    static void check(boolean v,String m){if(!v)throw new AssertionError(m);checks++;}
    static final Context C=new Context("session","overworld","trace");
    static void rejects(Runnable r){try{r.run();throw new AssertionError("expected rejection");}catch(IllegalStateException expected){checks++;}}
    public static void main(String[] args)throws Exception{
        check(!active(),"disabled by default");
        record(Kind.INTENT,0,0,0);
        var s=open(C,new Chunk(-1,0),2);
        try(s){
            record(Kind.SECTION_CHANGED,-16,-64,0);
            record(Kind.SECTION_UNCHANGED,-1,319,15);
            record(Kind.INTENT,-1,10,3);
            phase(Phase.POST_FLUSH);
            record(Kind.DIRECT_ACCEPTED,0,5,1);
            record(Kind.DIRECT_REJECTED,0,6,1);
            warnUnknownPath();
            var nested=open(C,new Chunk(2,0),1);
            rejects(s::close);
            try(nested){record(Kind.BLOCK_ENTITY,32,50,0);nested.returnedNormally();}
            check(nested.summary().observations()==1,"nested scope isolated");
            phase(Phase.POST_TODO);
            record(Kind.BLOCK_ENTITY,32,7,1);
            record(Kind.DIRECT_ACCEPTED,32,8,1);
            record(Kind.SECTION_CHANGED,-2,20,2);
            s.returnedNormally();
        }
        var r=s.summary();
        check(!active(),"scope removed");
        check(r.returnedNormally()&&r.truncated(),"normal but truncated");
        check(!r.placementAuthorized(),"diagnostics never authorize placement");
        check(r.observations()==8&&r.outsideOrigin()==4,"all observations counted despite cap");
        check(r.destinations().size()==2,"bounded destination count");
        check(r.destinations().getFirst().chunk().equals(new Chunk(-1,0)),"negative coordinates sorted");
        check(r.destinations().getFirst().observedBounds().equals(new Box(-16,-64,0,-1,319,15)),"absolute bounds");
        check(r.destinations().getFirst().observations()==4,"local observation count");
        check(r.kinds().get(Kind.SECTION_CHANGED)==2L&&r.kinds().get(Kind.SECTION_UNCHANGED)==1L,"unchanged separate");
        check(r.kinds().get(Kind.DIRECT_ACCEPTED)==2L&&r.kinds().get(Kind.DIRECT_REJECTED)==1L,"direct result separate");
        check(r.phases().get(Phase.POST_TODO)==3L&&r.phases().get(Phase.POST_FLUSH)==2L,"phase restored after nested scope");
        check(r.unscopedPathWarnings()==1L,"known path gap retained");
        rejects(s::close);
        var failed=open(C,new Chunk(0,0),1);
        try(failed){record(Kind.INTENT,1,2,3);throw new IllegalArgumentException("native failure");}
        catch(IllegalArgumentException expected){check(expected.getMessage().equals("native failure"),"original failure preserved");}
        check(!failed.summary().returnedNormally()&&!active(),"failed scope cleaned");
        try(var executor=Executors.newFixedThreadPool(4)){
            var own=open(C,new Chunk(0,0),1);
            try(own){
                var jobs=new java.util.ArrayList<Future<Long>>();
                for(int i=0;i<16;i++)jobs.add(executor.submit(()->{
                    if(active())throw new AssertionError("thread leaked");
                    var other=open(C,new Chunk(0,0),1);
                    try(other){record(Kind.SECTION_CHANGED,1,2,3);other.returnedNormally();}
                    return other.summary().observations();
                }));
                for(var job:jobs)check(job.get()==1L,"worker scope isolated");
                check(executor.submit(()->{try{own.close();return false;}catch(IllegalStateException expected){return true;}}).get(),"foreign close rejected");
                own.returnedNormally();
            }
            check(own.summary().observations()==0,"no cross-thread pollution");
        }
        System.out.println("NativeWriteTraceTest: "+checks+" assertions passed");
    }
}
