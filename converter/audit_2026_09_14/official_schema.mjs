// Validate EVERY bank with the exact precompiled AJV validators used by Yomitan.
// No modified schema, sampling, downloaded dependencies, or package writes.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import * as validators from '../../yomitan-ext/lib/validate-schemas.js';
import {ZipReader, Uint8ArrayReader, TextWriter, configure} from '../../yomitan-ext/lib/zip.js';
const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, '../..');
configure({useWebWorkers: false});
const sha = b => crypto.createHash('sha256').update(b).digest('hex');
const mapping = [
  [/^index\.json$/, 'dictionaryIndex'],
  [/^term_bank_\d+\.json$/, 'dictionaryTermBankV3'],
  [/^term_meta_bank_\d+\.json$/, 'dictionaryTermMetaBankV3'],
  [/^tag_bank_\d+\.json$/, 'dictionaryTagBankV3'],
];
for (const [, name] of mapping) if (typeof validators[name] !== 'function') throw new Error(`Missing validator ${name}`);

// LDOCE release requirements, in addition to the schema of each individual file.
function checkCoverage(rec) {
  if (!rec.files.some(f => f.file === 'index.json')) rec.failures.push({missing: 'index.json'});
  for (const bank of rec.files.filter(f => f.file.startsWith('term_meta_bank_'))) {
    rec.failures.push({unexpected: bank.file});
  }
  for (const prefix of ['term_bank', 'tag_bank']) {
    const banks = rec.files.filter(f => f.file.startsWith(prefix + '_'));
    const names = new Set(banks.map(f => f.file));
    for (let i = 1; i <= Math.max(1, banks.length); i++) {
      const expected = `${prefix}_${i}.json`;
      if (!names.has(expected)) rec.failures.push({missing: expected});
    }
    for (const bank of banks) {
      if (bank.rows === 0) rec.failures.push({empty: bank.file});
    }
  }
}
// Positive + negative controls ensure that the real validator is being invoked.
const sample = [['probe', '', '', '', 10, [{type: 'structured-content', content: {tag: 'span', content: 'word'}}], 0, '']];
if (!validators.dictionaryTermBankV3(sample)) throw new Error('Positive control rejected');
const bad = structuredClone(sample); bad[0][5][0].content.style = {display: 'none'};
if (validators.dictionaryTermBankV3(bad)) throw new Error('Illegal style negative control accepted');
const wrongSequence = structuredClone(sample); wrongSequence[0][6] = '0';
if (validators.dictionaryTermBankV3(wrongSequence)) throw new Error('Sequence type negative control accepted');
const result = {yomitan_version: JSON.parse(fs.readFileSync(path.join(root, 'yomitan-ext/manifest.json'), 'utf8')).version,
  validator_sha256: sha(fs.readFileSync(path.join(root, 'yomitan-ext/lib/validate-schemas.js'))),
  controls: {valid: true, illegal_style_rejected: true, wrong_sequence_type_rejected: true}, packages: []};
const args = process.argv.slice(2);
// One report per PACKAGE (keyed by content hash), not one shared file: the
// default name was overwritten on every invocation, so a four-package run left
// only the last package's report on disk (PR #10 review round).
let outputPath = null;
if (args[0] === '--output') {
  if (args.length < 3) throw new Error('--output needs a filename and package paths');
  outputPath = path.resolve(args[1]); args.splice(0, 2);
}
if (outputPath && !outputPath.startsWith(path.join(here, 'results') + path.sep))
  throw new Error('Schema results must stay under audit results/');
const packages = args;
if (packages.length === 0) throw new Error('Provide explicit package paths');
for (const packageName of packages) {
  const started = performance.now(); const filename = path.resolve(packageName);
  const bytes = fs.readFileSync(filename);
  const rec = {path: filename, sha256: sha(bytes), bytes: bytes.length, files: [], failures: []};
  const reader = new ZipReader(new Uint8ArrayReader(new Uint8Array(bytes)));
  try {
    const entries = await reader.getEntries();
    if (new Set(entries.map(e => e.filename)).size !== entries.length) rec.failures.push({duplicate_zip_members: true});
    for (const entry of entries) {
      const matched = mapping.find(([pattern]) => pattern.test(entry.filename));
      if (!matched) {
        if (entry.filename.endsWith('.json')) rec.failures.push({unexpected_json: entry.filename});
        continue;
      }
      const [ , name] = matched; const validator = validators[name];
      const text = await entry.getData(new TextWriter(), {checkSignature: true});
      const data = JSON.parse(text); const ok = validator(data);
      if (name === 'dictionaryIndex' && data?.format !== 3) rec.failures.push({expected_format: 3});
      rec.files.push({file: entry.filename, validator: name, rows: Array.isArray(data) ? data.length : null, ok});
      if (!ok) rec.failures.push({file: entry.filename, errors: structuredClone(validator.errors)});
      console.log(path.basename(filename), entry.filename, Array.isArray(data) ? data.length : 1, ok ? 'PASS' : 'FAIL');
    }
  } finally { await reader.close(); }
  checkCoverage(rec);
  if (rec.failures.length) console.error(filename, JSON.stringify(rec.failures).slice(0, 1500));
  rec.seconds = +(performance.now() - started).toFixed(1) / 1000;
  result.packages.push(rec);
  // per-package report: <name>_<sha8>.json, so four packages leave four files
  const outPath = outputPath ?? path.join(here, 'results',
    `official_schema_${path.basename(filename, '.zip')}_${rec.sha256.slice(0, 8)}.json`);
  fs.mkdirSync(path.dirname(outPath), {recursive: true});
  const report = outputPath ? result : {...result, packages: [rec]};
  fs.writeFileSync(outPath, JSON.stringify(report, null, 2) + '\n');
  console.log('schema report:', path.basename(outPath));
}
console.log('Schema failures:', result.packages.reduce((n, p) => n + p.failures.length, 0));
if (result.packages.some(p => p.failures.length)) process.exitCode = 1;
