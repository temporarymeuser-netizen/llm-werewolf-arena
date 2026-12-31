// Run from the repository root with @resvg/resvg-js installed under dist/cover.
const fs = require('node:fs');
const {Resvg} = require('../dist/cover/node_modules/@resvg/resvg-js');
function fragment(name) {
  return fs.readFileSync('site/' + name + '.svg', 'utf8')
    .replace(/^<svg[^>]*>/, '').replace(/<\/svg>\s*$/, '');
}
const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="640">
<rect width="1280" height="640" fill="#faf9f2"/>
<g transform="translate(255 0) scale(1.164)">${fragment('ridge')}</g>
<linearGradient id="fade"><stop offset="0.52" stop-color="#faf9f2"/><stop offset="1" stop-color="#faf9f2" stop-opacity="0"/></linearGradient>
<rect width="745" height="640" fill="url(#fade)"/>
<g transform="translate(71 76) scale(1.08)">${fragment('mark')}</g>
<g font-family="Arial" fill="#102f2d">
<text x="140" y="111" font-size="21" letter-spacing="3.5" font-weight="bold">OPEN SOURCE  /  PYTHON</text>
<g font-weight="bold" letter-spacing="-5" font-size="104">
<text x="66" y="262">LLM Werewolf</text>
<text x="66" y="366" fill="#11695a">Arena</text>
</g>
<g font-size="34" fill="#31544e">
<text x="73" y="447">A multi-agent benchmark for</text>
<text x="73" y="491">reasoning, bluffing and teamwork.</text>
</g>
<circle cx="84" cy="561" r="8" fill="#188573"/>
<text x="105" y="569" font-size="24" font-weight="bold" fill="#126054">Interactive demo · No API key</text>
</g></svg>`;
const png = new Resvg(svg, {font:{loadSystemFonts:true}}).render().asPng();
if (png.length >= 1000000) throw Error("Card exceeds the upload limit");
fs.writeFileSync('site/social.png', png);
