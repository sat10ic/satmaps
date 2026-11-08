// Atomic JSON/string writer for the Node exporters: temp file in the same directory, then rename over the target.
// Windows refuses the rename while a reader (dev server or an open browser tab) holds the target, so it is retried
// on EPERM / EBUSY / EACCES / UNKNOWN (errno -4094) with synchronous backoff. The temp file is always removed.
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

const ATTEMPTS = 12;
const BASE_DELAY_MS = 100;
const MAX_DELAY_MS = 2000;
const RETRY_CODES = new Set(['EPERM', 'EBUSY', 'EACCES', 'UNKNOWN']);

function sleepSync(ms) {
  Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms);
}

function isLockError(err) {
  return Boolean(err) && (RETRY_CODES.has(err.code) || err.errno === -4094);
}

function writeJsonAtomic(target, value) {
  const text = typeof value === 'string' ? value : JSON.stringify(value);
  const dir = path.dirname(target);
  fs.mkdirSync(dir, { recursive: true });
  const temp = `${target}.tmp-${process.pid}-${crypto.randomBytes(6).toString('hex')}`;
  let fd;
  try {
    fd = fs.openSync(temp, 'wx');
    fs.writeFileSync(fd, text, 'utf8');
    fs.fsyncSync(fd);
  } catch (err) {
    if (fd !== undefined) fs.closeSync(fd);
    if (fs.existsSync(temp)) fs.unlinkSync(temp);
    throw err;
  }
  fs.closeSync(fd);
  let lastError = null;
  for (let attempt = 0; attempt < ATTEMPTS; attempt += 1) {
    try {
      fs.renameSync(temp, target);
      return;
    } catch (err) {
      lastError = err;
      if (!isLockError(err)) break;
      if (attempt + 1 < ATTEMPTS) sleepSync(Math.min(BASE_DELAY_MS * 2 ** attempt, MAX_DELAY_MS));
    }
  }
  if (fs.existsSync(temp)) fs.unlinkSync(temp);
  const errno = lastError && lastError.errno !== undefined ? lastError.errno : 'none';
  const code = lastError && lastError.code ? lastError.code : 'UNKNOWN';
  const error = new Error(`atomic write failed for ${target}: ${code} (errno ${errno})`);
  error.code = code;
  error.errno = lastError && lastError.errno;
  error.cause = lastError;
  throw error;
}

module.exports = { writeJsonAtomic, sleepSync };
