"""Finite Stage boilerplate compaction, authenticated by the import receipt.

Unchanged imports retain spatial, pose and timing instructions. An edited request
supersedes the imported actor timeline; custom guide notes and reference mappings
remain. Stored inputs, source text and historical prompts never change.
"""
import hashlib
import re
from app.store import digest
from app.stage_semantic import retained_guide


IMAGE_HEADER = ('Use this image as a composition guide for the {phase} frame of the shot. '
    'It is a simple 3D previsualization with stand-in shapes, not a finished frame: keep its framing, '
    'camera angle and lens, and the position, orientation and pose of the mapped characters.')
VIDEO_HEADERS = {
    'Use the reference video as a combined guide for camera movement and the mapped characters. Follow its timing and evolving framing, and the characters’ positions and orientation.',
    'Use the reference video as a combined guide for camera movement and the movement of the mapped characters. Follow its timing, trajectory, changes of orientation and evolving framing.',
}
PROP_DECLARATION = re.compile(r'^The (?P<shape>.+?) represents (?:a|an) (?P<name>.+?) in the final scene(?P<dimensions> \(about [^\n]+?\))?\. Replace it with the intended (?P=name), consistent with the scene\'s visual style; do not reproduce the (?P=shape)\.$')
GROUP_PROP_DECLARATION = re.compile(r'^The (?P<shape>(?:gray|simple 3D) blocks) represent (?:a|an) (?P<name>.+?) in the final scene(?P<dimensions> \(about [^\n]+?\))?\. Replace them with the intended (?P=name), consistent with the scene\'s visual style; do not reproduce the (?P=shape)\.$')


def prop_declaration(line):
    return PROP_DECLARATION.fullmatch(line) or GROUP_PROP_DECLARATION.fullmatch(line)


def prop_verb(shape):
    # These are the two declared Stage group shapes, not a plural-language parser.
    return 'mark' if shape.lower() in {'the gray blocks', 'the simple 3d blocks'} else 'marks'


def known_image_header(line, phase, mappings):
    header = IMAGE_HEADER.format(phase=phase)
    return line == header or (len(mappings) == 1 and line == header.replace(
        'the mapped characters.', f'the character mapped to {mappings[0].figure.strip()}.'))


def known_video_header(line, mappings):
    if line in VIDEO_HEADERS:
        return True
    # The single-character exporter names the mapped proxy in its header.
    # Accept only that exact template and the declared mapping, never free prose.
    return len(mappings) == 1 and line in {(
        'Use the reference video as a combined guide for camera movement and the movement of '
        f'the character mapped to {mappings[0].figure.strip()}. '
        'Follow its timing, trajectory, changes of orientation and evolving framing.'), (
        'Use the reference video as a combined guide for camera movement and '
        f'the character mapped to {mappings[0].figure.strip()}. '
        'Follow its timing and evolving framing, and the character’s position and orientation.')}


def compact_motion_guide(data, reference):
    if reference.role not in {'subject_motion', 'camera_and_subject_motion'}:
        return False
    original = stage_source(data, reference, 'video')
    return bool(original and original[0].splitlines() and
                known_video_header(original[0].splitlines()[0], reference.guidance.mappings))


def stage_request_base(data, original):
    """Use the same imported baseline for precedence and timeline ownership."""
    receipt = next(r for r in reversed(data.stage_imports)
                   if r.get('producer', {}).get('name') == 'Stage'
                   and any(b == original[2] for b in r.get('references', {}).values()))
    base = receipt.get('request_base')
    if not base and receipt.get('origin'):
        base = next((r.get('request_base') for r in reversed(data.stage_imports)
                     if r.get('producer', {}).get('name') == 'Stage'
                     and r.get('origin') == receipt['origin'] and r.get('request_base')), None)
    return base


