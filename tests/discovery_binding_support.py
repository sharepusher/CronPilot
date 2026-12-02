"""Owned byte views and actual unittest observations; no application imports."""
import hashlib
import json
import os
import stat
import unittest
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType

TEST_FILE = 'tests/test_api_gates_retirement.py'
SCANNER = 'scripts/api_gates/retirement.py'
COMMON = 'scripts/api_gates/common.py'
SCHEMA = 'contracts/api/schemas/retirement.schema.json'
INPUTS = (TEST_FILE, SCANNER, COMMON, SCHEMA)
MARKERS = ('tests/__init__.py', 'scripts/__init__.py', 'scripts/api_gates/__init__.py')
CAL_MARKER = 'CAL-RET04 EXPECTED_SHARED_ASSERTION_NOT_RAISED'
SHARED_MARKER = 'RET-04 shared_asset_removal guard'


class InputIdentityError(AssertionError):
    def __init__(self, code, path='', stage='input'):
        self.code, self.path, self.stage = code, str(path), stage
        super().__init__('%s:%s:%s' % (stage, code, path))


class FailureReasonMismatch(AssertionError):
    def __init__(self, code):
        self.code = code
        super().__init__('failure_reason:' + code)


EXCEPTION_CAPTURE = r'''
class ObservationProtocolError(RuntimeError):
    def __init__(self, code):
        self.code = code
        super().__init__('observation_protocol:' + code)

def _graph_require(condition, code):
    if not condition:
        raise ObservationProtocolError(code)

def validate_exception_graph(graph):
    _graph_require(type(graph) is dict and set(graph) == {'version', 'root_id', 'nodes'}, 'graph_fields')
    _graph_require(type(graph['version']) is int and graph['version'] == 1 and
                   type(graph['root_id']) is int and graph['root_id'] == 0, 'graph_version_or_root')
    nodes = graph['nodes']
    _graph_require(type(nodes) is list and 1 <= len(nodes) <= 9, 'graph_node_limit')
    fields = {'id', 'type', 'message', 'suppress_context', 'cause_id', 'context_id'}
    for index, node in enumerate(nodes):
        _graph_require(type(node) is dict and set(node) == fields, 'graph_node_fields')
        _graph_require(type(node['id']) is int and node['id'] == index, 'graph_node_id')
        _graph_require(type(node['type']) is str and type(node['message']) is str and
                       len(node['type']) <= 4096 and len(node['message']) <= 4096, 'graph_metadata')
        _graph_require(type(node['suppress_context']) is bool, 'graph_suppress_type')
        for key in ('cause_id', 'context_id'):
            ref = node[key]
            _graph_require(ref is None or (type(ref) is int and 0 <= ref < len(nodes)), 'graph_reference')
    colors, heights = [0] * len(nodes), [0] * len(nodes)
    def visit(index):
        _graph_require(colors[index] != 1, 'exception_graph_cycle')
        if colors[index] == 2:
            return heights[index]
        colors[index] = 1
        height = 0
        for key in ('cause_id', 'context_id'):
            ref = nodes[index][key]
            if ref is not None:
                height = max(height, 1 + visit(ref))
        heights[index], colors[index] = height, 2
        return height
    _graph_require(visit(0) <= 8, 'exception_graph_depth')
    _graph_require(all(color == 2 for color in colors), 'graph_unreachable_node')
    return nodes

def capture_exception_graph(exc):
    _graph_require(isinstance(exc, BaseException), 'exception_root_type')
    objects, identifiers, nodes = [exc], {id(exc): 0}, []
    for index, obj in enumerate(objects):
        try:
            cause, context, suppressed = obj.__cause__, obj.__context__, obj.__suppress_context__
            message = str(obj)
            name = type(obj).__module__ + '.' + type(obj).__qualname__
            _graph_require(obj.__cause__ is cause and obj.__context__ is context and
                           obj.__suppress_context__ is suppressed, 'exception_metadata_changed')
        except ObservationProtocolError:
            raise
        except Exception as error:
            raise ObservationProtocolError('exception_metadata_failed') from error
        refs = []
        for neighbor in (cause, context):
            if neighbor is None:
                refs.append(None)
                continue
            _graph_require(isinstance(neighbor, BaseException), 'exception_edge_type')
            identity = id(neighbor)
            if identity not in identifiers:
                _graph_require(len(objects) < 9, 'graph_node_limit')
                identifiers[identity] = len(objects)
                objects.append(neighbor)
            refs.append(identifiers[identity])
        nodes.append({'id': index, 'type': name, 'message': message, 'suppress_context': suppressed,
                      'cause_id': refs[0], 'context_id': refs[1]})
    graph = {'version': 1, 'root_id': 0, 'nodes': nodes}
    validate_exception_graph(graph)
    return graph

def project_exception_chain(graph):
    nodes = validate_exception_graph(graph)
    chain, index = [], 0
    while index is not None:
        node = nodes[index]
        index = node['cause_id'] if node['cause_id'] is not None else node['context_id']
        if index is not None:
            chain.append({'type': nodes[index]['type'], 'message': nodes[index]['message']})
    return chain
'''
_capture_namespace = {}
exec(EXCEPTION_CAPTURE, _capture_namespace)
ObservationProtocolError = _capture_namespace['ObservationProtocolError']
capture_exception_graph = _capture_namespace['capture_exception_graph']
validate_exception_graph = _capture_namespace['validate_exception_graph']
project_exception_chain = _capture_namespace['project_exception_chain']


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, code, path='', stage='input'):
    if not condition:
        raise InputIdentityError(code, path, stage)


