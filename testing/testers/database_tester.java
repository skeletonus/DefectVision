package testers;

import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.sql.Statement;
import java.sql.Savepoint;
import java.sql.ResultSet;

public class database_tester implements component_tester {

    private final String url;
    private final String username;
    private final String password;

    public database_tester(String url, String username, String password) {
        this.url = url;
        this.username = username;
        this.password = password;
    }

    private Connection connect() throws SQLException {
        return DriverManager.getConnection(url, username, password);
    }

    @Override
    public void health() throws SQLException {
        try (Connection connection = connect()) {
            if (!connection.isValid(5)) {
                throw new SQLException("Database is unavailable");
            }
        }
    }

    @Override
    public void test_layer_cycle() throws SQLException {
        // Тесты, исходящие снизу
        try (Connection connection = connect();
            Statement statement = connection.createStatement()) {

            connection.setAutoCommit(false);

            try {
                // Корректный INSERT
                if (statement.executeUpdate("""
                    INSERT INTO inference.categories (id, name)
                    VALUES (-1, 'Тестовая категория')
                    """) != 1) {
                    throw new AssertionError("INSERT failed");
                }

                // Корректный UPDATE
                if (statement.executeUpdate("""
                    UPDATE inference.categories
                    SET name = 'Изменённая категория'
                    WHERE id = -1
                    """) != 1) {
                    throw new AssertionError("UPDATE failed");
                }

                // Подготовка данных
                statement.executeUpdate("""
                    INSERT INTO inference.categories (id, name, parent_category_id)
                    VALUES (-2, 'Дочерняя категория', -1)
                    """);

                statement.executeUpdate("""
                    INSERT INTO inference.defect_types (id, name)
                    VALUES (-1, 'Тестовый дефект')
                    """);

                // Некорректные операции и ожидаемые коды ошибок PostgreSQL
                String[][] invalid_queries = {
                    // PRIMARY KEY
                    {
                        "INSERT INTO inference.categories (id, name) VALUES (-1, 'Дубликат')",
                        "23505"
                    },
                    // NOT NULL
                    {
                        "UPDATE inference.categories SET name = NULL WHERE id = -1",
                        "23502"
                    },
                    // CHECK
                    {
                        "UPDATE inference.categories SET parent_category_id = -1 WHERE id = -1",
                        "23514"
                    },
                    // FOREIGN KEY
                    {
                        "DELETE FROM inference.categories WHERE id = -1",
                        "23503"
                    },
                    // UNIQUE
                    {
                        "INSERT INTO inference.defect_types (id, name) VALUES (-2, 'Тестовый дефект')",
                        "23505"
                    }
                };

                for (String[] query : invalid_queries) {
                    Savepoint savepoint = connection.setSavepoint();

                    try {
                        statement.executeUpdate(query[0]);
                        throw new AssertionError("Expected SQL error: " + query[0]);

                    } catch (SQLException e) {
                        if (!query[1].equals(e.getSQLState())) {
                            throw e;
                        }
                    } finally {
                        connection.rollback(savepoint);
                    }
                }

                // Корректный DELETE
                if (statement.executeUpdate("""
                    DELETE FROM inference.categories
                    WHERE id IN (-1, -2)
                    """) != 2) {
                    throw new AssertionError("DELETE failed");
                }

            } finally {
                connection.rollback();
            }
        }

        // Тесты, исходящие сверху
        try (Connection connection = connect();
            Statement statement = connection.createStatement()) {

            connection.setAutoCommit(false);

            try {
                // Получение корневых категорий
                try (ResultSet result = statement.executeQuery("""
                    SELECT id, name
                    FROM inference.categories
                    WHERE parent_category_id IS NULL
                    """)) {

                    if (!result.next()) {
                        throw new AssertionError("Root categories not found");
                    }
                }

                // Получение активной модели
                int model_id;
                int category_id;

                try (ResultSet result = statement.executeQuery("""
                    SELECT id, category_id
                    FROM inference.models
                    WHERE in_production
                    ORDER BY id
                    LIMIT 1
                    """)) {

                    if (!result.next()) {
                        throw new AssertionError("Active model not found");
                    }

                    model_id = result.getInt("id");
                    category_id = result.getInt("category_id");
                }

                // Проверка представления
                try (ResultSet result = statement.executeQuery("""
                    SELECT id, architecture, class_mapping, defect_names
                    FROM inference.active_models
                    WHERE category_id = %d
                    """.formatted(category_id))) {

                    if (!result.next() || result.getInt("id") != model_id) {
                        throw new AssertionError("Invalid active model");
                    }

                    if (result.next()) {
                        throw new AssertionError("Multiple active models");
                    }
                }

                // Получение модели несуществующей категории
                try (ResultSet result = statement.executeQuery("""
                    SELECT * FROM inference.active_models
                    WHERE category_id = -1
                    """)) {

                    if (result.next()) {
                        throw new AssertionError("Unexpected model found");
                    }
                }

                // Деактивация модели
                statement.executeUpdate("""
                    UPDATE inference.models
                    SET in_production = false
                    WHERE id = %d
                    """.formatted(model_id));

                // Активация модели через функцию
                statement.execute("""
                    SELECT inference.activate_model(%d)
                    """.formatted(model_id));

                // Проверка результата активации
                try (ResultSet result = statement.executeQuery("""
                    SELECT EXISTS (
                        SELECT 1 FROM inference.active_models
                        WHERE id = %d
                    )
                    """.formatted(model_id))) {

                    if (!result.next() || !result.getBoolean(1)) {
                        throw new AssertionError("Model activation failed");
                    }
                }

                // Активация несуществующей модели
                Savepoint savepoint = connection.setSavepoint();

                try {
                    statement.execute("SELECT inference.activate_model(-1)");
                    throw new AssertionError("Expected activation error");

                } catch (SQLException e) {
                    if (!"P0002".equals(e.getSQLState())) {
                        throw e;
                    }
                } finally {
                    connection.rollback(savepoint);
                }

            } finally {
                connection.rollback();
            }
        }
    }
}