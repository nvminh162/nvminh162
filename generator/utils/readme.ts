import imageConfig from '#data/image-config.json';
import type { ImagePiece } from '#types';
import { PDFiumLibrary, type PDFiumDocument } from '@hyzyla/pdfium';
import { hash } from 'hasha';
import zip from 'just-zip-it';
import fs from 'node:fs';
import { outdent } from 'outdent';
import path from 'pathe';
import sharp from 'sharp';
import { monorepoDirpath } from './paths.ts';
// @ts-expect-error: bad typings
import { convert2img } from 'mdimg';
import { readmeHeader, readmeFooter } from './readmeContent.ts';

const pagesUrl = 'https://nvminh162.github.io/nvminh162/generator/';

export async function generateReadmeMarkdownFile({
	imageWidth,
	darkModeImagePieces,
	lightModeImagePieces,
	imageOverrides,
}: {
	imageWidth: number;
	darkModeImagePieces: ImagePiece[];
	lightModeImagePieces: ImagePiece[];
	imageOverrides: Record<string, { light: string; dark: string }>;
}) {
	// We use GitHub pages to host our static images since it seems like that's more
	// reliable compared to using `raw.githubusercontent.com` URLs.
	const getImagePieceSrc = ({ filepath, imgSrc }: ImagePiece, theme: 'light' | 'dark') => {
		const override = imgSrc && imageOverrides[imgSrc]?.[theme];
		const filename = override ? path.basename(override) : imgSrc ?? path.basename(filepath);
		if (imgSrc === '${CV_PDF_SRC}') return `./generator/generated/${filename}`;
		return `${pagesUrl}generated/${filename}`;
	};

	const getImgWidth = (width: number) => `${(width / imageWidth) * 100}%`;
	const { cvUrl } = imageConfig;

	const readme = readmeHeader + zip(lightModeImagePieces, darkModeImagePieces).map(
		([lightModeImagePiece, darkModeImagePiece]) => {
			const { href } = lightModeImagePiece;
			const imgWidth = getImgWidth(lightModeImagePiece.width);
			const lightModeImgSrc = getImagePieceSrc(lightModeImagePiece, 'light');
			const darkModeImgSrc = getImagePieceSrc(darkModeImagePiece, 'dark');
			const alt = href === '${CV_PDF_URL}' ? ' alt="View full CV (PDF)"' : '';

			const pictureHtml = outdent`
				<picture><source media="(prefers-color-scheme: light)" srcset="${lightModeImgSrc}"><source media="(prefers-color-scheme: dark)" srcset="${darkModeImgSrc}"><img src="${lightModeImgSrc}" width="${imgWidth}"${alt} /></picture>
			`;

			const markdown = href === null ?
				pictureHtml :
				`<a href="${href.replace('${CV_PDF_URL}', cvUrl)}">${pictureHtml}</a>`;

			return markdown;
		},
	).join('') + readmeFooter;

	await fs.promises.writeFile(
		path.join(monorepoDirpath, '../readme.markdown'),
		readme,
	);
}

export async function convertCvPdfToImages({ width, height }: Pick<ImagePiece, 'width' | 'height'>) {
	const response = await fetch(imageConfig.cvSource, { signal: AbortSignal.timeout(15000) });
	if (!response.ok) throw new Error(`CV download failed (HTTP ${response.status})`);
	const pdf = Buffer.from(await response.arrayBuffer());
	if (pdf.toString('ascii', 0, 5) !== '%PDF-') throw new Error('Invalid CV PDF');
	const library = await PDFiumLibrary.init();
	let document: PDFiumDocument | undefined;
	try {
		document = await library.loadDocument(pdf);
		const { data, width: pageWidth, height: pageHeight } = await document.getPage(0).render({ scale: 2 });
		const image = sharp(Buffer.from(data), { raw: { width: pageWidth, height: pageHeight, channels: 4 } });
		// Render at 2× the Figma frame size so small CV text stays sharp.
		const [light, dark] = await Promise.all((['light', 'dark'] as const).map(async (theme) => {
			const background = theme === 'light' ? '#ffffff' : '#0c1117';
			const border = theme === 'light' ? '#000000' : '#eeeeee';
			const buffer = await image.clone()
				.resize((width - 2) * 2, (height - 2) * 2, { fit: 'contain', background })
				.extend({ top: 2, bottom: 2, left: 2, right: 2, background: border })
				.png()
				.toBuffer();
			const filepath = path.join(monorepoDirpath, 'generated', `cv-${theme}.png`);
			await fs.promises.writeFile(filepath, buffer);
			return filepath;
		}));
		return { light, dark };
	} finally {
		document?.destroy();
		library.destroy();
	}
}

export async function convertReadmeMdToImage({
	imageWidth,
	imageHeight,
	theme,
}: {
	imageWidth: number;
	imageHeight: number;
	theme: 'light' | 'dark';
}) {
	const img = await convert2img({
		mdFile: path.join(monorepoDirpath, '../README.md'),
		encoding: 'blob',
		width: imageWidth,
		height: imageHeight,
		cssTemplate: theme === 'light' ? 'github' : 'githubdark',
	});

	const imgHash = await hash(img.data);
	const image = sharp(img.data);
	const { width, height } = await image.metadata();
	if (!width || !height) {
		throw new Error('Could not get image dimensions');
	}

	const readmeMdImageFilepath = path.join(
		monorepoDirpath,
		`generated/readme-${theme}.${imgHash}.png`,
	);

	await image
		.resize(369, 230)
		.extract({
			left: 1,
			top: 1,
			width: 369 - 2,
			height: 230 - 2,
		})
		.extend({
			top: 1,
			bottom: 1,
			left: 1,
			right: 1,
			background: theme === 'light' ? '#000000' : '#EEEEEE',
		}).toFile(readmeMdImageFilepath);

	return readmeMdImageFilepath;
}
