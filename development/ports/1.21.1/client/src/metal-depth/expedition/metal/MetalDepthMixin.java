package expedition.metal;

import com.metalupscaler.render.DepthBlitter;
import com.metalupscaler.render.DepthUpscaleShader;
import com.mojang.blaze3d.pipeline.RenderTarget;
import com.mojang.blaze3d.platform.GlStateManager;
import org.lwjgl.opengl.GL11;
import org.lwjgl.opengl.GL13;
import org.lwjgl.system.Platform;
import org.slf4j.LoggerFactory;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(value = DepthBlitter.class, remap = false)
abstract class MetalDepthMixin {
    @Unique private static boolean expedition$depthReported;
    @Unique private static boolean expedition$depthFailed;

    // Apple's OpenGL driver rejects depth blits between the differently sized targets.
    @Inject(method = "upscaleDepth", at = @At("HEAD"), cancellable = true)
    private static void expedition$copyDepth(RenderTarget source, RenderTarget output,
                                             CallbackInfoReturnable<Boolean> result) {
        if (Platform.get() != Platform.MACOSX || expedition$depthFailed
                || (source.width == output.width && source.height == output.height)) return;
        int from = source.getDepthTextureId();
        int to = output.getDepthTextureId();
        if (from <= 0 || to <= 0 || from == to) return;

        int unit = GL11.glGetInteger(GL13.GL_ACTIVE_TEXTURE);
        GlStateManager._activeTexture(GL13.GL_TEXTURE0);
        int texture = GL11.glGetInteger(GL11.GL_TEXTURE_BINDING_2D);
        boolean scissor = GL11.glIsEnabled(GL11.GL_SCISSOR_TEST);
        try {
            if (scissor) GlStateManager._disableScissorTest();
            if (DepthUpscaleShader.upscale(from, to, output.width, output.height, false)) {
                if (!expedition$depthReported) {
                    LoggerFactory.getLogger("ExpeditionMetalDepth").info(
                            "Depth shader active at {}x{} to {}x{}", source.width, source.height,
                            output.width, output.height);
                    expedition$depthReported = true;
                }
                result.setReturnValue(true);
            } else {
                expedition$depthFailed = true;
                LoggerFactory.getLogger("ExpeditionMetalDepth").warn("Depth shader unavailable, using default blit");
            }
        } finally {
            GlStateManager._bindTexture(texture);
            GlStateManager._activeTexture(unit);
            if (scissor) GlStateManager._enableScissorTest();
        }
    }
}
