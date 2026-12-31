package expedition.tickstalls.mixin;

import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import com.llamalad7.mixinextras.injector.wrapoperation.WrapOperation;
import com.llamalad7.mixinextras.sugar.Local;
import dev.ryanhcode.sable.api.physics.PhysicsPipeline;
import dev.ryanhcode.sable.api.sublevel.ServerSubLevelContainer;
import dev.ryanhcode.sable.sublevel.system.SubLevelPhysicsSystem;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

/**
 * Skips the native physics step in dimensions with no vehicle, rope or other simulated object.
 * The surrounding events, pipeline upkeep and collider updates still run, so the first
 * vehicle assembled or loaded in the dimension is simulated from that tick on.
 */
@Mixin(value = SubLevelPhysicsSystem.class, remap = false)
abstract class IdlePhysicsMixin {
    @WrapOperation(method = "tickPipelinePhysics", at = @At(value = "INVOKE",
        target = "Ldev/ryanhcode/sable/api/physics/PhysicsPipeline;physicsTick(D)V"))
    private void expedition$skipIdleStep(PhysicsPipeline pipeline, double timeStep, Operation<Void> original,
            @Local(argsOnly = true) ServerSubLevelContainer container) {
        var system = (SubLevelPhysicsSystem) (Object) this;
        if (!container.getAllSubLevels().isEmpty() || system.getArbitraryObjects().iterator().hasNext()) {
            original.call(pipeline, timeStep);
        }
    }
}
