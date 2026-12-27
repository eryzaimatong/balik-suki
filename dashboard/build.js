// Builds the single-file dashboard: inlines the engine into the page.  Usage: node dashboard/build.js
const fs = require("fs"), path = require("path");
const dir = __dirname;
const page = fs.readFileSync(path.join(dir, "src/app.html"), "utf8");
const engine = fs.readFileSync(path.join(dir, "src/engine.js"), "utf8");
if (!page.includes("/*ENGINE*/")) throw new Error("placeholder missing");
const out = page.replace("/*ENGINE*/", () => engine);
fs.writeFileSync(path.join(dir, "BALIK-SUKI_Dashboard.html"), out);
console.log("Built BALIK-SUKI_Dashboard.html", (out.length / 1024).toFixed(0), "KB");