def _token(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def read_regular(path):
    try:
        before = path.lstat()
        require(stat.S_ISREG(before.st_mode), 'not_regular', path)
        require(hasattr(os, 'O_NOFOLLOW'), 'nofollow_unavailable', path)
        with os.fdopen(os.open(str(path), os.O_RDONLY | os.O_NOFOLLOW), 'rb') as stream:
            opened = os.fstat(stream.fileno())
            require(_token(before) == _token(opened), 'identity_changed', path)
            data = stream.read(8 * 1024 * 1024 + 1)
            require(_token(opened) == _token(os.fstat(stream.fileno())), 'read_changed', path)
        require(len(data) <= 8 * 1024 * 1024, 'oversize', path)
        require(_token(before) == _token(path.lstat()), 'identity_changed', path)
        return data, _token(before)
    except OSError as exc:
        raise InputIdentityError('read_failed', path) from exc


def marker_state(root):
    states = {}
    for name in MARKERS:
        path = root / name
        if path.is_symlink():
            raise InputIdentityError('marker_type', name)
        states[name] = path.exists()
        require(not states[name] or path.is_file(), 'marker_type', name)
    return states


@dataclass(frozen=True)
class View:
    data: object
    modes: object
    markers: object
    base: object
    tokens: object
    origin: str
    chain: tuple = ()
    initial: object = None


def _view(data, modes, markers, tokens, origin, base=None, chain=(), initial=None):
    return View(MappingProxyType(dict(data)), MappingProxyType(dict(modes)),
                MappingProxyType(dict(markers)), MappingProxyType(
                    dict(base) if base is not None else {n: sha(b) for n, b in data.items()}),
                MappingProxyType(dict(tokens)), str(origin), tuple(chain),
                MappingProxyType(dict(data if initial is None else initial)))


def validate_lineage(view):
    data = dict(view.initial)
    require({n: sha(b) for n, b in data.items()} == dict(view.base), 'base_mismatch', stage='lineage')
    for name, before, after, old, new in view.chain:
        require(name in data and sha(data[name]) == before, 'before_mismatch', name, 'lineage')
        require(data[name].count(old.encode()) == 1, 'recipe_not_unique', name, 'lineage')
        data[name] = data[name].replace(old.encode(), new.encode(), 1)
        require(sha(data[name]) == after, 'after_mismatch', name, 'lineage')
    require(data == dict(view.data), 'derived_mismatch', stage='lineage')


def validate_origin(root, view):
    require(marker_state(root) == dict(view.markers), 'marker_inventory_changed', stage='capture')
    for name, expected in view.data.items():
        actual, token = read_regular(root / name)
        require(token == view.tokens[name] and actual == expected, 'source_changed', name, 'capture')


def capture(root, hook=None):
    root = Path(root).resolve()
    markers = marker_state(root)
    names = sorted(set(INPUTS) | {n for n, present in markers.items() if present})
    try:
        initial = {n: _token((root / n).lstat()) for n in names}
    except OSError as exc:
        raise InputIdentityError('inventory_failed', stage='capture') from exc
    if hook:
        hook('after_inventory', root)
    data, modes, tokens = {}, {}, {}
    for name in names:
        data[name], tokens[name] = read_regular(root / name)
        require(tokens[name] == initial[name], 'source_changed', name, 'capture')
        modes[name] = stat.S_IMODE(tokens[name][2])
    view = _view(data, modes, markers, tokens, root)
    if hook:
        hook('after_capture', root)
    validate_origin(root, view)
    return view


def validate_copy(root, view):
    validate_lineage(view)
    require(marker_state(root) == dict(view.markers), 'marker_inventory_changed', stage='copy')
    for name, expected in view.data.items():
        actual, token = read_regular(root / name)
        require(actual == expected and stat.S_IMODE(token[2]) == view.modes[name],
                'copy_mismatch', name, 'copy')
    extra = {str(p.relative_to(root)) for p in root.rglob('*')
             if p.is_file() and p.suffix in ('.py', '.json')} - set(view.data)
    require(not extra, 'unknown_owned_input', sorted(extra), 'copy')


def write_view(root, view, hook=None):
    root.mkdir(parents=True, exist_ok=False)
    for name, data in view.data.items():
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        target.chmod(view.modes[name])
    if hook:
        hook(root)
    validate_copy(root, view)


def mutate(root, view, name, old, new):
    validate_copy(root, view)
    before = view.data[name]
    old, new = old.encode(), new.encode()
    require(before.count(old) == 1, 'mutation_target_not_unique', name, 'mutation')
    after = before.replace(old, new, 1)
    data = dict(view.data, **{name: after})
    entry = (name, sha(before), sha(after), old.decode(), new.decode())
    derived = _view(data, view.modes, view.markers, view.tokens, view.origin, view.base,
                    view.chain + (entry,), view.initial)
    (root / name).write_bytes(after)
    validate_copy(root, derived)
    return derived


def describe(view):
    return {'origin': view.origin, 'base': dict(view.base),
            'derived': {n: sha(b) for n, b in view.data.items()},
            'markers': dict(view.markers), 'chain': list(view.chain)}


def validate_consumption(root, view, value, mode, allow_package_alias=False):
    events = value['consumed']
    expected = {n: sha(b) for n, b in view.data.items()}
    seen = set()
    aliases = {'tests.test_api_gates_retirement'} if mode == 'package' else {'test_api_gates_retirement'}
    if allow_package_alias:
        aliases.add('tests.test_api_gates_retirement')
    for event in events:
        name = event['path']
        require(name in expected, 'unknown_consumed_input', name, 'consume')
        require(event['sha256'] == expected[name], 'consumed_bytes_mismatch', name, 'consume')
        require(event['kind'] == ('data' if name == SCHEMA else 'code'), 'consumption_kind', name, 'consume')
        if name == TEST_FILE:
            require(event['module'] in aliases, 'unknown_test_alias', name, 'consume')
        elif name != SCHEMA:
            module = name[:-3].replace('/', '.')
            if module.endswith('.__init__'):
                module = module[:-9]
            require(event['module'] == module, 'module_name_mismatch', name, 'consume')
        seen.add(name)
    required = set(expected)
    if mode == 'discovery' and not allow_package_alias:
        required.discard('tests/__init__.py')
    require(required <= seen, 'missing_consumption', sorted(required - seen), 'consume')
    for marker, present in view.markers.items():
        package = marker[:-12].replace('/', '.')
        observed = value['packages'].get(package)
        if not observed:
            require(package == 'tests' and mode == 'discovery' and not allow_package_alias,
                    'package_not_loaded', package, 'consume')
        elif present:
            require(observed == str(root / marker), 'package_origin', package, 'consume')
        else:
            require(observed == 'namespace', 'namespace_replaced', package, 'consume')


# A reviewed target version, not a digest learned from the current candidate.
TARGET_SHA256 = '9ced309e9677303b93cc4724138a7b0c2efb58cac1155aca8e5e74321c7df0ed'
SHARED_CALL = "self.assertIn('shared_asset_removal', self.codes(), 'RET-04 shared_asset_removal guard')"


SOURCE_ROLES = MappingProxyType({
    'test_actual_consumption_binding_rejected': (
        ('legacy', 'package', ''),
        ('legacy', 'package', 'compile-buffer'),
        ('legacy', 'package', 'schema-buffer'),
    ),
    'test_both_loading_modes': (
        ('legacy', 'package', ''),
        ('legacy', 'discovery', ''),
    ),
    'test_disabled_ret04_mutant': (
        ('legacy', 'package', ''),
        ('legacy', 'discovery', ''),
    ),
    'test_fixed_package_mutant': (
        ('legacy', 'package', ''),
        ('legacy', 'discovery', ''),
    ),
    'test_input_guards_disabled_calibration': (
        ('legacy', 'package', 'compile-buffer'),
    ),
    'test_marker_and_cache_boundaries': (
        ('legacy', 'package', ''),
    ),
    'test_missing_assertion_mutant': (
        ('legacy', 'package', ''),
        ('legacy', 'discovery', ''),
    ),
    'test_reason_guard_disabled_calibration': (
        ('legacy', 'package', ''),
        ('A1', 'package', ''),
        ('A1', 'discovery', ''),
        ('C1', 'package', ''),
        ('C1', 'discovery', ''),
    ),
    'test_reason_rejects_forged_marker_and_wrong_origin': (
        ('legacy', 'package', ''),
        ('legacy', 'discovery', ''),
        ('legacy', 'package', ''),
        ('legacy', 'package', ''),
        ('legacy', 'package', ''),
        ('A1', 'package', ''),
        ('A1', 'discovery', ''),
        ('A2', 'package', ''),
        ('A2', 'discovery', ''),
        ('A3', 'package', ''),
        ('A3', 'discovery', ''),
        ('C1', 'package', ''),
        ('C1', 'discovery', ''),
        ('C2', 'package', ''),
        ('C2', 'discovery', ''),
        ('C3', 'package', ''),
        ('C3', 'discovery', ''),
        ('R1', 'package', ''),
        ('R1', 'discovery', ''),
        ('R2', 'package', ''),
        ('R2', 'discovery', ''),
        ('R3', 'package', ''),
        ('R3', 'discovery', ''),
    ),
    'test_reason_rejects_same_method_unrelated_assertion': (
        ('legacy', 'package', ''),
        ('legacy', 'discovery', ''),
        ('legacy', 'package', ''),
    ),
    'test_result_checks_disabled_calibration': (
        ('legacy', 'package', ''),
    ),
    'test_result_checks_reject_unrelated_outcomes': (
        ('legacy', 'package', ''),
    ),
})


def expected_test_source(base, case, mode, vector, fault, ordinal):
    require(sha(base) == TARGET_SHA256, 'unapproved_target_base', TEST_FILE, 'approval')
    roles = SOURCE_ROLES.get(case, ())
    require(type(ordinal) is int and 0 <= ordinal < len(roles) and
            roles[ordinal] == (vector, mode, fault), 'unapproved_source_role', stage='approval')
    old, new = None, None
    if case == 'test_fixed_package_mutant' and vector == 'legacy' and not fault:
        old, new = ("patch(__name__ + '.check_retirement',",
                    "patch('tests.test_api_gates_retirement.check_retirement',")
    elif case == 'test_missing_assertion_mutant' and vector == 'legacy' and not fault:
        old, new = SHARED_CALL, 'self.codes()'
    elif vector in ('C1', 'C2', 'C3') and not fault:
        edge = {'C1': 'exc.__cause__ = node',
                'C2': 'exc.__context__ = node; exc.__suppress_context__ = True',
                'C3': 'exc.__cause__ = node; exc.__context__ = node'}[vector]
        old, new = SHARED_CALL, (
            "try:\n            " + SHARED_CALL + "\n        except AssertionError as exc:\n"
            "            class FalsyCause(ValueError):\n"
            "                def __bool__(self):\n                    return False\n"
            "            node = FalsyCause('hidden graph sentinel')\n"
            "            " + edge + "\n            raise")
    # Every other role gets only the reviewed base, never its observed mutation.
    if old is not None:
        require(base.count(old.encode()) == 1, 'approval_recipe_not_unique', TEST_FILE, 'approval')
        return base.replace(old.encode(), new.encode(), 1)
    return base


def validate_assertion_source(view, expected):
    if type(expected) is not bytes or view.data[TEST_FILE] != expected:
        raise FailureReasonMismatch('unapproved_assertion_source')


def validate_exception_chain(detail):
    if 'exception_graph' not in detail or type(detail.get('chain')) is not list:
        raise ObservationProtocolError('exception_detail_fields')
    nodes = validate_exception_graph(detail['exception_graph'])
    if nodes[0]['type'] != detail['type'] or nodes[0]['message'] != detail['message']:
        raise ObservationProtocolError('exception_root_mismatch')
    for item in detail['chain']:
        if (type(item) is not dict or set(item) != {'type', 'message'} or
                type(item['type']) is not str or type(item['message']) is not str):
            raise ObservationProtocolError('legacy_chain_fields')
    if detail['chain'] or nodes[0]['cause_id'] is not None or nodes[0]['context_id'] is not None:
        raise FailureReasonMismatch('unexpected_exception_chain')
    if len(nodes) != 1 or project_exception_chain(detail['exception_graph']) != detail['chain']:
        raise ObservationProtocolError('exception_projection_mismatch')


def validate_failure_reason(detail, kind, view):
    def check(condition, code):
        if not condition:
            raise FailureReasonMismatch(code)
    check(detail['type'] == 'builtins.AssertionError', 'wrong_type')
    shared = kind == 'shared'
    method = 'test_shared_removal' if shared else 'test_disabled_scanner_calibration'
    message = "'shared_asset_removal' not found in set() : " + SHARED_MARKER if shared else (
        'AssertionError not raised : ' + CAL_MARKER)
    check(detail['message'] == message, 'wrong_message')
    validate_exception_chain(detail)
    owned = [f for f in detail['frames'] if f['owned']]
    check(bool(owned), 'missing_owned_origin')
    last = owned[-1]
    check(last['path'] == TEST_FILE and last['function'] == method, 'wrong_origin')
    check(last['sha256'] == sha(view.data[TEST_FILE]), 'wrong_origin_bytes')
    standard = str(Path(unittest.case.__file__).resolve())
    chain = [f['function'] for f in detail['frames'] if not f['owned'] and f['path'] == standard]
    check(chain[-2:] == (['assertIn', 'fail'] if shared else ['__exit__', '_raiseFailure']),
          'wrong_assertion_chain')


CHILD = r'''
import hashlib, io, json, os, stat, sys, types, unittest
from pathlib import Path
from importlib.machinery import SourceFileLoader
from unittest.mock import patch
''' + EXCEPTION_CAPTURE + r'''
root = Path.cwd().resolve()
mode, report, fault = sys.argv[1:]
events, code_origins = [], {}
old_compile, old_open = SourceFileLoader.source_to_code, Path.open
def digest(data): return hashlib.sha256(data).hexdigest()
def relative(path):
    p = Path(path).resolve()
    return str(p.relative_to(root)) if root in p.parents else None
def register(code, path, sha):
    code_origins[id(code)] = (code, path, sha)
    for item in code.co_consts:
        if isinstance(item, types.CodeType): register(item, path, sha)
def compiling(loader, data, path, *, _optimize=-1):
    name = relative(path)
    if name is None: return old_compile(loader, data, path, _optimize=_optimize)
    if type(data) is not bytes: raise TypeError('owned_compile_requires_bytes')
    if fault == 'compile-buffer' and name == 'scripts/api_gates/retirement.py':
        data += b'\n# actual compiler buffer sentinel\n'
    code = old_compile(loader, data, path, _optimize=_optimize)
    register(code, name, digest(data))
    events.append({'kind':'code','path':name,'module':loader.name,'sha256':digest(data)})
    return code
schema = root / 'contracts/api/schemas/retirement.schema.json'
def opening(path, mode='r', buffering=-1, encoding=None, errors=None, newline=None):
    logical = Path(os.path.abspath(path))
    if logical != schema: return old_open(path, mode, buffering, encoding, errors, newline)
    if mode != 'r' or logical.resolve() != schema or logical.is_symlink():
        raise ValueError('schema_path_or_mode')
    with os.fdopen(os.open(str(logical), os.O_RDONLY | os.O_NOFOLLOW),'rb') as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode): raise ValueError('schema_not_regular')
        data = stream.read(8 * 1024 * 1024 + 1)
        after = os.fstat(stream.fileno())
        if (before.st_ino,before.st_size,before.st_mtime_ns) != (after.st_ino,after.st_size,after.st_mtime_ns):
            raise ValueError('schema_changed')
        if len(data) > 8 * 1024 * 1024: raise ValueError('schema_oversize')
    if fault == 'schema-buffer': data += b'\n '
    class Reader(io.TextIOWrapper):
        def read(self, size=-1):
            if size != -1: raise ValueError('partial_schema_read')
            result = super().read(size)
            events.append({'kind':'data','path':str(schema.relative_to(root)),
                           'module':'schema','sha256':digest(data)})
            return result
    return Reader(io.BytesIO(data),encoding=encoding,errors=errors,newline=newline)
def failure(test, err):
    cls, exc, tb = err
    frames=[]
    while tb is not None:
        if len(frames) >= 256: raise ObservationProtocolError('traceback_limit')
        code=tb.tb_frame.f_code; name=relative(code.co_filename)
        origin=code_origins.get(id(code))
        frames.append({'path':name if name is not None else str(Path(code.co_filename).resolve()),
                       'function':code.co_name,'line':tb.tb_lineno,'lasti':tb.tb_lasti,
                       'owned':name is not None,'sha256':origin[2] if origin else None})
        tb=tb.tb_next
    graph=capture_exception_graph(exc)
    message=graph['nodes'][0]['message']
    return {'id':test.id(),'type':cls.__module__+'.'+cls.__qualname__,
            'message':message,'frames':frames,'chain':project_exception_chain(graph),
            'exception_graph':graph}
summary={}
class Result(unittest.TextTestResult):
    def startTest(self,test):
        summary['actual_ids'].append(test.id()); super().startTest(test)
    def addFailure(self,test,err):
        summary['failure_details'].append(failure(test,err)); super().addFailure(test,err)
class Runner(unittest.TextTestRunner):
    def run(self,suite):
        summary.update(discovered=suite.countTestCases(),actual_ids=[],failure_details=[])
        result=super().run(suite)
        summary.update(run=result.testsRun,failures=[t.id() for t,_ in result.failures],
                       errors=[t.id() for t,_ in result.errors],
                       skipped=[(t.id(),reason) for t,reason in result.skipped],success=result.wasSuccessful())
        return result
argv=['unittest']+(['tests.test_api_gates_retirement','-v'] if mode=='package' else
                  ['discover','-s','tests','-p','test_api_gates_retirement.py','-v'])
with patch.object(SourceFileLoader,'source_to_code',compiling), patch.object(Path,'open',opening):
    program=unittest.TestProgram(module=None,argv=argv,exit=False,
                                testRunner=Runner(verbosity=2,resultclass=Result))
module='tests.test_api_gates_retirement' if mode=='package' else 'test_api_gates_retirement'
summary['sources']={n:str(Path(sys.modules[n].__file__).resolve())
                    for n in (module,'scripts.api_gates.retirement','scripts.api_gates.common') if n in sys.modules}
summary['packages']={}
for n in ('tests','scripts','scripts.api_gates'):
    if n in sys.modules:
        origin=sys.modules[n].__spec__.origin
        summary['packages'][n]=str(Path(origin).resolve()) if origin else 'namespace'
summary['consumed']=events
summary['capture_sha256']='1eff2862db7e851512e79a7c73087dda78bfe33056784ffb1bb7748626152a21'
Path(report).write_text(json.dumps(summary))
sys.exit(0 if program.result.wasSuccessful() else 1)
'''
