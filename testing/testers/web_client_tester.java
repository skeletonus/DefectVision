package testers;

import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.chrome.ChromeDriver;
import org.openqa.selenium.support.ui.WebDriverWait;
import org.openqa.selenium.JavascriptExecutor;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.file.Path;
import java.time.Duration;

import static org.openqa.selenium.support.ui.ExpectedConditions.*;

public class web_client_tester implements component_tester {

    private final String url;
    private final Path image_path;
    private final int[] category_path;

    public web_client_tester(String url, Path image_path,
                             int... category_path) {
        this.url = url;
        this.image_path = image_path;
        this.category_path = category_path;
    }

    @Override
    public void health() throws Exception {

        // Проверка доступности веб-клиента
        var request = HttpRequest.newBuilder(URI.create(url))
            .timeout(Duration.ofSeconds(5))
            .GET()
            .build();

        var response = HttpClient.newHttpClient().send(
            request,
            HttpResponse.BodyHandlers.ofString()
        );

        if (response.statusCode() != 200) {
            throw new AssertionError(
                "Web client unavailable: " + response.statusCode()
            );
        }

        // Проверка наличия формы анализа
        if (!response.body().contains("inspection__form")) {
            throw new AssertionError("Inspection form not found");
        }
    }

    @Override
    public void test_layer_cycle() throws Exception {

        WebDriver driver = new ChromeDriver();

        try {
            var wait = new WebDriverWait(
                driver, Duration.ofSeconds(10)
            );

            // Открытие веб-клиента
            driver.get(url);

            // Ожидание загрузки категорий
            wait.until(visibilityOfElementLocated(
                By.cssSelector(".materials__item")
            ));

            // Проверка начального состояния кнопки анализа
            WebElement submit = driver.findElement(
                By.cssSelector(".inspection__submit")
            );

            if (submit.isEnabled()) {
                throw new AssertionError(
                    "Submit button must be disabled"
                );
            }

            // Последовательный выбор категорий
            for (int id : category_path) {
                By category = By.xpath(
                    "//label[input[@name='category' and @value='"
                    + id + "']]"
                );

                WebElement item = wait.until(
                    elementToBeClickable(category)
                );

                item.click();
            }

            // Проверка невозможности отправки без изображения
            if (submit.isEnabled()) {
                throw new AssertionError(
                    "Submit enabled without image"
                );
            }

            // Загрузка тестового изображения
            WebElement upload = driver.findElement(
                By.cssSelector("input[name='image']")
            );

            upload.sendKeys(
                image_path.toAbsolutePath().normalize().toString()
            );

            // Проверка доступности кнопки анализа
            wait.until(elementToBeClickable(submit));

            // Прокрутка страницы до кнопки анализа
            ((JavascriptExecutor) driver).executeScript(
                "arguments[0].scrollIntoView({block: 'center', behavior: 'instant'});",
                submit
            );

            // Отправка изображения на сервер
            submit.click();

            // Ожидание результата обработки
            var result_wait = new WebDriverWait(
                driver, Duration.ofSeconds(90)
            );

            result_wait.until(browser -> {
                String status = browser.findElement(
                    By.cssSelector(".inspection__status")
                ).getText();

                if (status.startsWith("Ошибка")
                        || status.startsWith("Размер изображения")) {
                    throw new AssertionError(status);
                }

                return browser.findElement(
                    By.cssSelector(".result__content")
                ).isDisplayed();
            });

            // Проверка отображения результирующего изображения
            WebElement result_image = wait.until(
                visibilityOfElementLocated(
                    By.cssSelector(".result__image")
                )
            );

            wait.until(browser ->
                "true".equals(result_image.getDomProperty("complete"))
                && Integer.parseInt(
                    result_image.getDomProperty("naturalWidth")
                ) > 0
            );

            // Получение списка обнаруженных дефектов
            var defects = driver.findElements(
                By.cssSelector(".diagnosis__item")
            );

            // Проверка результата при отсутствии дефектов
            if (defects.isEmpty()) {
                String message = driver.findElement(
                    By.cssSelector(".diagnosis__content")
                ).getDomProperty("textContent").trim();

                if (!message.equals("Дефекты не обнаружены")) {
                    throw new AssertionError(
                        "Incorrect empty result"
                    );
                }
            }

            // Проверка переключения исходника и разметки
            WebElement tabs = driver.findElement(
                By.cssSelector(".result__tabs")
            );

            if (tabs.isDisplayed()) {
                String marked = result_image.getDomProperty("src");

                driver.findElement(
                    By.cssSelector("[data-view='original']")
                ).click();

                String original = result_image.getDomProperty("src");

                if (original.equals(marked)) {
                    throw new AssertionError(
                        "Original image not displayed"
                    );
                }

                driver.findElement(
                    By.cssSelector("[data-view='marked']")
                ).click();

                if (!marked.equals(result_image.getDomProperty("src"))) {
                    throw new AssertionError(
                        "Marked image not displayed"
                    );
                }
            }

            // Проверка повторной доступности кнопки анализа
            wait.until(elementToBeClickable(submit));

        } finally {
            driver.quit();
        }
    }
}