def request_overrides_stage(data, reference):
    """The imported request is a starting point, never a hidden live instruction.

    Compare provenance, not the meaning/language of the user's prose. Without a
    recorded baseline, nonempty prose is user-authored. A receipt is read only;
    neither it nor the current request is rewritten during compilation.
    """
    original = stage_source(data, reference, 'video')
    if not original or not compact_motion_guide(data, reference):
        return False
    prose = re.sub(r'<[^>]+>|\[\[regia:[^]]+\]\]|\bd[1-9][0-9]*\b', '', data.request)
    if not re.search(r'[^\W\d_]', prose):
        return False
    base = stage_request_base(data, original)
    if not isinstance(base, dict):
        return True
    normalize = lambda text: ' '.join(text.split()) if isinstance(text, str) else ''
    inserted = base.get('inserted_text', base.get('source_text', ''))
    # Edits made in the import preview are already user instructions.
    if normalize(base.get('source_text', inserted)) != normalize(inserted):
        return True
    expected = base.get('request_after_sha256')
    if expected and digest(data.request) == expected and base.get('request_before_sha256', digest('')) == digest(''):
        return False
    # Whitespace alone is not an edit when the base was the whole request.
    if inserted and normalize(data.request) == normalize(inserted):
        return False
    return True


def request_timeline_source(data, reference):
    """Only a complete unchanged imported base with camera can own both timelines.

    This is provenance and exact text comparison, not semantic deduplication.
    Edited requests keep their existing priority; older/incomplete receipts keep
    the previous guide rendering. No saved receipt or input is changed.
    """
    original = stage_source(data, reference, 'video')
    if not original or not compact_motion_guide(data, reference) or request_overrides_stage(data, reference):
        return None
    base = stage_request_base(data, original)
    if (not isinstance(base, dict) or base.get('include_camera') is not True
            or not re.fullmatch(r'[a-f0-9]{64}', base.get('source_asset_sha256', '') or '')):
        return None
    source = base.get('source_text')
    if not isinstance(source, str) or not source.strip() or ' '.join(source.split()) != ' '.join(data.request.split()):
        return None
    return source


def compact_request_timeline(details, source):
    """Omit known timed guide clauses already expressed by the imported base.

    Only Stage's finite English templates are compared. Unknown clauses stay
    intact. Model action_en and manual tail notes never enter this function.
    Non-timed camera endpoints, spatial facts and support contacts remain.
    """
    canonical = lambda text: re.sub(r'\bits\b', 'their', ' '.join(text.split()))
    requested = {canonical(line) for line in source.splitlines() if line.strip()}
    relationship = 'Preserve the changing relationship between the camera and the moving character shown in the reference.'
    screen_position = 'Preserve its changing screen position and distance from the camera as shown in the reference.'
    kept, annotations = [], []
    clock = r'[0-9]+(?:\.[0-9]+)?'
    token = r'<Subject [1-9][0-9]*>'
    for line in details:
        if not re.match(r'(?:From ' + clock + r's (?:to ' + clock + r's|onward),|At approximately ' + clock + r's,)', line):
            kept.append(line); continue
        core = line
        notes = []
        for note in [relationship, screen_position]:
            if core.endswith(' ' + note):
                core = core[:-len(note)].rstrip(); notes.append(note)
        duplicate = canonical(core) in requested
        # Equivalent exporter wording for the same timed rotation.
        turn = re.fullmatch(r'(From ' + clock + r's to ' + clock + r's, ' + token + r') gradually turns approximately (' + clock + r') degrees to its own (left|right)\.', core)
        if turn:
            duplicate |= canonical(f'{turn[1]} turns about {turn[2]} degrees to their own {turn[3]}, at constant speed.') in requested
        # The guide's generic path reminder adds no new action; its actual
        # trajectory remains authoritative through the Video role and mapping.
        path = re.fullmatch(r'(From ' + clock + r's to ' + clock + r's, ' + token + r') follows the reference trajectory\.', core)
        if path:
            duplicate |= any(re.fullmatch(re.escape(path[1]) + r' moves about ' + clock + r' m to the (?:left|right)(?: \(as seen in the opening frame, about ' + clock + r' m/s\))?, at constant speed\.', text) for text in requested)
        still = re.fullmatch(r'From (' + clock + r')s onward, (' + token + r') remains stationary in the scene while the camera continues moving until (' + clock + r')s\.', core)
        if still:
            body = f'From {still[1]}s to {still[3]}s, {still[2]} stays still.'
            camera = any(re.match(r'From ' + clock + r's to ' + re.escape(still[3]) + r's, the camera ', text) for text in requested)
            duplicate |= canonical(body) in requested and camera
        if duplicate:
            annotations.extend(notes)
        else:
            kept.append(line)
    return kept + [note for note in dict.fromkeys(annotations) if note not in kept]


