package dev.robin.mcremote;

import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.client.Minecraft;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public final class MinecraftRemoteClient implements ClientModInitializer {
    public static final String MOD_ID = "minecraft-remote";
    public static final Logger LOGGER = LoggerFactory.getLogger(MOD_ID);

    private RemoteWebSocketServer server;
    private WorldVersionNotifier versionNotifier;

    @Override
    public void onInitializeClient() {
        Minecraft client = Minecraft.getInstance();
        RemoteConfig config = RemoteConfig.load();
        InputController inputController = new InputController(client);
        LookController lookController = new LookController(client);
        RemoteCommandHandler commandHandler = new RemoteCommandHandler(client, inputController, lookController);
        String version = FabricLoader.getInstance()
            .getModContainer(MOD_ID)
            .orElseThrow(() -> new IllegalStateException("Minecraft Remote mod metadata is missing"))
            .getMetadata()
            .getVersion()
            .getFriendlyString();

        LOGGER.info("Minecraft Remote v{} initialized", version);
        versionNotifier = new WorldVersionNotifier(client, version);
        versionNotifier.start();

        Runtime.getRuntime().addShutdownHook(new Thread(() -> {
            if (versionNotifier != null) {
                versionNotifier.stop();
            }
            if (server != null) {
                try {
                    server.stop(1000);
                } catch (InterruptedException interrupted) {
                    Thread.currentThread().interrupt();
                }
            }
        }, "minecraft-remote-shutdown"));

        if (!config.enabled()) {
            LOGGER.info("Minecraft Remote WebSocket server is disabled in config.");
            return;
        }

        server = new RemoteWebSocketServer(config, commandHandler);
        server.setDaemon(true);
        server.start();
    }
}
