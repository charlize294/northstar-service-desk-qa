using System.Text.RegularExpressions;
using Microsoft.Playwright;
using Microsoft.Playwright.NUnit;
using NUnit.Framework;
using static Microsoft.Playwright.Assertions;

namespace QAFusion.Playwright;

[TestFixture]
[Parallelizable(ParallelScope.Self)]
public sealed class LoginSmokeTests : PageTest
{
    private static string BaseUrl => Environment.GetEnvironmentVariable("QAFUSION_BASE_URL")
        ?.TrimEnd('/') ?? "http://127.0.0.1:8000";

    private static string AgentEmail => Environment.GetEnvironmentVariable("QAFUSION_AGENT_EMAIL")
        ?? "agent@qafusion.demo";

    private static string AgentPassword => Environment.GetEnvironmentVariable("QAFUSION_AGENT_PASSWORD")
        ?? "Demo123!";

    // PageTest provides a new browser context and page for every test.
    public override BrowserNewContextOptions ContextOptions() => new() { BaseURL = BaseUrl };

    public override BrowserTypeLaunchOptions LaunchOptions() => new()
    {
        Headless = !string.Equals(
            Environment.GetEnvironmentVariable("QAFUSION_HEADLESS"), "false",
            StringComparison.OrdinalIgnoreCase),
    };

    [Test]
    public async Task Agent_can_sign_in_to_the_service_queue()
    {
        await Page.GotoAsync("/login");
        await Page.GetByLabel("Email address").FillAsync(AgentEmail);
        await Page.GetByLabel("Password").FillAsync(AgentPassword);
        await Page.GetByRole(AriaRole.Button, new() { Name = "Sign in", Exact = true }).ClickAsync();

        await Expect(Page).ToHaveURLAsync(new Regex("/dashboard$"));
        await Expect(Page.GetByRole(AriaRole.Heading, new() { Name = "Service queue", Exact = true }))
            .ToBeVisibleAsync();
        await Expect(Page.Locator(".user-identity strong")).ToHaveTextAsync("Agent Demo");
    }
}
