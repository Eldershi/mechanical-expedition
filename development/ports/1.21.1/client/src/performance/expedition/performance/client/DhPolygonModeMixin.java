package expedition.performance.client;

import com.seibel.distanthorizons.common.render.openGl.glObject.GLState;
import com.seibel.distanthorizons.lwjgl.ILWJGLService;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;
import org.spongepowered.asm.mixin.injection.Slice;

/** Apple's driver returns the front and back polygon modes, so the query needs room for two integers. */
@Mixin(value = GLState.class, remap = false)
abstract class DhPolygonModeMixin {
    @Redirect(method = "saveState()V", at = @At(value = "INVOKE",
        target = "Lcom/seibel/distanthorizons/lwjgl/ILWJGLService;glGetInteger(I)I"),
        slice = @Slice(from = @At(value = "CONSTANT", args = "intValue=2880")),
        require = 1, allow = 1)
    private int expedition$readBothPolygonModes(ILWJGLService gl, int polygonMode) {
        int[] modes = new int[2];
        gl.glGetIntegerv(polygonMode, modes);
        return modes[0];
    }
}
