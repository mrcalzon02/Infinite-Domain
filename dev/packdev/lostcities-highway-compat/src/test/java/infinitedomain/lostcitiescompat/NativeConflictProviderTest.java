package infinitedomain.lostcitiescompat;
import java.util.*;
import static infinitedomain.lostcitiescompat.PlacementAdmission.*;
public final class NativeConflictProviderTest {
    static int checks;
    static void check(boolean b){if(!b)throw new AssertionError();checks++;}
    static Candidate candidate(String world,String dim,int x,int y,int z,boolean verified){
        Box b=new Box(x,y,z,x,y,z);return new Candidate(new Context(world,dim,"r"),List.of(b),b,verified);
    }
    public static void main(String[] args){
        var p=new NativeConflictProvider("w","d",-64,319,4);var t=p.token();
        check(p.record(t,-2,-1,-1,0,"building"));check(p.state().columns()==4);
        check(p.record(t,-1,0,-1,0,"rail"));check(p.state().columns()==4);
        check(p.probe(t,candidate("w","d",-17,-64,-1,true)).result().decision()==Decision.CONFLICT);
        check(p.probe(t,candidate("w","d",-1,319,0,true)).result().decision()==Decision.CONFLICT);
        check(p.probe(t,candidate("w","d",0,64,0,true)).result().decision()==Decision.UNKNOWN);
        check(p.probe(t,candidate("w","d",-1,320,0,true)).result().decision()==Decision.UNKNOWN);
        check(p.probe(t,candidate("other","d",-1,64,0,true)).result().decision()==Decision.UNKNOWN);
        check(p.probe(t,candidate("w","other",-1,64,0,true)).result().decision()==Decision.UNKNOWN);
        check(p.probe(t,candidate("w","d",-1,64,0,false)).result().decision()==Decision.UNKNOWN);
        check(!p.record(t,0,0,1,0,"road"));check(p.state().saturated());check(p.state().columns()==4);
        check(p.probe(t,candidate("w","d",0,64,0,true)).result().reason().equals("partial_catalog_saturated"));
        check(p.probe(t,candidate("w","d",-1,64,0,true)).result().decision()==Decision.CONFLICT);
        p.invalidate();check(p.state().columns()==0&&!p.state().saturated());check(!p.record(t,0,0,0,0,"stale"));
        var next=p.token();check(next!=t);check(p.record(next,0,0,0,0,"road"));
        check(p.probe(t,candidate("w","d",0,64,0,true)).result().decision()==Decision.UNKNOWN);
        check(p.probe(next,candidate("w","d",0,64,0,true)).result().decision()==Decision.CONFLICT);
        var foreign=new NativeConflictProvider("w","d",-64,319,4);
        check(!foreign.record(next,0,0,0,0,"foreign"));
        check(foreign.probe(next,candidate("w","d",0,64,0,true)).result().decision()==Decision.UNKNOWN);
        p.close();check(p.state().closed());check(!p.record(p.token(),0,0,0,0,"closed"));
        check(p.probe(p.token(),candidate("w","d",0,64,0,true)).result().decision()==Decision.UNKNOWN);
        System.out.println("NativeConflictProviderTest: "+checks+" assertions passed");
    }
}
