"""Protect HTTP responses and the original legacy business return protocol."""
import unittest

from flask import Flask, jsonify
from werkzeug.wrappers import Response

from app.decorated import api_deal_return


class ApiDealReturnTests(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)
        self.context = self.app.app_context()
        self.context.push()
        self.addCleanup(self.context.pop)

    def wrapped(self, result):
        return api_deal_return(lambda: result)()

    def test_response_identity_and_headers(self):
        response = Response('denied', status=403, headers={'X-Test': 'keep'})
        self.assertIs(self.wrapped(response), response)

    def test_flask_json_response_identity(self):
        response = jsonify(errcode=1, errmsg='任务不存在')
        self.assertIs(self.wrapped(response), response)

    def test_response_status_tuple(self):
        value = (jsonify(errcode=1, errmsg='权限不足'), 403)
        self.assertIs(self.wrapped(value), value)
        response = self.app.make_response(self.wrapped(value))
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.get_json()['errmsg'], '权限不足')

    def test_response_status_headers_tuple(self):
        value = (Response('blocked'), 401, {'WWW-Authenticate': 'Bearer'})
        # Werkzeug Response conversion reads request.environ in Flask.make_response.
        with self.app.test_request_context():
            response = self.app.make_response(self.wrapped(value))
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.headers['WWW-Authenticate'], 'Bearer')
        self.assertEqual(response.get_data(as_text=True), 'blocked')

    def test_response_headers_tuple(self):
        with self.app.test_request_context():
            response = self.app.make_response(self.wrapped((Response('ok'), {'X-Test': 'keep'})))
        self.assertEqual(response.headers['X-Test'], 'keep')

    def test_original_business_protocol(self):
        cases = [('ok', 0, 'ok', None), ({'a': 1}, 0, 'success', {'a': 1}),
                 ([1, 2], 0, 'success', [1, 2]), (('message', {'x': 1}), 0, 'message', {'x': 1}),
                 ((None, 'payload'), 0, 'success', 'payload'),
                 (('', 'payload'), 0, 'success', 'payload'),
                 ((7, 'business failure', {'x': 1}), 7, 'business failure', {'x': 1})]
        for value, code, message, data in cases:
            with self.subTest(value=value):
                response = self.wrapped(value)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.get_json(), {'errcode': code, 'errmsg': message,
                                                       'data': data, 'result': data})

    def test_exception_still_generic(self):
        def broken():
            raise RuntimeError('private-secret')
        with self.assertLogs('app.decorated', level='ERROR'):
            response = api_deal_return(broken)()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['errcode'], 1)
        self.assertEqual(response.get_json()['errmsg'], '服务器内部错误')
        self.assertNotIn('private-secret', response.get_data(as_text=True))
