"""Read an inert Stage package. No database, models, URLs or project code."""
import hashlib
import json
import math
import re
import stat
import time
import unicodedata
from fractions import Fraction
from pathlib import PurePosixPath
from zipfile import ZipFile, BadZipFile

from PIL import Image

from app.direction import GuideUsage, GuideMapping
from app.store import StoreError

MAX_PACKAGE_BYTES = 1024 ** 3
MAX_MANIFEST_BYTES = 1024 ** 2
MAX_FILES = 64


def fail(message):
    raise StoreError('stage_invalid', message, 422)


def sha(path):
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def read_json(data):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result: fail('Il JSON Stage contiene chiavi duplicate.')
            result[key] = value
        return result
    def constant(value):
        fail('Il JSON Stage contiene numeri non finiti.')
    try:
        value = json.loads(data.decode('utf-8-sig'), object_pairs_hook=pairs, parse_constant=constant)
        def finite(item, depth=0):
            if depth > 50: fail('Il manifest Stage è troppo annidato.')
            if isinstance(item, float) and not math.isfinite(item): constant(item)
            if isinstance(item, dict):
                for v in item.values(): finite(v, depth + 1)
            elif isinstance(item, list):
                for v in item: finite(v, depth + 1)
        finite(value)
        return value
    except (ValueError, UnicodeError, RecursionError):
        fail('Il manifest Stage non è un JSON UTF-8 valido.')


def plain(value, label, maximum=1000):
    if not isinstance(value, str) or not value.strip() or len(value) > maximum or any(ord(c) < 32 or c in '<>{}' for c in value):
        fail(label + ': serve testo su una riga, senza marcatori riservati.')
    return value


def number(value, label, minimum=0):
    if type(value) not in (int, float) or not math.isfinite(value) or value < minimum:
        fail(label + ': numero non valido.')
    return value


def integer(value, label, minimum=0):
    if type(value) is not int or value < minimum: fail(label + ': intero non valido.')
    return value


def inspect_video(path):
    import av
    started = time.monotonic()
    try:
        with path.open('rb') as source, av.open(source, options={'protocol_whitelist': 'pipe', 'format_whitelist': 'mov'}) as container:
            if len(container.streams.video) != 1 or 'mov' not in container.format.name.split(','): fail('La guida Stage deve essere un MP4 leggibile.')
            stream = container.streams.video[0]
            if not stream.average_rate: fail('Il Video Stage non dichiara gli fps.')
            rate = Fraction(stream.average_rate)
            if not 0 < rate <= 240 or stream.width * stream.height > 4096 * 2160: fail('Risoluzione o fps del Video Stage fuori limite.')
            count, first, last = 0, None, None
            for frame in container.decode(stream):
                if time.monotonic() - started > 30 or count > 3600: fail('Il Video Stage supera il limite di verifica.')
                if frame.pts is None or frame.width * frame.height > 4096 * 2160: fail('Fotogrammi Stage non validi.')
                timestamp = float(frame.pts * frame.time_base)
                if abs(timestamp - count / float(rate)) > 0.0001: fail('Il Video Stage deve avere fps costanti e origine zero.')
                if first is None: first = frame.to_image()
                last = frame
                count += 1
            if not count: fail('Il Video Stage non contiene fotogrammi.')
            duration = float(last.pts * last.time_base) + (float(last.duration * last.time_base) if last.duration else 1 / float(rate))
            if not 2 <= duration <= 15 + 0.0001: fail('La guida Video Stage deve durare da 2 a 15 secondi.')
            return dict(width=stream.width, height=stream.height, fps=rate, frame_count=count, duration_s=duration,
                        codec=stream.codec_context.name, has_audio=bool(container.streams.audio), first=first, last=last.to_image())
    except StoreError:
        raise
    except (av.FFmpegError, OSError, ValueError, OverflowError):
        fail('Il Video Stage non è decodificabile.')


def inspect_package(zip_path, folder):
    """Extract checked regular files into a caller-owned private directory."""
    try:
        return _inspect(zip_path, folder)
    except StoreError:
        raise
    except (BadZipFile, KeyError, TypeError, ValueError, OSError, OverflowError, NotImplementedError, Image.DecompressionBombError):
        fail('Pacchetto Stage incompleto o non valido. Nessun dato del cut è stato modificato.')


