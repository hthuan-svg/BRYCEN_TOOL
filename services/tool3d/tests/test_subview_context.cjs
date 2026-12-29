'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const ReviewUtils = require('../static/review-utils.js');
const appSource = fs.readFileSync(path.join(__dirname, '..', 'static', 'app.js'), 'utf8');

function makePositionAttribute(values) {
  const positions = new Float32Array(values);
  return {
    count: positions.length / 3,
    getX: index => positions[index * 3],
    getY: index => positions[index * 3 + 1],
    getZ: index => positions[index * 3 + 2],
  };
}

test('overhead keeps the full cloud while side and rear use box-aligned cross-sections', () => {
  const points = makePositionAttribute([
    0, 0, 0,
    15, 0, 0,
    0, 0, 15,
    0, 1.31, 0,
    2.31, 0, 0,
    0, 0, 1.31,
  ]);
  const identity = [
    1, 0, 0, 0,
    0, 1, 0, 0,
    0, 0, 1, 0,
    0, 0, 0, 1,
  ];
  const [top, side, rear] = ReviewUtils.subviewProjectionSlices(points, identity, [4, 2, 2], 0.3);

  assert.deepEqual(Array.from(top.indices), [0, 1, 2, 3, 4, 5]);
  assert.deepEqual(Array.from(side.indices), [0, 1, 2, 4, 5]);
  assert.deepEqual(Array.from(rear.indices), [0, 2, 3, 5]);
});

test('keeps the default camera fitted to the selected box independently of point-cloud extent', () => {
  const resizeSub = appSource.match(/function resizeSub\(s\)\{([\s\S]*?)\n\}/)?.[1];

  assert.ok(resizeSub, 'Subview camera sizing function must exist');
  assert.match(resizeSub, /halfY=Math\.max\(size\[s\.dims\[1\]\]\/2\+\.5,\(size\[s\.dims\[0\]\]\/2\+\.5\)\/aspect\)/);
  assert.doesNotMatch(resizeSub, /SUBVIEW_CONTEXT_SPAN/);
  assert.match(appSource, /R\.boxPointMembership\(cloud\.geometry\.getAttribute\('position'\),inverse,o\.size\)/);
  assert.match(appSource, /R\.subviewProjectionSlices\(cloud\.geometry\.getAttribute\('position'\),inverse,o\.size,\.3\)/);
});
