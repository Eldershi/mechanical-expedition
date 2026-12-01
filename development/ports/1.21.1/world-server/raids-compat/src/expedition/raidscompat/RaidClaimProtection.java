package expedition.raidscompat;

import dev.ftb.mods.ftbchunks.api.FTBChunksAPI;
import dev.ftb.mods.ftblibrary.math.ChunkDimPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingDestroyBlockEvent;

@Mod("expedition_raids_compat")
public final class RaidClaimProtection {
    private static final ResourceLocation GOLEM = ResourceLocation.fromNamespaceAndPath(
        "raidsenhanced", "golem_of_last_resort");

    public RaidClaimProtection() {
        NeoForge.EVENT_BUS.addListener(this::protectClaim);
    }

    private void protectClaim(LivingDestroyBlockEvent event) {
        var entity = event.getEntity();
        if (entity.level() instanceof ServerLevel level
            && GOLEM.equals(BuiltInRegistries.ENTITY_TYPE.getKey(entity.getType()))
            && FTBChunksAPI.api().getManager().getChunk(new ChunkDimPos(level, event.getPos())) != null) {
            event.setCanceled(true);
        }
    }
}
