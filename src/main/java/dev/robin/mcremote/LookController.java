package dev.robin.mcremote;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.player.LocalPlayer;

import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.ScheduledFuture;
import java.util.concurrent.TimeUnit;

/** Smoothly interpolates player camera rotation on Minecraft's client thread. */
public final class LookController {
    private static final long FRAME_MILLIS = 16L;

    private final Minecraft client;
    private final ScheduledExecutorService scheduler = Executors.newSingleThreadScheduledExecutor(runnable -> {
        Thread thread = new Thread(runnable, "minecraft-remote-look");
        thread.setDaemon(true);
        return thread;
    });

    private ScheduledFuture<?> animation;
    private long generation;

    public LookController(Minecraft client) {
        this.client = client;
    }

    public synchronized void setLook(float targetYaw, float targetPitch, long durationMillis) {
        setLook(targetYaw, targetPitch, durationMillis, false);
    }

    /**
     * Turn to an absolute rotation. Linear easing keeps a constant turn rate,
     * so back-to-back steering updates join without slowing down in between.
     */
    public synchronized void setLook(float targetYaw, float targetPitch, long durationMillis, boolean linear) {
        LocalPlayer player = requirePlayer();
        cancelLocked();

        float clampedPitch = clamp(targetPitch, -90.0f, 90.0f);
        if (durationMillis <= 0) {
            player.setYRot(targetYaw);
            player.setXRot(clampedPitch);
            return;
        }

        long token = generation;
        long startedNanos = System.nanoTime();
        float startYaw = player.getYRot();
        float startPitch = player.getXRot();
        float yawDelta = shortestAngleDelta(startYaw, targetYaw);
        float pitchDelta = clampedPitch - startPitch;
        long durationNanos = TimeUnit.MILLISECONDS.toNanos(durationMillis);

        animation = scheduler.scheduleAtFixedRate(
            () -> client.execute(() -> applyFrame(
                token,
                startedNanos,
                durationNanos,
                startYaw,
                startPitch,
                yawDelta,
                pitchDelta,
                linear
            )),
            0,
            FRAME_MILLIS,
            TimeUnit.MILLISECONDS
        );
    }

    public synchronized void cancel() {
        cancelLocked();
    }

    private synchronized void applyFrame(
        long token,
        long startedNanos,
        long durationNanos,
        float startYaw,
        float startPitch,
        float yawDelta,
        float pitchDelta,
        boolean linear
    ) {
        if (token != generation) {
            return;
        }
        Screen screen = client.gui.screen();
        if (screen != null && screen.isPauseScreen()) {
            cancelLocked();
            return;
        }
        LocalPlayer player = client.player;
        if (player == null) {
            cancelLocked();
            return;
        }

        double linearProgress = Math.min(1.0, (double) (System.nanoTime() - startedNanos) / durationNanos);
        double smoothProgress = linear
            ? linearProgress
            : linearProgress * linearProgress * (3.0 - 2.0 * linearProgress);
        player.setYRot(startYaw + yawDelta * (float) smoothProgress);
        player.setXRot(clamp(startPitch + pitchDelta * (float) smoothProgress, -90.0f, 90.0f));

        if (linearProgress >= 1.0) {
            cancelLocked();
        }
    }

    private void cancelLocked() {
        generation++;
        if (animation != null) {
            animation.cancel(false);
            animation = null;
        }
    }

    private LocalPlayer requirePlayer() {
        if (client.player == null) {
            throw new IllegalStateException("Open a single-player world before using this command");
        }
        return client.player;
    }

    static float shortestAngleDelta(float from, float to) {
        float delta = (to - from) % 360.0f;
        if (delta > 180.0f) {
            delta -= 360.0f;
        } else if (delta < -180.0f) {
            delta += 360.0f;
        }
        return delta;
    }

    private static float clamp(float value, float min, float max) {
        return Math.max(min, Math.min(max, value));
    }
}
