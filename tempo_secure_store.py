"""Native credential storage; never fall back to a plaintext password backend."""
import configparser
from contextlib import contextmanager
import hmac
import importlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import threading

SERVICE = 'TEMPO/HuggingFace'
ACCOUNT = 'active-token'
BROWSER_SERVICE = 'TEMPO/HuggingFace/BrowserSession'
_LOCK = threading.RLock()
_pending_refresh = None


class CredentialStorageError(RuntimeError):
    """Safe, actionable errors that never include a credential/backend exception."""


class CredentialMigrationRequired(CredentialStorageError):
    """A protected write must migrate or clean up the active credential."""


class InvalidSavedSession(CredentialStorageError):
    """The current browser session needs to be replaced."""


@contextmanager
def _write_lock():
    from filelock import FileLock, Timeout
    from tempo_config import CONFIG_DIR
    try:
        with FileLock(str(Path(CONFIG_DIR) / '.credential-lock'), timeout=20):
            yield
    except Timeout:
        raise CredentialStorageError('Another TEMPO window is updating the saved account. Try again shortly.') from None


def _decode(value):
    if value is None:
        return None
    from tempo_oauth import OAuthSession
    try:
        record = json.loads(value)
        if record.pop('version') != 1:
            raise ValueError('Unknown credential version.')
        return OAuthSession(**record)
    except (AttributeError, TypeError, ValueError, KeyError):
        raise InvalidSavedSession('The saved browser session could not be read. Sign in again in Account Setup.') from None


def _encode(session):
    from dataclasses import asdict
    return json.dumps({'version': 1, **asdict(session)}, separators=(',', ':'))


def _access_token(credential):
    return credential if credential is None or isinstance(credential, str) else credential.access_token


def native_backend():
    try:
        if sys.platform == 'win32':
            backend = importlib.import_module('keyring.backends.Windows').WinVaultKeyring()
            backend.persist = 'local machine'
        elif sys.platform == 'darwin':
            backend = importlib.import_module('keyring.backends.macOS').Keyring()
            backend.keychain = None
        elif sys.platform.startswith('linux'):
            backend = importlib.import_module('keyring.backends.SecretService').Keyring()
            backend.appid = 'TEMPO'
        else:
            raise RuntimeError('Unsupported platform.')
        if backend.priority <= 0:
            raise RuntimeError('No native credential storage.')
        return backend
    except Exception:
        raise CredentialStorageError('Secure credential storage is unavailable. Install TEMPO’s credential-storage dependency and unlock your operating system’s credential store, then retry.') from None


def _read(backend, service=SERVICE):
    try:
        token = backend.get_password(service, ACCOUNT)
        if token is not None and (not isinstance(token, str) or not token.strip()):
            raise ValueError('Invalid stored credential.')
        return token
    except Exception:
        raise CredentialStorageError('The saved account could not be read from secure storage. Unlock your operating system’s credential store and retry.') from None


def _write_verified(backend, token, service=SERVICE):
    previous = _read(backend, service)
    try:
        backend.set_password(service, ACCOUNT, token)
        saved = backend.get_password(service, ACCOUNT)
        if not isinstance(saved, str) or not hmac.compare_digest(saved, token):
            raise ValueError('Credential read-back failed.')
    except Exception:
        restored = False
        try:
            if previous is None:
                if backend.get_password(service, ACCOUNT) is not None:
                    backend.delete_password(service, ACCOUNT)
            else:
                backend.set_password(service, ACCOUNT, previous)
            restored = _read(backend, service) == previous
        except Exception:
            pass
        message = 'The token could not be saved and verified in secure storage. Unlock the credential store and retry.'
        if not restored:
            message += ' The previous saved credential could not be restored; reconnect your account.'
        raise CredentialStorageError(message) from None


def _delete_verified(backend, service):
    try:
        backend.delete_password(service, ACCOUNT)
    except Exception:
        # A backend can delete successfully but lose its acknowledgement.
        if _read(backend, service) is not None:
            raise CredentialStorageError('The saved token could not be removed. Unlock secure storage and retry.') from None
    if _read(backend, service) is not None:
        raise CredentialStorageError('Secure storage still contains the saved token. Retry removal.')


def legacy_paths():
    from huggingface_hub import constants
    return Path(constants.HF_TOKEN_PATH), Path(constants.HF_STORED_TOKENS_PATH)


def _snapshot(path):
    if path.is_symlink():
        raise CredentialStorageError('A legacy credential file is a symbolic link. Resolve the link before migrating your account.')
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return None
    except Exception:
        raise CredentialStorageError('A legacy credential file could not be read. Check its permissions and retry account migration.') from None


def _unchanged(path, snapshot):
    if _snapshot(path) != snapshot:
        raise CredentialStorageError('A legacy credential file changed during migration. Close other Hugging Face sign-in operations and retry.')


def _replace_legacy(path, snapshot, replacement):
    _unchanged(path, snapshot)
    if replacement is None:
        path.unlink()
        return
    temporary = None
    try:
        fd, temporary = tempfile.mkstemp(prefix='.tempo-credentials-', dir=path.parent)
        with os.fdopen(fd, 'wb') as stream:
            stream.write(replacement); stream.flush(); os.fsync(stream.fileno())
        _unchanged(path, snapshot)
        os.replace(temporary, path)
    finally:
        if temporary and os.path.exists(temporary):
            os.unlink(temporary)


