const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { writeJsonAtomic } = require('./atomic_write.cjs');

function tempDir() {
  return fs.mkdtempSync(path.join(os.tmpdir(), 'atomic-write-'));
}

function tempFiles(dir) {
  return fs.readdirSync(dir).filter((name) => name.includes('.tmp-'));
}

function silentSleep(run) {
  const wait = Atomics.wait;
  Atomics.wait = () => 'timed-out';
  try {
    return run();
  } finally {
    Atomics.wait = wait;
  }
}

test('rename fails three times with EPERM then succeeds: target written, no temp left', () => {
  const dir = tempDir();
  const target = path.join(dir, 'today_slice.json');
  const original = fs.renameSync;
  let calls = 0;
  fs.renameSync = (src, dst) => {
    calls += 1;
    if (calls <= 3) {
      const error = new Error('EPERM: operation not permitted');
      error.code = 'EPERM';
      error.errno = -4048;
      throw error;
    }
    return original(src, dst);
  };
  try {
    silentSleep(() => writeJsonAtomic(target, { session: '2026-11-03' }));
  } finally {
    fs.renameSync = original;
  }
  assert.equal(calls, 4);
  assert.deepEqual(JSON.parse(fs.readFileSync(target, 'utf8')), { session: '2026-11-03' });
  assert.deepEqual(tempFiles(dir), []);
  fs.rmSync(dir, { recursive: true, force: true });
});

test('rename always fails with UNKNOWN errno -4094: throws naming the file and errno, no temp left', () => {
  const dir = tempDir();
  const target = path.join(dir, 'stuck.json');
  const original = fs.renameSync;
  let calls = 0;
  fs.renameSync = () => {
    calls += 1;
    const error = new Error('UNKNOWN: unknown error, open');
    error.code = 'UNKNOWN';
    error.errno = -4094;
    throw error;
  };
  try {
    silentSleep(() => {
      assert.throws(() => writeJsonAtomic(target, '{"a":1}'), (error) => {
        assert.match(error.message, /stuck\.json/);
        assert.match(error.message, /-4094/);
        assert.equal(error.errno, -4094);
        return true;
      });
    });
  } finally {
    fs.renameSync = original;
  }
  assert.equal(calls, 12);
  assert.equal(fs.existsSync(target), false);
  assert.deepEqual(tempFiles(dir), []);
  fs.rmSync(dir, { recursive: true, force: true });
});
