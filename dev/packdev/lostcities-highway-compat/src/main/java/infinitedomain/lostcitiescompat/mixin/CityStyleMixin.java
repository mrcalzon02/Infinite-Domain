package infinitedomain.lostcitiescompat.mixin;

import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import com.llamalad7.mixinextras.injector.wrapoperation.WrapOperation;
import com.llamalad7.mixinextras.sugar.Local;
import mcjty.lostcities.config.LostCityProfile;
import mcjty.lostcities.varia.ChunkCoord;
import mcjty.lostcities.worldgen.IDimensionInfo;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

@Mixin(targets = "mcjty.lostcities.worldgen.lost.City", remap = false)
abstract class CityStyleMixin {
    @WrapOperation(
        method = "getCityStyleInt",
        at = @At(
            value = "INVOKE",
            target = "Lmcjty/lostcities/worldgen/lost/City;getCityStyleForCityCenter("
                + "Lmcjty/lostcities/varia/ChunkCoord;Lmcjty/lostcities/worldgen/IDimensionInfo;)Ljava/lang/String;",
            ordinal = 1
        )
    )
    private static String infiniteDomain$useInfluencingCityCenter(
        ChunkCoord queriedChunk,
        IDimensionInfo dimension,
        Operation<String> selectStyle,
        @Local(argsOnly = true) LostCityProfile profile,
        @Local(ordinal = 1) ChunkCoord cityCenter
    ) {
        // Lost Cities 8.4.1 passes the queried chunk from the outer method
        // instead of the center identified by the city influence loop.
        String localStyle = selectStyle.call(queriedChunk, dimension);
        if (!"infinite_domain".equals(profile.getName()) || !isWastelandStyle(localStyle)) {
            return localStyle;
        }
        String centerStyle = selectStyle.call(cityCenter, dimension);
        // The queried chunk's selector already enforces the regional biome rules.
        return isWastelandStyle(centerStyle) ? centerStyle : localStyle;
    }

    private static boolean isWastelandStyle(String style) {
        return "infinite_domain:wasteland".equals(style)
            || (style != null && style.startsWith("infinite_domain:wasteland_"));
    }
}
