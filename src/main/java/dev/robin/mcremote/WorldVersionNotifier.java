package dev.robin.mcremote;

import net.minecraft.client.Minecraft;
import net.minecraft.network.chat.Component;

import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;

/** Announces the installed mod version whenever the client enters a world. */
public final class WorldVersionNotifier {
    private static final long CHECK_INTERVAL_MILLIS = 250L;

    private final Minecraft client;
    private final String version;
    private final ScheduledExecutorService scheduler = Executors.newSingleThreadScheduledExecutor(runnable -> {
        Thread thread = new Thread(runnable, "minecraft-remote-world-version");
        thread.setDaemon(true);
        return thread;
    });

    private boolean worldOpen;

    public WorldVersionNotifier(Minecraft client, String version) {
        this.client = client;
        this.version = version;
    }

    public void start() {
        scheduler.scheduleAtFixedRate(
            () -> client.execute(this::checkWorld),
            0,
            CHECK_INTERVAL_MILLIS,
            TimeUnit.MILLISECONDS
        );
    }

    public void stop() {
        scheduler.shutdownNow();
    }

    private void checkWorld() {
        boolean isWorldOpen = client.player != null && client.level != null;
        if (isWorldOpen && !worldOpen) {
            String message = "Minecraft Remote v" + version + " loaded";
            client.player.sendSystemMessage(Component.literal(message));
            MinecraftRemoteClient.LOGGER.info(message);
        }
        worldOpen = isWorldOpen;
    }
}
