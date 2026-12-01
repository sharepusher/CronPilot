"""B4.3 real production Redis lock contracts on one allocation-owned instance."""
import importlib.metadata
import json
import threading
import time
import types
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

from scripts.backend_test_resources import OwnedDockerService, ResourceError

REDIS_SCENES = ('contention', 'ttl_successor', 'token_release', 'decorator_success',
                'decorator_exception', 'decorator_suppression', 'mutation_controls')


class RedisContractError(AssertionError):
    """Executed assertion with a cause-specific, credential-free identifier."""


def require_redis_owner(owner):
    if not isinstance(owner, OwnedDockerService) or owner.backend != 'redis':
        raise ResourceError('redis_owner_required')
    owner.assert_identity()


def check_contention(data, enabled=True):
    if enabled and not (data['successful_writers'] == 1 and data['winner_retained']
                        and data['distinct_connections'] and 0 < data['pttl_ms'] <= 5000):
        raise RedisContractError('redis_nx_exclusivity')


def check_successor(data, enabled=True):
    if enabled and not (data['expired_observed'] and data['new_token_distinct']
                        and data['old_release_count'] == 0 and data['successor_retained']
                        and 0 < data['initial_pttl_ms'] <= 1000):
        raise RedisContractError('redis_successor_token_preserved')


def target_control(data, checker, expected):
    try:
        checker(data)
    except RedisContractError as error:
        if str(error) != expected:
            raise
    else:
        raise RedisContractError('redis_mutation_not_detected:' + expected)
    checker(data, enabled=False)
    return {'specific_rejection': expected, 'disabled_check_accepts': True}


def observe_contention(clients, key, acquire):
    barrier = threading.Barrier(2, timeout=5)

    def write(index):
        client = clients[index]
        identity = client.client_id()
        barrier.wait()
        return identity, acquire(client, key, ttl_seconds=5)

    with ThreadPoolExecutor(max_workers=2) as pool:
        rows = list(pool.map(write, (0, 1)))
    tokens = [token for _, token in rows if token is not None]
    return {'successful_writers': len(tokens), 'distinct_connections': rows[0][0] != rows[1][0],
            'winner_retained': len(tokens) == 1 and clients[0].get(key) == tokens[0].encode(),
            'pttl_ms': clients[0].pttl(key), 'client_ids': [row[0] for row in rows]}


def observe_successor(clients, key, acquire, release):
    old = acquire(clients[0], key, ttl_seconds=1)
    if old is None:
        raise RedisContractError('redis_initial_lock_missing')
    ttl = clients[0].pttl(key)
    deadline = time.monotonic() + 5
    while clients[1].get(key) is not None:
        if time.monotonic() >= deadline:
            raise RedisContractError('redis_expiration_deadline')
        time.sleep(0.01)
    new = acquire(clients[1], key, ttl_seconds=5)
    if new is None:
        raise RedisContractError('redis_successor_acquire_failed')
    count = release(clients[0], key, old)
    return {'expired_observed': True, 'initial_pttl_ms': ttl, 'new_token_distinct': old != new,
            'old_release_count': count, 'successor_retained': clients[1].get(key) == new.encode()}


def observe_release(client, key, acquire, release):
    token = acquire(client, key, ttl_seconds=5)
    if token is None:
        raise RedisContractError('redis_release_positive_acquire_failed')
    wrong = release(client, key, 'wrong-' + uuid.uuid4().hex)
    retained = client.get(key) == token.encode()
    correct = release(client, key, token)
    absent = client.get(key) is None
    new = acquire(client, key, ttl_seconds=5)
    if not (wrong == 0 and retained and correct == 1 and absent and new is not None and new != token):
        raise RedisContractError('redis_token_release')
    if release(client, key, new) != 1:
        raise RedisContractError('redis_reacquired_release')
    return {'wrong_release': wrong, 'wrong_token_retained': retained, 'correct_release': correct,
            'absent_after_release': absent, 'distinct_reacquisition': True}


