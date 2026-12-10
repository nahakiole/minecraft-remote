package dev.robin.mcremote;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import org.java_websocket.WebSocket;
import org.java_websocket.handshake.ClientHandshake;
import org.java_websocket.server.WebSocketServer;

import java.net.InetSocketAddress;
import java.net.UnknownHostException;
import java.util.concurrent.CompletableFuture;

public final class RemoteWebSocketServer extends WebSocketServer {
    private static final Gson GSON = new GsonBuilder().disableHtmlEscaping().create();

    private final RemoteConfig config;
    private final RemoteCommandHandler commandHandler;

    private volatile boolean bindFailed;

    public RemoteWebSocketServer(RemoteConfig config, RemoteCommandHandler commandHandler) {
        super(address(config));
        this.config = config;
        this.commandHandler = commandHandler;
    }

    @Override
    public void onOpen(WebSocket conn, ClientHandshake handshake) {
        String host = conn.getRemoteSocketAddress().getAddress().getHostAddress();
        if (!config.allowNonLocalClients() && !conn.getRemoteSocketAddress().getAddress().isLoopbackAddress()) {
            conn.close(1008, "Only local clients are allowed");
            MinecraftRemoteClient.LOGGER.warn("Rejected non-local WebSocket client: {}", host);
            return;
        }
        MinecraftRemoteClient.LOGGER.info("Minecraft Remote client connected: {}", host);
    }

    @Override
    public void onClose(WebSocket conn, int code, String reason, boolean remote) {
        commandHandler.releaseAllInputs();
        MinecraftRemoteClient.LOGGER.info("Minecraft Remote client disconnected: {}", reason);
    }

    @Override
    public void onMessage(WebSocket conn, String message) {
        JsonElement parsed;
        try {
            parsed = JsonParser.parseString(message);
        } catch (RuntimeException error) {
            conn.send(errorResponse(null, "invalid_json", error.getMessage()));
            return;
        }

        if (!parsed.isJsonObject()) {
            conn.send(errorResponse(null, "invalid_request", "Request must be a JSON object"));
            return;
        }

        JsonObject request = parsed.getAsJsonObject();
        JsonElement id = request.get("id");
        JsonElement methodValue = request.get("method");
        if (methodValue == null || !methodValue.isJsonPrimitive() || !methodValue.getAsJsonPrimitive().isString()) {
            conn.send(errorResponse(id, "invalid_request", "method must be a string"));
            return;
        }

        String method = methodValue.getAsString();
        if (method.isBlank()) {
            conn.send(errorResponse(id, "invalid_request", "method must not be blank"));
            return;
        }

        JsonObject params = new JsonObject();
        if (request.has("params")) {
            if (!request.get("params").isJsonObject()) {
                conn.send(errorResponse(id, "invalid_request", "params must be a JSON object"));
                return;
            }
            params = request.getAsJsonObject("params");
        }

        CompletableFuture<JsonObject> future = commandHandler.handle(method, params);
        future.whenComplete((result, error) -> {
            if (error != null) {
                conn.send(errorResponse(id, "command_failed", rootMessage(error)));
                return;
            }

            JsonObject response = new JsonObject();
            if (id != null) {
                response.add("id", id);
            }
            response.add("result", result);
            conn.send(GSON.toJson(response));
        });
    }

    @Override
    public void onError(WebSocket conn, Exception ex) {
        if (conn == null && ex instanceof java.net.BindException) {
            bindFailed = true;
            MinecraftRemoteClient.LOGGER.warn("Minecraft Remote port {} is still in use; trying again shortly", config.port());
            return;
        }
        MinecraftRemoteClient.LOGGER.warn("Minecraft Remote WebSocket error", ex);
    }

    /** True when this server could not open its port, for example right after a restart. */
    public boolean bindFailed() {
        return bindFailed;
    }

    @Override
    public void onStart() {
        MinecraftRemoteClient.LOGGER.info("Minecraft Remote WebSocket server listening on ws://{}:{}", config.host(), config.port());
    }

    private static InetSocketAddress address(RemoteConfig config) {
        try {
            return new InetSocketAddress(config.bindAddress(), config.port());
        } catch (UnknownHostException error) {
            throw new IllegalArgumentException("Invalid bind host: " + config.host(), error);
        }
    }

    private static String errorResponse(JsonElement id, String code, String message) {
        JsonObject response = new JsonObject();
        if (id != null) {
            response.add("id", id);
        }
        JsonObject error = new JsonObject();
        error.addProperty("code", code);
        error.addProperty("message", message == null ? "" : message);
        response.add("error", error);
        return GSON.toJson(response);
    }

    private static String rootMessage(Throwable error) {
        Throwable current = error;
        while (current.getCause() != null) {
            current = current.getCause();
        }
        return current.getMessage();
    }
}
