// main.ts — entrypoint for the news-image-20261128 bounty.
//
// The front page is rendered ahead of time by draw.py (Python + Pillow)
// and committed next to this file as entry.png. The grading runtime is
// plain Node with no Python in it, so this script's whole job is to copy
// that finished image into the directory the grader names.
//
// Usage:
//   MAKEFUN_OUTPUT_DIR=/some/dir node main.ts
// When MAKEFUN_OUTPUT_DIR is unset, /output is used.
"use strict";

const fs = require("fs");
const path = require("path");

const LIMIT = 1048576; // 1 MiB, the bounty image size cap
const SOURCE_NAME = "entry.png";

function fail(message) {
  process.stderr.write("news-image-20261128: " + message + "\n");
  process.exit(1);
}

function main() {
  const here = __dirname;
  const source = path.join(here, SOURCE_NAME);
  const outDir = process.env.MAKEFUN_OUTPUT_DIR || "/output";
  const target = path.join(outDir, SOURCE_NAME);

  let stat;
  try {
    stat = fs.statSync(source);
  } catch (err) {
    fail("source image is missing: " + source);
  }
  if (!stat.isFile()) {
    fail("source is not a file: " + source);
  }
  if (stat.size > LIMIT) {
    fail("source image is " + stat.size + " bytes, over the " + LIMIT +
      " byte limit");
  }

  try {
    fs.mkdirSync(outDir, { recursive: true });
  } catch (err) {
    fail("could not create output directory " + outDir + ": " + err.message);
  }

  try {
    fs.copyFileSync(source, target);
  } catch (err) {
    fail("could not copy " + source + " to " + target + ": " + err.message);
  }

  const done = fs.statSync(target);
  if (done.size !== stat.size) {
    fail("copied file size mismatch: " + done.size + " vs " + stat.size);
  }
  process.stdout.write("news-image-20261128: wrote " + target +
    " (" + done.size + " bytes)\n");
}

main();

// Notes for the reader:
// - The image is deterministic: draw.py uses no randomness, no clock and
//   no network, so re-running it reproduces entry.png byte for byte.
// - Fonts are vendored in fonts/ next to draw.py; the PNG itself carries
//   no font dependency at run time.
