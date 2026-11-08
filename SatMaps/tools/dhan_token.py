"""Small Dhan token helper. No credentials in output, tracebacks, or sidecar files.

Commands: status, renew [--if-under-hours 20], login, set-token.
Nightly callers use ensure(env_path=None, opener=None); it never prompts.
TOTP must first be enabled in Dhan Web > DhanHQ Trading APIs > Setup TOTP.
"""
import argparse
import base64
import datetime as dt
import getpass
import hashlib
import hmac
import json
import os
import struct
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import warnings

API = 'https://api.dhan.co/v2'
AUTH = 'https://auth.dhan.co/app/generateAccessToken'
ENV_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), '.env')
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
EXPIRED_MESSAGE = "Token expired. Double-click 'Dhan Login.cmd' (PIN + 6-digit authenticator code)"
_warned = False


def _now():
    return dt.datetime.now(dt.timezone.utc)


def _date(value):
    if not isinstance(value, str):
        return None
    try:
        parsed = dt.datetime.fromisoformat(value.strip().replace('Z', '+00:00'))
        # Dhan timestamps without an offset are interpreted in the repo's IST timezone.
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=IST)
    except ValueError:
        return None


def read_env(env_path=None):
    """Read only the selected .env; do not import sibling modules or mutate os.environ."""
    values = {}
    try:
        with open(env_path or ENV_PATH, 'rb') as fh:
            raw = fh.read()
    except FileNotFoundError:
        return values
    for line in raw.decode('utf-8-sig', errors='replace').splitlines():
        line = line.strip()
        if line and not line.startswith('#') and '=' in line:
            key, value = line.split('=', 1)
            values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def _token_ok(value):
    return (isinstance(value, str) and bool(value) and
            all(33 <= ord(c) <= 126 and c not in "\"'" for c in value))


def write_token(env_path, token, expiry):
    """Replace only the two managed lines, via a same-directory temp and os.replace.

    No backup. Untouched lines (including mixed newlines and a BOM) remain bytes.
    Callers catch IO errors without exposing their potentially sensitive messages.
    """
    if not _token_ok(token) or _date(expiry) is None:
        raise ValueError('Invalid DHAN_ACCESS_TOKEN or DHAN_TOKEN_EXPIRY') from None
    path = os.path.abspath(env_path or ENV_PATH)
    try:
        with open(path, 'rb') as fh:
            raw = fh.read()
    except FileNotFoundError:
        raw = b''
    lines = raw.splitlines(keepends=True)
    newline = next((b'\r\n' if x.endswith(b'\r\n') else x[-1:] for x in lines if x.endswith((b'\r', b'\n'))), os.linesep.encode())
    replacements = {b'DHAN_ACCESS_TOKEN': token.encode('ascii'), b'DHAN_TOKEN_EXPIRY': expiry.encode('ascii')}
    found = set()
    out = []
    for i, line in enumerate(lines):
        bom = b'\xef\xbb\xbf' if i == 0 and line.startswith(b'\xef\xbb\xbf') else b''
        content = line[len(bom):]
        key = content.split(b'=', 1)[0].strip()
        if b'=' in content and key in replacements:
            ending = b'\r\n' if line.endswith(b'\r\n') else line[-1:] if line.endswith((b'\r', b'\n')) else b''
            out.append(bom + key + b'=' + replacements[key] + ending)
            found.add(key)
        else:
            out.append(line)
    for key, value in replacements.items():
        if key not in found:
            if out and not out[-1].endswith((b'\r', b'\n')):
                out.append(newline)
            out.append(key + b'=' + value + newline)
    fd, temp = tempfile.mkstemp(prefix='.dhan-', suffix='.tmp', dir=os.path.dirname(path))
    try:
        with os.fdopen(fd, 'wb') as fh:
            fh.write(b''.join(out))
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def totp(secret, at=None):
    """RFC 6238: SHA1, 30 seconds, six digits; whitespace/padding tolerant base32."""
    try:
        text = ''.join(secret.split()).upper().rstrip('=')
        key = base64.b32decode(text + '=' * (-len(text) % 8))
        if not key:
            raise ValueError
        counter = int(_now().timestamp() if at is None else at) // 30
        digest = hmac.new(key, struct.pack('>Q', counter), hashlib.sha1).digest()
        offset = digest[-1] & 15
        return f'{(struct.unpack(">I", digest[offset:offset + 4])[0] & 0x7fffffff) % 1000000:06d}'
    except Exception:
        raise ValueError('Invalid DHAN_TOTP_SECRET') from None


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.URLError('Redirect refused')


def _default_open(req, timeout):
    # Never forward a credential-bearing URL or header to a redirected host.
    return urllib.request.build_opener(_NoRedirect()).open(req, timeout=timeout)


def _result(status, valid_until=None, message='', **extra):
    return dict(status=status, valid_until=valid_until, message=message, **extra)


def _error(message='Dhan request failed. Check the connection and try again.'):
    return _result('ERROR', message=message)


