"""Local, reviewable preference evidence. The feedback files remain authoritative."""
import json
from pathlib import Path

PROFILES = ('interview', 'podcast', 'auto', 'gameplay', 'tutorial', 'livestream', 'vlog')
VALUES = {
    'captions': ('plain', 'word', 'progressive', 'active_word'), 'caption_scale': (.8, 1.2),
    'graphics': ('off',), 'graphics_style': ('detailed_translation',),
    'background': ('neutral',), 'framing': ('full',),
    'music': ('off', 'quieter'), 'b_roll': ('off',),
}
RATINGS = ('Very dissatisfied', 'Needs significant improvement',
           'Acceptable but imperfect', 'Good output', 'Strongly preferred')


def read(path, default):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return default


def valid(key, value):
    return type(value) in (str, float, int) and value in VALUES.get(key, ())


def clip_details(job, index):
    files = job.get('files', [])
    if type(index) is not int or not 0 <= index < len(files):
        return {}
    m = read(Path(files[index]).with_suffix('.json'), {})
    e = m.get('suggestion') or {}
    return {
        'interval': [e.get('start'), e.get('end')], 'reason': e.get('reason'),
        'render': e.get('render', {}), 'enhancements': e.get('enhancements', {}),
        'caption_qc': m.get('caption_qc'), 'audio_qc': m.get('final_audio'),
        'duration': m.get('duration'), 'editorial_qc': m.get('editorial_qc', {}),
    }


def history(root):
    """Read Phase 21 and later records without migrating or replacing any file."""
    rows = []
    for path in sorted(root.glob('*/project.json')):
        p = read(path, {})
        jobs = {job['id']: job for job in p.get('jobs', []) if job.get('action') == 'auto'}
        for jid, job in jobs.items():
            opts = job.get('options', {})
            original = jobs.get(opts.get('revision_of'))
            original_index = opts.get('revision_clip')
            old_feedback = read(path.parent / original['id'] / 'feedback.json', []) if original else []
            prior = next((f for f in old_feedback if f.get('id') == opts.get('feedback_id')), {})
            for f in read(path.parent / jid / 'feedback.json', []):
                rating = f.get('rating')
                rows.append({
                    **f, 'project': path.parent.name, 'job': jid,
                    'profile': opts.get('profile', 'auto'), 'original_job': opts.get('revision_of') or jid,
                    'original_clip': original_index if original else f.get('clip'),
                    'source_group': [p.get('source', {}).get('size') or
                                     job.get('source_identity', {}).get('size'),
                                     p.get('source', {}).get('duration')],
                    'revision_changes': opts.get('changes', {}) if original else {},
                    'rating_before': prior.get('rating'),
                    'rating_meaning': RATINGS[rating-1] if type(rating) is int and 1 <= rating <= 5 else None,
                    'before': clip_details(original, original_index) if original else None,
                    'after': clip_details(job, f.get('clip')),
                })
    return rows


def proposals(rows, registry):
    """A vote is an explicit decision on a completed, single-change revision."""
    votes = {}
    for row in rows:
        changes = row['revision_changes']
        profile = row['profile']
        if (row.get('scope') not in ('project', 'global') or row.get('status') not in ('approved', 'rejected')
                or row.get('technical_verification') != 'completed'
                or len(changes) != 1 or profile not in PROFILES or profile == 'auto'):
            continue
        key, value = next(iter(changes.items()))
        if not valid(key, value):
            continue
        size, duration = row['source_group']
        if not size or not duration:
            continue
        source = (size, round(duration, 1))
        settings = votes.setdefault((profile, key), {})
        group = settings.setdefault(source, [])
        before, after = row.get('rating_before'), row.get('rating')
        status = row['status']
        if status == 'approved' and type(before) is int and type(after) is int and after < before:
            status = 'rating_declined'
        group.append((value, status, row))
    result = []
    for (profile, key), sources in votes.items():
        if key in registry['profiles'].get(profile, {}).get('changes', {}):
            continue
        selected = {}
        for source, outcomes in sources.items():
            distinct = {(value, status) for value, status, _ in outcomes}
            if len(distinct) != 1 or next(iter(distinct))[1] != 'approved':
                selected.clear()
                break
            value, _, row = outcomes[0]
            selected.setdefault(value, []).append(row)
        if len(selected) != 1:
            continue
        value, evidence = next(iter(selected.items()))
        proposal_id = json.dumps([profile, key, value], separators=(',', ':'))
        if len(evidence) >= 2 and proposal_id not in registry.get('dismissed', []):
            result.append(dict(id=proposal_id, profile=profile, key=key, value=value,
                               confidence='Repeated explicit decisions', recordings=len(evidence),
                               evidence=[{k: r.get(k) for k in ('project', 'job', 'id', 'rating_before',
                                          'rating', 'note')} for r in evidence]))
    return result


def restore_registry(document):
    if not isinstance(document, dict) or document.get('schema') != 1 or not isinstance(document.get('registry'), dict):
        raise ValueError('Choose a CLIPPS editorial memory export')
    incoming = document['registry']
    if (type(incoming.get('enabled')) is not bool or type(incoming.get('paused', False)) is not bool
            or not isinstance(incoming.get('profiles'), dict)):
        raise ValueError('Invalid personalization settings')
    profiles = {}
    for profile, entry in incoming['profiles'].items():
        if profile not in PROFILES or not isinstance(entry, dict) or not isinstance(entry.get('changes'), dict):
            raise ValueError('Unknown preference profile')
        if not all(valid(k, v) for k, v in entry['changes'].items()):
            raise ValueError('Unknown preference value')
        evidence = entry.get('evidence', [])
        if not isinstance(evidence, list):
            raise ValueError('Invalid preference evidence')
        profiles[profile] = {'changes': entry['changes'], 'evidence': evidence}
    dismissed = incoming.get('dismissed', [])
    if not isinstance(dismissed, list) or not all(isinstance(x, str) for x in dismissed):
        raise ValueError('Invalid dismissed suggestions')
    return dict(enabled=incoming['enabled'], paused=incoming.get('paused', False),
                profiles=profiles, dismissed=dismissed)

def project_preferences(root):
    return {path.parent.name: read(path, {})
            for path in sorted(root.glob('*/editorial-preferences.json'))}


def restore_projects(root, document):
    settings = document.get('project_preferences', {})
    if not isinstance(settings, dict):
        raise ValueError('Invalid project preferences')
    allowed = {p.parent.name: p.parent / 'editorial-preferences.json'
               for p in root.glob('*/project.json')}
    restored = {}
    for project, scopes in settings.items():
        if not isinstance(scopes, dict):
            raise ValueError('Invalid project preference profile')
        for profile, changes in scopes.items():
            if profile not in PROFILES or not isinstance(changes, dict) or not all(
                    valid(key, value) for key, value in changes.items()):
                raise ValueError('Unknown project preference')
        if project in allowed:
            restored[allowed[project]] = scopes
    return restored
