# -*- coding:utf-8 -*-
import unittest

from app.services.job_log_display import job_log_badge, job_log_content_preview, job_log_status_line
from app.services.job_log_outcome import (
    STATUS_ERROR,
    STATUS_FAIL,
    STATUS_PENDING,
    STATUS_RUNNING,
    STATUS_SUCCESS,
    STATUS_TIMEOUT,
)


class TestJobLogDisplay(unittest.TestCase):
    def test_status_from_http_code(self):
        self.assertEqual(job_log_status_line(200, 'ok body'), ('HTTP 200', 'ok'))
        self.assertEqual(job_log_status_line(404, 'nf'), ('HTTP 404', 'warn'))
        self.assertEqual(job_log_status_line(500, 'err'), ('HTTP 500', 'fail'))

    def test_status_from_error_content(self):
        self.assertEqual(
            job_log_status_line(None, '发生严重错误: timeout'),
            ('请求异常', 'fail'),
        )
        self.assertEqual(
            job_log_status_line(None, '触发URL安全校验未通过'),
            ('未执行触发', 'muted'),
        )

    def test_status_from_legacy_blocked_url_wording(self):
        self.assertEqual(
            job_log_status_line(None, '回调URL安全校验未通过: http://127.0.0.1/x'),
            ('未执行触发', 'muted'),
        )

    def test_badge(self):
        cases = (
            ('success', STATUS_SUCCESS, ('成功', 'ok')),
            ('fail', STATUS_FAIL, ('失败', 'fail')),
            ('error', STATUS_ERROR, ('异常', 'error')),
            ('timeout', STATUS_TIMEOUT, ('超时', 'timeout')),
            ('running', STATUS_RUNNING, ('执行中', 'running')),
            ('pending', STATUS_PENDING, ('已入队', 'pending')),
            ('none', None, (None, None)),
            ('unknown', 'bogus', (None, None)),
            # Keep the original persisted-value literals independent of constants.
            ('literal_success', 'success', ('成功', 'ok')),
            ('literal_fail', 'fail', ('失败', 'fail')),
            ('literal_pending', 'pending', ('已入队', 'pending')),
        )
        for case_id, status, expected in cases:
            with self.subTest(case=case_id, status=status):
                self.assertEqual(job_log_badge(status), expected)

    def test_content_preview_truncates(self):
        long_text = 'x' * 200
        self.assertTrue(job_log_content_preview(long_text, 120).endswith('…'))
        self.assertEqual(job_log_content_preview('short', 120), 'short')


if __name__ == '__main__':
    unittest.main()
