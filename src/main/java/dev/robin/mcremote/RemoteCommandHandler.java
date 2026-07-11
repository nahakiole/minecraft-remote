package dev.robin.mcremote;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.inventory.ContainerInput;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import org.lwjgl.glfw.GLFW;

import java.util.Locale;
import java.util.concurrent.CompletableFuture;

public final class RemoteCommandHandler {
    private final Minecraft client;
    private final InputController inputController;
    private final LookController lookController;

    public RemoteCommandHandler(Minecraft client, InputController inputController, LookController lookController) {
        this.client = client;
        this.inputController = inputController;
        this.lookController = lookController;
    }

    public CompletableFuture<JsonObject> handle(String method, JsonObject params) {
        CompletableFuture<JsonObject> future = new CompletableFuture<>();
        client.execute(() -> {
            try {
                if (shouldActivateWindow(method)) {
                    activateWindow();
                }
                if (shouldStopForPause(method) && isPauseScreenOpen()) {
                    inputController.releaseAll();
                    lookController.cancel();
                    throw new IllegalStateException("Game is paused");
                }
                future.complete(handleOnClientThread(method, params));
            } catch (Throwable error) {
                future.completeExceptionally(error);
            }
        });
        return future;
    }

    public void releaseAllInputs() {
        client.execute(() -> {
            inputController.releaseAll();
            lookController.cancel();
        });
    }

    private JsonObject handleOnClientThread(String method, JsonObject params) {
        return switch (method) {
            case "ping" -> ok();
            case "focus" -> focus();
            case "chat" -> chat(params);
            case "state" -> state();
            case "scan_blocks" -> scanBlocks(params);
            case "scan_entities" -> scanEntities(params);
            case "inventory" -> inventory();
            case "container" -> container();
            case "click_slot" -> clickSlot(params);
            case "drag_slots" -> dragSlots(params);
            case "key" -> key(params);
            case "release_all" -> releaseAll();
            case "look" -> look(params);
            case "set_look" -> setLook(params);
            case "attack" -> attack();
            case "use" -> use();
            case "interact_block" -> interactBlock(params);
            case "interact_entity" -> interactEntity(params);
            case "select_hotbar" -> selectHotbar(params);
            default -> throw new IllegalArgumentException("Unknown method: " + method);
        };
    }

    private boolean shouldActivateWindow(String method) {
        return switch (method) {
            case "chat",
                 "click_slot",
                 "drag_slots",
                 "key",
                 "look",
                 "set_look",
                 "attack",
                 "use",
                 "interact_block",
                 "interact_entity",
                 "select_hotbar" -> true;
            default -> false;
        };
    }

    private boolean shouldStopForPause(String method) {
        return switch (method) {
            case "key",
                 "look",
                 "set_look",
                 "attack",
                 "use",
                 "interact_block",
                 "interact_entity",
                 "select_hotbar" -> true;
            default -> false;
        };
    }

    private JsonObject ok() {
        JsonObject result = new JsonObject();
        result.addProperty("ok", true);
        return result;
    }

    private JsonObject focus() {
        activateWindow();
        closePauseScreen();
        JsonObject result = ok();
        result.addProperty("focused", client.getWindow().isFocused());
        result.addProperty("paused", client.isPaused());
        addScreenState(result);
        return result;
    }

    private void activateWindow() {
        long handle = client.getWindow().handle();
        if (client.getWindow().isIconified()) {
            GLFW.glfwRestoreWindow(handle);
        }
        if (!client.getWindow().isFocused()) {
            GLFW.glfwFocusWindow(handle);
        }
    }

    private boolean isPauseScreenOpen() {
        Screen screen = client.gui.screen();
        return screen != null && screen.isPauseScreen();
    }

    private void closePauseScreen() {
        Screen screen = client.gui.screen();
        if (screen == null || !screen.isPauseScreen()) {
            return;
        }

        screen.keyPressed(new KeyEvent(GLFW.GLFW_KEY_ESCAPE, 0, 0));
        client.gui.setScreen(null);
    }

    private JsonObject chat(JsonObject params) {
        requirePlayer().sendSystemMessage(Component.literal(string(params, "message", "")));
        return ok();
    }

