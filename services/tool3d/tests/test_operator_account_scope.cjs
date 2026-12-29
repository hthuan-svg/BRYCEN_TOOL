'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const source = fs.readFileSync(path.join(__dirname, '..', 'static', 'app.js'), 'utf8');
const start = source.indexOf('function createOperatorAccount(');
const end = source.indexOf('\nwindow.OperatorAccount=', start);
assert(start >= 0 && end > start, 'operator account factory not found');

const context = {};
vm.runInNewContext(
  `${source.slice(start, end)}\nthis.createOperatorAccount=createOperatorAccount;`,
  context,
);

function memoryStorage() {
  const values = new Map();
  return {
    getItem: key => values.has(key) ? values.get(key) : null,
    setItem: (key, value) => values.set(key, String(value)),
  };
}

const sharedStorage = memoryStorage();
const accountA = context.createOperatorAccount(sharedStorage, memoryStorage());
const accountB = context.createOperatorAccount(sharedStorage, memoryStorage());
const profileA = accountA.save({ location: 'VN_A', name: 'User A' });
const profileB = accountB.save({ location: 'VN_C', name: 'User B' });

assert.equal(JSON.stringify(accountA.read()), JSON.stringify(profileA));
assert.equal(JSON.stringify(accountB.read()), JSON.stringify(profileB));
assert.equal(accountA.history().length, 2);

const legacyStorage = memoryStorage();
const legacyProfile = { location: 'VN_A', name: 'Legacy User' };
legacyStorage.setItem('brycen-bpo3d-operator-account', JSON.stringify(legacyProfile));
const migratedIdentityStorage = memoryStorage();
const migratedAccount = context.createOperatorAccount(legacyStorage, migratedIdentityStorage);
assert.equal(JSON.stringify(migratedAccount.read()), JSON.stringify(legacyProfile));
assert.equal(
  migratedIdentityStorage.getItem('brycen-bpo3d-operator-account'),
  JSON.stringify(legacyProfile),
);
