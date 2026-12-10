package infinitedomain.lostcitiescompat;
import java.util.Arrays;
import java.util.BitSet;
public final class SectionDeltaTest {
    static int checks;
    static void check(boolean b){if(!b)throw new AssertionError();checks++;}
    static void rejects(Runnable r){try{r.run();throw new AssertionError();}catch(IllegalArgumentException expected){checks++;}}
    public static void main(String[] args) {
        Object[] before=new Object[8192],after=new Object[8192];Arrays.fill(before,"air");Arrays.fill(after,"air");
        BitSet observed=new BitSet();
        int a=SectionDelta.index(15,0,2,8192),b=SectionDelta.index(0,31,15,8192);
        after[a]="stone";after[b]="glass";observed.set(a);observed.set(0);
        var result=SectionDelta.compare(before,after,observed);
        check(result.changed()==2);check(result.observedChanged()==1);check(result.unobservedChanged()==1);
        check(result.observedNoNetChange()==1);check(result.minX()==0&&result.maxX()==15);
        check(result.minY()==0&&result.maxY()==31);check(result.minZ()==2&&result.maxZ()==15);
        check(!result.placementAuthorized());
        var empty=SectionDelta.compare(before,before,new BitSet());check(empty.changed()==0&&empty.minX()==-1&&empty.maxY()==-1);
        rejects(()->SectionDelta.index(-1,0,0,8192));rejects(()->SectionDelta.index(0,32,0,8192));
        rejects(()->SectionDelta.compare(before,new Object[4096],observed));
        rejects(()->SectionDelta.compare(before,new Object[8192],observed));
        observed.set(8192);rejects(()->SectionDelta.compare(before,after,observed));
        System.out.println("SectionDeltaTest: "+checks+" assertions passed");
    }
}
