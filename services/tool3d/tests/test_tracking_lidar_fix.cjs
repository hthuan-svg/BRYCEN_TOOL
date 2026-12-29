'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

const root = path.resolve(__dirname, '..');
const editorSource = fs.readFileSync(path.join(root, 'static', 'editor.js'), 'utf8');
const styleSource = fs.readFileSync(path.join(root, 'static', 'style.css'), 'utf8');
const startMarker = '/* TRACKING_LIDAR_FIX_BEGIN */';
const endMarker = '/* TRACKING_LIDAR_FIX_END */';
const start = editorSource.indexOf(startMarker);
const end = editorSource.indexOf(endMarker);
assert.ok(start >= 0 && end > start, 'Tracking LiDAR face matcher must exist');

const context = {};
vm.runInNewContext(
  `${editorSource.slice(start + startMarker.length, end)}
   globalThis.findShift = trackingLidarNearestFaceShift;
   globalThis.matchState = trackingLidarFixMatchState;
   globalThis.fixResidual = trackingLidarFixResidual;
   globalThis.fixIndices = trackingLidarFixIndices;
   globalThis.fixPose = trackingLidarFixPose;
   globalThis.fixPoseMatches = trackingLidarFixPoseMatches;
   globalThis.fixPoseKey = trackingLidarFixPoseStorageKey;
   globalThis.fixSubviewHit = trackingLidarFixSubviewHit;
   globalThis.fixFacingEdge = trackingLidarFixFacingEdge;
   globalThis.fixFaceLabel = trackingLidarFixFaceLabel;
   globalThis.stageKeyValue = trackingLidarFixStageKeyValue;
   globalThis.withinShiftLimit = trackingLidarFixWithinShiftLimit;
   globalThis.fixLocalOffset = trackingLidarFixLocalOffset;
   globalThis.shouldResizeEdge = trackingLidarFixShouldResizeEdge;
   globalThis.resizeLocalOffset = trackingLidarFixResizeLocalOffset;
   globalThis.resizedBox = trackingLidarFixResizedBox;`,
  context
);

test('ignores below-ground points but accepts points at ground level', () => {
  const identity = [1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1];
  const points = new Float32Array([
    -1.96,0,0.31,
    -1.95,0,0.30,
    -1.99,0,-0.01,
    1.95,0,0.4,
    2.12,0,0.4,
    2,1.36,0.4,
  ]);
  const result = context.findShift(points, identity, [4,2,2], 0);

  assert.equal(result.face, -1);
  assert.ok(Math.abs(result.shift - 0.04) < 1e-5);
  const groundLevel=context.findShift(new Float32Array([1.95,0,0]),identity,[4,2,2],0,1);
  assert.ok(Math.abs(groundLevel.shift+0.05)<1e-5);
});

test('accepts a supported point cluster 1.3 m away and up to 2 m, but ignores one beyond 2 m', () => {
  const identity=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1];
  const at13=[1.99,0,0.5];
  for(let x=2.05;x<=3.30001;x+=0.05) at13.push(Number(x.toFixed(2)),0,0.5);
  const match13=context.findShift(new Float32Array(at13),identity,[4,2,2],0,1);
  assert.ok(Math.abs(match13.shift-1.3)<1e-5);
  assert.equal(context.withinShiftLimit(match13),true);

  const within=[1.99,0,0.5];
  for(let x=2.05;x<=4.00001;x+=0.05) within.push(Number(x.toFixed(2)),0,0.5);
  const atLimit=context.findShift(new Float32Array(within),identity,[4,2,2],0,1);
  assert.equal(atLimit.face,1);
  assert.ok(Math.abs(atLimit.shift-2)<1e-5);
  assert.equal(context.withinShiftLimit(atLimit),true);

  const beyond=new Float32Array([1.99,0,0.5, 4.01,0,0.5, 4.06,0.01,0.5, 4.11,-0.01,0.5]);
  const outsideLimit=context.findShift(beyond,identity,[4,2,2],0,1);
  assert.ok(Math.abs(outsideLimit.shift+0.01)<1e-5);
  assert.equal(context.withinShiftLimit({shift:2.00001}),false);
  assert.equal(context.withinShiftLimit({shift:-2}),true);
});

