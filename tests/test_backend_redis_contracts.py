"""B4.3 ownership and cause-specific oracle calibration; real Redis is separate."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from redis.exceptions import ConnectionError

from scripts import verify_backend_contracts as gate
from scripts import verify_redis_backend as probe
from scripts.backend_test_resources import OwnedDockerService, ResourceError


class TestRedisOwnership(unittest.TestCase):
    def test_missing_owner_never_initializes_redis(self):
        with patch('redis.Redis') as client:
            with self.assertRaisesRegex(ResourceError, '^redis_owner_required$'):
                probe.verify(None, Path('/unused'))
            client.assert_not_called()

    def test_mysql_owner_rejected_before_docker_or_driver(self):
        owner = OwnedDockerService('mysql', Path('/unused'))
        with patch.object(owner, '_docker') as docker, patch('redis.Redis') as client:
            with self.assertRaisesRegex(ResourceError, '^redis_owner_required$'):
                probe.verify(owner, Path('/unused'))
            docker.assert_not_called()
            client.assert_not_called()

    def test_unregistered_redis_never_initializes_driver(self):
        owner = OwnedDockerService('redis', Path('/unused'))
        with patch.object(owner, '_docker') as docker, patch('redis.Redis') as client:
            with self.assertRaisesRegex(ResourceError, '^backend_owner_unregistered$'):
                probe.verify(owner, Path('/unused'))
            docker.assert_not_called()
            client.assert_not_called()

    def test_disabled_admission_reaches_next_stage(self):
        owner = MagicMock(spec=OwnedDockerService)
        owner.redis_client.side_effect = RuntimeError('controlled_client_stage')
        with patch.object(probe, 'require_redis_owner'):
            with self.assertRaisesRegex(RuntimeError, '^controlled_client_stage$'):
                probe.verify(owner, Path('/unused'))


class TestRedisOracle(unittest.TestCase):
    def test_nx_positive_negative_and_disabled_check(self):
        data = {'successful_writers': 1, 'winner_retained': True, 'distinct_connections': True, 'pttl_ms': 4999}
        probe.check_contention(data)
        for key, value in (('successful_writers', 2), ('winner_retained', False),
                           ('distinct_connections', False), ('pttl_ms', -1)):
            bad = dict(data, **{key: value})
            with self.subTest(key=key), self.assertRaisesRegex(probe.RedisContractError, '^redis_nx_exclusivity$'):
                probe.check_contention(bad)
            self.assertTrue(probe.target_control(bad, probe.check_contention,
                                                'redis_nx_exclusivity')['disabled_check_accepts'])

    def test_successor_positive_negative_and_disabled_check(self):
        data = dict(expired_observed=True, new_token_distinct=True, old_release_count=0,
                    successor_retained=True, initial_pttl_ms=999)
        probe.check_successor(data)
        for key, value in (('old_release_count', 1), ('successor_retained', False),
                           ('expired_observed', False), ('new_token_distinct', False), ('initial_pttl_ms', -1)):
            bad = dict(data, **{key: value})
            with self.subTest(key=key), self.assertRaisesRegex(
                probe.RedisContractError, '^redis_successor_token_preserved$',
            ):
                probe.check_successor(bad)
            probe.target_control(bad, probe.check_successor, 'redis_successor_token_preserved')

    def test_unrelated_network_error_cannot_count_as_detected_mutation(self):
        def disconnected(*args, **kwargs):
            raise ConnectionError('controlled_unrelated_connection_error')
        with self.assertRaises(ConnectionError):
            probe.target_control({}, disconnected, 'redis_nx_exclusivity')
        clients = [MagicMock(), MagicMock()]
        with self.assertRaises(ConnectionError):
            probe.observe_contention(clients, 'isolated-unit-key', disconnected)

    def test_wrong_failure_and_undetected_mutation_are_rejected(self):
        def unrelated(data, enabled=True):
            raise probe.RedisContractError('different_contract')
        with self.assertRaisesRegex(probe.RedisContractError, '^different_contract$'):
            probe.target_control({}, unrelated, 'redis_nx_exclusivity')
        with self.assertRaisesRegex(probe.RedisContractError, '^redis_mutation_not_detected:'):
            probe.target_control({}, lambda data, enabled=True: None, 'redis_nx_exclusivity')

    def test_missing_duplicate_or_failed_scene_blocks_complete_matrix(self):
        rows = [{'scene': name, 'status': 'PASS'} for name in probe.REDIS_SCENES]
        gate.validate_complete(rows, probe.REDIS_SCENES)
        for invalid in (rows[:-1], rows + rows[:1], [dict(row, status='NOT_RUN') for row in rows]):
            with self.assertRaises(gate.ContractError):
                gate.validate_complete(invalid, probe.REDIS_SCENES)

    def test_redis_selector_rejects_partial_real_verifier_result(self):
        environment = {'source_sha256': {}, 'source_modes': {}}
        with tempfile.TemporaryDirectory() as directory, patch.object(gate, 'inspect_environment',
                return_value=environment), patch.object(gate, 'OwnedDockerService'), patch.object(
                    probe, 'verify', return_value=[{'scene': 'contention', 'status': 'PASS'}]):
            self.assertEqual(gate.main(['--backend', 'redis', '--output-dir', directory]), 2)
            result = json.loads((Path(directory) / 'result.json').read_text())
            self.assertEqual(result['status'], 'FAIL')
            self.assertEqual(result['reason'], 'backend_required_matrix_incomplete')