def motion_guide_segments(data):
    """Imported Stage motion videos cover the full cut, beginning in its first span."""
    from app.inline_direction import request_segments
    from app.direction import guide_key
    segments = request_segments(data)
    return {guide_key(ref, 'video'): segments[0]['id'] for ref in data.active_video_guides
            if compact_motion_guide(data, ref)} if segments else {}


def motion_guide_prefix(data):
    """The same full-cut Stage scope also belongs to the program without Regia."""
    from app.inline_direction import request_segments
    from app.direction import guide_key
    if request_segments(data):
        return []
    return [guide_key(ref, 'video') for ref in data.active_video_guides if compact_motion_guide(data, ref)]


def validate_motion_request(data, narrative, error):
    """Reject a guide-only replacement of source prose, before camera expansion.

    This checks missing content, not semantic translation accuracy. Historical
    saved prompts and unrecognized/custom guide formats are never rewritten.
    """
    if not any(compact_motion_guide(data, ref) for ref in data.active_video_guides):
        return
    from app.inline_direction import request_segments, SEGMENT_EVENT
    segments = request_segments(data)
    if segments:
        events = list(SEGMENT_EVENT.finditer(narrative))
        contents = {event[1]: narrative[event.end():events[i+1].start() if i+1 < len(events) else len(narrative)]
                    for i, event in enumerate(events)}
        spans = [(segment['text'], contents.get(segment['id'], '')) for segment in segments]
    else:
        spans = [(data.request, narrative)]
    for source, content in spans:
        source = re.sub(r'<[^>]+>|\[\[regia:[^]]+\]\]|#[\w-]+|\bd[1-9][0-9]*\b', '', source)
        prose = re.sub(r'\{\{[^{}]+\}\}', '', content)
        # A registered speech event may itself fulfill a dialogue-only request.
        if re.search(r'[^\W\d_]', source) and not prose.strip() and '{{dialogue:' not in content:
            raise error('Il modello ha sostituito il testo della richiesta con la sola guida Stage. '
                        'Le indicazioni aggiuntive devono essere tradotte nelle azioni, non solo nel summary. Ricompila il prompt.')


def joined(items):
    return items[0] if len(items) == 1 else ', '.join(items[:-1]) + ' and ' + items[-1]


def environment_token(data, prop):
    """Use a Subject only when it actually sources this environment Picture."""
    picture_id = prop.get('source_picture_id')
    units = [u for u in data.active_units if u.role == 'environment' and
             any(s.picture_id == picture_id for s in u.sources)] if picture_id else []
    if len(units) == 1: return units[0].token
    picture = next((p for p in data.active_pictures if p.id == picture_id), None)
    return f'<Picture {picture.slot}>' if picture else None


def adapted_environments(data):
    """Only an explicit per-cut choice relaxes the layout of an environment photo."""
    return {prop.source_picture_id for ref in [*data.active_picture_guides, *data.active_video_guides]
            for prop in ref.guidance.scene_props if prop.environment_layout == 'adapt_to_stage'}


def environment_layout_instruction(picture):
    return (f'<Picture {picture.slot}> supplies the environment design, furnishings, materials and lighting. '
            'Adapt their placement and perspective to the Stage guide; the photo does not fix the screen layout. '
            'Preserve the mapped support contacts without duplicating existing furniture.')


def human_motion_subjects(data, reference):
    characters = {u.subject for u in data.active_units if u.role == 'character'}
    return characters & {m.subject for m in reference.guidance.mappings} if reference.role in {'subject_motion', 'camera_and_subject_motion'} else set()


