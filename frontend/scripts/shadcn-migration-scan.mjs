import fs from 'node:fs';
import path from 'node:path';

const root = process.cwd();
const frontendSrc = path.join(root, 'src');
const repoRoot = path.resolve(root, '..');
const outputPath = path.join(repoRoot, 'docs', 'SHADCN_MIGRATION.md');

const componentPatterns = [
  'btn', 'card', 'alert', 'badge', 'menu', 'dropdown', 'modal', 'drawer',
  'join', 'fieldset', 'input', 'select', 'textarea', 'checkbox', 'radio',
  'toggle', 'table', 'tabs', 'tab', 'stats?', 'loading', 'skeleton', 'avatar',
  'progress', 'swap', 'chat', 'steps?', 'validator', 'toast', 'tooltip',
  'navbar', 'divider', 'kbd', 'countdown', 'diff', 'mockup', 'rating', 'carousel',
];
const componentRe = new RegExp(
  `(?<![\\w/-])(?:${componentPatterns.join('|')})(?:-[\\w\\[\\]/.%-]+)?(?![\\w/-])`,
  'g',
);
const legacyPrefixedRe = /(?<![\w/-])(?:badge-(?:xs|sm|md|lg|neutral|primary|secondary|accent|info|success|warning|error|ghost|outline|soft)|btn-(?:xs|sm|md|lg|primary|secondary|accent|neutral|ghost|link|outline|info|success|warning|error)|input-(?:xs|sm|md|lg)|select-(?:xs|sm|md|lg)|textarea-(?:xs|sm|md|lg)|menu-(?:xs|sm|md|lg)|card-(?:body|title|actions)|loading-(?:xs|sm|md|lg|spinner|dots|ring|ball|bars|infinity)|modal-(?:box|action|backdrop)|drawer-(?:toggle|side|content|overlay)|dropdown-(?:content|trigger)|join-(?:item|vertical|horizontal)|tabs-(?:boxed|lifted|bordered)|tab-(?:active|disabled)|swap-(?:on|off)|chat-(?:start|end|bubble|header|footer|image)|stat(?:s|-title|-value|-desc|-figure|-actions)?|steps-(?:vertical|horizontal)|tooltip(?:-(?:top|right|bottom|left))?)(?![\w/-])/g;
const legacyCssVarRe = /--(?:color-base-(?:100|200|300|content)|color-(?:primary|secondary|accent|neutral|info|success|warning|error)-content|radius-(?:box|field|selector))(?![\w-])/g;

const colorRe = /(?<![\w/-])(?:bg|text|border|ring|outline|fill|stroke|divide|placeholder|caret|accent|decoration|shadow|from|via|to)-(?:base-(?:100|200|300|content)|primary-content|secondary-content|accent-content|neutral-content|info-content|success-content|warning-content|error(?:-content)?)(?:\/[\w\[\].%-]+)?(?![\w/-])/g;

function walk(dir, extension, files = []) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) walk(full, extension, files);
    else if (entry.name.endsWith(extension)) files.push(full);
  }
  return files;
}

