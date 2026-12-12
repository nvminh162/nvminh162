import { writeFile } from 'node:fs/promises';
import sharp from 'sharp';

const avatarUrl = 'https://avatars.githubusercontent.com/u/121565657?v=4';
const response = await fetch(avatarUrl, { signal: AbortSignal.timeout(15_000) });
if (!response.ok || !response.headers.get('content-type')?.startsWith('image/')) {
	throw new Error(`Could not fetch GitHub avatar (HTTP ${response.status})`);
}

const avatar = sharp(Buffer.from(await response.arrayBuffer()), { limitInputPixels: 2_000_000 });
const { width, height } = await avatar.metadata();
if (!width || !height) {
	throw new Error('Could not read the GitHub avatar dimensions');
}

const size = Math.max(1, Math.round(Math.min(width, height) * 0.65));
const columns = 104;
const rows = 56;
const pixels = await avatar
	.extract({ left: Math.floor((width - size) / 2), top: Math.round((height - size) * 0.18), width: size, height: size })
	.flatten({ background: '#fff' })
	.resize(columns, rows, { fit: 'fill' })
	.toColourspace('b-w')
	.raw()
	.toBuffer();
if (pixels.length !== columns * rows) {
	throw new Error('The GitHub avatar did not render as a grayscale grid');
}

const ramp = ' .:-=+*#%@';
const portrait = Array.from({ length: rows }, (_, index) => {
	const row = pixels.subarray(index * columns, (index + 1) * columns);
	const text = Array.from(row, (lightness) => {
		const ink = Math.sqrt(Math.max(0, 1 - lightness / 244));
		return ramp[Math.round(ink * (ramp.length - 1))];
	}).join('');
	return `<text x="582" y="${(37 + index * 4.05).toFixed(2)}" textLength="245" lengthAdjust="spacingAndGlyphs" xml:space="preserve" style="animation-delay:${(index * 0.015).toFixed(3)}s">${text}</text>`;
}).join('\n');

const banner = `<svg xmlns="http://www.w3.org/2000/svg" width="880" height="284" viewBox="0 0 880 284" role="img" aria-labelledby="title">
  <title id="title">Nguyen Van Minh, Software Engineer</title>
  <defs>
    <linearGradient id="background" x2="1" y2="1">
      <stop stop-color="#101923"/>
      <stop offset="1" stop-color="#0d2b2b"/>
    </linearGradient>
    <linearGradient id="portrait" x1="0" y1="0" x2="0" y2="1">
      <stop stop-color="#75f3d8"/>
      <stop offset="1" stop-color="#9bb8d1"/>
    </linearGradient>
    <clipPath id="portrait-frame"><rect x="560" y="20" width="292" height="244" rx="10"/></clipPath>
  </defs>
  <style>
    @media (prefers-reduced-motion: no-preference) {
      .portrait text { animation: appear 350ms ease-out both; }
    }
    @keyframes appear { from { opacity: 0; } to { opacity: 1; } }
  </style>
  <rect width="880" height="284" rx="16" fill="url(#background)"/>
  <path d="M44 52h36" stroke="#70f0d0" stroke-width="3" stroke-linecap="round"/>
  <text x="44" y="76" fill="#8cedd7" font-family="monospace" font-size="15" letter-spacing="2">SOFTWARE ENGINEER</text>
  <text x="42" y="143" fill="#f2f7fb" font-family="system-ui, sans-serif" font-size="52" font-weight="700">Nguyen Van Minh</text>
  <text x="44" y="182" fill="#b8c9d8" font-family="monospace" font-size="18">code | build | ship</text>
  <text x="44" y="235" fill="#8cedd7" font-family="monospace" font-size="16">nvminh162.id.vn &#8599;</text>
  <rect x="560" y="20" width="292" height="244" rx="10" fill="#101e28" stroke="#305460"/>
  <g class="portrait" clip-path="url(#portrait-frame)" fill="url(#portrait)" font-family="Consolas, 'DejaVu Sans Mono', monospace" font-size="4.8">
${portrait}
  </g>
</svg>
`;

await writeFile(new URL('profile.svg', import.meta.url), banner, 'utf8');
