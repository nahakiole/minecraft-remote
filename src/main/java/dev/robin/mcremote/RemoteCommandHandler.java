package dev.robin.mcremote;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.inventory.ContainerInput;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.VoxelShape;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.material.FluidState;
import net.minecraft.world.level.material.Fluids;
import org.lwjgl.glfw.GLFW;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.IdentityHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.PriorityQueue;
import java.util.concurrent.CompletableFuture;
import java.util.regex.Pattern;

public final class RemoteCommandHandler {
    private final Minecraft client;
    private final InputController inputController;
    private final LookController lookController;

    private boolean pauseWasOpen;
    private boolean pausedByFocusLoss;
    private long lastUnfocusedMillis;
    private final java.util.Map<Object, Long> chatIds = new java.util.WeakHashMap<>();
    private long nextChatId = 1;
    private static final int FOCUS_WAIT_TRIES = 40;
    private static final int JUMP_PLACE_MAX_TICKS = 30;
    private static final long JUMP_PLACE_BACKSTOP_MILLIS = 4000L;
    /** Ends the jump_place that is going on with an error; null when there is none. */
    private java.util.function.Consumer<String> jumpPlaceStop;
    private long jumpPlaceStarted;

    public RemoteCommandHandler(Minecraft client, InputController inputController, LookController lookController) {
        this.client = client;
        this.inputController = inputController;
        this.lookController = lookController;
    }

    public CompletableFuture<JsonObject> handle(String method, JsonObject params) {
        CompletableFuture<JsonObject> future = new CompletableFuture<>();
        // A program that sends commands is someone using the game. Without
        // this, Minecraft sees no keyboard or mouse input, calls the player
        // away, and slows down to 30 and later 10 frames per second. Every
        // command waits for a frame, so that made programs slow.
        client.getFramerateLimitTracker().onInputReceived();
        client.execute(() -> attempt(method, params, future, 0));
        return future;
    }