    private JsonObject state() {
        LocalPlayer player = requirePlayer();
        refreshHitResult();
        JsonObject result = new JsonObject();
        result.add("position", vec(player.position()));
        result.addProperty("block_x", player.blockPosition().getX());
        result.addProperty("block_y", player.blockPosition().getY());
        result.addProperty("block_z", player.blockPosition().getZ());
        result.addProperty("yaw", player.getYRot());
        result.addProperty("pitch", player.getXRot());
        result.addProperty("health", player.getHealth());
        result.addProperty("max_health", player.getMaxHealth());
        result.addProperty("food", player.getFoodData().getFoodLevel());
        result.addProperty("saturation", player.getFoodData().getSaturationLevel());
        result.addProperty("experience_level", player.experienceLevel);
        result.addProperty("on_ground", player.onGround());
        result.addProperty("under_water", player.isUnderWater());
        result.addProperty("selected_hotbar", player.getInventory().getSelectedSlot());
        result.addProperty("paused", client.isPaused());
        addScreenState(result);
        result.add("looking_at", lookingAt());
        return result;
    }

    private void addScreenState(JsonObject result) {
        Screen screen = client.gui.screen();
        result.addProperty("pause_screen", screen != null && screen.isPauseScreen());
        if (screen != null) {
            result.addProperty("screen", screen.getClass().getSimpleName());
            result.addProperty("screen_title", screen.getTitle().getString());
        }
    }

    private JsonObject scanBlocks(JsonObject params) {
        LocalPlayer player = requirePlayer();
        int radius = clamp(intValue(params, "radius", 4), 1, 16);
        BlockPos center = player.blockPosition();
        JsonArray blocks = new JsonArray();

        BlockPos.betweenClosed(center.offset(-radius, -radius, -radius), center.offset(radius, radius, radius)).forEach(pos -> {
            var state = player.level().getBlockState(pos);
            if (!state.isAir()) {
                JsonObject block = new JsonObject();
                block.addProperty("id", BuiltInRegistries.BLOCK.getKey(state.getBlock()).toString());
                block.addProperty("x", pos.getX());
                block.addProperty("y", pos.getY());
                block.addProperty("z", pos.getZ());
                block.addProperty("distance", Math.sqrt(pos.distSqr(center)));
                blocks.add(block);
            }
        });

        JsonObject result = new JsonObject();
        result.add("blocks", blocks);
        return result;
    }

    private JsonObject scanEntities(JsonObject params) {
        LocalPlayer player = requirePlayer();
        double radius = clamp(doubleValue(params, "radius", 8.0), 1.0, 64.0);
        AABB bounds = player.getBoundingBox().inflate(radius);
        JsonArray entities = new JsonArray();

        for (Entity entity : player.level().getEntities(player, bounds)) {
            JsonObject item = new JsonObject();
            item.addProperty("id", entity.getId());
            item.addProperty("type", BuiltInRegistries.ENTITY_TYPE.getKey(entity.getType()).toString());
            item.add("position", vec(entity.position()));
            item.addProperty("distance", entity.distanceTo(player));
            item.addProperty("name", entity.getDisplayName().getString());
            entities.add(item);
        }

        JsonObject result = new JsonObject();
        result.add("entities", entities);
        return result;
    }

    private JsonObject inventory() {
        LocalPlayer player = requirePlayer();
        JsonArray slots = new JsonArray();
        for (int i = 0; i < player.getInventory().getContainerSize(); i++) {
            JsonObject slot = stack(player.getInventory().getItem(i));
            slot.addProperty("slot", i);
            slots.add(slot);
        }
        JsonObject result = new JsonObject();
        result.add("slots", slots);
        result.addProperty("selected_hotbar", player.getInventory().getSelectedSlot());
        return result;
    }

    private JsonObject container() {
        LocalPlayer player = requirePlayer();
        JsonArray slots = new JsonArray();
        for (Slot slot : player.containerMenu.slots) {
            JsonObject item = stack(slot.getItem());
            item.addProperty("slot", slot.index);
            item.addProperty("container_slot", slot.getContainerSlot());
            item.addProperty("x", slot.x);
            item.addProperty("y", slot.y);
            slots.add(item);
        }
        JsonObject result = new JsonObject();
        result.addProperty("container_id", player.containerMenu.containerId);
        result.add("slots", slots);
        return result;
    }

