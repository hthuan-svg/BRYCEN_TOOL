'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');

const editorPath = path.resolve(__dirname, '..', 'static', 'editor.js');
const editorSource = fs.readFileSync(editorPath, 'utf8');
const rangeStart = editorSource.indexOf('async function deleteRange()');
const wholeStart = editorSource.indexOf('async function deleteWholeTrack()', rangeStart);
const nextSection = editorSource.indexOf('// [PHASE:P6] Let operators choose full-track', wholeStart);
assert.ok(rangeStart >= 0 && wholeStart > rangeStart && nextSection > wholeStart);

const rangeHandler = editorSource.slice(rangeStart, wholeStart);
const wholeHandler = editorSource.slice(wholeStart, nextSection);

test('range deletion remains limited to the selected frame interval', () => {
  assert.match(rangeHandler, /const rng = bulkRangeValues\(\)/);
  assert.match(rangeHandler, /trackAction\('delete', \{start:rng\.start, end:rng\.end\}/);
});

test('whole-track deletion ignores range fields and deletes every tagged frame', () => {
  assert.doesNotMatch(wholeHandler, /bulkRangeValues|rng\./);
  assert.match(wholeHandler, /const n = t\.frames\?\.length \|\| 0/);
  assert.match(wholeHandler, /Xóa toàn bộ ID \$\{t\.label\} \(\$\{t\.class\}\) ở tất cả \$\{n\} frame\?/);
  assert.match(wholeHandler, /trackAction\('delete', \{\}, `Đã xóa toàn bộ ID/);
  assert.match(editorSource, /wholeDelete\.title = 'Xóa ID đã chọn ở tất cả frame trong scene hiện tại'/);
});
