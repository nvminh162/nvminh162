from base64 import b64encode
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen

from PIL import Image, ImageFilter, ImageOps


AVATAR_URL = "https://avatars.githubusercontent.com/u/121565657?v=4"
BANNER_DIR = Path(__file__).resolve().parent
MAX_AVATAR_BYTES = 2_000_000
COLUMNS, ROWS = 144, 84
RAMP = " .:-=+*#%@"


def render_portrait(avatar):
    width, height = avatar.size
    size = max(1, round(min(width, height) * 0.50))
    left = (width - size) // 2
    top = round((height - size) * 0.12)
    crop = avatar.crop((left, top, left + size, top + size)).convert("RGBA")
    gray = Image.alpha_composite(Image.new("RGBA", crop.size, "white"), crop).convert("L")
    detailed = ImageOps.autocontrast(gray, cutoff=1).filter(
        ImageFilter.UnsharpMask(radius=1.5, percent=140, threshold=3)
    )
    grid = detailed.resize((COLUMNS, ROWS), Image.Resampling.LANCZOS).tobytes()
    glyphs = [
        RAMP[round(max(0, 1 - level / 235) * (len(RAMP) - 1))]
        for level in range(256)
    ]

    lines = []
    for index in range(ROWS):
        row = grid[index * COLUMNS : (index + 1) * COLUMNS]
        text = "".join(glyphs[level] for level in row)
        lines.append(
            f'<text x="534" y="{39 + index * 3.22:.2f}" textLength="302" '
            f'lengthAdjust="spacingAndGlyphs" xml:space="preserve" '
            f'style="animation-delay:{index * 0.011:.3f}s">{text}</text>'
        )
    return "\n".join(lines)


def main():
    with urlopen(AVATAR_URL, timeout=15) as response:
        data = response.read(MAX_AVATAR_BYTES + 1)
        content_type = response.headers.get_content_type()
        if not content_type.startswith("image/") or len(data) > MAX_AVATAR_BYTES:
            raise ValueError("Expected a GitHub avatar image up to 2 MB")

    with Image.open(BytesIO(data)) as avatar:
        if avatar.width * avatar.height > 2_000_000:
            raise ValueError("GitHub avatar exceeds 2 million pixels")
        portrait = render_portrait(avatar)

    fonts = BANNER_DIR / "fonts"
    regular = b64encode((fonts / "instrument-serif.woff").read_bytes()).decode("ascii")
    italic = b64encode((fonts / "instrument-serif-italic.woff").read_bytes()).decode("ascii")
    banner = f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="412" viewBox="0 0 880 412" role="img" aria-labelledby="title">
  <title id="title">Nguyen Van Minh, Software Engineer</title>
  <defs>
    <linearGradient id="name-shine" gradientUnits="userSpaceOnUse" x1="45" y1="0" x2="430" y2="0" gradientTransform="translate(-265 0)">
      <stop offset="36%" stop-color="#171817"/>
      <stop offset="50%" stop-color="#3158ed"/>
      <stop offset="64%" stop-color="#171817"/>
      <animateTransform attributeName="gradientTransform" type="translate" values="-265 0;265 0;265 0" keyTimes="0;.48;1" begin="0.5s" dur="5.5s" repeatCount="indefinite"/>
    </linearGradient>
  </defs>
  <style>
    @font-face {{ font-family: 'Instrument Serif'; font-style: normal; src: url(data:font/woff;base64,{regular}) format('woff'); }}
    @font-face {{ font-family: 'Instrument Serif'; font-style: italic; src: url(data:font/woff;base64,{italic}) format('woff'); }}
    @media (prefers-reduced-motion: no-preference) {{
      .name-accent {{ fill: url(#name-shine); }}
      .portrait text {{ animation: appear 320ms ease-out both; }}
    }}
    @keyframes appear {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
  </style>
  <rect width="880" height="412" rx="16" fill="#f3f3f1"/>
  <path d="M48 54h20" stroke="#325b6b" stroke-width="2" stroke-linecap="round"/>
  <text x="80" y="58" fill="#4d555a" font-family="monospace" font-size="13" letter-spacing="1.7">SOFTWARE ENGINEER</text>
  <g fill="#171817" font-family="'Instrument Serif', Georgia, serif" font-size="112" letter-spacing="-1.6">
    <text x="45" y="171">Nguyen</text>
    <text class="name-accent" x="45" y="273" font-style="italic">Van Minh</text>
  </g>
  <text x="48" y="328" fill="#3f4545" font-family="system-ui, sans-serif" font-size="18">
    <tspan x="48">I build full-stack apps with Spring Boot,</tspan>
    <tspan x="48" dy="25">Node.js, NestJS, React, and Next.js.</tspan>
  </text>
  <text x="48" y="383" fill="#325b6b" font-family="monospace" font-size="15">nvminh162.id.vn &#8599;</text>
  <g class="portrait" transform="translate(0 36)" fill="#313533" font-family="Consolas, 'DejaVu Sans Mono', monospace" font-size="3.6">
{portrait}
  </g>
</svg>
'''
    (BANNER_DIR / "profile.svg").write_text(banner, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