def compact_image_detail(line):
    """Finite wording changes; retain orientation, sizes and joint constraints."""
    framing = re.fullmatch(r'(Horizontal|Vertical) ([\d:]+) framing, (.+?) view with a (.+?) lens: (.+)', line)
    if framing:
        clauses = []
        for clause in framing[5].removesuffix('.').split('; '):
            full = re.fullmatch(r'full shot of (<Subject \d+>), from the front, facing the camera', clause)
            partial = re.fullmatch(r'partial view of (<Subject \d+>) (.+)', clause)
            if full: clause = f'{full[1]} is shown full-body, facing the camera'
            elif partial: clause = f'{partial[1]} is partially visible {partial[2]}'
            clauses.append(clause + '.')
        return f'In {framing[1].lower()} {framing[2]} framing, {framing[3]} view with a {framing[4]} lens, ' + ' '.join(clauses)
    seated = re.fullmatch(r'Opening pose of (<Subject \d+>): seated upright with its knees bent at a right angle, both feet on the floor and its arms lowered at its sides, sitting on the (.+)\.', line)
    if seated:
        return f'{seated[1]} sits upright on the {seated[2]}, with both feet on the floor, knees at 90 degrees and arms at its sides.'
    return line


def compact_video_details(lines, mappings, human_subjects=()):
    """Shorten known exporter sentences; only merge identical camera endpoints."""
    result = []
    for line in lines:
        duration = re.fullmatch(r'A ([\d.]+)-second continuous shot in (horizontal|vertical) ([\d:]+) framing, with no cuts\.', line)
        pose = re.fullmatch(r'(<Subject \d+>) starts in this pose: (.+)', line)
        if duration:
            line = f'One continuous {duration[1]}-second {duration[2]} {duration[3]} shot.'
        elif pose:
            shortened = compact_image_detail(f'Opening pose of {pose[1]}: {pose[2]}')
            if shortened != f'Opening pose of {pose[1]}: {pose[2]}':
                line = shortened
                # This exact exporter preset describes stand-in articulation.
                # Keep the seated state and floor contact; custom poses are untouched.
                if int(re.search(r'\d+', pose[1])[0]) in human_subjects:
                    prop = re.fullmatch(r'seated upright with its knees bent at a right angle, both feet on the floor and its arms lowered at its sides, sitting on the (.+)\.', pose[2])
                    if prop:
                        line = f'{pose[1]} starts seated upright on the {prop[1]}, with both feet on the floor.'
        result.append(line)
    if len(mappings) == 1:
        for i, line in enumerate(result):
            opening = re.fullmatch(r'Opening: (?:a static |a |an )(.+?) view with a (.+?) lens: (.+)\.', line)
            if not opening:
                continue
            endpoint = opening[3].replace(f'full shot of <Subject {mappings[0].subject}>', 'full shot')
            closing = f'Final composition: {opening[1]}, {opening[2]} lens; {endpoint}, matching the reference.'
            if closing in result:
                result[i] = line.replace('Opening:', 'Opening and closing composition:', 1)
                result.remove(closing)
            break
    return result


def compact_image_exclusion(props, mappings):
    shapes = list(dict.fromkeys(p['shape'].removeprefix('the ') for p in props))
    figures = 'mannequins' if any('mannequin' in m.figure for m in mappings) else 'proxy figures'
    return 'No ' + ', '.join([figures, *shapes, 'floor grid']) + ', or transition from the preview into the finished scene appears.'


def stage_source(data, reference, kind):
    """Find the exact imported source prefix. Edited source text stays verbatim."""
    if kind == 'picture' and reference.role not in {'initial_composition', 'composition_previz'}: return None
    if kind == 'video' and reference.role not in {'camera', 'subject_motion', 'camera_and_subject_motion'}: return None
    text = reference.guidance.prompt_en
    for receipt in reversed(data.stage_imports):
        if receipt.get('producer', {}).get('name') != 'Stage': continue
        for binding in receipt.get('references', {}).values():
            if binding.get('reference_id') != reference.id or binding.get('kind') != ('image' if kind == 'picture' else 'video'): continue
            expected = binding.get('source_prompt_sha256')
            if not expected: return None
            ends = {len(text)} | {i for i, char in enumerate(text) if char == '\n'} | {i + 1 for i, char in enumerate(text) if char == '\n'}
            for end in sorted(ends, reverse=True):
                if hashlib.sha256(text[:end].encode()).hexdigest() == expected:
                    return text[:end], text[end:].strip(), binding
            return None
    return None


def declared_props(source):
    return [dict(name=m['name'], shape='the ' + m['shape'], dimensions=m['dimensions'])
            for line in source.splitlines() if (m := prop_declaration(line))]


