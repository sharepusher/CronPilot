"""Verify redacted B4a CUA observations; this module does not control a browser."""
import json
from collections import Counter
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ENDPOINTS = {
    '/cron_edit': 'main.cron_edit', '/cron_retire': 'main.cron_retire',
    '/rbac/users/add': 'rbac.users_add', '/rbac/users/edit': 'rbac.users_edit',
    '/rbac/groups/add': 'rbac.groups_add', '/rbac/groups/edit': 'rbac.groups_edit',
    '/cron_list': 'main.cron_list', '/rbac/users': 'rbac.users_list',
    '/rbac/groups': 'rbac.groups_list', '/api/tags/suggest': 'main.tag_suggest',
}
FORMS = tuple(list(ENDPOINTS)[:6])


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def verify(output, interactions=None):
    output = Path(output)
    rows = [json.loads(line) for line in (output / 'http.jsonl').read_text().splitlines()]
    logs = [json.loads(line) for line in (output / 'request-events.jsonl').read_text().splitlines()]
    checks = json.loads(Path(interactions or output.parent / 'interaction-checks.json').read_text())
    preflight = json.loads((output / 'fixture-preflight.json').read_text())
    require(preflight.get('memory_only') and preflight.get('users_retained'), 'fixture_not_isolated')
    for row in rows:
        require(row['response_id'] == row['id'], 'response_id_mismatch')
    posts = {}
    for path in FORMS:
        roots = [r for r in rows if r['path'] == path and r['method'] == 'GET' and r['status'] == 200]
        successes = [r for r in rows if r['path'] == path and r['method'] == 'POST' and r.get('errcode') == 0]
        require(roots and successes, 'missing_form_leg:' + path)
        post = posts[path] = successes[-1]
        rid = post['id']
        chain = [r for r in rows if r['id'] == rid]
        for leg in chain:
            if leg['method'] == 'POST':
                require(leg['generated'] == 0 and leg['incoming_id'] == rid
                        and leg['navigation_ids'] == [rid], 'post_carrier_mismatch')
        target = urlsplit(post.get('url') or '')
        require(parse_qs(target.query).get('_cp_trace') == [rid], 'result_url_mismatch')
        require(any(r['path'] == target.path and r['method'] == 'GET'
                    and r['navigation_ids'] == [rid] and r['generated'] == 0 for r in chain),
                'missing_actual_result_get')
        completed = [r for r in logs if r.get('event') == 'request.completed' and r.get('request_id') == rid]
        expected = Counter((r['method'], ENDPOINTS[r['path']], r['status']) for r in chain)
        actual = Counter((r.get('method'), r.get('endpoint'), r.get('status_code')) for r in completed)
        require(actual == expected, 'completion_log_mismatch')
        if path in ('/rbac/groups/add', '/rbac/groups/edit', '/cron_retire'):
            root = chain[0]
            require(root['path'] == path and root['method'] == 'GET' and root['generated'] == 1
                    and not root['navigation_ids'] and not root['incoming_id'], 'root_owner_mismatch')
            require(sum(r['generated'] for r in chain) == 1, 'downstream_generation')
        if path in ('/rbac/groups/add', '/cron_retire'):
            require(any(r['method'] == 'POST' and r.get('errcode') == 1 for r in chain),
                    'validation_failure_missing')
    confirmation = [r for r in rows if r['path'] == '/rbac/users/add' and r.get('confirm_reactivation')]
    require(confirmation and confirmation[-1]['id'] != posts['/rbac/users/add']['id'], 'cancel_not_detached')
    for kind, path in (('user', '/rbac/users/edit'), ('task', '/cron_edit')):
        require(checks.get(kind + '_noop_before') == checks.get(kind + '_noop_after') == 0,
                'noop_sent_post:' + kind)
        require(checks.get(kind + '_edit_get_id') != posts[path]['id'], 'next_action_reused_id:' + kind)
        require(checks.get(kind + '_next_post_id') == posts[path]['id'], 'interaction_post_mismatch:' + kind)
    for path in ('/cron_retire', '/cron_edit', '/rbac/users/add', '/rbac/groups/add'):
        require(any(r['path'] == path and r['status'] == 403 for r in rows), 'role_denial_missing:' + path)
    facts = rows[-1]['facts']
    tasks, groups, users = facts['tasks'], facts['groups'], facts['users']
    require(any(t['description'] == 'B4 browser task metadata' and t['status'] == -1 for t in tasks),
            'task_effect_missing')
    require(any(g['name'] == 'B4 browser group' and g['description'] == 'B4 isolated group updated'
                for g in groups), 'group_effect_missing')
    require(any(u['username'] == 'b4-browser-user' and u['role'] == 'viewer' and u['active'] for u in users),
            'user_effect_missing')
    require(any(u['username'] == 'b4-disabled' and not u['active'] for u in users), 'cancel_changed_user')
    require(any(u['username'] == 'b3-viewer' and not u['has_email'] and u['auth_version'] == 1
                and u['role'] == 'viewer' for u in users), 'profile_effect_mismatch')
    return {'status': 'PASS', 'forms': len(FORMS), 'http_observations': len(rows),
            'scope': 'CUA real form writes, result GETs, file completion logs, cancellation and role denials'}