def _inspect(zip_path, folder):
    if zip_path.stat().st_size > MAX_PACKAGE_BYTES: fail('Il pacchetto Stage supera 1 GiB.')
    with ZipFile(zip_path) as archive:
        entries = archive.infolist()
        if not entries or len(entries) > MAX_FILES or sum(e.file_size for e in entries) > MAX_PACKAGE_BYTES:
            fail('Il pacchetto Stage supera i limiti di file o dimensione estratta.')
        names = set()
        for entry in entries:
            name = entry.filename.rstrip('/') if entry.is_dir() else entry.filename
            path = PurePosixPath(name)
            key = unicodedata.normalize('NFKC', name).casefold()
            mode = entry.external_attr >> 16
            if (not name or path.is_absolute() or '\\' in name or ':' in name
                    or any(p in {'', '.', '..'} or p.endswith((' ', '.')) for p in name.split('/'))
                    or any(re.fullmatch(r'(?i)(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?', p) for p in path.parts)
                    or any(ord(c) < 32 or c in '<>"|?*' for c in entry.filename) or key in names
                    or stat.S_ISLNK(mode) or stat.S_IFMT(mode) not in (0, stat.S_IFDIR if entry.is_dir() else stat.S_IFREG)
                    or entry.is_dir() and entry.file_size != 0
                    or entry.flag_bits & 1):
                fail('Il pacchetto Stage contiene percorsi o file non sicuri.')
            names.add(key)
        info = archive.getinfo('manifest.json')
        if info.file_size > MAX_MANIFEST_BYTES: fail('Il manifest Stage supera 1 MiB.')
        manifest_bytes = archive.read(info)
        manifest = read_json(manifest_bytes)
        if not isinstance(manifest, dict) or manifest.get('format') != 'stage-compiler-package' or type(manifest.get('schema_version')) is not int or manifest['schema_version'] != 1:
            fail('Versione del pacchetto Stage non supportata.')
        from uuid import UUID
        UUID(manifest['export_id'])
        from datetime import datetime
        if datetime.fromisoformat(manifest['created_at'].replace('Z', '+00:00')).tzinfo is None: fail('La data Stage deve includere il fuso orario.')
        producer, origin = manifest['producer'], manifest['origin']
        for key in ['name', 'version']: plain(producer[key], 'Produttore Stage')
        for key in ['project_id', 'shot_id', 'project_name', 'shot_name']: plain(origin[key], 'Provenienza Stage')
        assets, figures, guides = manifest['assets'], manifest['figures'], manifest['guides']
        if not isinstance(assets, list) or not isinstance(figures, list) or not isinstance(guides, list) or not 1 <= len(guides) <= 12 or len(figures) > 64:
            fail('Elenchi di asset, figure o guide Stage non validi.')
        by_id, paths = {}, set()
        for asset in assets:
            identity = plain(asset['id'], 'ID asset', 200)
            if identity in by_id or asset['path'] in paths: fail('Gli asset Stage devono avere ID e percorsi univoci.')
            by_id[identity] = asset; paths.add(asset['path'])
            if asset['path'] == 'manifest.json': fail('Il manifest non può essere un asset.')
            if asset['kind'] not in {'image', 'video', 'text', 'json'}: fail('Tipo di asset Stage non supportato.')
            size = integer(asset['bytes'], 'Dimensione asset')
            limit = {'image': 25 * 1024 ** 2, 'video': 300 * 1024 ** 2, 'text': 100000, 'json': MAX_PACKAGE_BYTES}[asset['kind']]
            if size > limit or archive.getinfo(asset['path']).file_size != size: fail('Dimensioni dei file Stage incoerenti o fuori limite.')
            if not re.fullmatch('[a-f0-9]{64}', asset['sha256']): fail('Checksum Stage non valido.')
        if {e.filename for e in entries if not e.is_dir()} != paths | {'manifest.json'}: fail('Il pacchetto Stage contiene file non dichiarati.')
        for asset in assets:
            destination = folder / asset['path']; destination.parent.mkdir(parents=True, exist_ok=True)
            total = 0; digest = hashlib.sha256()
            with archive.open(asset['path']) as source, destination.open('xb') as target:
                while chunk := source.read(1024 * 1024):
                    total += len(chunk)
                    if total > asset['bytes']: fail('Dimensione estratta Stage incoerente.')
                    digest.update(chunk); target.write(chunk)
            if total != asset['bytes'] or digest.hexdigest() != asset['sha256']: fail('Un checksum del pacchetto Stage non corrisponde al file.')
        (folder / 'manifest.json').write_bytes(manifest_bytes)
    labels, figure_ids = set(), set()
    for figure in figures:
        identity = plain(figure['id'], 'ID figura', 200)
        label = plain(figure['guide_label'], 'Etichetta figura', 200)
        key = label.strip().casefold()
        if identity in figure_ids or key in labels or figure.get('mapping_required') is not True: fail('Figure Stage duplicate o prive di mapping esplicito.')
        figure_ids.add(identity); labels.add(key)
        for state_key in ['initial_state', 'final_state']:
            state = figure.get(state_key)
            if state is None:
                if state_key == 'initial_state': fail('Manca lo stato iniziale di una figura Stage.')
                continue
            number(state['time_s'], 'Tempo dello stato')
            if state_key == 'initial_state' and state['time_s'] != 0: fail('Lo stato iniziale Stage deve riferirsi al tempo zero.')
            if state['presence'] not in {'in_frame', 'partially_in_frame', 'out_of_frame', 'unknown'}: fail('Presenza Stage non valida.')
            pose = state.get('pose') or {}
            if pose and not pose.get('description_en', '').strip(): fail('Una posa Stage richiede la descrizione inglese.')
    media = {}; texts = {}; timeline = manifest.get('timeline')
    for asset in assets:
        path = folder / asset['path']
        if asset['kind'] in {'image', 'video'}:
            plain(asset['description_en'], 'Descrizione del media', 6000)
            width, height = integer(asset['width'], 'Larghezza', 1), integer(asset['height'], 'Altezza', 1)
            ratio = asset['aspect_ratio'].split(':')
            if len(ratio) != 2 or Fraction(int(ratio[0]), int(ratio[1])) != Fraction(width, height): fail('Rapporto del media Stage incoerente.')
        if asset['kind'] == 'image':
            with Image.open(path) as image:
                if image.format not in {'PNG', 'JPEG', 'WEBP'} or image.width * image.height > 40000000 or getattr(image, 'n_frames', 1) != 1:
                    fail('Immagine Stage non supportata.')
                mime = Image.MIME[image.format]
                if mime != asset['mime_type'] or image.size != (width, height): fail('Metadati immagine Stage incoerenti.')
                image.verify()
            with Image.open(path) as image: image.load()
            media[asset['id']] = dict(width=width, height=height, mime=mime)
        elif asset['kind'] == 'video':
            if asset['mime_type'] != 'video/mp4' or not timeline: fail('Il Video Stage richiede timeline e MIME MP4.')
            actual = inspect_video(path); rate = Fraction(integer(timeline['fps']['numerator'], 'Fps', 1), integer(timeline['fps']['denominator'], 'Denominatore fps', 1))
            count = integer(timeline['frame_count'], 'Numero frame', 2)
            duration = number(timeline['duration_s'], 'Durata video', 2)
            number(timeline['scene_duration_s'], 'Durata scena', 0.000001)
            if (actual['fps'] != rate or count != actual['frame_count'] or (width, height) != (actual['width'], actual['height'])
                    or abs(actual['duration_s'] - duration) > 1 / float(rate) + 1e-6 or abs(count / float(rate) - duration) > 1e-6
                    or timeline['sampling'] not in {'endpoint_inclusive', 'frame_time'}): fail('Timeline Stage diversa dal Video reale.')
            media[asset['id']] = actual
        elif asset['kind'] == 'text':
            if asset['mime_type'].split(';')[0].strip() != 'text/plain': fail('MIME del testo Stage non valido.')
            texts[asset['id']] = path.read_bytes().decode('utf-8-sig')
            if any(ord(c) < 32 and c not in '\r\n\t' for c in texts[asset['id']]): fail('Il testo Stage contiene caratteri di controllo non validi.')
        elif asset['mime_type'] != 'application/json': fail('MIME JSON Stage non valido.')
    keys = set()
    for guide in guides:
        asset = by_id[guide['asset_id']]
        kind = asset['kind']; role = guide['role']; ids = guide['figure_ids']
        key = (guide['asset_id'], role, guide.get('reference_phase'), guide.get('anchor'))
        if key in keys or not isinstance(ids, list) or len(ids) != len(set(ids)) or not set(ids) <= figure_ids or len(ids) > 12:
            fail('Riferimenti o figure delle guide Stage non validi.')
        keys.add(key)
        if kind == 'video':
            if role not in {'camera', 'subject_motion', 'camera_and_subject_motion'} or guide.get('clip_scope') != 'full_action': fail('Ruolo o copertura del Video Stage non supportati.')
            if (role == 'camera' and ids) or (role != 'camera' and not ids): fail('Il ruolo del Video Stage non coincide con le figure da associare.')
        elif kind == 'image':
            if role not in {'initial_composition', 'composition_previz', 'frame_anchor'} or guide.get('reference_phase') not in {'opening', 'closing', 'unspecified'}:
                fail('Ruolo o fase della Picture Stage non supportati.')
            if role == 'initial_composition' and guide['reference_phase'] != 'opening': fail('La composizione iniziale deve avere fase opening.')
            if role == 'initial_composition' and not ids: fail('La composizione iniziale Stage richiede figure da associare; per un’immagine finale effettiva usa un frame anchor esplicito.')
            if role == 'frame_anchor':
                if guide.get('anchor') not in {'first', 'last'} or not str(guide.get('workflow', '')).strip(): fail('Il frame anchor Stage richiede estremo e workflow espliciti.')
                if guide['reference_phase'] != {'first': 'opening', 'last': 'closing'}[guide['anchor']]: fail('Fase e frame anchor Stage incoerenti.')
            elif any(guide.get(k) is not None for k in ['anchor', 'workflow']): fail('Parametri frame anchor presenti su una composizione Stage.')
            if guide['reference_phase'] == 'closing' and any(not f.get('final_state') for f in figures if f['id'] in ids): fail('Una guida finale richiede lo stato finale delle figure.')
            number(guide['scene_time_s'], 'Tempo scena PNG')
            if guide['reference_phase'] == 'closing' and any(abs(f['final_state']['time_s'] - guide['scene_time_s']) > 1e-6 for f in figures if f['id'] in ids):
                fail('Lo stato finale delle figure non coincide con il tempo della Picture finale.')
            if timeline and any(a['kind'] == 'video' for a in assets):
                index = integer(guide['source_frame_index'], 'Indice PNG')
                count = timeline['frame_count']; fps = Fraction(timeline['fps']['numerator'], timeline['fps']['denominator'])
                expected_scene = index / (count - 1) * timeline['scene_duration_s'] if timeline['sampling'] == 'endpoint_inclusive' else index / float(fps)
                if index >= count or abs(number(guide['source_time_s'], 'Timestamp PNG') - index / float(fps)) > 1e-6 or abs(number(guide['scene_time_s'], 'Tempo scena PNG') - expected_scene) > 1e-6:
                    fail('Tempi della Picture Stage incoerenti con la timeline.')
                if guide['reference_phase'] == 'opening' and index != 0 or guide['reference_phase'] == 'closing' and index != count - 1: fail('La Picture Stage non corrisponde al suo estremo dichiarato.')
            elif guide['reference_phase'] == 'opening' and guide.get('scene_time_s') != 0: fail('L’immagine iniziale Stage deve riferirsi al tempo zero.')
        else: fail('Una guida Stage deve puntare a un media.')
        prompt = texts.get(guide.get('prompt_asset_id'))
        if prompt is None:
            if kind != 'image' or guide.get('prompt_asset_id') is not None:
                fail('Il testo inglese della guida Stage non è disponibile.')
            # Only declared English metadata; never infer missing poses or camera.
            phase = guide['reference_phase']
            purpose = 'opening frame' if phase == 'opening' else 'closing frame' if phase == 'closing' else 'shot composition'
            prompt = f'Use this reference image as a guide for the {purpose}. '
            if role == 'frame_anchor': prompt += f'Use it as the declared {guide["anchor"]} frame anchor. '
            else: prompt += 'It is a previsualization, not a finished frame. '
            prompt += 'The mapped proxy figures represent their assigned Subjects; appearance comes from separate references. Do not reproduce the proxy shapes or floor grid.'
            for figure in figures:
                if figure['id'] not in ids: continue
                state = figure.get('final_state') if phase == 'closing' else figure['initial_state']
                pose = (state or {}).get('pose', {}).get('description_en')
                if pose: prompt += f' Pose of the character mapped to {figure["guide_label"]}: {pose}.'
            texts['generated:' + str(len(keys) - 1)] = prompt
        if re.search(r'<(?:Subject|Picture|Video)\b|\[Shot\b', prompt, re.I): fail('Il testo Stage contiene token H3 o Shot già risolti.')
        try:
            GuideUsage(enabled=True, prompt_en=prompt, mappings=[GuideMapping(figure=f['guide_label'], role='motion' if kind == 'video' else 'figure', subject=i + 1) for i, f in enumerate(figures) if f['id'] in ids])
        except ValueError: fail('Il testo o le etichette della guida Stage non rispettano i limiti del Compiler.')
    return dict(manifest=manifest, assets=by_id, media=media, texts=texts, folder=folder, package_sha256=sha(zip_path))


def prompt_for(record, guide):
    return record['texts'][guide['prompt_asset_id']] if guide.get('prompt_asset_id') else record['texts']['generated:' + str(record['manifest']['guides'].index(guide))]