    public void releaseAllInputs() {
        client.execute(() -> {
            if (jumpPlaceStop != null) {
                jumpPlaceStop.accept("The program disconnected");
            }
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
            case "find_blocks" -> findBlocks(params);
            case "nav_scan" -> navScan(params);
            case "block_at" -> blockAt(params);
            case "close_screen" -> closeScreen();
            case "command" -> runCommand(params);
            case "chat_log" -> chatLog(params);
            case "advancements" -> advancements();
            case "menu_button" -> menuButton(params);
            case "select_trade" -> selectTrade(params);
            case "respawn" -> respawn();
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
            case "place_block" -> placeBlock(params);
            case "interact_entity" -> interactEntity(params);
            case "select_hotbar" -> selectHotbar(params);
            default -> throw new IllegalArgumentException("Unknown method: " + method);
        };
    }

    private void attempt(String method, JsonObject params, CompletableFuture<JsonObject> future, int tries) {
        try {
            watchPause();
            if (shouldActivateWindow(method)) {
                activateWindow();
                boolean focusPause = pausedByFocusLoss && isPauseScreenOpen();
                if (focusPause) {
                    // Minecraft paused itself because another window was
                    // clicked. That is not the player's stop signal.
                    closePauseScreen();
                    watchPause();
                }
                if ((focusPause || tries > 0) && !client.getWindow().isFocused() && tries < FOCUS_WAIT_TRIES) {
                    // Focus arrives a moment after it is requested. Until
                    // then the game would pause again, so wait for it.
                    CompletableFuture.delayedExecutor(50, java.util.concurrent.TimeUnit.MILLISECONDS)
                        .execute(() -> client.execute(() -> attempt(method, params, future, tries + 1)));
                    return;
                }
            }
            if (shouldStopForPause(method) && isPauseScreenOpen()) {
                inputController.releaseAll();
                lookController.cancel();
                throw new IllegalStateException("Game is paused");
            }
            client.getFramerateLimitTracker().onInputReceived();
            if (method.equals("jump_place")) {
                jumpPlace(params, future);
                return;
            }
            future.complete(handleOnClientThread(method, params));
        } catch (Throwable error) {
            future.completeExceptionally(error);
        }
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
                 "place_block",
                 "jump_place",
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
                 "place_block",
                 "jump_place",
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

    /**
     * Remembers why the pause menu opened. Minecraft opens it by itself when
     * its window loses focus; the player opens it with Escape, which needs
     * focus. Call this often, on the client thread.
     */
    public void watchPause() {
        boolean open = isPauseScreenOpen();
        long now = System.currentTimeMillis();
        if (!client.getWindow().isFocused()) {
            lastUnfocusedMillis = now;
        }
        if (open && !pauseWasOpen) {
            // Focus arrives a moment after it is requested, so a window that
            // was unfocused very recently still counts.
            pausedByFocusLoss = now - lastUnfocusedMillis < 1000L;
        } else if (!open) {
            pausedByFocusLoss = false;
        }
        pauseWasOpen = open;
        if (jumpPlaceStop != null) {
            if (open) {
                jumpPlaceStop.accept("Game is paused");
            } else if (now - jumpPlaceStarted > JUMP_PLACE_BACKSTOP_MILLIS) {
                // Ticks stand still (the player died or left the world).
                jumpPlaceStop.accept("The jump did not finish");
            }
        }
    }

    /**
     * Returns chat lines newer than {@code since}. Lines are read from the
     * chat HUD, so they include what the player typed, command answers, and
     * this mod's own messages.
     */
    private JsonObject advancements() {
        LocalPlayer player = requirePlayer();
        net.minecraft.client.multiplayer.ClientAdvancements known = player.connection.getAdvancements();
        Map<?, ?> progress;
        try {
            java.lang.reflect.Field field = known.getClass().getDeclaredField("progress");
            field.setAccessible(true);
            progress = (Map<?, ?>) field.get(known);
        } catch (ReflectiveOperationException | RuntimeException error) {
            throw new IllegalStateException("This Minecraft version does not let the mod read advancements");
        }
        JsonArray list = new JsonArray();
        int done = 0;
        for (Map.Entry<?, ?> entry : progress.entrySet()) {
            if (!(entry.getKey() instanceof net.minecraft.advancements.AdvancementHolder holder)
                || !(entry.getValue() instanceof net.minecraft.advancements.AdvancementProgress state)) {
                continue;
            }
            // Recipe unlocks are advancements too, but have nothing to show.
            if (holder.value().display().isEmpty()) {
                continue;
            }
            net.minecraft.advancements.DisplayInfo display = holder.value().display().get();
            JsonObject item = new JsonObject();
            item.addProperty("id", holder.id().toString());
            item.addProperty("title", display.getTitle().getString());
            item.addProperty("description", display.getDescription().getString());
            item.addProperty("kind", display.getType().name().toLowerCase(Locale.ROOT));
            holder.value().parent().ifPresent(parent -> item.addProperty("parent", parent.toString()));
            item.addProperty("done", state.isDone());
            item.addProperty("percent", state.getPercent());
            JsonArray remaining = new JsonArray();
            for (String criterion : state.getRemainingCriteria()) {
                remaining.add(criterion);
            }
            item.add("remaining", remaining);
            JsonArray completed = new JsonArray();
            for (String criterion : state.getCompletedCriteria()) {
                completed.add(criterion);
            }
            item.add("completed", completed);
            if (state.isDone()) {
                done++;
            }
            list.add(item);
        }
        JsonObject result = new JsonObject();
        result.add("advancements", list);
        result.addProperty("done", done);
        result.addProperty("total", list.size());
        return result;
    }

    private JsonObject respawn() {
        LocalPlayer player = requirePlayer();
        boolean wasDead = !player.isAlive();
        if (wasDead) {
            player.respawn();
            client.gui.setScreen(null);
        }
        JsonObject result = ok();
        result.addProperty("respawned", wasDead);
        return result;
    }

    private JsonObject chatLog(JsonObject params) {
        requirePlayer();
        long since = params.has("since") ? params.get("since").getAsLong() : -1L;
        JsonArray messages = new JsonArray();
        java.util.List<?> all = chatMessages();
        // The HUD keeps the newest line first.
        for (int index = all.size() - 1; index >= 0; index--) {
            Object message = all.get(index);
            Long id = chatIds.get(message);
            if (id == null) {
                id = nextChatId++;
                chatIds.put(message, id);
            }
            if (id > since && message instanceof net.minecraft.client.multiplayer.chat.GuiMessage guiMessage) {
                JsonObject entry = new JsonObject();
                entry.addProperty("id", id);
                entry.addProperty("text", guiMessage.content().getString());
                messages.add(entry);
            }
        }
        JsonObject result = new JsonObject();
        result.add("messages", messages);
        result.addProperty("last_id", nextChatId - 1);
        return result;
    }

    private java.util.List<?> chatMessages() {
        try {
            Object chat = client.gui.hud.getChat();
            java.lang.reflect.Field field = chat.getClass().getDeclaredField("allMessages");
            field.setAccessible(true);
            return (java.util.List<?>) field.get(chat);
        } catch (ReflectiveOperationException error) {
            throw new IllegalStateException("This Minecraft version does not let the mod read the chat");
        }
    }

    private JsonObject runCommand(JsonObject params) {
        LocalPlayer player = requirePlayer();
        String command = string(params, "command", "").strip();
        while (command.startsWith("/")) {
            command = command.substring(1);
        }
        if (command.isEmpty()) {
            throw new IllegalArgumentException("command is empty");
        }
        player.connection.sendCommand(command);
        return ok();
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
        result.addProperty("auto_jump", client.options.autoJump().get());
        result.addProperty("sneaking", player.isShiftKeyDown());
        result.addProperty("sprinting", player.isSprinting());
        long dayTime = client.level.getOverworldClockTime();
        result.addProperty("time_of_day", Math.floorMod(dayTime, 24000L));
        result.addProperty("day", Math.floorDiv(dayTime, 24000L));
        result.addProperty("raining", client.level.isRaining());
        result.addProperty("thundering", client.level.isThundering());
        result.addProperty("dimension", client.level.dimension().identifier().toString());
        result.addProperty("biome", client.level.getBiome(player.blockPosition()).getRegisteredName());
        result.addProperty("light", client.level.getMaxLocalRawBrightness(player.blockPosition()));
        result.addProperty("alive", player.isAlive());
        result.addProperty("in_water", player.isInWater());
        result.addProperty("in_lava", player.isInLava());
        result.addProperty("on_fire", player.isOnFire());
        result.addProperty("air", player.getAirSupply());
        result.addProperty("sleeping", player.isSleeping());
        result.addProperty("riding", player.isPassenger());
        if (client.gameMode != null) {
            result.addProperty("game_mode", client.gameMode.getPlayerMode().getName());
        }
        result.addProperty("selected_hotbar", player.getInventory().getSelectedSlot());
        result.addProperty("paused", client.isPaused());
        addScreenState(result);
        result.add("looking_at", lookingAt());
        return result;
    }

    private void addScreenState(JsonObject result) {
        Screen screen = client.gui.screen();
        boolean pauseOpen = screen != null && screen.isPauseScreen();
        // A pause caused by clicking another window is reported separately,
        // so programs only stop for a pause the player asked for.
        result.addProperty("pause_screen", pauseOpen && !pausedByFocusLoss);
        result.addProperty("focus_paused", pauseOpen && pausedByFocusLoss);
        result.addProperty("window_focused", client.getWindow().isFocused());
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

    /** One block that {@code find_blocks} found. */
    private record FoundBlock(int x, int y, int z, double distanceSquared, String id) {
    }

    /**
     * Search a cube around the player for blocks with given IDs.
     *
     * <p>Unlike {@code scan_blocks} this filters in the game and sends back
     * only the matches, nearest first, so the cube can be much bigger. Chunks
     * that are not loaded on this client are skipped. An ID
     * may contain {@code *} (any letters) and {@code ?} (one letter).
     */
    private JsonObject findBlocks(JsonObject params) {
        LocalPlayer player = requirePlayer();
        int radius = clamp(intValue(params, "radius", 8), 1, 256);
        int limit = clamp(intValue(params, "limit", 4096), 1, 20000);
        if (!params.has("ids") || !params.get("ids").isJsonArray() || params.getAsJsonArray("ids").isEmpty()) {
            throw new IllegalArgumentException("ids must be a list with at least one block ID");
        }
        List<Pattern> patterns = new ArrayList<>();
        for (var element : params.getAsJsonArray("ids")) {
            String id = element.getAsString().trim().toLowerCase(Locale.ROOT);
            if (id.isEmpty()) {
                throw new IllegalArgumentException("a block ID cannot be empty");
            }
            patterns.add(globPattern(id.contains(":") ? id : "minecraft:" + id));
        }

        var level = player.level();
        BlockPos center = player.blockPosition();
        // Nothing exists below or above the world, so do not look there.
        int minY = Math.max(center.getY() - radius, level.getMinY());
        int maxY = Math.min(center.getY() + radius, level.getMaxY());
        int minX = center.getX() - radius, maxX = center.getX() + radius;
        int minZ = center.getZ() - radius, maxZ = center.getZ() + radius;
        // Each kind of block is matched against the names once.
        Map<net.minecraft.world.level.block.Block, String> wanted = new IdentityHashMap<>();
        java.util.function.Function<BlockState, String> wantedId = state -> wanted.computeIfAbsent(state.getBlock(), block -> {
            String name = BuiltInRegistries.BLOCK.getKey(block).toString();
            return patterns.stream().anyMatch(pattern -> pattern.matcher(name).matches()) ? name : "";
        });
        // Keeps the nearest matches: the farthest one sits on top, ready to be dropped.
        PriorityQueue<FoundBlock> nearest = new PriorityQueue<>(Comparator.comparingDouble(FoundBlock::distanceSquared).reversed());
        int matches = 0;
        // The world is stored in 16x16x16 sections. A section knows which kinds
        // of block it holds, so most of them are skipped without looking inside.
        for (int chunkX = minX >> 4; chunkX <= maxX >> 4; chunkX++) {
            for (int chunkZ = minZ >> 4; chunkZ <= maxZ >> 4; chunkZ++) {
                var chunk = level.getChunkSource().getChunkNow(chunkX, chunkZ);
                if (chunk == null) {
                    continue;                    // not loaded: too far away to know
                }
                var sections = chunk.getSections();
                for (int index = 0; index < sections.length; index++) {
                    var section = sections[index];
                    int baseY = chunk.getSectionYFromSectionIndex(index) << 4;
                    if (section == null || baseY > maxY || baseY + 15 < minY || section.hasOnlyAir()
                        || !section.maybeHas(state -> !wantedId.apply(state).isEmpty())) {
                        continue;
                    }
                    int baseX = chunkX << 4, baseZ = chunkZ << 4;
                    for (int dy = Math.max(0, minY - baseY); dy <= Math.min(15, maxY - baseY); dy++) {
                        for (int dz = Math.max(0, minZ - baseZ); dz <= Math.min(15, maxZ - baseZ); dz++) {
                            for (int dx = Math.max(0, minX - baseX); dx <= Math.min(15, maxX - baseX); dx++) {
                                BlockState state = section.getBlockState(dx, dy, dz);
                                if (state.isAir()) {
                                    continue;
                                }
                                String id = wantedId.apply(state);
                                if (id.isEmpty()) {
                                    continue;
                                }
                                matches++;
                                int x = baseX + dx, y = baseY + dy, z = baseZ + dz;
                                double distanceSquared = center.distSqr(new net.minecraft.core.Vec3i(x, y, z));
                                if (nearest.size() < limit) {
                                    nearest.add(new FoundBlock(x, y, z, distanceSquared, id));
                                } else if (distanceSquared < nearest.peek().distanceSquared()) {
                                    nearest.poll();
                                    nearest.add(new FoundBlock(x, y, z, distanceSquared, id));
                                }
                            }
                        }
                    }
                }
            }
        }

        List<FoundBlock> sorted = new ArrayList<>(nearest);
        sorted.sort(Comparator.comparingDouble(FoundBlock::distanceSquared));
        JsonArray blocks = new JsonArray();
        for (FoundBlock found : sorted) {
            JsonObject block = new JsonObject();
            block.addProperty("id", found.id());
            block.addProperty("x", found.x());
            block.addProperty("y", found.y());
            block.addProperty("z", found.z());
            block.addProperty("distance", Math.sqrt(found.distanceSquared()));
            blocks.add(block);
        }
        JsonObject result = new JsonObject();
        result.add("blocks", blocks);
        result.addProperty("radius", radius);
        result.addProperty("matches", matches);
        result.addProperty("truncated", matches > blocks.size());
        return result;
    }

    /** Turn a name with {@code *} and {@code ?} into a pattern for whole IDs. */
    private static Pattern globPattern(String glob) {
        StringBuilder regex = new StringBuilder();
        StringBuilder literal = new StringBuilder();
        for (char character : glob.toCharArray()) {
            if (character == '*' || character == '?') {
                if (literal.length() > 0) {
                    regex.append(Pattern.quote(literal.toString()));
                    literal.setLength(0);
                }
                regex.append(character == '*' ? ".*" : ".");
            } else {
                literal.append(character);
            }
        }
        if (literal.length() > 0) {
            regex.append(Pattern.quote(literal.toString()));
        }
        return Pattern.compile(regex.toString());
    }

    /**
     * Compact terrain data for the Python navigator.
     *
     * <p>Covers the same cube as {@code scan_blocks}. {@code cells} lists one
     * palette index per block, x fastest, then z, then y:
     * {@code index = ((y - originY) * size + (z - originZ)) * size + (x - originX)}.
     * Palette entries are keyed by block state because the collision shape of
     * a door, gate, slab or snow layer depends on its state. Entry 0 is air.
     */
    private JsonObject navScan(JsonObject params) {
        LocalPlayer player = requirePlayer();
        int radius = clamp(intValue(params, "radius", 8), 1, 16);
        int size = radius * 2 + 1;
        BlockPos origin = player.blockPosition().offset(-radius, -radius, -radius);
        var level = player.level();
        Map<BlockState, Integer> indices = new HashMap<>();
        JsonArray palette = new JsonArray();
        palette.add(navPaletteEntry("minecraft:air", null, ""));
        JsonArray cells = new JsonArray();
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();

        for (int dy = 0; dy < size; dy++) {
            for (int dz = 0; dz < size; dz++) {
                for (int dx = 0; dx < size; dx++) {
                    pos.set(origin.getX() + dx, origin.getY() + dy, origin.getZ() + dz);
                    BlockState state = level.getBlockState(pos);
                    FluidState fluidState = state.getFluidState();
                    if (state.isAir() && fluidState.isEmpty()) {
                        cells.add(0);
                        continue;
                    }
                    Integer index = indices.get(state);
                    if (index == null) {
                        index = palette.size();
                        indices.put(state, index);
                        palette.add(navPaletteEntry(
                            BuiltInRegistries.BLOCK.getKey(state.getBlock()).toString(),
                            state.getCollisionShape(level, pos),
                            fluidName(fluidState)
                        ));
                    }
                    cells.add(index);
                }
            }
        }

        JsonObject originJson = new JsonObject();
        originJson.addProperty("x", origin.getX());
        originJson.addProperty("y", origin.getY());
        originJson.addProperty("z", origin.getZ());
        JsonObject result = new JsonObject();
        result.add("origin", originJson);
        result.addProperty("size", size);
        result.add("palette", palette);
        result.add("cells", cells);
        return result;
    }

    private static JsonObject navPaletteEntry(String id, VoxelShape shape, String fluid) {
        JsonObject entry = new JsonObject();
        boolean collides = shape != null && !shape.isEmpty();
        entry.addProperty("id", id);
        entry.addProperty("top", collides ? round4(shape.max(Direction.Axis.Y)) : 0.0);
        entry.addProperty("collides", collides);
        entry.addProperty("fluid", fluid);
        JsonArray boxes = new JsonArray();
        if (collides) {
            for (AABB box : shape.toAabbs()) {
                JsonArray values = new JsonArray();
                values.add(round4(box.minX));
                values.add(round4(box.minY));
                values.add(round4(box.minZ));
                values.add(round4(box.maxX));
                values.add(round4(box.maxY));
                values.add(round4(box.maxZ));
                boxes.add(values);
            }
        }
        entry.add("boxes", boxes);
        return entry;
    }

    private static String fluidName(FluidState fluidState) {
        if (fluidState.isEmpty()) {
            return "";
        }
        var type = fluidState.getType();
        if (type == Fluids.WATER || type == Fluids.FLOWING_WATER) {
            return "water";
        }
        if (type == Fluids.LAVA || type == Fluids.FLOWING_LAVA) {
            return "lava";
        }
        return "";
    }

    private static double round4(double value) {
        return Math.round(value * 10000.0) / 10000.0;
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
            item.addProperty("category", entity.getType().getCategory().getName());
            item.addProperty("living", entity instanceof LivingEntity);
            if (entity instanceof ItemEntity dropped) {
                // A dropped item: say what it is and how many lie in the pile.
                ItemStack pile = dropped.getItem();
                item.addProperty("item", BuiltInRegistries.ITEM.getKey(pile.getItem()).toString());
                item.addProperty("count", pile.getCount());
            }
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
        result.addProperty("kind", menuKind(player.containerMenu));
        result.add("slots", slots);
        if (player.containerMenu instanceof net.minecraft.world.inventory.MerchantMenu merchant) {
            JsonArray offers = new JsonArray();
            int index = 0;
            for (net.minecraft.world.item.trading.MerchantOffer offer : merchant.getOffers()) {
                JsonObject item = new JsonObject();
                item.addProperty("index", index++);
                item.add("cost", stack(offer.getCostA()));
                item.add("cost_2", stack(offer.getCostB()));
                item.add("result", stack(offer.getResult()));
                item.addProperty("out_of_stock", offer.isOutOfStock());
                offers.add(item);
            }
            result.add("offers", offers);
        }
        if (player.containerMenu instanceof net.minecraft.world.inventory.AbstractFurnaceMenu furnace) {
            result.addProperty("lit", furnace.isLit());
            result.addProperty("cook_progress", furnace.getBurnProgress());
            result.addProperty("fuel_left", furnace.getLitProgress());
        }
        if (player.containerMenu instanceof net.minecraft.world.inventory.EnchantmentMenu enchanting) {
            // Experience levels needed for each of the three options; 0 = no option.
            JsonArray costs = new JsonArray();
            for (int cost : enchanting.costs) {
                costs.add(cost);
            }
            result.add("enchant_costs", costs);
        }
        return result;
    }

    /** A short name for the open screen's kind: "chest", "furnace", "merchant", "inventory"... */
    private static String menuKind(net.minecraft.world.inventory.AbstractContainerMenu menu) {
        String name = menu.getClass().getSimpleName();
        if (name.endsWith("Menu")) {
            name = name.substring(0, name.length() - 4);
        }
        return name.replaceAll("([a-z])([A-Z])", "$1_$2").toLowerCase(Locale.ROOT);
    }

    private JsonObject menuButton(JsonObject params) {
        LocalPlayer player = requirePlayer();
        requireGameMode();
        client.gameMode.handleInventoryButtonClick(player.containerMenu.containerId, intValue(params, "button", 0));
        return container();
    }

    private JsonObject selectTrade(JsonObject params) {
        LocalPlayer player = requirePlayer();
        if (!(player.containerMenu instanceof net.minecraft.world.inventory.MerchantMenu merchant)) {
            throw new IllegalStateException("No villager trading screen is open");
        }
        int index = intValue(params, "index", 0);
        if (index < 0 || index >= merchant.getOffers().size()) {
            throw new IllegalArgumentException("This villager has no trade number " + index);
        }
        merchant.setSelectionHint(index);
        merchant.tryMoveItems(index);
        player.connection.send(new net.minecraft.network.protocol.game.ServerboundSelectTradePacket(index));
        return container();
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
            durationMillis,
            "linear".equalsIgnoreCase(string(params, "easing", "smooth"))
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

    /**
     * Jumps and puts a block into the cell the feet just left, the way
     * players build a pillar. The right moment lasts only a few game ticks,
     * so the mod watches every tick itself instead of being asked from
     * outside. Answers like place_block, with {@code reason: "no_jump"} when
     * the player never got high enough.
     */
    private void jumpPlace(JsonObject params, CompletableFuture<JsonObject> future) {
        requirePlayer();
        requireGameMode();
        if (jumpPlaceStop != null) {
            throw new IllegalStateException("Another jump is still going on");
        }
        BlockPos pos = new BlockPos(intValue(params, "x", 0), intValue(params, "y", 0), intValue(params, "z", 0));
        double high = pos.getY() + 1.0 - 1e-3;
        int[] ticks = {0};
        java.util.function.BooleanSupplier[] task = new java.util.function.BooleanSupplier[1];
        java.util.function.Consumer<JsonObject> finish = result -> {
            inputController.key("jump", false, 0);
            inputController.forget(task[0]);
            jumpPlaceStop = null;
            future.complete(result);
        };
        task[0] = () -> {
            if (future.isDone()) {
                return true;
            }
            try {
                LocalPlayer player = requirePlayer();
                ticks[0]++;
                if (player.getY() >= high) {
                    inputController.key("jump", false, 0);
                    JsonObject result = placeBlockAt(pos);
                    boolean again = "blocked".equals(reasonOf(result)) && ticks[0] < JUMP_PLACE_MAX_TICKS;
                    if (!again) {
                        result.addProperty("ticks", ticks[0]);
                        finish.accept(result);
                    }
                    return !again;  // "blocked": the feet are still in the cell for a moment
                }
                if (ticks[0] > 2 && player.getDeltaMovement().y > 0) {
                    inputController.key("jump", false, 0);  // in the air: one jump is enough
                }
                boolean landed = ticks[0] > 6 && player.onGround();
                if (landed || ticks[0] >= JUMP_PLACE_MAX_TICKS) {
                    JsonObject result = new JsonObject();
                    result.addProperty("placed", false);
                    result.addProperty("reason", "no_jump");
                    result.addProperty("ticks", ticks[0]);
                    finish.accept(result);
                    return true;
                }
                return false;
            } catch (Throwable error) {
                inputController.key("jump", false, 0);
                jumpPlaceStop = null;
                future.completeExceptionally(error);
                return true;
            }
        };
        jumpPlaceStop = message -> {
            inputController.key("jump", false, 0);
            inputController.forget(task[0]);
            jumpPlaceStop = null;
            future.completeExceptionally(new IllegalStateException(message));
        };
        jumpPlaceStarted = System.currentTimeMillis();
        inputController.key("jump", true, 0);
        if (!inputController.everyTick(task[0])) {
            jumpPlaceStop.accept("Open a single-player world before using this command");
        }
    }

    private static String reasonOf(JsonObject result) {
        return result.has("reason") ? result.get("reason").getAsString() : "";
    }

    private JsonObject placeBlock(JsonObject params) {
        return placeBlockAt(new BlockPos(intValue(params, "x", 0), intValue(params, "y", 0), intValue(params, "z", 0)));
    }

    private JsonObject placeBlockAt(BlockPos pos) {
        LocalPlayer player = requirePlayer();
        requireGameMode();
        JsonObject result = new JsonObject();
        result.addProperty("placed", false);

        if (!(player.getMainHandItem().getItem() instanceof BlockItem)) {
            result.addProperty("reason", "not_holding_block");
            return result;
        }
        if (!client.level.getBlockState(pos).canBeReplaced()) {
            result.addProperty("reason", "occupied");
            result.addProperty("id", BuiltInRegistries.BLOCK.getKey(client.level.getBlockState(pos).getBlock()).toString());
            return result;
        }
        double reach = player.blockInteractionRange();
        if (player.getEyePosition().distanceTo(Vec3.atCenterOf(pos)) > reach + 0.5) {
            result.addProperty("reason", "too_far");
            return result;
        }

        // A block is placed by clicking the face of a neighbor that touches the
        // target. Prefer the block below, then the sides, then the block above.
        Direction[] order = {
            Direction.DOWN, Direction.NORTH, Direction.SOUTH, Direction.WEST, Direction.EAST, Direction.UP
        };
        boolean tried = false;
        for (Direction direction : order) {
            BlockPos neighbor = pos.relative(direction);
            var neighborState = client.level.getBlockState(neighbor);
            if (neighborState.isAir() || neighborState.canBeReplaced()) {
                continue;
            }
            if (neighborState.getMenuProvider(client.level, neighbor) != null) {
                // Clicking a chest or crafting table would open it instead.
                continue;
            }
            Direction face = direction.getOpposite();
            Vec3 point = Vec3.atCenterOf(neighbor).add(
                face.getStepX() * 0.5, face.getStepY() * 0.5, face.getStepZ() * 0.5
            );
            client.gameMode.useItemOn(player, InteractionHand.MAIN_HAND, new BlockHitResult(point, face, neighbor, false));
            var placedState = client.level.getBlockState(pos);
            if (!placedState.canBeReplaced()) {
                player.swing(InteractionHand.MAIN_HAND);
                result.addProperty("placed", true);
                result.addProperty("id", BuiltInRegistries.BLOCK.getKey(placedState.getBlock()).toString());
                return result;
            }
            // Some blocks only attach to certain faces: a ladder needs a
            // wall, a torch a floor or a wall. Try the next neighbor.
            tried = true;
            if (!(player.getMainHandItem().getItem() instanceof BlockItem)) {
                break;
            }
        }
        result.addProperty("reason", tried ? "blocked" : "no_support");
        return result;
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

    private JsonObject closeScreen() {
        LocalPlayer player = requirePlayer();
        Screen screen = client.gui.screen();
        // The pause menu is the stop signal and is never closed from here.
        if (screen != null && !screen.isPauseScreen()) {
            player.closeContainer();
        }
        return state();
    }

    private JsonObject blockAt(JsonObject params) {
        requirePlayer();
        BlockPos pos = new BlockPos(intValue(params, "x", 0), intValue(params, "y", 0), intValue(params, "z", 0));
        var state = client.level.getBlockState(pos);
        JsonObject result = new JsonObject();
        result.addProperty("id", BuiltInRegistries.BLOCK.getKey(state.getBlock()).toString());
        result.addProperty("name", state.getBlock().getName().getString());
        result.addProperty("x", pos.getX());
        result.addProperty("y", pos.getY());
        result.addProperty("z", pos.getZ());
        result.addProperty("air", state.isAir());
        result.addProperty("loaded", client.level.hasChunkAt(pos));
        result.add("properties", blockProperties(state));
        return result;
    }

    private static JsonObject blockProperties(net.minecraft.world.level.block.state.BlockState state) {
        JsonObject properties = new JsonObject();
        for (var property : state.getProperties()) {
            properties.addProperty(property.getName(), String.valueOf(state.getValue(property)));
        }
        return properties;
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
            result.add("properties", blockProperties(state));
        } else if (hit instanceof EntityHitResult entityHit) {
            Entity entity = entityHit.getEntity();
            String entityType = BuiltInRegistries.ENTITY_TYPE.getKey(entity.getType()).toString();
            result.addProperty("entity_id", entity.getId());
            result.addProperty("entity_type", entityType);
            result.addProperty("id", entityType);
            result.addProperty("name", entity.getDisplayName().getString());
            result.addProperty("category", entity.getType().getCategory().getName());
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
