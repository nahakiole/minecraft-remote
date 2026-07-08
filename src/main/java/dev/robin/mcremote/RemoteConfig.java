package dev.robin.mcremote;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonObject;
import net.fabricmc.loader.api.FabricLoader;

import java.io.IOException;
import java.io.Reader;
import java.io.Writer;
import java.net.InetAddress;
import java.net.UnknownHostException;
import java.nio.file.Files;
import java.nio.file.Path;

public record RemoteConfig(boolean enabled, String host, int port, boolean allowNonLocalClients) {
    private static final Gson GSON = new GsonBuilder().setPrettyPrinting().create();

    public static RemoteConfig load() {
        Path path = FabricLoader.getInstance().getConfigDir().resolve("minecraft-remote.json");
        RemoteConfig defaults = new RemoteConfig(true, "127.0.0.1", 8765, false);

        if (!Files.exists(path)) {
            writeDefault(path, defaults);
            return defaults;
        }

        try (Reader reader = Files.newBufferedReader(path)) {
            JsonObject json = GSON.fromJson(reader, JsonObject.class);
            return new RemoteConfig(
                json.has("enabled") ? json.get("enabled").getAsBoolean() : defaults.enabled(),
                json.has("host") ? json.get("host").getAsString() : defaults.host(),
                json.has("port") ? json.get("port").getAsInt() : defaults.port(),
                json.has("allowNonLocalClients") ? json.get("allowNonLocalClients").getAsBoolean() : defaults.allowNonLocalClients()
            );
        } catch (IOException | RuntimeException error) {
            MinecraftRemoteClient.LOGGER.warn("Failed to read minecraft-remote.json, using defaults", error);
            return defaults;
        }
    }

    public InetAddress bindAddress() throws UnknownHostException {
        return InetAddress.getByName(host);
    }

    private static void writeDefault(Path path, RemoteConfig defaults) {
        JsonObject json = new JsonObject();
        json.addProperty("enabled", defaults.enabled());
        json.addProperty("host", defaults.host());
        json.addProperty("port", defaults.port());
        json.addProperty("allowNonLocalClients", defaults.allowNonLocalClients());

        try {
            Files.createDirectories(path.getParent());
            try (Writer writer = Files.newBufferedWriter(path)) {
                GSON.toJson(json, writer);
            }
        } catch (IOException error) {
            MinecraftRemoteClient.LOGGER.warn("Failed to write default minecraft-remote.json", error);
        }
    }
}
