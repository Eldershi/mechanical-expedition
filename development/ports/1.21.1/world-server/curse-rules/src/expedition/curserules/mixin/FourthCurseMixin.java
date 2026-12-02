package expedition.curserules.mixin;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

@Mixin(targets = "auviotre.enigmatic.legacy.contents.item.rings.CursedRing$Events", remap = false)
abstract class FourthCurseMixin {
    @Redirect(method = "onDamageIncoming",
        at = @At(value = "INVOKE", target = "Ljava/lang/Math;max(FF)F"), allow = 1)
    private static float expedition$capMonsterDamageMultiplier(float upperBound, float multiplier) {
        return Math.min(upperBound, multiplier);
    }
}