function classLikeText(text) {
  // Inspect class attributes, class expressions, and class directives only.
  // Plain element names and unrelated attributes such as role="alert" are not
  // class usage. This is a heuristic: deeply nested class expressions are
  // still reviewed manually when a file remains flagged.
  const chunks = [];
  for (const match of text.matchAll(/\bclass\s*=\s*(["'`])([\s\S]*?)\1/g)) {
    chunks.push(match[2]);
  }
  for (const match of text.matchAll(/\bclass\s*=\s*\{([\s\S]*?)\}/g)) {
    // Expressions contain identifiers such as `badge` or `loading`; only
    // string literals in those expressions are class candidates. Template
    // literal interpolation is stripped before scanning the static text.
    for (const literal of match[1].matchAll(/(["'`])([\s\S]*?)\1/g)) {
      chunks.push(literal[2].replace(/\$\{[\s\S]*?\}/g, ' '));
    }
  }
  for (const match of text.matchAll(/\bclass:([A-Za-z0-9_-]+)\s*=/g)) {
    chunks.push(match[1]);
  }
  return chunks.join('\n');
}

const falsePositives = new Set([
  'select-none',
  'select-all',
  'select-text',
  'select-auto',
]);


function stringLiteralText(text) {
  const chunks = [];
  const withoutDataSlots = text.replace(
    /data-slot=(["'`])(?:\\.|(?!\1)[\s\S])*\1/g,
    'data-slot=$1$1',
  );
  for (const match of withoutDataSlots.matchAll(/(["'`])((?:\\.|(?!\1)[\s\S])*)\1/g)) {
    chunks.push(match[2]);
  }
  return chunks.join('\n');
}

function uniqueLiteralMatches(text, regex) {
  return [...new Set([...stringLiteralText(text).matchAll(regex)].map((match) => match[0]))]
    .filter((match) => !falsePositives.has(match))
    .sort();
}

function uniqueCssVarMatches(text) {
  return [...new Set([...text.matchAll(legacyCssVarRe)].map((match) => match[0]))].sort();
}

function uniqueMatches(text, regex) {
  return [...new Set([...classLikeText(text).matchAll(regex)].map((match) => match[0]))]
    .filter((match) => !falsePositives.has(match))
    .sort();
}

const rows = [];
const generatedUi = (relative) =>
  relative.startsWith('lib/components/ui/') &&
  ![
    'lib/components/ui/date-picker.svelte',
    'lib/components/ui/date-time-picker.svelte',
    'lib/components/ui/select/native-select.svelte',
  ].includes(relative) &&
  !relative.startsWith('lib/components/ui/stat/');

for (const file of walk(frontendSrc, '.svelte').sort()) {
  const relative = path.relative(frontendSrc, file).replaceAll(path.sep, '/');
  const text = fs.readFileSync(file, 'utf8');
  const componentHits = generatedUi(relative)
    ? []
    : [...new Set([...uniqueMatches(text, componentRe), ...uniqueLiteralMatches(text, legacyPrefixedRe)])].sort();
  const colorHits = generatedUi(relative)
    ? []
    : [...new Set([...uniqueMatches(text, colorRe), ...uniqueCssVarMatches(text)])].sort();
  rows.push({
    file: `src/${relative}`,
    componentHits,
    colorHits,
    clean: componentHits.length === 0 && colorHits.length === 0,
  });
}

const packageText = fs.readFileSync(path.join(root, 'package.json'), 'utf8');
const cssText = fs.readFileSync(path.join(root, 'src', 'app.css'), 'utf8');
const appHtmlText = fs.readFileSync(path.join(root, 'src', 'app.html'), 'utf8');
const foundation = [
  {
    item: 'package.json',
    clean: !packageText.includes('daisyui'),
    notes: packageText.includes('daisyui') ? 'daisyui dependency present' : 'DaisyUI dependency removed',
  },
  {
    item: 'src/app.css',
    clean: !cssText.includes('daisyui') && !colorRe.test(cssText),
    notes: cssText.includes('daisyui') ? 'DaisyUI plugin/theme present' : 'DaisyUI plugin removed',
  },
  {
    item: 'src/app.html',
    clean: !appHtmlText.includes('data-theme'),
    notes: appHtmlText.includes('data-theme') ? 'DaisyUI theme bootstrapping present' : 'Theme bootstrapping uses shadcn tokens',
  },
];

function groupFor(file) {
  if (file.startsWith('src/lib/components/ui/')) return 'shadcn UI primitives';
  if (file.startsWith('src/lib/components/icons/')) return 'Icons';
  if (file.startsWith('src/lib/components/')) return 'Shared components';
  if (file.startsWith('src/routes/')) return 'Routes and route-local components';
  return 'Other';
}

const groups = new Map();
for (const row of rows) {
  const group = groupFor(row.file);
  if (!groups.has(group)) groups.set(group, []);
  groups.get(group).push(row);
}

const dirty = rows.filter((row) => !row.clean);
const now = '2026-12-15';
const lines = [
  '---',
  `date_created: 2026-12-15`,
  `date_modified: ${now}`,
  'title: shadcn-svelte Migration Tracker',
  'description: File-level tracker for replacing DaisyUI classes and theme tokens with shadcn-svelte components',
  '---',
  '',
  '# shadcn-svelte Migration Tracker',
  '',
  'Generated by `cd frontend && node scripts/shadcn-migration-scan.mjs`. Checked items currently have no detected DaisyUI component classes, DaisyUI semantic color utilities, or DaisyUI theme variables; unchecked items still need migration or manual review.',
  '',
  '## Summary',
  '',
  `- Svelte files scanned: ${rows.length}`,
  `- Clean / no detected DaisyUI usage: ${rows.length - dirty.length}`,
  `- Still requiring migration or review: ${dirty.length}`,
  `- Foundation clean: ${foundation.every((item) => item.clean) ? 'yes' : 'no'}`,
  '',
  '## Foundation',
  '',
  '| Done | Item | Notes |',
  '| --- | --- | --- |',
];
for (const item of foundation) {
  lines.push(`| ${item.clean ? 'x' : ' '} | \`${item.item}\` | ${item.notes} |`);
}
lines.push('');

for (const [group, groupRows] of groups) {
  lines.push(`## ${group}`, '', '| Done | File | Remaining detected tokens |', '| --- | --- | --- |');
  for (const row of groupRows) {
    const hits = [...row.componentHits, ...row.colorHits].join(', ').replaceAll('|', '\\|');
    lines.push(`| ${row.clean ? 'x' : ' '} | \`${row.file}\` | ${hits || 'None detected'} |`);
  }
  lines.push('');
}

fs.writeFileSync(outputPath, `${lines.join('\n')}\n`);
console.log(`wrote ${path.relative(repoRoot, outputPath)}: ${dirty.length}/${rows.length} files need migration or review`);
