package infinitedomain.lostcitiescompat;
import java.util.*;
import static infinitedomain.lostcitiescompat.NativePlannerGrid.*;
public final class NativePlannerGridTest {
    static int checks;
    static void check(boolean v){if(!v)throw new AssertionError();checks++;}
    public static void main(String[] args){
        Cell[] grid=new Cell[16];grid[5]=new Cell("a",0,0);grid[6]=new Cell("a",0,1);
        grid[9]=new Cell("a",1,0);grid[10]=new Cell("a",1,1);
        Lot lot=new Lot("a",1,1,2,2);
        var r=verify(4,List.of(lot),grid);
        check(r.gridVerified());check(r.occupied()==4);check(r.owners()==1);check(!r.placementAuthorized());
        check(verify(4,List.of(),new Cell[16]).gridVerified());
        check(!verify(4,List.of(lot,lot),grid).gridVerified());
        check(!verify(4,List.of(new Lot("a",3,3,2,2)),grid).gridVerified());
        check(!verify(4,List.of(new Lot("a",Integer.MAX_VALUE,0,2,2)),grid).gridVerified());
        grid[10]=new Cell("a",1,0);
        check(!verify(4,List.of(lot),grid).gridVerified());
        grid[10]=new Cell("b",1,1);
        check(!verify(4,List.of(lot),grid).gridVerified());
        grid[10]=null;
        check(!verify(4,List.of(lot),grid).gridVerified());
        check(!verify(129,List.of(),new Cell[0]).gridVerified());
        check(!verify(4,List.of(),new Cell[3]).gridVerified());
        check(verify(4,List.of(lot),grid).lots().isEmpty());
        System.out.println("NativePlannerGridTest: "+checks+" assertions passed");
    }
}