def legacy_prop(prop, tail):
    """Read only the exact notes generated by earlier versions of this importer."""
    prefix = f'The {prop["name"]} represented by {prop["shape"]} '
    for line in tail.splitlines():
        if line == prefix + 'is already present in the selected environment image; do not add a duplicate.':
            return prop | dict(relation='existing', locator_en='the selected environment image', source_picture_id=None), line
        if line == prefix + 'is additional to the environment supplied by separate references.':
            return prop | dict(relation='additional', locator_en='', source_picture_id=None), line
        start, end = prefix + 'corresponds to ', ' in the separately supplied environment; do not add a duplicate.'
        if line.startswith(start) and line.endswith(end):
            return prop | dict(relation='existing', locator_en=line[len(start):-len(end)], source_picture_id=None), line
    return prop | dict(relation='no_environment_reference', locator_en='', source_picture_id=None), None


def prop_instruction(prop, data):
    name, shape = prop['name'], prop['shape']
    verb = prop_verb(shape)
    shape = shape[:1].upper() + shape[1:]
    if prop['relation'] == 'existing':
        picture = next((p for p in data.active_pictures if p.id == prop.get('source_picture_id')), None)
        where = f'<Picture {picture.slot}>' if picture else 'the supplied environment'
        locator = f' ({prop["locator_en"].strip()})' if prop.get('locator_en', '').strip() else ''
        if prop.get('environment_layout') == 'adapt_to_stage':
            return f'{shape} {verb} the existing {name} from {where}{locator}; adapt its placement and perspective to the guide, preserving support contacts without adding a duplicate.'
        return f'{shape} {verb} the {name} already present in {where}{locator}; use that existing object without adding a duplicate.'
    scope = 'additional to the separately supplied environment' if prop['relation'] == 'additional' else 'in the scene'
    return f'{shape} {verb} a {name} {scope}.'