def _request(url, opener, headers=None, method='GET', renew_response=False):
    try:
        req = urllib.request.Request(url, headers=headers or {}, method=method)
        with (opener if opener is not None else _default_open)(req, timeout=15) as response:
            code = getattr(response, 'status', 200)
            if code == 401:
                return _result('EXPIRED', message=EXPIRED_MESSAGE), None
            if not 200 <= code < 300:
                return _error('Dhan rejected the request.'), None
            raw = response.read()
        try:
            data = json.loads(raw.decode('utf-8'))
        except ValueError:
            if renew_response:
                return None, {}
            return _error('Dhan returned an invalid response.'), None
        if not isinstance(data, dict):
            if renew_response:
                return None, {}
            return _error('Dhan returned an invalid response.'), None
        return None, data
    except urllib.error.HTTPError as exc:
        if exc.code == 401:
            return _result('EXPIRED', message=EXPIRED_MESSAGE), None
        return _error('Dhan rejected the request.'), None
    except Exception:
        # Never stringify an exception: urllib errors can contain the login URL.
        return _error(), None


def _secrets(values):
    secrets = [values[k] for k in ('DHAN_ACCESS_TOKEN', 'DHAN_PIN', 'DHAN_TOTP_SECRET', '_totp', '_new_token') if values.get(k)]
    if values.get('DHAN_TOTP_SECRET'):
        secrets.append(''.join(values['DHAN_TOTP_SECRET'].split()).upper().rstrip('='))
    return [value for value in secrets if value]


def _safe_scalar(value, values):
    if not isinstance(value, (str, bool, int, float)):
        return 'unknown'
    text = str(value)
    if len(text) > 100 or any(ord(c) < 32 for c in text) or '://' in text:
        return '[redacted]'
    return '[redacted]' if any(s in text for s in _secrets(values)) else text


def _status(values, opener, token=None):
    token = values.get('DHAN_ACCESS_TOKEN', '') if token is None else token
    if not token:
        return _result('NOT_CONFIGURED', message='Set DHAN_CLIENT_ID in .env, then run login or set-token.')
    failure, data = _request(API + '/profile', opener, {'access-token': token})
    if failure:
        return failure
    end = _date(data.get('tokenValidity'))
    if end is None:
        return _error('Dhan profile has no valid tokenValidity.')
    hours = (end - _now()).total_seconds() / 3600
    values = dict(values, _new_token=token)
    return _result('VALID' if hours > 0 else 'EXPIRED', end.isoformat(), 'Token valid.' if hours > 0 else EXPIRED_MESSAGE,
                   tokenValidity=end.isoformat(), hours_remaining=hours,
                   dataPlan=_safe_scalar(data.get('dataPlan'), values), dataValidity=_safe_scalar(data.get('dataValidity'), values))


def _emit(result, quiet=False, profile=False):
    if not quiet:
        if profile:
            print(result['status'])
            if 'hours_remaining' in result:
                print(f"tokenValidity: {result['valid_until']}; hours remaining: {result['hours_remaining']:.2f}")
                print(f"dataPlan: {result['dataPlan']}; dataValidity: {result['dataValidity']}")
        if not profile or result['status'] not in ('VALID',):
            print(result['message'])
    return result


def status(env_path=None, opener=None, quiet=False):
    try:
        result = _status(read_env(env_path), opener)
    except Exception:
        result = _error('Could not read Dhan configuration.')
    return _emit(result, quiet, profile=True)


def _key_names(data, values):
    names = []
    for prefix, obj in (('', data), ('data.', data.get('data'))):
        if isinstance(obj, dict):
            for key in obj:
                safe = (isinstance(key, str) and key.isascii() and key.isidentifier() and len(key) <= 64 and
                        not any(s in key for s in _secrets(values)))
                names.append(prefix + key if safe else '[redacted key]')
    return ', '.join(sorted(names)) or '(none)'


def _response_token(data):
    nested = data.get('data') if isinstance(data.get('data'), dict) else {}
    return next((obj.get(k) for obj in (data, nested) for k in ('accessToken', 'token') if _token_ok(obj.get(k))), None)


def _save_response(path, data, values, renewed=False):
    nested = data.get('data') if isinstance(data.get('data'), dict) else {}
    token = _response_token(data)
    if token is None:
        if renewed:
            return _error('RENEW_UNPARSEABLE: keys: ' + _key_names(data, values) +
                          '. The old token may already be expired; run login (Dhan Login.cmd).')
        return _error('Dhan login returned no valid accessToken.')
    end = _date(data.get('expiryTime')) or _date(nested.get('expiryTime')) or (_now() + dt.timedelta(hours=24))
    write_token(path, token, end.isoformat())
    return _result('RENEWED' if renewed else 'LOGGED_IN', end.isoformat(),
                   ('Renewed.' if renewed else 'Logged in.') + ' Token valid until ' + end.isoformat())


