package dev.robin.mcremote;

import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;

import java.util.HashMap;
import java.util.Map;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.ScheduledFuture;
import java.util.concurrent.TimeUnit;

public final class InputController {
    private final Minecraft client;
    private final ScheduledExecutorService scheduler = Executors.newSingleThreadScheduledExecutor(runnable -> {
        Thread thread = new Thread(runnable, "minecraft-remote-input-release");
        thread.setDaemon(true);
        return thread;
    });
    private final Map<String, ScheduledFuture<?>> releaseTasks = new HashMap<>();

    public InputController(Minecraft client) {
        this.client = client;
    }

    public void key(String key, boolean down, long holdMillis) {
        KeyMapping mapping = keyMapping(key);
        mapping.setDown(down);
        cancelRelease(key);
        if (down && holdMillis > 0) {
            releaseTasks.put(key, scheduler.schedule(
                () -> client.execute(() -> {
                    keyMapping(key).setDown(false);
                    releaseTasks.remove(key);
                }),
                holdMillis,
                TimeUnit.MILLISECONDS
            ));
        }
    }

    public void releaseAll() {
        for (ScheduledFuture<?> task : releaseTasks.values()) {
            task.cancel(false);
        }
        releaseTasks.clear();
        String[] keys = {
            "forward", "back", "left", "right", "jump", "sneak", "sprint",
            "attack", "use", "drop", "inventory", "pick_item",
            "hotbar_1", "hotbar_2", "hotbar_3", "hotbar_4", "hotbar_5",
            "hotbar_6", "hotbar_7", "hotbar_8", "hotbar_9"
        };
        for (String key : keys) {
            key(key, false, 0);
        }
    }

    private void cancelRelease(String key) {
        ScheduledFuture<?> task = releaseTasks.remove(key);
        if (task != null) {
            task.cancel(false);
        }
    }

    private KeyMapping keyMapping(String key) {
        return switch (key) {
            case "forward", "w" -> client.options.keyUp;
            case "back", "backward", "s" -> client.options.keyDown;
            case "left", "a" -> client.options.keyLeft;
            case "right", "d" -> client.options.keyRight;
            case "jump", "space" -> client.options.keyJump;
            case "sneak", "shift" -> client.options.keyShift;
            case "sprint", "control", "ctrl" -> client.options.keySprint;
            case "attack", "left_mouse" -> client.options.keyAttack;
            case "use", "right_mouse" -> client.options.keyUse;
            case "drop", "q" -> client.options.keyDrop;
            case "inventory", "e" -> client.options.keyInventory;
            case "pick_item", "middle_mouse" -> client.options.keyPickItem;
            case "hotbar_1" -> client.options.keyHotbarSlots[0];
            case "hotbar_2" -> client.options.keyHotbarSlots[1];
            case "hotbar_3" -> client.options.keyHotbarSlots[2];
            case "hotbar_4" -> client.options.keyHotbarSlots[3];
            case "hotbar_5" -> client.options.keyHotbarSlots[4];
            case "hotbar_6" -> client.options.keyHotbarSlots[5];
            case "hotbar_7" -> client.options.keyHotbarSlots[6];
            case "hotbar_8" -> client.options.keyHotbarSlots[7];
            case "hotbar_9" -> client.options.keyHotbarSlots[8];
            default -> throw new IllegalArgumentException("Unknown key: " + key);
        };
    }
}
