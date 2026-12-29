'use strict';

const assert = require('node:assert/strict');
const test = require('node:test');

global.window = {};
require('../static/work-info.js');
const {statusStatistics, filterStatusStatistics, unknownAccountFilter} = window.WorkInfoUI;

const statuses = {
  '1': {A: 'A_Done', C: '', SC: '', status: 'A_Done', A_date: '2026-12-27', A_account: 'VN_A · Lan'},
  '2': {A: 'A_Done', C: 'C_Done', SC: '', status: 'C_Done', A_date: '2026-12-26', C_date: '2026-12-28', C_account: 'VN_C · Mai'},
  '3': {A: 'A_Done', C: 'C_Done', SC: 'SC_Done', status: 'PASS', A_date: '2026-12-25', C_date: '2026-12-26', SC_date: '2026-12-28', SC_account: 'VN_SC · An'},
  '4': {A: '', C: '', SC: '', status: 'A'},
};
const tracks = [
  {label: '1', class: 'Car', frames: [1, 2, 2]},
  {label: '2', class: 'Car', frames: [3, 4]},
  {label: '3', class: 'Truck', frames: [5]},
];

test('VN_A statistics include A_Done and every later stage, grouped by A confirmation', () => {
  const rows = statusStatistics(statuses, tracks, 'VN_A');
  assert.deepEqual(rows.map(({id, day, tags, account}) => [id, day, tags, account]), [
    ['3', '2026-12-25', 1, ''],
    ['2', '2026-12-26', 2, ''],
    ['1', '2026-12-27', 2, 'VN_A · Lan'],
  ]);
});

test('VN_C statistics include C_Done and Pass, while VN_SC includes only Pass', () => {
  const cRows = statusStatistics(statuses, tracks, 'VN_C');
  const scRows = statusStatistics(statuses, tracks, 'VN_SC');
  assert.deepEqual(cRows.map(({id, day, tags, account}) => [id, day, tags, account]), [
    ['3', '2026-12-26', 1, ''],
    ['2', '2026-12-28', 2, 'VN_C · Mai'],
  ]);
  assert.deepEqual(scRows.map(({id, day, tags, account}) => [id, day, tags, account]), [
    ['3', '2026-12-28', 1, 'VN_SC · An'],
  ]);
});

test('qualified records without a confirmation date remain in the unknown-date group', () => {
  const rows = statusStatistics({
    'missing-date': {A: 'A_Done', status: 'A_Done'},
  }, [], 'VN_A');
  assert.equal(rows.length, 1);
  assert.equal(rows[0].day, '');
  assert.equal(rows[0].tags, 0);
});

test('account filtering scopes both the named and unknown-account rows', () => {
  const rows = statusStatistics(statuses, tracks, 'VN_C');
  assert.deepEqual(filterStatusStatistics(rows, 'VN_C · Mai').map(row => row.id), ['2']);
  assert.deepEqual(filterStatusStatistics(rows, unknownAccountFilter).map(row => row.id), ['3']);
  assert.equal(filterStatusStatistics(rows, '').length, 2);
});
