"""Pinned release discovery and bounded, verified extraction; no implicit network calls."""
import hashlib
import json
import platform
import re
import stat
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

REPOSITORY = 'aledige63/MiniMax-H3-Compiler-Lite'
RELEASES = 'https://api.github.com/repos/' + REPOSITORY + '/releases/latest'
DOWNLOADS = 'https://github.com/' + REPOSITORY + '/releases/download/'
PROTOCOL = 1
MAX_ARCHIVE = 64 * 1024 * 1024
MAX_EXPANDED = 128 * 1024 * 1024
MAX_METADATA = 1024 * 1024


class UpdateError(ValueError):
    pass


def version(value):
    match = re.fullmatch(r'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)', str(value))
    if not match:
        raise UpdateError('Versione di aggiornamento non valida.')
    return tuple(map(int, match.groups()))


def target_platform():
    system, machine = platform.system(), platform.machine().lower()
    if system == 'Windows' and machine in {'amd64', 'x86_64'}:
        return 'windows-x64'
    if system == 'Darwin' and machine == 'arm64':
        return 'macos-arm64'
    raise UpdateError('Aggiornamenti disponibili per Windows x64 e Mac Apple Silicon.')


def sha256(path):
    with Path(path).open('rb') as file:
        return hashlib.file_digest(file, 'sha256').hexdigest()


def safe_url(url, *, redirect=False):
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != 'https' or parsed.username or parsed.password or parsed.port not in {None, 443} or parsed.fragment:
        raise UpdateError('Indirizzo di aggiornamento non consentito.')
    if url == RELEASES:
        return url
    if parsed.hostname == 'github.com' and parsed.path.startswith('/' + REPOSITORY + '/releases/download/'):
        return url
    if redirect and parsed.hostname in {'release-assets.githubusercontent.com', 'objects.githubusercontent.com'}:
        return url
    raise UpdateError('Scaricamento consentito soltanto dal repository ufficiale.')


class ReleaseRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, message, headers, new_url):
        safe_url(new_url, redirect=True)
        return super().redirect_request(request, fp, code, message, headers, new_url)


class GithubReleases:
    def read(self, url, limit, destination=None, progress=None):
        safe_url(url)
        request = urllib.request.Request(url, headers={'User-Agent': 'MiniMax-H3-Compiler-Lite-Updater/1',
                                                      'Accept': 'application/vnd.github+json' if url == RELEASES else 'application/octet-stream'})
        try:
            with urllib.request.build_opener(ReleaseRedirect()).open(request, timeout=30) as response:
                safe_url(response.url, redirect=True)
                length = response.headers.get('Content-Length')
                if length and int(length) > limit:
                    raise UpdateError('Pacchetto di aggiornamento troppo grande.')
                chunks, total = [], 0
                output = Path(destination).open('xb') if destination else None
                try:
                    while chunk := response.read(64 * 1024):
                        total += len(chunk)
                        if total > limit:
                            raise UpdateError('Pacchetto di aggiornamento troppo grande.')
                        if output:
                            output.write(chunk)
                        else:
                            chunks.append(chunk)
                        if progress:
                            progress(total)
                finally:
                    if output:
                        output.close()
                return b''.join(chunks) if destination is None else total
        except UpdateError:
            raise
        except (OSError, ValueError, urllib.error.URLError):
            raise UpdateError('Connessione agli aggiornamenti non riuscita. Controlla Internet e riprova.') from None

    def discover(self, current, target):
        try:
            release = json.loads(self.read(RELEASES, MAX_METADATA))
            if release.get('draft') or release.get('prerelease'):
                raise UpdateError('La versione proposta non è una release stabile.')
            latest = release['tag_name'].removeprefix('v')
            if version(latest) <= version(current):
                return None
            assets = release['assets']
            name = 'UPDATE-MANIFEST.json'
            matching = [a for a in assets if a['name'] == name]
            if len(matching) != 1:
                raise UpdateError('La nuova release non contiene il manifesto per l’aggiornamento assistito.')
            asset = matching[0]
            expected_url = DOWNLOADS + 'v' + latest + '/' + name
            if asset['browser_download_url'] != expected_url or asset['size'] > MAX_METADATA:
                raise UpdateError('Manifesto di aggiornamento non valido.')
            content = self.read(expected_url, MAX_METADATA)
            digest = asset.get('digest')
            if not isinstance(digest, str) or digest != 'sha256:' + hashlib.sha256(content).hexdigest():
                raise UpdateError('Il manifesto non corrisponde al checksum della release ufficiale.')
            manifest = json.loads(content)
            if manifest.get('version') != latest or manifest.get('protocol') != PROTOCOL or manifest.get('database_schema') != 8:
                raise UpdateError('Questa release richiede una procedura di aggiornamento diversa. La versione attuale è conservata.')
            package = manifest['packages'][target]
            filename = f'MiniMax-H3-Compiler-Lite-{latest}-{target}.zip'
            if package['file'] != filename or not re.fullmatch(r'[0-9a-f]{64}', package['sha256']) or not 1 <= package['bytes'] <= MAX_ARCHIVE:
                raise UpdateError('Dati del pacchetto di aggiornamento non validi.')
            asset_matches = [a for a in assets if a['name'] == filename]
            url = DOWNLOADS + 'v' + latest + '/' + filename
            if len(asset_matches) != 1 or asset_matches[0]['browser_download_url'] != url or asset_matches[0]['size'] != package['bytes']:
                raise UpdateError('Pacchetto della piattaforma non disponibile o incompleto.')
            if asset_matches[0].get('digest') != 'sha256:' + package['sha256']:
                raise UpdateError('Il checksum del pacchetto non corrisponde alla release ufficiale.')
            return {'version': latest, 'platform': target, 'file': filename, 'bytes': package['bytes'],
                    'sha256': package['sha256'], 'url': url, 'notes': str(release.get('body') or '')[:12000]}
        except UpdateError:
            raise
        except (KeyError, TypeError, ValueError):
            raise UpdateError('Metadati della release incompleti o non validi.') from None


