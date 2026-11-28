// Puts the iPhone bridge in front of app.js in the bundled index.html.
const fs = require("fs"), f = __dirname + "/www/index.html";
let h = fs.readFileSync(f, "utf8");
if (!h.includes("native-ios.js")) h = h.replace('<script src="/pq.js"></script>', '<script src="/native-ios.js"></script>\n  <script src="/pq.js"></script>');
fs.writeFileSync(f, h);
