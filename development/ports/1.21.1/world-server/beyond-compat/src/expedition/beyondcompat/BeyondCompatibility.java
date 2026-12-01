package expedition.beyondcompat;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.google.gson.JsonPrimitive;
import com.thebeyond.api.event.BeyondTerrainPackAssembleEvent;
import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Map;
import java.util.Optional;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.PackLocationInfo;
import net.minecraft.server.packs.PackResources;
import net.minecraft.server.packs.PackSelectionConfig;
import net.minecraft.server.packs.PackType;
import net.minecraft.server.packs.PathPackResources;
import net.minecraft.server.packs.repository.Pack;
import net.minecraft.server.packs.repository.PackSource;
import net.minecraft.server.packs.resources.IoSupplier;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModList;
import net.neoforged.fml.common.Mod;

@Mod(BeyondCompatibility.MOD_ID)
public final class BeyondCompatibility {
    static final String MOD_ID = "expedition_beyond_compat";
    private static final ResourceLocation END = ResourceLocation.withDefaultNamespace("dimension/the_end.json");
    private static final ResourceLocation END_TYPE = ResourceLocation.withDefaultNamespace("dimension_type/the_end.json");
    private static final String FUMAROLE = "the_beyond:fumarole_uplands";

    public BeyondCompatibility(IEventBus events) {
        events.addListener(this::assembleEndPack);
    }

    private void assembleEndPack(BeyondTerrainPackAssembleEvent event) {
        Path root = ModList.get().getModFileById(MOD_ID).getFile().findResource("end_overlay");
        var nullscape = ModList.get().getModFileById("nullscape").getFile();
        Map<ResourceLocation, byte[]> overrides;
        try (var dimension = Files.newBufferedReader(nullscape.findResource("data/minecraft/" + END.getPath()))) {
            JsonObject end = JsonParser.parseReader(dimension).getAsJsonObject();
            addFumaroleUplands(end);
            overrides = Map.of(
                END, end.toString().getBytes(StandardCharsets.UTF_8),
                END_TYPE, Files.readAllBytes(nullscape.findResource("data/minecraft/" + END_TYPE.getPath()))
            );
        } catch (IOException error) {
            throw new UncheckedIOException("Unable to read the installed Nullscape End", error);
        }
        PackLocationInfo location = new PackLocationInfo("expedition:end_compat",
            Component.literal("Expedition End Compatibility"), PackSource.DEFAULT, Optional.empty());
        Pack.ResourcesSupplier resources = new Pack.ResourcesSupplier() {
            @Override
            public PackResources openPrimary(PackLocationInfo info) {
                return new EndPackResources(info, root, overrides);
            }

            @Override
            public PackResources openFull(PackLocationInfo info, Pack.Metadata metadata) {
                return openPrimary(info);
            }
        };
        Pack pack = Pack.readMetaAndCreate(location, resources, PackType.SERVER_DATA,
            new PackSelectionConfig(true, Pack.Position.TOP, false));
        if (pack == null) {
            throw new IllegalStateException("Unable to load Expedition's End compatibility data");
        }
        event.contributeBoundsOverride(location.id(), 1000, pack,
            "Expedition End compatibility: Nullscape terrain with local Fumarole Uplands");
    }

    private static void addFumaroleUplands(JsonObject end) {
        JsonArray biomes = end.getAsJsonObject("generator").getAsJsonObject("biome_source").getAsJsonArray("biomes");
        for (var biome : biomes) {
            JsonObject row = biome.getAsJsonObject();
            if (!"nullscape:shadowlands".equals(row.get("biome").getAsString())) {
                continue;
            }
            JsonObject fumarole = row.deepCopy();
            JsonArray originalRange = row.getAsJsonObject("parameters").getAsJsonArray("continentalness");
            double low = originalRange.get(0).getAsDouble();
            double high = originalRange.get(1).getAsDouble();
            double boundary = high - (high - low) / 5;
            originalRange.set(1, new JsonPrimitive(boundary));
            fumarole.addProperty("biome", FUMAROLE);
            fumarole.getAsJsonObject("parameters").getAsJsonArray("continentalness")
                .set(0, new JsonPrimitive(boundary));
            biomes.add(fumarole);
            return;
        }
        throw new IllegalStateException("The installed Nullscape biome source is missing the Shadowlands");
    }

    private static final class EndPackResources extends PathPackResources {
        private final Map<ResourceLocation, byte[]> overrides;

        EndPackResources(PackLocationInfo info, Path root, Map<ResourceLocation, byte[]> overrides) {
            super(info, root);
            this.overrides = overrides;
        }

        @Override
        public IoSupplier<InputStream> getResource(PackType type, ResourceLocation resource) {
            byte[] content = type == PackType.SERVER_DATA ? overrides.get(resource) : null;
            return content == null ? super.getResource(type, resource) : () -> new ByteArrayInputStream(content);
        }

        @Override
        public void listResources(PackType type, String namespace, String directory, ResourceOutput output) {
            super.listResources(type, namespace, directory, output);
            if (type == PackType.SERVER_DATA) {
                overrides.forEach((id, content) -> {
                    if (id.getNamespace().equals(namespace) && id.getPath().startsWith(directory + "/")) {
                        output.accept(id, () -> new ByteArrayInputStream(content));
                    }
                });
            }
        }
    }
}
