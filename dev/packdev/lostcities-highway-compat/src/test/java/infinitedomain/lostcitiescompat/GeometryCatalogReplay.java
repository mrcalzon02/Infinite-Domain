package infinitedomain.lostcitiescompat;

import java.nio.file.*;
import java.util.*;
import static infinitedomain.lostcitiescompat.PlacementAdmission.*;

/** Replays real diagnostic claims through the actual placement admission engine.
 * No Minecraft hooks, no mutations, no clearance certificates.
 */
public final class GeometryCatalogReplay {
    private static Box box(String[] f,int offset){
        return new Box(Integer.parseInt(f[offset]),Integer.parseInt(f[offset+1]),Integer.parseInt(f[offset+2]),
            Integer.parseInt(f[offset+3]),Integer.parseInt(f[offset+4]),Integer.parseInt(f[offset+5]));
    }
    public static void main(String[] args)throws Exception{
        if(args.length!=1)throw new IllegalArgumentException("expected catalog replay TSV");
        List<String> lines=Files.readAllLines(Path.of(args[0]));
        if(lines.size()<3||lines.size()>16385)throw new IllegalArgumentException("invalid replay size");
        Context context=new Context("diagnostic-replay","minecraft:overworld","captured-run");
        List<Claim> claims=new ArrayList<>();
        List<String[]> probes=new ArrayList<>();
        Set<String> ids=new HashSet<>();
        for(String line:lines){
            String[] f=line.split("\\t",-1);
            if(f.length!=8)throw new IllegalArgumentException("invalid replay row");
            if(f[0].equals("claim")){
                if(!ids.add(f[1]))throw new IllegalArgumentException("duplicate claim");
                claims.add(new Claim(f[1],box(f,2)));
            }else if(f[0].equals("probe"))probes.add(f);
            else throw new IllegalArgumentException("unknown replay row");
        }
        if(claims.isEmpty()||probes.isEmpty())throw new IllegalArgumentException("empty evidence");
        Box first=claims.getFirst().envelope();
        // Coverage is deliberately incomplete, regardless of the extent of claims.
        Snapshot snapshot=new Snapshot(context,first,false,claims);
        int conflicts=0,unknown=0;
        for(String[] p:probes){
            Box b=box(p,2);
            Result result=evaluate(snapshot,new Candidate(context,List.of(b),b,true));
            if(!result.decision().name().equals(p[1])||result.decision()==Decision.ALLOW)
                throw new AssertionError("unexpected admission "+result);
            if(result.decision()==Decision.CONFLICT)conflicts++;else unknown++;
        }
        if(conflicts==0||unknown==0)throw new AssertionError("missing decision class");
        System.out.println("CATALOG_REPLAY claims="+claims.size()+" conflict="+conflicts+" unknown="+unknown+" allow=0 placementAuthorized=false");
    }
}