test('ignores LiDAR points within 20 cm of the box bottom', () => {
  const inverse = [1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,-1.5,1];
  const lowPoint = new Float32Array([-1.99,0,0.65]);
  const mixedPoints = new Float32Array([
    -1.99,0,0.65,
    -1.90,0,0.75,
  ]);

  assert.equal(context.findShift(lowPoint,inverse,[4,2,2],0),null);
  const result=context.findShift(mixedPoints,inverse,[4,2,2],0);
  assert.equal(result.face,-1);
  assert.ok(Math.abs(result.shift-0.1)<1e-5);
});

test('supports front and rear alignment and ignores points outside the search bounds', () => {
  const identity = [1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1];
  const front = context.findShift(new Float32Array([1.92,0,0.5]),identity,[4,2,2],0);
  assert.equal(front.face, 1);
  assert.ok(Math.abs(front.shift + 0.08) < 1e-5);
  const rear = context.findShift(new Float32Array([-1.92,0,0.5]),identity,[4,2,2],0,-1);
  assert.equal(rear.face, -1);
  assert.ok(Math.abs(rear.shift - 0.08) < 1e-5);
  assert.equal(context.findShift(new Float32Array([2.2,0,0.5]),identity,[4,2,2],0),null);
  assert.equal(context.findShift(new Float32Array([2.2,4,0.5]),identity,[4,2,2],0),null);
  assert.equal(context.findShift(new Float32Array([2.2,0,0.29]),identity,[4,2,2],0),null);
  assert.equal(context.findShift(new Float32Array([2,1.5,0.5]),identity,[4,2,2],0),null);
});

test('ignores an unconnected exterior cluster and selects the nearest interior point', () => {
  const identity = [1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1];
  const points = new Float32Array([
    -1.75,0,0.5,
    -2.20,0,0.5,
    -2.22,0.02,0.5,
    -2.24,-0.01,0.5,
  ]);
  const result = context.findShift(points,identity,[4,2,2],0,-1);

  assert.equal(result.face,-1);
  assert.ok(Math.abs(result.shift - 0.25) < 1e-5);
});

test('pushes the selected face outward to a supported LiDAR cluster connected to inside points', () => {
  const identity = [1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1];
  const points = new Float32Array([
    -1.99,0,0.5,
    -2.05,0,0.5,
    -2.07,0.02,0.5,
    -2.09,-0.01,0.5,
    -3.8,0,0.5,
    -3.81,0.01,0.5,
    -3.82,-0.01,0.5,
  ]);
  const result = context.findShift(points,identity,[4,2,2],0,-1);

  assert.equal(result.face,-1);
  assert.ok(Math.abs(result.shift + 0.09) < 1e-5);
});

test('chooses the stronger supported point cluster when both ends extend outside the box', () => {
  const identity = [1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1];
  const points = new Float32Array([
    -1.99,0,0.5,
    -2.05,0,0.5,
    -2.07,0.02,0.5,
    -2.09,-0.01,0.5,
    -2.11,0.03,0.5,
    -2.13,0,0.5,
    1.99,0,0.5,
    2.05,0,0.5,
    2.07,0.02,0.5,
    2.09,-0.01,0.5,
  ]);
  const result = context.findShift(points,identity,[4,2,2],0);

  assert.equal(result.face,-1);
  assert.ok(Math.abs(result.shift + 0.13) < 1e-5);
});

