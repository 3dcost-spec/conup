#!/usr/bin/env node
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const sharp = require("sharp");

const [outputPath, ...inputPaths] = process.argv.slice(2);
if (!outputPath || inputPaths.length === 0) {
  throw new Error("Usage: make_contact_sheet.mjs OUTPUT.png INPUT1.png [INPUT2.png ...]");
}

const tileWidth = 900;
const tileHeight = 650;
const columns = Math.min(3, inputPaths.length);
const rows = Math.ceil(inputPaths.length / columns);
const canvas = sharp({
  create: {
    width: tileWidth * columns,
    height: tileHeight * rows,
    channels: 4,
    background: "#FFFFFF",
  },
});
const composites = await Promise.all(
  inputPaths.map(async (path, index) => ({
    input: await sharp(path)
      .resize(tileWidth, tileHeight, { fit: "contain", background: "#FFFFFF" })
      .png()
      .toBuffer(),
    left: (index % columns) * tileWidth,
    top: Math.floor(index / columns) * tileHeight,
  })),
);
await canvas.composite(composites).png().toFile(outputPath);
