package dev.robin.mcremote;

import net.fabricmc.api.ClientModInitializer;
import net.minecraft.client.Minecraft;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public final class MinecraftRemoteClient implements ClientModInitializer {
    public static final String MOD_ID = "minecraft-remote";
    public static final Logger LOGGER = LoggerFactory.getLogger(MOD_ID);

    private RemoteWebSocketServer server;

    @Override
    public void onInitializeClient() {
        Minecraft client = Minecraft.getInstance();
        RemoteConfig config = RemoteConfig.load();
        InputController inputController = new InputController(client);
        LookController lookController = new LookController(client);
        RemoteCommandHandler commandHandler = new RemoteCommandHandler(client, inputController, lookController);

        if (!config.enabled()) {
            LOGGER.info("Minecraft Remote WebSocket server is disabled in config.");
            return;
        }

        server = new RemoteWebSocketServer(config, commandHandler);
        server.setDaemon(true);
        server.start();
        Runtime.getRuntime().addShutdownHook(new Thread(() -> {
            if (server != null) {
                try {
                    server.stop(1000);
                } catch (InterruptedException interrupted) {
                    Thread.currentThread().interrupt();
                }
            }
        }, "minecraft-remote-shutdown"));
    }
}
