package expedition.tickstalls.mixin;

import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import com.llamalad7.mixinextras.injector.wrapoperation.WrapOperation;
import com.ninni.teallib.api.common.block.entity.VariantHolderBlockEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;

/**
 * TealLib picks a block variant as soon as its chunk loads and then notifies nearby comparators.
 * While an adjacent chunk is still loading, that notification would hold the server thread until
 * the chunk is ready. In that case, only mark the block's own chunk for saving.
 */
@Mixin(value = VariantHolderBlockEntity.class, remap = false)
abstract class VariantSyncMixin {
    @WrapOperation(method = "sync", at = @At(value = "INVOKE",
        target = "Lcom/ninni/teallib/api/common/block/entity/VariantHolderBlockEntity;setChanged()V"))
    private void expedition$saveWithoutWaiting(VariantHolderBlockEntity block, Operation<Void> original) {
        if (block.getLevel() instanceof ServerLevel level && !expedition$neighborsReady(level, block.getBlockPos())) {
            level.blockEntityChanged(block.getBlockPos());
        } else {
            original.call(block);
        }
    }

    /** Comparators can read a container through one solid block, so the notification reaches two blocks out. */
    @Unique
    private static boolean expedition$neighborsReady(ServerLevel level, BlockPos pos) {
        for (Direction direction : Direction.Plane.HORIZONTAL) {
            BlockPos reach = pos.relative(direction, 2);
            if (level.getChunkSource().getChunkNow(reach.getX() >> 4, reach.getZ() >> 4) == null) {
                return false;
            }
        }
        return true;
    }
}
