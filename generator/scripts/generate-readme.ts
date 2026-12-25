#!/usr/bin/env tsx

import assert from 'node:assert/strict';
import fs from 'node:fs';
import ora from 'ora';
import path from 'pathe';
import sharp from 'sharp';
import { generateImagePieces } from '../utils/image.ts';
import { monorepoDirpath } from '../utils/paths.ts';
import {
	convertCvPdfToImages,
	convertReadmeMdToImage,
	generateReadmeMarkdownFile,
} from '../utils/readme.ts';

const lightModeImageFilepath = path.join(
	monorepoDirpath,
	'data/figma-exports/README (Light Mode).png',
);
const darkModeImageFilepath = path.join(
	monorepoDirpath,
	'data/figma-exports/README (Dark Mode).png',
);

const image = sharp(lightModeImageFilepath);
const { width: imageWidth, height: imageHeight } = await image.metadata();

if (!imageWidth || !imageHeight) {
	throw new Error('Could not get image dimensions');
}

const spinner = ora('Generating README images...').start();

await fs.promises.mkdir(path.join(monorepoDirpath, 'generated'), { recursive: true });

const [lightModeImagePieces, darkModeImagePieces] = await Promise.all([
	generateImagePieces({ imageFilepath: lightModeImageFilepath }),
	generateImagePieces({ imageFilepath: darkModeImageFilepath }),
]);

const cvImageSrc = '${CV_PDF_SRC}';
const [lightCvFrame, darkCvFrame] = [lightModeImagePieces, darkModeImagePieces].map(
	(pieces) => pieces.find(({ imgSrc }) => imgSrc === cvImageSrc),
);
assert(lightCvFrame && darkCvFrame, 'About me needs a frame in both themes');
assert(
	lightCvFrame.width === darkCvFrame.width && lightCvFrame.height === darkCvFrame.height,
	'About me frames must have the same size in both themes',
);
const cvImages = await convertCvPdfToImages(lightCvFrame);
if (process.argv.includes('--cv-only')) {
	spinner.succeed('CV previews generated!');
	process.exit(0);
}

const [lightModeReadmeMdImageFilepath, darkModeReadmeMdImageFilepath] = await Promise.all([
	convertReadmeMdToImage({ imageWidth, imageHeight, theme: 'light' }),
	convertReadmeMdToImage({ imageWidth, imageHeight, theme: 'dark' }),
]);

spinner.text = 'Generating README...';

await generateReadmeMarkdownFile({
	lightModeImagePieces,
	darkModeImagePieces,
	imageWidth,
	imageOverrides: {
		'${README_MD_SRC}': {
			light: lightModeReadmeMdImageFilepath,
			dark: darkModeReadmeMdImageFilepath,
		},
		[cvImageSrc]: cvImages,
	},
});

spinner.succeed('README generated!');
