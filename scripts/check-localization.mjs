import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';

const source = readFileSync('src/app/i18n.service.ts', 'utf8');
const [interfaceText, adminText = ''] = source.split('const adminTranslations:');
const dictionaries = [interfaceText, adminText.split('@Injectable')[0]];
const languages = ['ru', 'kz', 'en'];

function keysFor(block, language) {
  const start = block.indexOf(`  ${language}: {`);
  if (start < 0) throw new Error(`Missing ${language} dictionary`);
  const contents = block.slice(start + language.length + 5).split('\n  }')[0];
  return new Set([...contents.matchAll(/^\s*'([^']+)':/gm)].map((match) => match[1]));
}

const keys = Object.fromEntries(languages.map((language) => [
  language,
  new Set(dictionaries.flatMap((block) => [...keysFor(block, language)]))
]));
const problems = [];

for (const language of languages.slice(1)) {
  for (const key of keys.ru) {
    if (!keys[language].has(key)) problems.push(`Missing ${language}: ${key}`);
  }
  for (const key of keys[language]) {
    if (!keys.ru.has(key)) problems.push(`Missing ru: ${key}`);
  }
}

function filesIn(directory) {
  return readdirSync(directory, { withFileTypes: true }).flatMap((item) => {
    const path = join(directory, item.name);
    return item.isDirectory() ? filesIn(path) : /\.(ts|html)$/.test(path) ? [path] : [];
  });
}

for (const file of filesIn('src/app')) {
  const contents = readFileSync(file, 'utf8');
  for (const match of contents.matchAll(/i18n\.t\(\s*'([^']+)'/g)) {
    if (!match[1].endsWith('.') && !keys.ru.has(match[1])) {
      problems.push(`Undefined key in ${file}: ${match[1]}`);
    }
  }
}

if (problems.length) {
  console.error(problems.join('\n'));
  process.exitCode = 1;
} else {
  console.log(`Localization keys complete: ${keys.ru.size} keys in ru, kz and en.`);
}
