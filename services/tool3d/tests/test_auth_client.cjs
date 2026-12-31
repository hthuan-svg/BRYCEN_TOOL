const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

const script = fs.readFileSync(
    path.join(__dirname, '..', 'static', 'app-lifetime.js'),
    'utf8',
);

test('app lifetime sends CSRF proof on heartbeat and disconnect', () => {
    const listeners = {};
    const requests = [];
    const beacons = [];
    const root = {
        ReviewUtils: { randomId: () => 'h3-test-page' },
        addEventListener: (name, callback) => { listeners[name] = callback; },
        setInterval: () => 1,
        clearInterval: () => {},
    };
    const document = {
        cookie: 'tool3d_csrf=csrf-test-value',
        addEventListener: () => {},
    };
    const navigator = {
        sendBeacon: (...args) => { beacons.push(args); return true; },
    };
    const fetch = (url, options) => {
        requests.push({ url, options });
        return Promise.resolve({ ok: true, json: async () => ({ managed: false }) });
    };

    vm.runInNewContext(script, {
        window: root,
        document,
        navigator,
        fetch,
        Blob: class TestBlob {},
    });
    listeners.pagehide({ persisted: false });

    assert.equal(beacons.length, 0);
    assert.equal(requests.length, 2);
    for (const { url, options } of requests) {
        assert.equal(url, '/api/app-lifetime');
        assert.equal(options.headers['X-CSRF-Token'], 'csrf-test-value');
    }
});
