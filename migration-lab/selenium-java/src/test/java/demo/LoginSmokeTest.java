package demo;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.time.Duration;
import org.junit.jupiter.api.Test;
import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.chrome.ChromeDriver;
import org.openqa.selenium.chrome.ChromeOptions;
import org.openqa.selenium.support.ui.ExpectedConditions;
import org.openqa.selenium.support.ui.WebDriverWait;

class LoginSmokeTest {
    private static final String BASE_URL = System.getenv().getOrDefault(
            "QAFUSION_BASE_URL", "http://127.0.0.1:8000").replaceAll("/$", "");
    private static final String AGENT_EMAIL = System.getenv().getOrDefault(
            "QAFUSION_AGENT_EMAIL", "agent@qafusion.demo");
    private static final String AGENT_PASSWORD = System.getenv().getOrDefault(
            "QAFUSION_AGENT_PASSWORD", "Demo123!");
    private static final By EMAIL_LABEL = By.cssSelector("label[for='email']");
    private static final By EMAIL = By.cssSelector("input#email[name='email']");
    private static final By PASSWORD_LABEL = By.cssSelector("label[for='password']");
    private static final By PASSWORD = By.cssSelector("input#password[name='password']");

    @Test
    void agent_can_sign_in_to_the_service_queue() {
        ChromeOptions options = new ChromeOptions();
        if (isHeadless()) {
            options.addArguments("--headless=new");
        }

        // Selenium Manager resolves the local driver; no driver binary is committed.
        WebDriver driver = new ChromeDriver(options);
        try {
            WebDriverWait wait = new WebDriverWait(driver, Duration.ofSeconds(10));
            driver.get(BASE_URL + "/login");
            wait.until(ExpectedConditions.visibilityOfElementLocated(EMAIL_LABEL));
            wait.until(ExpectedConditions.elementToBeClickable(EMAIL)).sendKeys(AGENT_EMAIL);
            wait.until(ExpectedConditions.visibilityOfElementLocated(PASSWORD_LABEL));
            wait.until(ExpectedConditions.elementToBeClickable(PASSWORD)).sendKeys(AGENT_PASSWORD);
            wait.until(ExpectedConditions.elementToBeClickable(
                    By.cssSelector("button[type='submit']"))).click();

            wait.until(ExpectedConditions.urlToBe(BASE_URL + "/dashboard"));
            assertEquals("Service queue", wait.until(ExpectedConditions.visibilityOfElementLocated(
                    By.cssSelector("main h1"))).getText());
            assertEquals("Agent Demo", wait.until(ExpectedConditions.visibilityOfElementLocated(
                    By.cssSelector(".user-identity strong"))).getText());
        } finally {
            driver.quit();
        }
    }

    private static boolean isHeadless() {
        return !"false".equalsIgnoreCase(System.getenv().getOrDefault("QAFUSION_HEADLESS", "true"));
    }
}