    private JsonObject clickSlot(JsonObject params) {
        LocalPlayer player = requirePlayer();
        requireGameMode();
        int slot = intValue(params, "slot", -1);
        int button = intValue(params, "button", 0);
        ContainerInput input = containerInput(string(params, "click_type", "pickup"));
        client.gameMode.handleContainerInput(player.containerMenu.containerId, slot, button, input, player);
        return container();
    }

    private JsonObject dragSlots(JsonObject params) {
        LocalPlayer player = requirePlayer();
        requireGameMode();
        int source = intValue(params, "source", -1);
        int target = intValue(params, "target", -1);
        JsonArray over = params.has("over") ? params.getAsJsonArray("over") : new JsonArray();
        int button = intValue(params, "button", 0);

        client.gameMode.handleContainerInput(player.containerMenu.containerId, source, button, ContainerInput.PICKUP, player);
        for (int i = 0; i < over.size(); i++) {
            client.gameMode.handleContainerInput(player.containerMenu.containerId, over.get(i).getAsInt(), button, ContainerInput.PICKUP, player);
        }
        client.gameMode.handleContainerInput(player.containerMenu.containerId, target, button, ContainerInput.PICKUP, player);
        return container();
    }

    private JsonObject key(JsonObject params) {
        String key = string(params, "key", "");
        boolean down = bool(params, "down", true);
        long holdMillis = Math.round(doubleValue(params, "seconds", 0.0) * 1000.0);
        inputController.key(key, down, holdMillis);
        return ok();
    }

    private JsonObject releaseAll() {
        inputController.releaseAll();
        lookController.cancel();
        return ok();
    }

    private JsonObject look(JsonObject params) {
        LocalPlayer player = requirePlayer();
        float yawDelta = (float) doubleValue(params, "yaw", 0.0);
        float pitchDelta = (float) doubleValue(params, "pitch", 0.0);
        long durationMillis = Math.max(0L, Math.round(doubleValue(params, "seconds", 0.0) * 1000.0));
        lookController.setLook(
            player.getYRot() + yawDelta,
            clamp(player.getXRot() + pitchDelta, -90.0f, 90.0f),
            durationMillis
        );
        refreshHitResult();
        return state();
    }

    private JsonObject setLook(JsonObject params) {
        LocalPlayer player = requirePlayer();
        long durationMillis = Math.max(0L, Math.round(doubleValue(params, "seconds", 0.0) * 1000.0));
        lookController.setLook(
            (float) doubleValue(params, "yaw", player.getYRot()),
            clamp((float) doubleValue(params, "pitch", player.getXRot()), -90.0f, 90.0f),
            durationMillis
        );
        refreshHitResult();
        return state();
    }

    private JsonObject attack() {
        requirePlayer();
        requireGameMode();
        refreshHitResult();
        if (client.hitResult instanceof EntityHitResult entityHit) {
            client.gameMode.attack(client.player, entityHit.getEntity());
        } else if (client.hitResult instanceof BlockHitResult blockHit && blockHit.getType() == HitResult.Type.BLOCK) {
            client.gameMode.startDestroyBlock(blockHit.getBlockPos(), blockHit.getDirection());
        } else {
            throw new IllegalStateException("No block or entity under the crosshair");
        }
        client.player.swing(InteractionHand.MAIN_HAND);
        return state();
    }

    private void refreshHitResult() {
        if (client.player == null || client.level == null) {
            return;
        }
        Entity cameraEntity = client.getCameraEntity();
        client.hitResult = client.player.raycastHitResult(1.0f, cameraEntity != null ? cameraEntity : client.player);
    }

    private JsonObject use() {
        requirePlayer();
        requireGameMode();
        client.gameMode.useItem(client.player, InteractionHand.MAIN_HAND);
        return state();
    }

    private JsonObject interactBlock(JsonObject params) {
        LocalPlayer player = requirePlayer();
        requireGameMode();
        BlockPos pos = new BlockPos(intValue(params, "x", 0), intValue(params, "y", 0), intValue(params, "z", 0));
        BlockHitResult hit = new BlockHitResult(Vec3.atCenterOf(pos), player.getDirection(), pos, false);
        client.gameMode.useItemOn(player, InteractionHand.MAIN_HAND, hit);
        player.swing(InteractionHand.MAIN_HAND);
        return state();
    }

