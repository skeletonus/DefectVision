package testers;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import javax.imageio.ImageIO;
import java.io.ByteArrayInputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;

import static java.net.http.HttpRequest.BodyPublishers.*;

public class server_tester implements component_tester {

    private final HttpClient client = HttpClient.newHttpClient();
    private final URI url;
    private final int category_id;
    private final Path image_path;

    public server_tester(String url, int category_id, Path image_path) {
        this.url = URI.create(url);
        this.category_id = category_id;
        this.image_path = image_path;
    }

    private String send(HttpRequest request, int expected_status) throws Exception {
        var response = client.send(request, HttpResponse.BodyHandlers.ofString());

        if (response.statusCode() != expected_status) {
            throw new AssertionError(request.uri() + " expected " + expected_status
                + ", received " + response.statusCode() + " " + response.body());
        }

        return response.body();
    }

    @Override
    public void health() throws Exception {
        var request = HttpRequest.newBuilder(url.resolve("/openapi.json"))
            .timeout(Duration.ofSeconds(5))
            .GET()
            .build();

        var paths = JsonParser.parseString(send(request, 200))
            .getAsJsonObject().getAsJsonObject("paths");

        if (!paths.has("/categories") || !paths.has("/detect")) {
            throw new AssertionError("DefectVision endpoints missing");
        }
    }

    private HttpRequest categories(Integer parent_category_id) {
        return HttpRequest.newBuilder(url.resolve("/categories"))
            .timeout(Duration.ofSeconds(10))
            .header("Content-Type", "application/json")
            .POST(ofString("{\"parent_category_id\":" + parent_category_id + "}"))
            .build();
    }

    private HttpRequest detect(int id, byte[] image) {
        String boundary = "DefectVisionTestBoundary";

        String fields = "--" + boundary + "\r\n"
            + "Content-Disposition: form-data; name=\"category_id\"\r\n\r\n"
            + id + "\r\n--" + boundary + "\r\n"
            + "Content-Disposition: form-data; name=\"image\"; filename=\"test.jpg\"\r\n"
            + "Content-Type: image/jpeg\r\n\r\n";

        return HttpRequest.newBuilder(url.resolve("/detect"))
            .timeout(Duration.ofSeconds(60))
            .header("Content-Type", "multipart/form-data; boundary=" + boundary)
            .POST(concat(
                ofString(fields),
                ofByteArray(image),
                ofString("\r\n--" + boundary + "--\r\n")
            ))
            .build();
    }

    @Override
    public void test_layer_cycle() throws Exception {

        // Получение корневых категорий
        var roots = JsonParser.parseString(
            send(categories(null), 200)
        ).getAsJsonArray();

        if (roots.isEmpty()) {
            throw new AssertionError("No root categories");
        }

        // Получение дочерних категорий
        for (var item : roots) {
            var root = item.getAsJsonObject();

            if (root.get("has_children").getAsBoolean()) {
                int id = root.get("id").getAsInt();

                var children = JsonParser.parseString(
                    send(categories(id), 200)
                ).getAsJsonArray();

                if (children.isEmpty()) {
                    throw new AssertionError("No children for category " + id);
                }

                break;
            }
        }

        // Чтение тестового изображения
        byte[] image = Files.readAllBytes(image_path);
        var original = ImageIO.read(new ByteArrayInputStream(image));

        if (original == null) {
            throw new AssertionError("Cannot read " + image_path);
        }

        // Отправка изображения на обработку
        JsonObject response = JsonParser.parseString(
            send(detect(category_id, image), 200)
        ).getAsJsonObject();

        var result = response.getAsJsonObject("result");
        var size = result.getAsJsonObject("image_size");

        // Проверка размеров изображения
        if (size.get("width").getAsInt() != original.getWidth()
                || size.get("height").getAsInt() != original.getHeight()) {
            throw new AssertionError("Incorrect image size: " + size);
        }

        // Проверка соответствия идентификаторов и названий дефектов
        var targets = result.get("targets");
        var names = response.getAsJsonObject("defect_names");

        if ("cls".equals(result.get("target_type").getAsString())) {
            for (var id : targets.getAsJsonArray()) {
                if (!names.has(id.getAsString())) {
                    throw new AssertionError("Missing defect name for " + id);
                }
            }
        } else if (!targets.getAsJsonObject().keySet().equals(names.keySet())) {
            throw new AssertionError("Defect IDs do not match");
        }

        // Получение категорий с некорректным идентификатором
        send(categories(0), 422);

        // Обработка изображения с некорректной категорией
        send(detect(0, image), 422);

        // Обработка повреждённого изображения
        send(detect(category_id, new byte[]{1, 2, 3}), 400);
    }
}