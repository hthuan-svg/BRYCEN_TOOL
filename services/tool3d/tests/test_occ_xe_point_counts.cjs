'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

const editorPath = path.resolve(__dirname, '..', 'static', 'editor.js');
const editorSource = fs.readFileSync(editorPath, 'utf8');
const startMarker = '/* OCC_XE_POINT_COUNT_BEGIN */';
const endMarker = '/* OCC_XE_POINT_COUNT_END */';
const start = editorSource.indexOf(startMarker);
const end = editorSource.indexOf(endMarker);
assert.ok(start >= 0 && end > start, 'OCC_xe point counter must exist');

const context = {};
vm.runInNewContext(
  `${editorSource.slice(start + startMarker.length, end)}
   globalThis.countPoints = trackingBoxPointCount;
   globalThis.countBoxes = trackingBoxPointCounts;
   globalThis.keepBox = trackingOccXeKeepsBox;`,
  context
);

test('counts only LiDAR points inside the oriented box boundaries', () => {
  const identity = [1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1];
  const positions = new Float32Array([
    0,0,0,
    1,1,1,
    1.01,0,0,
    -1,0,0,
  ]);

  assert.equal(context.countPoints(positions, identity, [2,2,2]), 3);
});

test('applies the inverse box transform when counting points', () => {
  const inverseTranslation = [1,0,0,0, 0,1,0,0, 0,0,1,0, -5,0,0,1];
  const positions = new Float32Array([5,0,0, 5.5,0,0, 6.01,0,0]);

  assert.equal(context.countPoints(positions, inverseTranslation, [1,2,2]), 2);
});

test('keeps OCC_xe when its non-overlapping area contains points, even if total count ties', () => {
  const identity=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1];
  const shiftedVehicleInverse=[1,0,0,0,0,1,0,0,0,0,1,0,-1,0,0,1];
  const positions=new Float32Array([
    0.5,0,0,
    0.6,0,0,
    -0.5,0,0,
    -0.6,0,0,
    1.5,0,0,
    1.6,0,0,
  ]);
  const counts=context.countBoxes(positions,identity,[2,2,2],shiftedVehicleInverse,[2,2,2]);

  assert.equal(counts.vehicle,4);
  assert.equal(counts.occ,4);
  assert.equal(counts.extended,2);
  assert.equal(context.keepBox(counts.extended),true);
});

test('rejects OCC_xe when every point is also inside the vehicle box', () => {
  const identity=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1];
  const positions=new Float32Array([0,0,0,0.5,0,0,-0.5,0,0]);
  const counts=context.countBoxes(positions,identity,[2,2,2],identity,[1,1,1]);

  assert.equal(counts.occ,3);
  assert.equal(counts.extended,0);
  assert.equal(context.keepBox(counts.extended),false);
  assert.match(editorSource, /id:'trackingOccXeRemoveEmpty'/);
  assert.match(editorSource, /filterEmpty:document\.getElementById\('trackingOccXeRemoveEmpty'\)\.checked/);
  assert.match(editorSource, /if \(kind === 'occ_xe' && cfg\.filterEmpty\) \{/);
  assert.match(editorSource, /id:'trackingOccXeRemoveEmpty',checked:true/);
  assert.match(editorSource, /await window\.getAnnotationLidarPoints\(frame\)/);
  assert.match(editorSource, /if \(!counts\.keep\) \{\s*rejectedCount\+\+;\s*if \(linked\) removals\.push/);
  assert.match(editorSource, /objects:objects\.filter\(object=>object\.id!==existing\.id\)/);
  assert.match(editorSource,/trackingOccXeKeepsBox\(counts\.extended\)/);
  assert.match(editorSource,/phần nằm ngoài khung xe phải có ít nhất một point LiDAR/);
});
