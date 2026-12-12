from argparse import ArgumentParser
from base64 import b64encode
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen

from PIL import Image, ImageFilter, ImageOps


AVATAR_URL = "https://avatars.githubusercontent.com/u/121565657?v=4"
BANNER_DIR = Path(__file__).resolve().parent
MAX_AVATAR_BYTES = 2_000_000
COLUMNS, ROWS = 144, 84
BANNER_PORTRAIT_SIZE = (420, 408)
TERMINAL_PORTRAIT_SIZE = (544, 504)
WHITE_CUTOFF = 235
RAMP = " .:-=+*#%@"
BANNER_COLORS = {
    "profile.svg": {
        "background": "none",
        "title": "#171817",
        "label": "#4d555a",
        "body": "#3f4545",
        "accent": "#325b6b",
        "portrait": "#313533",
        "highlight": "#3158ed",
    },
    "profile-dark.svg": {
        "background": "#0c1117",
        "title": "#f0f6fc",
        "label": "#a5b1bd",
        "body": "#c9d1d9",
        "accent": "#8bbffd",
        "portrait": "#c9d1d9",
        "highlight": "#58a6ff",
    },
}


def avatar_rows(avatar, frame_size, *, trim_background=False):
    rgba = ImageOps.exif_transpose(avatar).convert("RGBA")
    gray = Image.alpha_composite(Image.new("RGBA", rgba.size, "white"), rgba).convert("L")
    if trim_background:
        box = gray.point(lambda level: 255 if level < WHITE_CUTOFF else 0).getbbox()
        if box:
            gray = gray.crop(box)
    gray = ImageOps.pad(gray, frame_size, method=Image.Resampling.LANCZOS, color=255)
    detailed = ImageOps.autocontrast(gray, cutoff=1).filter(
        ImageFilter.UnsharpMask(radius=1.5, percent=140, threshold=3)
    )
    grid = detailed.resize((COLUMNS, ROWS), Image.Resampling.LANCZOS).tobytes()
    glyphs = [
        RAMP[round(max(0, 1 - level / WHITE_CUTOFF) * (len(RAMP) - 1))]
        for level in range(256)
    ]

    return [
        "".join(glyphs[level] for level in grid[start : start + COLUMNS])
        for start in range(0, len(grid), COLUMNS)
    ]


def render_banner_portrait(rows):
    width, height = BANNER_PORTRAIT_SIZE
    return "\n".join(
        f'<text x="450" y="{6 + index * height / ROWS:.2f}" textLength="{width}" '
        f'lengthAdjust="spacingAndGlyphs" xml:space="preserve" '
        f'style="--portrait-row:{index}">{text}</text>'
        for index, text in enumerate(rows)
    )


