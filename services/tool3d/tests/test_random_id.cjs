'use strict';

const assert = require('node:assert/strict');
const test = require('node:test');

const utilsPath = require.resolve('../static/review-utils.js');

function loadUtils(crypto) {
  const previousWindow = global.window;
  delete require.cache[utilsPath];
  global.window = {crypto};
  try {
    return require(utilsPath);
  } finally {
    if (previousWindow === undefined) delete global.window;
    else global.window = previousWindow;
    delete require.cache[utilsPath];
  }
}

test('randomId prefers the browser native UUID generator', () => {
  let called = false;
  const utils = loadUtils({randomUUID: () => { called = true; return 'native-id'; }});

  assert.equal(utils.randomId(), 'native-id');
  assert.equal(called, true);
});

test('randomId creates a UUID when only getRandomValues is available', () => {
  let called = false;
  const utils = loadUtils({
    getRandomValues(bytes) {
      called = true;
      bytes.fill(1);
      return bytes;
    },
  });

  assert.equal(utils.randomId(), '01010101-0101-4101-8101-010101010101');
  assert.equal(called, true);
});
