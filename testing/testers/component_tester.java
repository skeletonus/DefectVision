package testers;

public interface component_tester {

    // Проверка работоспособности компонента
    void health() throws Exception;

    // Проверка полного цикла работы уровня
    void test_layer_cycle() throws Exception;

    // Выполнение всех проверок компонента
    default void test_all() throws Exception {
        health();
        test_layer_cycle();
    }
}