test('does not move when supported point clusters at both ends are similarly strong', () => {
  const identity = [1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1];
  const points = new Float32Array([
    -1.99,0,0.5,
    -2.05,0,0.5,
    -2.07,0.02,0.5,
    -2.09,-0.01,0.5,
    1.99,0,0.5,
    2.05,0,0.5,
    2.07,0.02,0.5,
    2.09,-0.01,0.5,
  ]);
  const result = context.findShift(points,identity,[4,2,2],0);

  assert.equal(result.ambiguous,true);
  assert.equal(context.matchState(result),'ambiguous');
});

test('does not count distant perpendicular points as already aligned', () => {
  assert.equal(context.matchState({face:1,shift:0,distance:0.5}),'off-axis');
  assert.equal(context.matchState({face:1,shift:0,distance:0.0441,outsideY:0,outsideZ:0.0441}),'off-axis');
  assert.equal(context.matchState({face:1,shift:0,distance:0.004}),'aligned');
  assert.equal(context.matchState({face:1,shift:0.4,distance:0.4}),'shift');
});

test('reports only the perpendicular residual after longitudinal alignment', () => {
  assert.ok(Math.abs(context.fixResidual({outsideY:0.02,outsideZ:0.04}) - Math.hypot(0.02,0.04)) < 1e-8);
});