def safe_member(name):
    p = PurePosixPath(name)
    parts = p.parts
    if not name or p.is_absolute() or str(p) != name or '\\' in name or ':' in name or '..' in parts:
        raise UpdateError('Il pacchetto contiene un percorso non consentito.')
    if any(part.endswith((' ', '.')) or re.fullmatch(r'(?i)(?:con|prn|aux|nul|com[0-9]|lpt[0-9])(?:\..*)?', part) for part in parts):
        raise UpdateError('Il pacchetto contiene un nome non compatibile.')
    if {'.git', '.venv', '.updates', 'data', 'models', '__pycache__'} & set(parts):
        raise UpdateError('Il pacchetto contiene dati o file non distribuibili.')
    return p


def extract_package(archive, destination, offer):
    archive, destination = Path(archive), Path(destination)
    if archive.stat().st_size != offer['bytes'] or sha256(archive) != offer['sha256']:
        raise UpdateError('Il pacchetto scaricato non supera la verifica del checksum.')
    if destination.is_symlink() or destination.parent.is_symlink() or destination.parent.parent.is_symlink():
        raise UpdateError('La destinazione dell’aggiornamento non può contenere collegamenti.')
    if destination.exists():
        raise UpdateError('La destinazione dell’aggiornamento esiste già.')
    with zipfile.ZipFile(archive) as z:
        entries = z.infolist()
        if len(entries) > 4000 or sum(e.file_size for e in entries) > MAX_EXPANDED:
            raise UpdateError('Il contenuto espanso del pacchetto supera il limite.')
        seen, names = set(), {}
        stem = offer['file'].removesuffix('.zip')
        for e in entries:
            p = safe_member(e.filename)
            if e.is_dir() or p.parts[0] != stem or len(p.parts) < 2 or stat.S_ISLNK(e.external_attr >> 16) or e.flag_bits & 1:
                raise UpdateError('Struttura del pacchetto non valida.')
            normalized = unicodedata.normalize('NFKC', e.filename).casefold()
            if normalized in seen:
                raise UpdateError('Il pacchetto contiene percorsi duplicati.')
            seen.add(normalized)
            names[str(PurePosixPath(*p.parts[1:]))] = e
        manifest_name = 'release-manifest.json'
        if manifest_name not in names or names[manifest_name].file_size > MAX_METADATA:
            raise UpdateError('Manifesto del pacchetto assente o troppo grande.')
        try:
            manifest = json.loads(z.read(names[manifest_name]))
            if manifest['version'] != offer['version'] or manifest['platform'] != offer['platform'] or manifest.get('update_protocol') != PROTOCOL or manifest.get('database_schema') != 8:
                raise UpdateError('Pacchetto incompatibile con questa installazione.')
            if set(names) != set(manifest['files']) | {manifest_name}:
                raise UpdateError('Il contenuto del pacchetto differisce dal manifesto.')
            required = {'VERSION', 'start.py', 'requirements.lock', 'requirements-asr.txt', 'scripts/launcher.py', 'scripts/guided_server.py',
                        'scripts/update_runtime.py', 'app/api.py', 'app/updates.py', 'app/static/index.html'}
            if not required <= set(names):
                raise UpdateError('Pacchetto incompleto per l’aggiornamento assistito.')
            for name, metadata in manifest['files'].items():
                safe_member(name)
                b = z.read(names[name])
                if len(b) != metadata['bytes'] or hashlib.sha256(b).hexdigest() != metadata['sha256']:
                    raise UpdateError('Un file del pacchetto non supera la verifica del checksum.')
            if z.read(names['VERSION']).decode().strip() != offer['version']:
                raise UpdateError('La versione del pacchetto non corrisponde alla release.')
        except (KeyError, TypeError, ValueError, zipfile.BadZipFile) as error:
            if isinstance(error, UpdateError):
                raise
            raise UpdateError('Manifesto del pacchetto non valido.') from None
        # All paths and hashes are validated before creating any extracted file.
        destination.mkdir(parents=True, mode=0o700)
        for name, entry in names.items():
            path = destination / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as f:
                f.write(z.read(entry))
            path.chmod(0o755 if name.endswith('.command') else 0o644)
    return manifest