def remove_legacy_copies(token, *, check_only=False):
    """Remove only copies of this token, retaining unrelated Hub credentials."""
    active_path, saved_path = legacy_paths()
    try:
        saved = _snapshot(saved_path)
        if saved:
            parser = configparser.RawConfigParser()
            parser.read_string(saved.decode('utf-8'))
            changed = False
            default_token = parser.defaults().get('hf_token', '').strip()
            if default_token and hmac.compare_digest(default_token, token):
                parser.remove_option(parser.default_section, 'hf_token')
                changed = True
            for section in parser.sections():
                value = parser.get(section, 'hf_token', fallback='').strip()
                if value and hmac.compare_digest(value, token):
                    parser.remove_option(section, 'hf_token')
                    if not parser.items(section):
                        parser.remove_section(section)
                    changed = True
            if changed:
                if check_only:
                    return True
                stream = io.StringIO(); parser.write(stream)
                replacement = stream.getvalue().encode('utf-8') if parser.sections() or parser.defaults() else None
                _replace_legacy(saved_path, saved, replacement)
        active = _snapshot(active_path)
        if active and hmac.compare_digest(active.decode('utf-8').strip(), token):
            if check_only:
                return True
            _replace_legacy(active_path, active, None)
        return False
    except CredentialStorageError:
        raise
    except Exception:
        raise CredentialStorageError('The token is saved securely, but an old plaintext copy could not be removed. Check the legacy credential-file permissions and retry. The secure copy has been retained.') from None


def load_hf_token(*, migrate=False):
    """Read a saved token or browser session, with optional legacy migration."""
    with _LOCK:
        backend = native_backend()
        if migrate:
            with _write_lock():
                return _load_token(backend, migrate=True)
        return _load_token(backend, migrate=migrate)


def _load_token(backend, *, migrate):
    # A personal token written by an earlier TEMPO build supersedes a browser
    # session, including after downgrading and signing in to a different account.
    credential = _read(backend) or _decode(_read(backend, BROWSER_SERVICE))
    if credential:
        token = _access_token(credential)
        if migrate:
            remove_legacy_copies(token)
        elif remove_legacy_copies(token, check_only=True):
            raise CredentialMigrationRequired('The saved token needs secure-storage migration. The existing sign-in will be preserved until the secure copy is verified.')
        return credential
    active_path, _ = legacy_paths()
    original = _snapshot(active_path)
    if not original:
        return None
    if not migrate:
        raise CredentialMigrationRequired('The saved token needs secure-storage migration. The existing sign-in will be preserved until the secure copy is verified.')
    try:
        token = original.decode('utf-8').strip()
    except Exception:
        raise CredentialStorageError('The legacy token could not be read. Reconnect your account with a valid token.') from None
    if not token or len(token) > 1024 or any(character.isspace() for character in token):
        raise CredentialStorageError('The legacy token is invalid. Reconnect your account with a valid token.')
    _write_verified(backend, token)
    _unchanged(active_path, original)
    remove_legacy_copies(token)
    return token


def save_hf_token(token, *, session=None):
    global _pending_refresh
    if not isinstance(token, str) or not token or len(token) > 1024 or any(character.isspace() for character in token):
        raise CredentialStorageError('Enter a valid Hugging Face token before saving.')
    if session is not None and session.access_token != token:
        raise CredentialStorageError('The browser session changed. Sign in again before saving.')
    with _LOCK, _write_lock():
        backend = native_backend()
        # Secure the previous TEMPO sign-in before switching accounts.
        try:
            previous = _load_token(backend, migrate=True)
        except InvalidSavedSession:
            previous = None  # A fresh, verified sign-in can replace a damaged record.
        if session is not None:
            _write_verified(backend, _encode(session), BROWSER_SERVICE)
            if isinstance(previous, str):
                _delete_verified(backend, SERVICE)
        else:
            _write_verified(backend, token)
            if _read(backend, BROWSER_SERVICE) is not None:
                _delete_verified(backend, BROWSER_SERVICE)
        _pending_refresh = None
        remove_legacy_copies(token)


def refresh_hf_session(session):
    """Renew a session once across workers and instances of TEMPO."""
    from queue import SimpleQueue

    # Startup and cloud reads run on daemon workers. Finish committing any token
    # rotation even if the user closes the window during the provider request.
    result = SimpleQueue()

    def refresh_and_save():
        global _pending_refresh
        try:
            from tempo_oauth import SignInRequired, refresh_session
            with _LOCK, _write_lock():
                backend = native_backend()
                current = None if _read(backend) else _decode(_read(backend, BROWSER_SERVICE))
                if current is None or current.session_id != session.session_id:
                    raise SignInRequired()
                if current.needs_refresh():
                    if _pending_refresh is None or _pending_refresh[0] != current:
                        _pending_refresh = (current, refresh_session(current))
                    renewed = _pending_refresh[1]
                    _write_verified(backend, _encode(renewed), BROWSER_SERVICE)
                    _pending_refresh = None
                    current = renewed
        except Exception as error:
            result.put((None, error))
        else:
            result.put((current, None))

    worker = threading.Thread(target=refresh_and_save, name='TEMPO credential renewal', daemon=False)
    worker.start()
    worker.join()
    current, error = result.get()
    if error is not None:
        raise error
    return current


def delete_hf_token():
    """Safely remove the active Hugging Face token from native secure storage."""
    global _pending_refresh
    with _LOCK, _write_lock():
        backend = native_backend()
        token = _read(backend)
        browser = _read(backend, BROWSER_SERVICE)
        if token is None and browser is None:
            token = _load_token(backend, migrate=True)
        if isinstance(token, str):
            remove_legacy_copies(token)
        if browser is not None:
            try:
                session = _decode(browser)
            except InvalidSavedSession:
                session = None  # An unreadable record can still be removed.
            if session is not None:
                remove_legacy_copies(session.access_token)
            _delete_verified(backend, BROWSER_SERVICE)
        if isinstance(token, str):
            _delete_verified(backend, SERVICE)
        _pending_refresh = None