def renew(env_path=None, opener=None, if_under_hours=20, quiet=False):
    try:
        if not 0 <= float(if_under_hours) < float('inf'):
            return _emit(_error('Invalid --if-under-hours.'), quiet)
        values = read_env(env_path)
        result = _status(values, opener)
        if result['status'] == 'VALID' and result['hours_remaining'] < float(if_under_hours):
            if not values.get('DHAN_CLIENT_ID'):
                result = _result('NOT_CONFIGURED', message='Set DHAN_CLIENT_ID in .env.')
            else:
                failure, data = _request(API + '/RenewToken', opener,
                                         {'access-token': values['DHAN_ACCESS_TOKEN'], 'dhanClientId': values['DHAN_CLIENT_ID']}, renew_response=True)
                result = failure or _save_response(env_path, data, values, renewed=True)
    except Exception:
        result = _error('Token renewal failed. Configuration was not saved; run login if needed.')
    return _emit(result, quiet)


def _warning(values):
    global _warned
    if not _warned and (values.get('DHAN_PIN') or values.get('DHAN_TOTP_SECRET')):
        print('Warning: PIN plus TOTP secret on disk means full account access to anyone with the file.')
        _warned = True

def _hidden(prompt):
    # Fail closed rather than allowing getpass's echoed-input fallback.
    with warnings.catch_warnings():
        warnings.simplefilter('error', getpass.GetPassWarning)
        return getpass.getpass(prompt)


def _login(env_path, opener, interactive):
    values = read_env(env_path)
    if not values.get('DHAN_CLIENT_ID'):
        return _result('NOT_CONFIGURED', message='Set DHAN_CLIENT_ID in .env before login.')
    if not interactive and not (values.get('DHAN_PIN') and values.get('DHAN_TOTP_SECRET')):
        return _result('EXPIRED', message=EXPIRED_MESSAGE)
    _warning(values)
    pin = values.get('DHAN_PIN') or _hidden('Dhan PIN: ')
    code = totp(values['DHAN_TOTP_SECRET']) if values.get('DHAN_TOTP_SECRET') else _hidden('6-digit authenticator code: ')
    values.update(DHAN_PIN=pin, _totp=code)
    if not pin or not pin.isascii() or not pin.isdigit():
        return _error('Invalid DHAN_PIN.')
    if len(code) != 6 or not code.isascii() or not code.isdigit():
        return _error('Invalid TOTP code; enter six digits.')
    query = urllib.parse.urlencode({'dhanClientId': values['DHAN_CLIENT_ID'], 'pin': pin, 'totp': code})
    failure, data = _request(AUTH + '?' + query, opener, method='POST')
    if failure:
        return failure
    token = _response_token(data)
    if token is None:
        return _error('Dhan login returned no valid accessToken.')
    # Complete all network checks before the atomic commit: even a profile timeout
    # must leave the original .env untouched. Display status after saving.
    checked = _status(values, opener, token=token)
    if checked['status'] != 'VALID':
        return checked
    result = _save_response(env_path, data, values)
    if interactive:
        _emit(checked, profile=True)
    return result


def login(env_path=None, opener=None, quiet=False):
    try:
        result = _login(env_path, opener, interactive=True)
    except (Exception, KeyboardInterrupt):
        result = _error('Login failed or cancelled. Check the configured fields and try again.')
    return _emit(result, quiet)


def set_token(env_path=None, opener=None, quiet=False):
    try:
        token = _hidden('Paste Dhan Web access token (hidden): ').strip()
        if not _token_ok(token):
            return _emit(_error('Invalid DHAN_ACCESS_TOKEN.'), quiet)
        result = _status(read_env(env_path), opener, token=token)
        if result['status'] == 'VALID':
            write_token(env_path, token, result['valid_until'])
            result['message'] = 'Token saved. Token valid until ' + result['valid_until']
    except (Exception, KeyboardInterrupt):
        result = _error('Token validation or save failed. Configuration was not saved.')
    return _emit(result, quiet)


def ensure(env_path=None, opener=None) -> dict:
    """No prompts. Renew an active token or use explicit on-disk login opt-ins."""
    try:
        result = renew(env_path, opener, quiet=True)
        if result['status'] in ('EXPIRED', 'NOT_CONFIGURED'):
            values = read_env(env_path)
            if values.get('DHAN_CLIENT_ID') and values.get('DHAN_PIN') and values.get('DHAN_TOTP_SECRET'):
                result = _login(env_path, opener, interactive=False)
        return result
    except Exception:
        return _error('Dhan token check failed. Run Dhan Token Status.cmd.')


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        # argparse normally echoes invalid arguments, which may be a mistaken paste.
        self.exit(1, 'Invalid command or options. Run --help.\n')


def main(argv=None, env_path=None, opener=None):
    parser = _Parser(description=__doc__)
    parser.add_argument('command', choices=('status', 'renew', 'login', 'set-token'))
    parser.add_argument('--if-under-hours', type=float, default=20)
    args = parser.parse_args(argv)
    commands = {'status': status, 'renew': renew, 'login': login, 'set-token': set_token}
    kwargs = {'if_under_hours': args.if_under_hours} if args.command == 'renew' else {}
    result = commands[args.command](env_path, opener, **kwargs)
    return 0 if result['status'] in ('VALID', 'RENEWED', 'LOGGED_IN') else 2 if result['status'] in ('EXPIRED', 'NOT_CONFIGURED') else 1


if __name__ == '__main__':
    sys.exit(main())
