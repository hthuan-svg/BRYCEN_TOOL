'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');

const staticPath = path.join(__dirname, '..', 'static');
const appSource = fs.readFileSync(path.join(staticPath, 'app.js'), 'utf8');
const editorSource = fs.readFileSync(path.join(staticPath, 'editor.js'), 'utf8');

test('shares the complete rotation result across orthographic subviews', () => {
  assert.match(editorSource, /rotationStart:o\.rotation\.slice\(\)/);
  assert.match(editorSource, /previewRotation\(d\.rotationStart,d\.o\.rotation\.slice\(\)\)/);
  assert.match(editorSource, /previewRotation\(from,to\).*detail:\{from:from\.slice\(\),to:to\.slice\(\)\}/);
  assert.match(appSource, /event=>previewSubviewRotation\(event\.detail\?\.from,event\.detail\?\.to\)/);
  assert.match(appSource, /subbox\.quaternion\.copy\(base\.quaternion\)\.invert\(\)\.multiply\(target\.quaternion\)/);
  assert.match(appSource, /s\.r\.render\(subworld,s\.c\)/);
});