    private JsonObject interactEntity(JsonObject params) {
        LocalPlayer player = requirePlayer();
        requireGameMode();
        int id = intValue(params, "id", -1);
        Entity entity = client.level.getEntity(id);
        if (entity == null) {
            throw new IllegalArgumentException("No entity with id " + id);
        }
        client.gameMode.interact(player, entity, new EntityHitResult(entity), InteractionHand.MAIN_HAND);
        player.swing(InteractionHand.MAIN_HAND);
        return state();
    }

    private JsonObject selectHotbar(JsonObject params) {
        LocalPlayer player = requirePlayer();
        int slot = clamp(intValue(params, "slot", 0), 0, 8);
        player.getInventory().setSelectedSlot(slot);
        return inventory();
    }

    private JsonObject lookingAt() {
        JsonObject result = new JsonObject();
        HitResult hit = client.hitResult;
        if (hit == null) {
            result.addProperty("type", "none");
            return result;
        }

        result.addProperty("type", hit.getType().name().toLowerCase(Locale.ROOT));
        result.add("position", vec(hit.getLocation()));
        if (hit instanceof BlockHitResult blockHit) {
            BlockPos pos = blockHit.getBlockPos();
            var state = client.level.getBlockState(pos);
            result.addProperty("x", pos.getX());
            result.addProperty("y", pos.getY());
            result.addProperty("z", pos.getZ());
            result.addProperty("id", BuiltInRegistries.BLOCK.getKey(state.getBlock()).toString());
            result.addProperty("name", state.getBlock().getName().getString());
            result.addProperty("face", blockHit.getDirection().getName());
        } else if (hit instanceof EntityHitResult entityHit) {
            result.addProperty("entity_id", entityHit.getEntity().getId());
            result.addProperty("entity_type", BuiltInRegistries.ENTITY_TYPE.getKey(entityHit.getEntity().getType()).toString());
        }
        return result;
    }

    private LocalPlayer requirePlayer() {
        if (client.player == null || client.level == null) {
            throw new IllegalStateException("Open a single-player world before using this command");
        }
        return client.player;
    }

    private void requireGameMode() {
        if (client.gameMode == null) {
            throw new IllegalStateException("No client game mode available");
        }
    }

    private static JsonObject vec(Vec3 vec) {
        JsonObject result = new JsonObject();
        result.addProperty("x", vec.x);
        result.addProperty("y", vec.y);
        result.addProperty("z", vec.z);
        return result;
    }

    private static JsonObject stack(ItemStack stack) {
        JsonObject result = new JsonObject();
        result.addProperty("empty", stack.isEmpty());
        if (!stack.isEmpty()) {
            result.addProperty("item", BuiltInRegistries.ITEM.getKey(stack.getItem()).toString());
            result.addProperty("count", stack.getCount());
            result.addProperty("max_count", stack.getMaxStackSize());
            result.addProperty("name", stack.getHoverName().getString());
        }
        return result;
    }

    private static ContainerInput containerInput(String value) {
        return switch (value.toLowerCase(Locale.ROOT)) {
            case "pickup" -> ContainerInput.PICKUP;
            case "quick_move", "shift" -> ContainerInput.QUICK_MOVE;
            case "swap" -> ContainerInput.SWAP;
            case "clone" -> ContainerInput.CLONE;
            case "throw", "drop" -> ContainerInput.THROW;
            case "quick_craft", "drag" -> ContainerInput.QUICK_CRAFT;
            case "pickup_all" -> ContainerInput.PICKUP_ALL;
            default -> throw new IllegalArgumentException("Unknown click_type: " + value);
        };
    }

    private static int intValue(JsonObject params, String key, int fallback) {
        return params.has(key) ? params.get(key).getAsInt() : fallback;
    }

    private static double doubleValue(JsonObject params, String key, double fallback) {
        return params.has(key) ? params.get(key).getAsDouble() : fallback;
    }

    private static String string(JsonObject params, String key, String fallback) {
        return params.has(key) ? params.get(key).getAsString() : fallback;
    }

    private static boolean bool(JsonObject params, String key, boolean fallback) {
        return params.has(key) ? params.get(key).getAsBoolean() : fallback;
    }

    private static int clamp(int value, int min, int max) {
        return Math.max(min, Math.min(max, value));
    }

    private static double clamp(double value, double min, double max) {
        return Math.max(min, Math.min(max, value));
    }

    private static float clamp(float value, float min, float max) {
        return Math.max(min, Math.min(max, value));
    }
}
