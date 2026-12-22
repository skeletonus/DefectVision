import testers.*;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import java.nio.file.Path;
import java.nio.charset.StandardCharsets;

public class integration_tester {

    private final JsonObject services;

    private final Path image_path = Path.of("000f6bf48.jpg");
    private final int[] category_path = {1, 2};

    public integration_tester() throws Exception {

        // Получение конфигурации Docker Compose
        Process process = new ProcessBuilder(
            "docker", "compose", "config", "--format", "json"
        )
            .directory(Path.of("../deploy").toFile())
            .redirectError(ProcessBuilder.Redirect.INHERIT)
            .start();

        String config = new String(
            process.getInputStream().readAllBytes(),
            StandardCharsets.UTF_8
        );

        if (process.waitFor() != 0) {
            throw new Exception("Cannot load deployment configuration");
        }

        services = JsonParser.parseString(config)
            .getAsJsonObject()
            .getAsJsonObject("services");
    }

    // Получение адреса компонента
    private String get_address(String service) {
        var port = services.getAsJsonObject(service)
            .getAsJsonArray("ports")
            .get(0)
            .getAsJsonObject();

        String host = port.has("host_ip")
            ? port.get("host_ip").getAsString()
            : "127.0.0.1";

        if (host.equals("0.0.0.0")) {
            host = "127.0.0.1";
        }

        return host + ":" + port.get("published").getAsString();
    }

    // Тестирование базы данных
    public void test_database() throws Exception {
        var env = services.getAsJsonObject("database")
            .getAsJsonObject("environment");

        var tester = new database_tester(
            "jdbc:postgresql://" + get_address("database")
                + "/" + env.get("POSTGRES_DB").getAsString(),
            env.get("POSTGRES_USER").getAsString(),
            env.get("POSTGRES_PASSWORD").getAsString()
        );

        tester.test_all();
    }

    // Тестирование сервера
    public void test_server() throws Exception {
        var tester = new server_tester(
            "http://" + get_address("server"),
            category_path[category_path.length - 1],
            image_path
        );

        tester.test_all();
    }

    // Тестирование веб-клиента
    public void test_web_client() throws Exception {
        var tester = new web_client_tester(
            "http://" + get_address("web"),
            image_path,
            category_path
        );

        tester.test_all();
    }

    // Последовательное тестирование всех уровней
    public void test_all() throws Exception {
        String layer = "Database";

        try {
            test_database();
            System.out.println("[OK] Database");

            layer = "Server";
            test_server();
            System.out.println("[OK] Server");

            layer = "Web client";
            test_web_client();
            System.out.println("[OK] Web client");

            System.out.println("All tests passed");

        } catch (Exception | AssertionError e) {
            System.err.println("[FAILED] " + layer);
            throw e;
        }
    }

    public static void main(String[] args) throws Exception {
        var tester = new integration_tester();

        String target = args.length == 0 ? "all" : args[0];

        switch (target) {
            case "database" -> tester.test_database();
            case "server" -> tester.test_server();
            case "web" -> tester.test_web_client();
            case "all" -> tester.test_all();

            default -> throw new IllegalArgumentException(
                "Expected: database, server, web, all"
            );
        }
    }
}