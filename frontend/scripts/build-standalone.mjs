import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import esbuild from 'esbuild';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const frontendDir = path.resolve(__dirname, '..');
const outHtmlPath = path.resolve(frontendDir, '..', '..', 'castguard-standalone.html');
const tmpOutDir = path.join(frontendDir, '.standalone-tmp');

fs.mkdirSync(tmpOutDir, { recursive: true });

try {
  await esbuild.build({
    entryPoints: [path.join(frontendDir, 'src', 'standalone-main.tsx')],
    bundle: true,
    minify: true,
    format: 'iife',
    platform: 'browser',
    target: ['es2020'],
    jsx: 'automatic',
    outfile: path.join(tmpOutDir, 'bundle.js'),
    define: {
      'process.env.NODE_ENV': '"production"',
    },
    loader: {
      '.png': 'dataurl',
      '.svg': 'dataurl',
      '.jpg': 'dataurl',
      '.gif': 'dataurl',
    },
  });

  const jsCode = fs.readFileSync(path.join(tmpOutDir, 'bundle.js'), 'utf8');
  const cssCode = fs.existsSync(path.join(tmpOutDir, 'bundle.css'))
    ? fs.readFileSync(path.join(tmpOutDir, 'bundle.css'), 'utf8')
    : '';

  const safeJs = jsCode.replace(/<\/script>/gi, '<\\/script>');
  const safeCss = cssCode.replace(/<\/style>/gi, '<\\/style>');

  const html = `<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>CASTGUARD — Independent Standalone Console</title>
    <style>${safeCss}</style>
  </head>
  <body>
    <div id="root"></div>
    <script>${safeJs}</script>
  </body>
</html>
`;

  fs.writeFileSync(outHtmlPath, html, 'utf8');
  const stats = fs.statSync(outHtmlPath);
  console.log(`Generated independent standalone HTML: ${outHtmlPath} (${(stats.size / 1024).toFixed(1)} KB)`);
} finally {
  fs.rmSync(tmpOutDir, { recursive: true, force: true });
}
