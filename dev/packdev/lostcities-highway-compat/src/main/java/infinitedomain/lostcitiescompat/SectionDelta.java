package infinitedomain.lostcitiescompat;

import java.util.BitSet;
import java.util.Objects;

/** Compare independently read block states with observed write coordinates.
 * Origin-chunk diagnostic only; never an admission certificate.
 */
public final class SectionDelta {
    private SectionDelta() {}
    public record Result(int cells, int changed, int observedChanged,
                         int unobservedChanged, int observedNoNetChange,
                         int minX,int minY,int minZ,int maxX,int maxY,int maxZ) {
        public boolean placementAuthorized(){return false;}
    }
    // Layout: section-major, then local y, z, x; y offset from min build height.
    public static int index(int x,int relativeY,int z,int cells) {
        if(x<0||x>=16||z<0||z>=16||relativeY<0||relativeY>=cells/256)
            throw new IllegalArgumentException("outside origin snapshot");
        return relativeY*256+z*16+x;
    }
    public static Result compare(Object[] before,Object[] after,BitSet observed) {
        Objects.requireNonNull(before);Objects.requireNonNull(after);Objects.requireNonNull(observed);
        if(before.length==0||before.length!=after.length||before.length%4096!=0||observed.length()>before.length)
            throw new IllegalArgumentException("incompatible snapshot");
        int changed=0,covered=0,unobserved=0,unchanged=0;
        int minX=16,minY=before.length/256,minZ=16,maxX=-1,maxY=-1,maxZ=-1;
        for(int i=0;i<before.length;i++) {
            if(before[i]==null||after[i]==null) throw new IllegalArgumentException("missing state");
            boolean seen=observed.get(i);
            if(Objects.equals(before[i],after[i])) {if(seen)unchanged++;continue;}
            changed++;
            if(seen)covered++;else unobserved++;
            int x=i&15,y=i>>>8,z=(i>>>4)&15;
            minX=Math.min(minX,x);minY=Math.min(minY,y);minZ=Math.min(minZ,z);
            maxX=Math.max(maxX,x);maxY=Math.max(maxY,y);maxZ=Math.max(maxZ,z);
        }
        if(changed==0)minX=minY=minZ=-1;
        return new Result(before.length,changed,covered,unobserved,unchanged,minX,minY,minZ,maxX,maxY,maxZ);
    }
}
