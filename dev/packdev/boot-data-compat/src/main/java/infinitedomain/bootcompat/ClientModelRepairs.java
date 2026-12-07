package infinitedomain.bootcompat;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.util.Map;

/** Transform only the known malformed model records, leaving installed artwork in its own JAR. */
public final class ClientModelRepairs {
    private ClientModelRepairs() {}

    public static String repair(String id, String raw) {
        JsonObject model = JsonParser.parseString(raw).getAsJsonObject();
        switch (id) {
            case "tfmg:models/block/large_transformer/meow.json" -> {
                for (JsonElement entry : model.getAsJsonArray("elements")) {
                    JsonObject e = entry.getAsJsonObject();
                    JsonObject r = e.getAsJsonObject("rotation");
                    if (r != null && r.has("angle") && r.get("angle").getAsDouble() == -180
                            && "y".equals(r.get("axis").getAsString())) bake(e, r, false);
                }
            }
            case "trackwork:models/block/wheels.json" -> {
                JsonObject textures = model.getAsJsonObject("textures");
                if (textures.has("4") && "tire_0".equals(textures.get("4").getAsString()))
                    textures.addProperty("4", "tracks:block/tire_0");
                for (JsonElement entry : model.getAsJsonArray("elements")) {
                    JsonObject e = entry.getAsJsonObject();
                    JsonObject r = e.getAsJsonObject("rotation");
                    if (r != null && r.has("x") && r.has("y") && r.has("z")
                            && r.get("x").getAsDouble() == 90
                            && r.get("y").getAsDouble() == 0 && r.get("z").getAsDouble() == 0)
                        bake(e, r, true);
                }
            }
            case "mekanite_mobs:models/custom/mekaniteshield.json",
                 "mekanite_mobs:models/custom/mekaniteshieldblock.json" -> {
                if (model.has("parent") && "Mekanite_Mobs".equals(model.get("parent").getAsString())) {
                    // This is a Blockbench project name, not a Minecraft parent.
                    // The model already contains the complete mesh and display transforms.
                    model.remove("parent");
                    JsonObject textures = model.has("textures") ? model.getAsJsonObject("textures") : new JsonObject();
                    textures.addProperty("2", "mekanite_mobs:block/texture_mekanite_shiled");
                    textures.addProperty("particle", "#2");
                    model.add("textures", textures);
                }
            }
            default -> throw new IllegalArgumentException("Unrecognized repair target: " + id);
        }
        return model.toString();
    }

    private static double[] vector(JsonArray a) {
        return new double[]{a.get(0).getAsDouble(), a.get(1).getAsDouble(), a.get(2).getAsDouble()};
    }

    private static JsonArray array(double[] a) {
        JsonArray out = new JsonArray();
        for (double v : a) out.add(Math.round(v * 1000000d) / 1000000d);
        return out;
    }

    // Bake the precise quarter/half-turn into an axis-aligned cuboid. A 90/180 degree
    // turn stays axis aligned; no approximation, geometry removal, or angle clamping.
    private static double[] rotate(double[] p, double[] o, boolean xQuarter) {
        double x = p[0]-o[0], y = p[1]-o[1], z = p[2]-o[2];
        return xQuarter ? new double[]{p[0], o[1]-z, o[2]+y}
                        : new double[]{o[0]-x, p[1], o[2]-z};
    }

    private static String direction(String old, boolean xQuarter) {
        return (xQuarter
            ? Map.of("north","up","south","down","up","south","down","north","east","east","west","west")
            : Map.of("north","south","south","north","east","west","west","east","up","up","down","down"))
            .get(old);
    }

    private static int uvTurn(String face, boolean xQuarter) {
        if (!xQuarter) return face.equals("up") || face.equals("down") ? 180 : 0;
        return switch (face) {
            case "north", "down" -> 180;
            case "west" -> 90;
            case "east" -> 270;
            default -> 0;
        };
    }

    private static void bake(JsonObject element, JsonObject rotation, boolean xQuarter) {
        double[] from = vector(element.getAsJsonArray("from"));
        double[] to = vector(element.getAsJsonArray("to"));
        double[] origin = vector(rotation.getAsJsonArray("origin"));
        double[] a = rotate(from, origin, xQuarter), b = rotate(to, origin, xQuarter);
        for (int i=0;i<3;i++) {
            double min = Math.min(a[i], b[i]), max = Math.max(a[i], b[i]);
            a[i] = min; b[i] = max;
        }
        element.add("from", array(a));
        element.add("to", array(b));
        JsonObject faces = new JsonObject();
        for (var pair : element.getAsJsonObject("faces").entrySet()) {
            String old = pair.getKey();
            JsonObject face = pair.getValue().getAsJsonObject().deepCopy();
            // Pinned models contain explicit UVs. Fail rather than invent UVs.
            if (!face.has("uv")) throw new IllegalArgumentException("Missing authored UV: " + old);
            int turn = (face.has("rotation") ? face.get("rotation").getAsInt() : 0) + uvTurn(old, xQuarter);
            if (turn % 360 == 0) face.remove("rotation"); else face.addProperty("rotation", turn % 360);
            if (face.has("cullface")) face.addProperty("cullface", direction(face.get("cullface").getAsString(), xQuarter));
            faces.add(direction(old, xQuarter), face);
        }
        element.add("faces", faces);
        element.remove("rotation");
    }
}
