package dev.robin.mcremote;

import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.client.Minecraft;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public final class MinecraftRemoteClient implements ClientModInitializer {
    public static final String MOD_ID = "minecraft-remote";
    public static final Logger LOGGER = LoggerFactory.getLogger(MOD_ID);

    private volatile RemoteWebSocketServer server;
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
        versionNotifier.setWatcher(commandHandler::watchPause);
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

        Thread starter = new Thread(() -> {
            // The port can stay busy for a moment when Minecraft was just
            // restarted, so keep trying for about a minute.
            for (int attempt = 0; attempt < 30; attempt++) {
                RemoteWebSocketServer candidate = new RemoteWebSocketServer(config, commandHandler);
                candidate.setDaemon(true);
                candidate.setReuseAddr(true);
                candidate.start();
                server = candidate;
                try {
                    Thread.sleep(2000);
                } catch (InterruptedException interrupted) {
                    Thread.currentThread().interrupt();
                    return;
                }
                if (!candidate.bindFailed()) {
                    return;
                }
            }
            LOGGER.error("Minecraft Remote could not open its port. Is another Minecraft still running?");
        }, "minecraft-remote-start");
        starter.setDaemon(true);
        starter.start();
    }
}