def decorator_contracts(owner, client, functions):
    pools, calls = [], []
    real_pool = functions.redis.ConnectionPool
    config = {'is_single': '0', 'redis_host': '127.0.0.1', 'redis_port': owner.port,
              'redis_db': 0, 'redis_pwd': owner._worker_password}

    class ProbeFailure(Exception):
        pass

    failure = ProbeFailure('b43_controlled_body_error')
    task_id = owner.run_id

    def probe(cron_id, fail=False):
        calls.append(client.get(key) is not None)
        if fail:
            raise failure
        return 'owned-ok'

    probe.__name__ = 'b43_probe_' + owner.run_id
    key = 'task:' + probe.__name__ + ':' + task_id
    wrapped = functions.single_task()(probe)
    with ExitStack() as cleanup:
        def make_pool(**kwargs):
            require_redis_owner(owner)
            if kwargs != {'host': '127.0.0.1', 'port': owner.port, 'db': 0,
                          'password': owner._worker_password}:
                raise ResourceError('redis_decorator_target_not_owned')
            pool = real_pool(socket_connect_timeout=2, socket_timeout=2, **kwargs)
            cleanup.callback(pool.disconnect)
            pools.append(pool)
            return pool

        cleanup.enter_context(patch.object(functions, 'configs', return_value=config))
        cleanup.enter_context(patch.object(functions.redis, 'ConnectionPool', side_effect=make_pool))
        held = functions.acquire_task_lock(client, key)
        if held is None:
            raise RedisContractError('redis_decorator_preheld_acquire')
        skipped = wrapped(task_id)
        if skipped is not None or calls or client.get(key) != held.encode():
            raise RedisContractError('redis_decorator_suppression')
        if functions.release_task_lock(client, key, held) != 1:
            raise RedisContractError('redis_decorator_preheld_release')
        success = wrapped(task_id)
        if success != 'owned-ok' or calls != [True] or client.get(key) is not None:
            raise RedisContractError('redis_decorator_success_release')
        try:
            wrapped(task_id, fail=True)
        except ProbeFailure as error:
            if error is not failure:
                raise RedisContractError('redis_decorator_error_changed') from None
        else:
            raise RedisContractError('redis_decorator_error_swallowed')
        if calls != [True, True] or client.get(key) is not None:
            raise RedisContractError('redis_decorator_exception_release')
        if len(pools) != 3:
            raise RedisContractError('redis_decorator_real_pool_matrix')
    return {'decorator_suppression': {'body_calls': 0, 'holder_retained': True},
            'decorator_success': {'body_lock_observed': True, 'released': True},
            'decorator_exception': {'same_exception_propagated': True, 'released': True}}


def mutation_module(source, old, new, filename):
    if source.count(old) != 1:
        raise RedisContractError('redis_mutation_source_shape_changed')
    changed = source.replace(old, new, 1)
    filename.write_text(changed)
    module = types.ModuleType('b43_' + filename.stem)
    exec(compile(changed, str(filename), 'exec'), module.__dict__)
    return module


def verify(owner, output):
    require_redis_owner(owner)  # Before production imports, client creation or any command.
    from app.common import functions
    output = Path(output)
    scenes = []

    def record(name, data):
        scenes.append({'scene': name, 'status': 'PASS', 'observations': data})
        (output / 'scenes.json').write_text(json.dumps(scenes, indent=2))

    with ExitStack() as cleanup:
        clients = []
        for _ in range(2):
            client = owner.redis_client()
            cleanup.callback(client.connection_pool.disconnect)
            clients.append(client)
        info = [client.info('server') for client in clients]
        if not info[0].get('run_id') or info[0]['run_id'] != info[1]['run_id']:
            raise ResourceError('redis_server_identity_mismatch')
        owner.server_identity = info[0]['run_id']
        owner._record()
        prefix = 'cp-b43:' + owner.run_id + ':'
        sentinel = uuid.uuid4().hex
        if not clients[0].set(prefix + 'sentinel', sentinel, nx=True, ex=30):
            raise RedisContractError('redis_sentinel_not_empty')
        if clients[1].get(prefix + 'sentinel') != sentinel.encode():
            raise ResourceError('redis_instance_sentinel_mismatch')
        (output / 'redis-environment.json').write_text(json.dumps({
            'server_run_id': info[0]['run_id'], 'server_version': info[0]['redis_version'],
            'client_version': importlib.metadata.version('redis'), 'host': '127.0.0.1',
            'port': owner.port, 'independent_pools': clients[0].connection_pool is not clients[1].connection_pool,
        }, indent=2))
        data = observe_contention(clients, prefix + 'competition', functions.acquire_task_lock)
        check_contention(data)
        record('contention', data)
        data = observe_successor(clients, prefix + 'successor', functions.acquire_task_lock,
                                 functions.release_task_lock)
        check_successor(data)
        record('ttl_successor', data)
        record('token_release', observe_release(clients[0], prefix + 'release', functions.acquire_task_lock,
                                                functions.release_task_lock))
        for name, data in decorator_contracts(owner, clients[0], functions).items():
            record(name, data)
        source = Path(functions.__file__).read_text()
        mutations = output / 'mutations'
        mutations.mkdir()
        no_nx = mutation_module(source, 'nx=True, ex=ttl_seconds', 'nx=False, ex=ttl_seconds',
                                mutations / 'without_nx.py')
        no_token = mutation_module(source, "if redis.call('get', KEYS[1]) == ARGV[1] then ",
                                   'if true then ', mutations / 'without_token_comparison.py')
        nx_data = observe_contention(clients, prefix + 'no-nx', no_nx.acquire_task_lock)
        token_data = observe_successor(clients, prefix + 'no-token', functions.acquire_task_lock,
                                       no_token.release_task_lock)
        controls = {'without_nx': target_control(nx_data, check_contention, 'redis_nx_exclusivity'),
                    'without_token_comparison': target_control(token_data, check_successor,
                                                               'redis_successor_token_preserved'),
                    'observations': {'without_nx': nx_data, 'without_token_comparison': token_data}}
        record('mutation_controls', controls)
    return scenes
