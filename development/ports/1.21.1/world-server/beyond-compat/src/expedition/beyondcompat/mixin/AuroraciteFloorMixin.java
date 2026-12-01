package expedition.beyondcompat.mixin;

import com.bawnorton.mixinsquared.TargetHandler;
import net.minecraft.world.level.StructureManager;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.chunk.ChunkAccess;
import net.minecraft.world.level.chunk.ChunkGenerator;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(value = ChunkGenerator.class, priority = 1500)
abstract class AuroraciteFloorMixin {
    // Beyond's biome modifier places the floor in the tagged biome.
    @TargetHandler(mixin = "com.thebeyond.mixin.AuroraciteLayerFillMixin", name = "the_beyond$fillAuroraciteFloor")
    @Inject(method = "@MixinSquared:Handler", at = @At("HEAD"), cancellable = true, remap = false)
    private void expedition$useBiomePlacement(WorldGenLevel level, ChunkAccess chunk, StructureManager structures,
                                             CallbackInfo original, CallbackInfo handler) {
        handler.cancel();
    }
}