def compact_stage_guide(data, reference, kind):
    original = stage_source(data, reference, kind)
    if original is None: return None
    source, tail, binding = original
    initial_size_names = {w.get('name') for w in (binding.get('group_warnings') or [])
                          if isinstance(w, dict) and w.get('code') == 'group_part_moves' and w.get('blocking') is False}
    lines = source.splitlines()
    phase = 'opening' if reference.role == 'initial_composition' else 'closing'
    if kind == 'picture' and (not lines or not known_image_header(lines[0], phase, reference.guidance.mappings)): return None
    if kind == 'video' and (not lines or not known_video_header(lines[0], reference.guidance.mappings)): return None
    semantic_source = None
    if kind == 'video' and request_timeline_source(data, reference) is not None:
        semantic_source = retained_guide(source, binding, stage_request_base(data, original), reference)
        if semantic_source is not None:
            lines = semantic_source.splitlines()
    mappings = reference.guidance.mappings
    # Short aliases are used only when they remain unique, even for same-color figures.
    aliases = [re.sub(r' named "[^"]+"$', '', m.figure.strip()).replace(' mannequin', ' figure') for m in mappings]
    aliases = [alias if aliases.count(alias) == 1 else m.figure.strip() for alias, m in zip(aliases, mappings)]
    replacements = []
    for m in mappings:
        for prefix in ['the character mapped to ', 'the character of ', 'The character mapped to ', 'The character of ']:
            replacements.append((prefix + m.figure.strip(), f'<Subject {m.subject}>'))
    props = declared_props(source)
    selected_props = [p.model_dump() for p in reference.guidance.scene_props]
    original_notes = []
    for prop in props:
        legacy, note = legacy_prop(prop, tail)
        if note: original_notes.append(note)
        if not reference.guidance.scene_props: selected_props.append(legacy)
    # A user-written note is never removed or interpreted as importer boilerplate.
    custom = [line for line in tail.splitlines() if line not in original_notes]
    labels = [m.figure.strip() for m in mappings]
    # Match the exporter's declaration structure for any names/colors, never free prose.
    def standard_proxy_line(line):
        if len(labels) == 1:
            head = labels[0][:1].upper() + labels[0][1:]
            suffix = ' Its identity, appearance, clothing and environment come from separate references.'
            if line in {head + ' stands in for its assigned character.' + suffix,
                        head + " represents its assigned character's position and orientation." + suffix}:
                return True
        if len(labels) == 1 and line == (
                labels[0][:1].upper() + labels[0][1:] +
                " represents its assigned character's movement, position and orientation. "
                'Its identity, appearance, clothing and environment come from separate references.'):
            return True
        endings = [" stand in for their assigned characters.", " represent their assigned characters' position and orientation.", " represent their assigned characters' movement, position and orientation."]
        suffix = ' Their identity, appearance, clothing and environment come from separate references.'
        if not line.endswith(suffix): return False
        for ending in endings:
            if line.endswith(ending + suffix):
                head = line[:-len(ending + suffix)]
                # Exporter list uses lower-case 'the' after the first figure's 'The'.
                remaining = head
                for label in sorted(labels, key=len, reverse=True):
                    for alias in [label, label[:1].upper() + label[1:], label.removeprefix('the ')]:
                        remaining = remaining.replace(alias, '')
                return not re.sub(r'\b(?:and)\b|[,\s]', '', remaining)
        return False
    boilerplate = {'Exclude the floor grid.', 'Exclude the floor grid and do not transfer the reference video\'s audio.',
                   'Transfer the character’s path and orientation without reproducing the mannequins’ rigid mechanical appearance.',
                   'Transfer the character’s path and orientation without reproducing the mannequin’s rigid mechanical appearance.'}
    def standard_render_line(line):
        if len(labels) == 1:
            shape = re.sub(r' named "[^"]+"$', '', labels[0]).removeprefix('the ')
            if line == f'Render the assigned character, not the {shape} shape.':
                return True
        start, end = 'Render the assigned characters, not the ', ' shapes.'
        if not (line.startswith(start) and line.endswith(end)): return False
        remaining = line[len(start):-len(end)]
        for label in sorted(labels, key=len, reverse=True):
            shape = re.sub(r' named "[^"]+"$', '', label).removeprefix('the ')
            remaining = remaining.replace(shape, '')
        return not re.sub(r'\b(?:and|or)\b|[,\s]', '', remaining)
    details = []
    for line in lines[1:]:
        if standard_proxy_line(line) or standard_render_line(line) or line in boilerplate or prop_declaration(line): continue
        for before, after in sorted(replacements, key=lambda pair: len(pair[0]), reverse=True): line = line.replace(before, after)
        if kind == 'picture' and line.startswith('Pose of '): line = phase.capitalize() + ' pose of ' + line[len('Pose of '):]
        details.append(line)
    if kind == 'video':
        details = compact_video_details(details, mappings, human_motion_subjects(data, reference))
        timeline_source = request_timeline_source(data, reference)
        if timeline_source is not None and semantic_source is None:
            details = compact_request_timeline(details, timeline_source)
    if kind == 'picture':
        tokens = list(dict.fromkeys(f'<Subject {m.subject}>' for m in mappings if m.subject is not None))
        environments = list(dict.fromkeys(token for p in selected_props if p['relation'] == 'existing'
                                          and (token := environment_token(data, p))))
        if not environments:
            environments = [u.token for u in data.active_units if u.role == 'environment']
        environment = f'the environment of {environments[0]}' if len(environments) == 1 else 'the declared environment'
        start = 'From the first frame' if phase == 'opening' else 'At the closing frame'
        # An off-screen/unknown mapping must never become a forced opening presence.
        present = tokens and all(re.search(r'(?:shot of|view of) ' + re.escape(token), ' '.join(details)) for token in tokens)
        present = present and not re.search(r'outside|out of frame|off.screen|not visible', source + '\n' + tail, re.I)
        if present:
            appearance = 'already has its referenced appearance' if len(tokens) == 1 else 'already have their referenced appearances'
            occupy = 'occupies' if len(tokens) == 1 else 'occupy'
            opening = f'{start}, {joined(tokens)} {appearance} and {occupy} {environment}.'
        elif tokens:
            opening = f'{start}, {joined(tokens)} use their referenced appearances whenever visible in {environment}.'
        else:
            opening = f'{start}, the scene already uses {environment}.'
        parts = [opening]
        role = 'opening viewpoint and spatial arrangement' if phase == 'opening' else 'closing viewpoint and spatial arrangement'
        marks = [f'{alias} marks <Subject {m.subject}>' for alias, m in zip(aliases, mappings) if m.subject is not None]
        for prop in selected_props:
            where = environment_token(data, prop)
            if prop['relation'] == 'existing' and where and not prop.get('environment_layout'):
                locator = prop.get('locator_en', '').strip()
                note = f' ({locator})' if locator and locator.casefold() != prop['name'].casefold() else ''
                marks.append(f'{prop["shape"]} {prop_verb(prop["shape"])} the existing {prop["name"]} in {where}{note}')
            else:
                marks.append(prop_instruction(prop, data).removesuffix('.'))
        parts.append(f'<Picture {reference.slot}> provides only the {role}' + (': ' + '; '.join(marks) if marks else '') + '.')
        geometry = [compact_image_detail(line) for line in details]
        # Do not repeat the Stage pose paragraph separately from its framing.
        if geometry: parts.append(' '.join(geometry))
    else:
        parts = ['Use the declared Subject appearances whenever visible.']
        role = {'camera': 'camera movement', 'subject_motion': 'mapped Subject motion', 'camera_and_subject_motion': 'camera and mapped Subject motion'}[reference.role]
        override = request_overrides_stage(data, reference)
        if override:
            parts.append('The current request governs actions, manner, initial state and explicit timing; + Regia governs its selected camera instructions. '
                         f'Use {role} from <Video {reference.slot}> only for compatible details left unspecified by that request.')
            # Do not append the old action timeline/opening/final state after
            # the user's replacement. It otherwise defeats prompt precedence.
            details = []
        else:
            parts.append(f'Follow {role} from <Video {reference.slot}>.')
        if mappings:
            parts.append('; '.join(f'{alias} marks <Subject {m.subject}>' for alias, m in zip(aliases, mappings)) + '.')
        parts.extend(prop_instruction(prop, data) for prop in selected_props)
        if human_motion_subjects(data, reference):
            parts.append(('Reconstruct a natural human performance consistent with the current request: ' if override else
                          'Reconstruct a natural human performance within the guide path and timing: ') + 'coordinated joints, '
                         'preparatory weight transfer, balance and credible contact with furniture and floor. '
                         'Proxy joint angles and transition mechanics are only approximate. Preserve explicit poses, contacts and user direction; '
                         'do not force incidental mannequin articulation or rigid vertical motion.')
    # Existing objects retain their reference dimensions; Stage block sizes are not target furniture dimensions.
    for prop in props:
        if prop.get('dimensions') and not any(p['name'] == prop['name'] and p['relation'] == 'existing' for p in selected_props):
            prefix = 'At the opening (time 0), the ' if prop['name'] in initial_size_names else 'The '
            parts.append(f'{prefix}{prop["name"]} measures {prop["dimensions"].removeprefix(" (").removesuffix(")")}.')
    parts.extend((details if kind == 'video' else []) + custom)
    if kind == 'picture':
        parts.append(compact_image_exclusion(props, mappings))
        return '\n\n'.join(filter(None, parts))
    parts.append('No proxy figures, placeholder blocks, floor grid or preview-to-scene transition appears. Do not transfer guide audio.')
    return ' '.join(filter(None, parts))


def merge_opening_pose(data, reference, guide, following):
    """Merge only an immediate, equivalent natural seated opening, never timed actions.

    The action's naturalness is added to the retained Stage pose. Knee/arm
    constraints stay in that pose. Unknown wording, props and environment bindings
    stay untouched. No prose is removed across a camera/shot/dialogue event.
    """
    if reference.role != 'initial_composition': return guide, following
    for prop in reference.guidance.scene_props:
        item = prop.model_dump()
        if prop.relation != 'existing' or not (where := environment_token(data, item)): continue
        pattern = (r'^\s*(<Subject \d+>) (?:is sitting|sits|is seated) naturally on (?:the|that) '
                   + re.escape(prop.name) + r'(?: (?:of|in) ' + re.escape(where) + r')?'
                   + r' with (?:both|her|his|their|its) feet (?:resting |flat )?on the floor\.\s*')
        match = re.match(pattern, following)
        if not match: continue
        pose = f'{match[1]} sits upright on the {prop.name}, with both feet on the floor, knees at 90 degrees and arms at its sides.'
        if pose not in guide: continue
        guide = guide.replace(pose, pose.replace('sits upright', 'sits naturally upright'), 1)
        return guide, following[match.end():]
    return guide, following