def render_terminal_portrait(rows):
    width, height = TERMINAL_PORTRAIT_SIZE
    row_ms, line_height = 64, height // ROWS
    total_ms = len(rows) * row_ms
    portrait = "\n".join(
        f'    <text class="row" x="48" y="{65 + index * line_height}" textLength="{width}" '
        f'lengthAdjust="spacingAndGlyphs" xml:space="preserve" '
        f'style="animation-delay:{index * row_ms}ms">{text}</text>'
        for index, text in enumerate(rows)
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="640" height="618" viewBox="0 0 640 618" role="img" aria-labelledby="title">
  <title id="title">ASCII portrait of Nguyen Van Minh</title>
  <style>
    .print-cursor {{ opacity: 0; }}
    @media (prefers-reduced-motion: no-preference) {{
      .row {{ animation: print {row_ms}ms linear both; }}
      .print-cursor {{
        animation: next-line {total_ms}ms steps({len(rows)}, end) both,
                   hide-cursor 0s {total_ms}ms forwards;
      }}
      .print-cursor rect {{ animation: scan-line {row_ms}ms linear {len(rows)}; }}
      .prompt-cursor {{ animation: blink 1.1s step-end infinite; }}
    }}
    @keyframes print {{ from {{ clip-path: inset(0 100% 0 0) fill-box; }} to {{ clip-path: inset(0) fill-box; }} }}
    @keyframes next-line {{ from {{ opacity: 1; }} to {{ opacity: 1; transform: translateY({len(rows) * line_height}px); }} }}
    @keyframes scan-line {{ to {{ transform: translateX({width}px); }} }}
    @keyframes hide-cursor {{ to {{ opacity: 0; }} }}
    @keyframes blink {{ 50% {{ opacity: 0; }} }}
  </style>
  <rect width="640" height="618" rx="14" fill="#101820"/>
  <rect x=".5" y=".5" width="639" height="617" rx="13.5" fill="none" stroke="#2f414e"/>
  <path d="M1 42h638M1 578h638" stroke="#2f414e"/>
  <g font-family="Consolas, 'DejaVu Sans Mono', monospace">
    <text x="22" y="26" fill="#80d8c1" font-size="13">&gt;_</text>
    <text x="48" y="26" fill="#a6b9c7" font-size="13">nvminh162@github ~ / avatar</text>
    <g fill="#c9d8e2" font-size="6.15">
{portrait}
    </g>
    <g class="print-cursor"><rect x="48" y="59" width="4" height="6" fill="#80d8c1"/></g>
    <text x="22" y="602" fill="#dce7ee" font-size="13"><tspan fill="#80d8c1">$ whoami</tspan>  Nguyen Van Minh</text>
    <rect class="prompt-cursor" x="220" y="592" width="7" height="12" rx="1" fill="#80d8c1"/>
  </g>
</svg>
'''


def main():
    parser = ArgumentParser(description="Render the GitHub profile banner")
    parser.add_argument("--terminal", action="store_true", help="Render the standalone ASCII portrait")
    args = parser.parse_args()

    with urlopen(AVATAR_URL, timeout=15) as response:
        data = response.read(MAX_AVATAR_BYTES + 1)
        content_type = response.headers.get_content_type()
        if not content_type.startswith("image/") or len(data) > MAX_AVATAR_BYTES:
            raise ValueError("Expected a GitHub avatar image up to 2 MB")

    with Image.open(BytesIO(data)) as avatar:
        if avatar.width * avatar.height > 2_000_000:
            raise ValueError("GitHub avatar exceeds 2 million pixels")
        frame_size = TERMINAL_PORTRAIT_SIZE if args.terminal else BANNER_PORTRAIT_SIZE
        rows = avatar_rows(avatar, frame_size, trim_background=not args.terminal)

    if args.terminal:
        terminal = render_terminal_portrait(rows)
        (BANNER_DIR / "avatar-ascii.svg").write_text(terminal, encoding="utf-8", newline="\n")
        return

    portrait = render_banner_portrait(rows)
    fonts = BANNER_DIR / "fonts"
    regular = b64encode((fonts / "instrument-serif.woff").read_bytes()).decode("ascii")
    italic = b64encode((fonts / "instrument-serif-italic.woff").read_bytes()).decode("ascii")
    for filename, colors in BANNER_COLORS.items():
        banner = f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="412" viewBox="0 0 880 412" role="img" aria-labelledby="title">
  <title id="title">Nguyen Van Minh, Software Engineer</title>
  <defs>
    <linearGradient id="name-shine" gradientUnits="userSpaceOnUse" x1="45" y1="0" x2="430" y2="0" gradientTransform="translate(-265 0)">
      <stop offset="36%" stop-color="{colors['title']}"/>
      <stop offset="50%" stop-color="{colors['highlight']}"/>
      <stop offset="64%" stop-color="{colors['title']}"/>
      <animateTransform attributeName="gradientTransform" type="translate" values="-265 0;265 0;265 0" keyTimes="0;.48;1" begin="0.5s" dur="5.5s" repeatCount="indefinite"/>
    </linearGradient>
  </defs>
  <style>
    @font-face {{ font-family: 'Instrument Serif'; font-style: normal; src: url(data:font/woff;base64,{regular}) format('woff'); }}
    @font-face {{ font-family: 'Instrument Serif'; font-style: italic; src: url(data:font/woff;base64,{italic}) format('woff'); }}
    @property --printed-rows {{ syntax: '&lt;number&gt;'; inherits: true; initial-value: {ROWS}; }}
    @media (prefers-reduced-motion: no-preference) {{
      .name-accent {{ fill: url(#name-shine); }}
      .portrait {{ animation: print-portrait 8.5s linear infinite; }}
      .portrait text {{
        clip-path: inset(0 calc(100% * (1 - clamp(0, var(--printed-rows, {ROWS}) - var(--portrait-row), 1))) 0 0) fill-box;
      }}
    }}
    @keyframes print-portrait {{
      from {{ --printed-rows: 0; opacity: 1; }}
      60%, 94% {{ --printed-rows: {ROWS}; opacity: 1; }}
      to {{ --printed-rows: {ROWS}; opacity: 0; }}
    }}
  </style>
  <rect width="880" height="412" rx="16" fill="{colors['background']}"/>
  <path d="M48 54h20" stroke="{colors['accent']}" stroke-width="2" stroke-linecap="round"/>
  <text x="80" y="58" fill="{colors['label']}" font-family="monospace" font-size="13" letter-spacing="1.7">SOFTWARE ENGINEER</text>
  <g fill="{colors['title']}" font-family="'Instrument Serif', Georgia, serif" font-size="112" letter-spacing="-1.6">
    <text x="45" y="171">Nguyen</text>
    <text class="name-accent" x="45" y="273" font-style="italic">Van Minh</text>
  </g>
  <text x="48" y="328" fill="{colors['body']}" font-family="system-ui, sans-serif" font-size="18">
    <tspan x="48">I build full-stack apps with Spring Boot,</tspan>
    <tspan x="48" dy="25">Node.js, NestJS, React, and Next.js.</tspan>
  </text>
  <text x="48" y="383" fill="{colors['accent']}" font-family="monospace" font-size="15">nvminh162.id.vn &#8599;</text>
  <g class="portrait" fill="{colors['portrait']}" font-family="Consolas, 'DejaVu Sans Mono', monospace" font-size="5.4">
{portrait}
  </g>
</svg>
'''
        (BANNER_DIR / filename).write_text(banner, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