test('prevents repeating an outward Fix at the same box pose but permits a changed pose', () => {
  const box={center:[1,2,3],size:[4,2,2],rotation:[0,0,0.5]};
  const pose=context.fixPose(box);

  assert.equal(context.fixPoseMatches(box,pose),true);
  assert.equal(context.fixPoseMatches({...box,center:[1.0005,2,3]},pose),true);
  assert.equal(context.fixPoseMatches({...box,center:[1.002,2,3]},pose),false);
  assert.equal(context.fixPoseMatches({...box,size:[4.1,2,2]},pose),false);
  assert.equal(context.fixPoseMatches({...box,rotation:[0,0,0.6]},pose),false);
  assert.notEqual(context.fixPoseKey('scene-a','track-a',365),context.fixPoseKey('scene-a','track-a',366));
  assert.notEqual(context.fixPoseKey('scene-a','track-a',365,0,-1),context.fixPoseKey('scene-a','track-a',365,0,1));
  assert.match(editorSource,/if \(savedFixPose&&trackingLidarFixPoseMatches\(box,JSON\.parse\(savedFixPose\)\)\) \{\s*alreadyFixed\+\+;continue;/);
  assert.match(editorSource,/if \(match\.outward>0\|\|edge\)\s*localStorage\.setItem\(trackingLidarFixPoseStorageKey/);
});

test('only treats a real box edge as a double-click Fix target', () => {
  assert.equal(context.fixSubviewHit({mode:'resize',axis:0,sign:1}),true);
  assert.equal(context.fixSubviewHit({mode:'resize',axis:2,sign:-1}),true);
  assert.equal(context.fixSubviewHit({mode:'move'}),false);
  assert.equal(context.fixSubviewHit({mode:'constrainedMove'}),false);
  assert.equal(context.fixSubviewHit({mode:'resize',interpolated:true}),false);
  assert.equal(context.fixSubviewHit({mode:'resize',axis:3,sign:1}),false);
});

test('selects the face toward the LiDAR origin for front, rear, side and diagonal positions', () => {
  const inverse=(x,y,z=0)=>[1,0,0,0,0,1,0,0,0,0,1,0,x,y,z,1];
  const facing=(x,y)=>JSON.parse(JSON.stringify(context.fixFacingEdge(inverse(x,y))));

  assert.deepEqual(facing(-10,1),{axis:0,sign:-1});
  assert.deepEqual(facing(10,1),{axis:0,sign:1});
  assert.deepEqual(facing(1,-10),{axis:1,sign:-1});
  assert.deepEqual(facing(1,10),{axis:1,sign:1});
  assert.deepEqual(facing(-4,8),{axis:1,sign:1});
  assert.equal(facing(0,0),null);
  assert.equal(context.fixFaceLabel({axis:1,face:-1}),'cạnh phải');
  assert.equal(context.fixFaceLabel({axis:1,face:1}),'cạnh trái');
});

test('preserves Key state only for explicit edge Fix', () => {
  assert.equal(context.stageKeyValue(true,true),true);
  assert.equal(context.stageKeyValue(false,true),false);
  assert.equal(context.stageKeyValue(true,false),false);
});

test('translates along the selected face normal without changing box dimensions', () => {
  const box={center:[0,0,0],size:[4,2,2]};
  const cases=[
    [{axis:0,face:-1,shift:0.2},[0.2,0,0]],
    [{axis:1,face:1,shift:-0.3},[0,-0.3,0]],
    [{axis:2,face:-1,shift:0.1},[0,0,0.1]],
  ];

  for (const [match,expected] of cases) {
    assert.deepEqual(Array.from(context.fixLocalOffset(match)),expected);
    assert.deepEqual(box.size,[4,2,2]);
  }
  assert.equal(context.fixLocalOffset({axis:3,face:1,shift:0.1}),null);
  const updateStart=editorSource.indexOf('const localOffset=resizeEdge?trackingLidarFixResizeLocalOffset(match):trackingLidarFixLocalOffset(match);');
  const updateEnd=editorSource.indexOf('prepared.push',updateStart);
  const updateSource=editorSource.slice(updateStart,updateEnd);
  assert.match(updateSource,/:\{\.\.\.box,center:box\.center\.map/);
  assert.doesNotMatch(updateSource,/size\s*:/);
});

test('resizes only a singly-tagged ID and keeps the opposite edge fixed', () => {
  const box={center:[0,0,0],size:[4,2,2],rotation:[0,0,0]};
  assert.equal(context.shouldResizeEdge({axis:0,sign:1},[12]),true);
  assert.equal(context.shouldResizeEdge({axis:0,sign:1},[12,15]),false);
  assert.equal(context.shouldResizeEdge(null,[12]),false);

  const positiveMatch={axis:0,face:1,shift:0.2};
  assert.deepEqual(Array.from(context.resizeLocalOffset(positiveMatch)),[0.1,0,0]);
  const positive=context.resizedBox(box,positiveMatch,[0.1,0,0]);
  assert.deepEqual(Array.from(positive.center),[0.1,0,0]);
  assert.deepEqual(Array.from(positive.size),[4.2,2,2]);
  assert.ok(Math.abs((positive.center[0]-positive.size[0]/2)-(-2))<1e-8);

  const negativeMatch={axis:0,face:-1,shift:0.2};
  const negative=context.resizedBox(box,negativeMatch,[0.1,0,0]);
  assert.deepEqual(Array.from(negative.center),[0.1,0,0]);
  assert.deepEqual(Array.from(negative.size),[3.8,2,2]);
  assert.ok(Math.abs((negative.center[0]-negative.size[0]/2)-(-1.8))<1e-8);
  assert.equal(context.resizedBox({...box,size:[0.1,2,2]},negativeMatch,[0.1,0,0]),null);
});

test('a clicked side chooses that exact box face on any local axis', () => {
  const identity=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1];
  const sidePoints=new Float32Array([
    0,0.99,0.5,
    0,1.05,0.5,
    0,1.07,0.52,
    0,1.09,0.49,
  ]);
  const topPoints=new Float32Array([
    0,0,0.99,
    0,0,1.05,
    0.02,0,1.07,
    -0.01,0,1.09,
  ]);

  const side=context.findShift(sidePoints,identity,[4,2,2],0,1,1);
  const top=context.findShift(topPoints,identity,[4,2,2],0,1,2);
  assert.equal(side.axis,1);
  assert.equal(side.face,1);
  assert.ok(Math.abs(side.shift-0.09)<1e-5);
  assert.equal(top.axis,2);
  assert.equal(top.face,1);
  assert.ok(Math.abs(top.shift-0.09)<1e-5);
});

test('chooses the supported point side without using track motion', () => {
  const identity=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1];
  const points=new Float32Array([1.92,0,0.5]);
  const match=context.findShift(points,identity,[4,2,2],0);
  assert.equal(match.face,1);
  assert.ok(Math.abs(match.shift+0.08)<1e-5);
});

test('includes the source frame in Fix while preserving a custom range', () => {
  assert.deepEqual(Array.from(context.fixIndices(2,[3,4],'forward',0,0)),[2,3,4]);
  assert.deepEqual(Array.from(context.fixIndices(2,[3,4],'custom',1,5)),[2,3,4]);
  assert.deepEqual(Array.from(context.fixIndices(2,[3,4],'custom',4,5)),[3,4]);
  assert.deepEqual(Array.from(context.fixIndices(2,[],'custom',3,3)),[2]);
  assert.deepEqual(Array.from(context.fixIndices(2,[3,4],'forward',0,0,true)),[2]);
});

test('adds the Fix button beside Tracking and skips keyed frames before editing', () => {
  assert.match(editorSource, /id:'objectTrackingActions'/);
  assert.match(editorSource, /id:'objectTrackingFix',type:'button',textContent:'Fix'/);
  assert.match(editorSource, /objectTrackingActions\.append\(objectTrackingRun,objectTrackingFix\)/);
  assert.match(editorSource, /ID chỉ có một tag sẽ kéo cạnh đó, giữ cạnh đối diện; ID nhiều tag chỉ dịch chuyển box/);
  assert.match(editorSource,/const resizeEdge=trackingLidarFixShouldResizeEdge\(edge,track\.frames\)/);
  assert.match(editorSource,/trackingLidarFixResizedBox\(box,match,delta\)/);
  assert.match(editorSource, /objectTrackingFixStatus/);
  assert.match(editorSource, /if \(!edge&&annotationKeyValue\(source\.id,frame\)\) \{ skippedKeys\+\+; continue; \}/);
  assert.match(editorSource,/alreadyFixed=0,ambiguous=0,offAxis=0/);
  assert.doesNotMatch(editorSource,/if \(trackFixedAtFrame\(source\.id,frame\)\)/);
  assert.match(editorSource,/trackingLidarFixFacingEdge\(inverse\)/);
  assert.match(editorSource,/trackingLidarNearestFaceShift\(positions,inverse,box\.size,ground,fixEdge\.sign,fixEdge\.axis\)/);
  assert.match(editorSource,/targetIndices=trackingLidarFixIndices\(sourceIndex,targetIndices,direction,start,end\)/);
  assert.match(editorSource,/const sourceOnlyCustom=direction==='custom'&&start===sourceIndex\+1&&end===sourceIndex\+1/);
  assert.match(editorSource,/host\.addEventListener\('dblclick',e=>/);
  assert.match(editorSource,/runObjectTrackingLidarFix\(\{\s*frameOnly:true,skipConfirm:true,edge:\{axis:hit\.axis,sign:hit\.sign\},\s*\}\)/);
  assert.match(editorSource,/if \(frameOnly\) targetIndices=\[sourceIndex\]/);
  assert.match(editorSource,/if \(!edge&&annotationKeyValue\(source\.id,frame\)\)/);
  assert.match(editorSource,/preserveKeys:!!edge/);
  assert.match(editorSource,/trackingLidarFixLocalOffset\(match\)/);
  assert.match(editorSource,/const currentFrameChanged=frameChanges\.some\(item=>item\.frame===current\?\.frame\)/);
  assert.match(editorSource,/if \(currentFrameChanged\) refresh\(\)/);
  assert.match(editorSource,/đúp cạnh ở 3 view để Fix frame hiện tại kể cả Key/);
  assert.match(editorSource, /stageObjectFrameBatch\(sceneId,source\.id,frameChanges/);
  assert.match(styleSource, /#objectTrackingActions\{display:grid;grid-template-columns:minmax\(0,1fr\) 52px/);
  assert.match(styleSource, /\.objectTrackingFixStatus\{max-height:72px;overflow:auto;overflow-wrap:anywhere;white-space:normal/);
});
