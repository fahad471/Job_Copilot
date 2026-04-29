const fs = require("fs");
const path = require("path");

const root = __dirname;
const dist = path.join(root, "dist");
const distSrc = path.join(dist, "src");

fs.mkdirSync(distSrc, { recursive: true });

fs.copyFileSync(
  path.join(root, "manifest.json"),
  path.join(dist, "manifest.json")
);

fs.copyFileSync(
  path.join(root, "src", "background.js"),
  path.join(distSrc, "background.js")
);

fs.copyFileSync(
  path.join(root, "src", "content.js"),
  path.join(distSrc, "content.js")
);

console.log("Copied extension files.");