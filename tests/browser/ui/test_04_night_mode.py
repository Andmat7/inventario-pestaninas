"""I-19: night mode keeps the text of the login and the photo screens readable (WCAG AA: at least 4.5:1)"""
import re

from cascade import step

AA_NORMAL_TEXT = 4.5
# Gradient cards in night mode blend these tokens, so text is checked against every one of them
NIGHT_BACKGROUND_TOKENS = ["--background", "--background-2", "--card", "--card-2"]
LOGIN_TEXT = [".login-title", ".login-text", ".store-button b"]
PHOTO_TEXT = [".upload-title", "#progress-title", ".upload-row b", ".upload-row small", "#chips .option:not(.active)"]
SELECTED_CHIP_STOPS = ["#d4c8ff", "#9b7bff"]
RGB_PATTERN = re.compile(r"rgba?\((\d+),\s*(\d+),\s*(\d+)")


@step("I-19", "I-03", "I-10")
def test_i19_night_mode_text_meets_aa_contrast_on_login_and_photos(page, base_url, open_photo_screen):
    page.add_init_script("localStorage.setItem('pest_v3_noche', '1')")
    page.goto(f"{base_url}/entrar.html")
    _check_contrast(page, "entrar.html", LOGIN_TEXT)
    open_photo_screen("danubio")
    _check_contrast(page, "subir_fotos.html", PHOTO_TEXT)
    # The selected chip is light violet with dark text, so it is checked against the gradient stops of its own background
    _check_contrast(page, "subir_fotos.html selected chip", ["#chips .option.active"], SELECTED_CHIP_STOPS)


def _check_contrast(page, page_name: str, selectors: list[str], backgrounds: list[str] = NIGHT_BACKGROUND_TOKENS) -> None:
    assert page.evaluate("document.documentElement.classList.contains('night')"), f"{page_name} did not open in night mode"
    for selector in selectors:
        page.locator(selector).first.wait_for()
        text_color = _rgb(page.evaluate("(selector) => getComputedStyle(document.querySelector(selector)).color", selector))
        worst_ratio = min(_contrast_ratio(text_color, _rgb(color)) for color in _resolved_colors(page, backgrounds))
        assert worst_ratio >= AA_NORMAL_TEXT, f"{page_name} {selector}: contrast {worst_ratio:.2f}:1 is below {AA_NORMAL_TEXT}:1"


def _resolved_colors(page, values: list[str]) -> list[str]:
    """Turns each token name (--card) or hex color into the browser's rgb() form"""
    return page.evaluate(
        """(names) => names.map((name) => {
            const probe = document.createElement('div');
            const value = name.startsWith('--') ? getComputedStyle(document.documentElement).getPropertyValue(name).trim() : name;
            probe.style.color = value;
            document.body.append(probe);
            const resolved = getComputedStyle(probe).color;
            probe.remove();
            return resolved;
        })""",
        values,
    )


def _rgb(css_color: str) -> tuple[int, int, int]:
    red, green, blue = RGB_PATTERN.match(css_color).groups()
    return int(red), int(green), int(blue)


def _relative_luminance(rgb: tuple[int, int, int]) -> float:
    channels = []
    for value in rgb:
        scaled = value / 255
        channels.append(scaled / 12.92 if scaled <= 0.03928 else ((scaled + 0.055) / 1.055) ** 2.4)
    red, green, blue = channels
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def _contrast_ratio(first: tuple[int, int, int], second: tuple[int, int, int]) -> float:
    lighter, darker = sorted((_relative_luminance(first), _relative_luminance(second)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)
