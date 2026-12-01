"""B6 real factory, signatures/permissions and memory-only service writes; no outbound."""

import unittest
from urllib.parse import parse_qs, urlsplit

from bs4 import BeautifulSoup

import tests.test_request_trace_status as memory
from app import db
from datas.model.rbac_user import RbacUser
from datas.model.user_group import UserGroup

T = memory.T


class TestManagementTrace(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        memory.TestStatusTrace.setUpClass()
        cls.app = memory.TestStatusTrace.app
        cls.group_id = memory.TestStatusTrace.group_id
        cls.user_ids = memory.TestStatusTrace.user_ids
        try:
            with cls.app.app_context():
                target = RbacUser(
                    username="b6-target",
                    role="viewer",
                    is_active=1,
                    auth_version=1,
                    email="b6-target@example.invalid",
                    job_title="tech",
                    nickname="B6 target",
                )
                target.set_password("b6-isolated-browser")
                db.session.add(target)
                db.session.flush()
                cls.target_id = target.id
                db.session.add(UserGroup(user_id=target.id, group_id=cls.group_id))
                db.session.commit()
        except Exception:
            cls.tearDownClass()
            raise

    @classmethod
    def tearDownClass(cls):
        memory.TestStatusTrace.tearDownClass()

    def client(self, role="admin"):
        return memory.TestStatusTrace.client(self, role)

    def test_a_dynamic_native_actions_keep_post_redirect_and_actual_result_id(self):
        client = self.client()
        for path, data, result in (
            ("/rbac/users/reset_password", {"id": self.target_id}, "/rbac/users"),
            ("/rbac/users/reset_token", {"id": self.target_id}, "/rbac/users"),
            ("/rbac/api_token/reset", {}, "/rbac/api_token"),
        ):
            with self.subTest(path=path):
                response = client.post(path + "?_cp_trace=" + T, data=dict(csrf_token="b3-csrf", **data))
                self.assertEqual(response.status_code, 302)
                self.assertEqual(response.headers["X-Request-Id"], T)
                self.assertEqual(parse_qs(urlsplit(response.location).query)["_cp_trace"], [T])
                page = client.get(response.location)
                self.assertEqual(page.status_code, 200)
                self.assertEqual(urlsplit(response.location).path, result)
                self.assertEqual(page.headers["X-Request-Id"], T)
        with self.app.app_context():
            target = db.session.get(RbacUser, self.target_id)
            self.assertEqual(target.must_reset_password, 1)
            self.assertTrue(target.api_token)

    def test_a_standalone_disable_seed_validation_and_final_result(self):
        client = self.client()
        page = client.get("/rbac/users/set_active?id=%s&is_active=0&_cp_trace=%s" % (self.target_id, T))
        self.assertEqual(page.status_code, 200)
        form = BeautifulSoup(page.data, "html.parser").select_one("form.js-ajax-form[data-cp-trace-id]")
        self.assertIsNotNone(form)
        self.assertEqual(urlsplit(form["action"]).path, "/rbac/users/set_active")
        self.assertEqual(form["data-cp-trace-id"], T)
        bad = client.post(
            "/rbac/users/set_active?_cp_trace=" + T,
            data={"id": self.target_id, "is_active": 0, "reason": "", "csrf_token": "b3-csrf"},
            headers={"X-Request-Id": T, "X-Requested-With": "XMLHttpRequest"},
        )
        self.assertEqual(bad.json["errcode"], 1)
        good = client.post(
            "/rbac/users/set_active?_cp_trace=" + T,
            data={"id": self.target_id, "is_active": 0, "reason": "B6 isolated disable", "csrf_token": "b3-csrf"},
        )
        self.assertEqual(good.status_code, 302)
        self.assertEqual(parse_qs(urlsplit(good.location).query)["_cp_trace"], [T])
        with self.app.app_context():
            self.assertEqual(db.session.get(RbacUser, self.target_id).is_active, 0)

    def test_a_permissions_scope_csrf_and_existing_group_form_contract(self):
        for role in ("viewer", "operator"):
            for path in ("/rbac/users/reset_token", "/rbac/users/reset_password", "/rbac/users/set_active"):
                response = self.client(role).post(path, data={"id": self.target_id, "csrf_token": "b3-csrf"})
                self.assertEqual(response.status_code, 403)
        response = self.client().post("/rbac/users/reset_token", data={"id": self.target_id})
        self.assertEqual(response.json["errcode"], 1)
        self.assertIn("CSRF", response.json["errmsg"])
        for path in ("/rbac/groups", "/rbac/groups/edit?id=" + str(self.group_id)):
            page = self.client().get(path)
            self.assertEqual(page.status_code, 200)
        form = BeautifulSoup(page.data, "html.parser").select_one("form[data-cp-trace-id]:not(#cp-logout-form)")
        self.assertIsNotNone(form)

    def test_b_single_and_batch_review_use_real_services_and_one_http_context(self):
        from unittest.mock import patch

        from flask import g

        import app.rbac.views as views
        from datas.model.rbac_registration_request import RbacRegistrationRequest
        from datas.model.rbac_registration_request_group import RbacRegistrationRequestGroup
        from datas.utils.times import utc_now_hms

        with self.app.app_context():
            ids = []
            for index in range(5):
                name = "b6-unit-review-" + str(index)
                row = RbacRegistrationRequest(
                    username=name,
                    email=name + "@example.invalid",
                    role="viewer",
                    group_ids=str(self.group_id),
                    status="pending",
                    pending_username=name,
                    job_title="tech",
                    nickname="B6 unit",
                    create_time=utc_now_hms(),
                )
                row.set_password("b6-isolated-password")
                db.session.add(row)
                db.session.flush()
                ids.append(row.id)
                db.session.add(RbacRegistrationRequestGroup(registration_request_id=row.id, group_id=self.group_id))
            db.session.commit()
        client = self.client()
        approved = client.post(
            "/rbac/registration_review/approve?_cp_trace=" + T, data={"id": ids[0], "csrf_token": "b3-csrf"}
        )
        self.assertEqual(approved.status_code, 302)
        self.assertEqual(parse_qs(urlsplit(approved.location).query)["_cp_trace"], [T])
        original = views.reject_registration
        adopted = []

        def reject(*args, **kwargs):
            adopted.append(g.request_id)
            return original(*args, **kwargs)

        with patch.object(views, "reject_registration", side_effect=reject):
            single = client.post(
                "/rbac/registration_review/reject?_cp_trace=" + T,
                data={"id": ids[1], "comment": "isolated rejection", "csrf_token": "b3-csrf"},
            )
            self.assertEqual(single.status_code, 302)
            batch = client.post(
                "/rbac/registration_review/batch_reject",
                headers={"X-Request-Id": T},
                data={"ids": ",".join(str(i) for i in ids[2:4]), "comment": "isolated batch", "csrf_token": "b3-csrf"},
            )
            self.assertEqual(batch.json["errcode"], 0)
            self.assertEqual(batch.json["result"]["outcome"], "all_success")
        self.assertEqual(adopted, [T, T, T])
        partial = client.post(
            "/rbac/registration_review/batch_reject",
            headers={"X-Request-Id": T},
            data={"ids": str(ids[4]) + ",999999", "comment": "isolated partial", "csrf_token": "b3-csrf"},
        )
        self.assertEqual(partial.json["errcode"], 1)
        self.assertEqual(partial.json["result"]["outcome"], "partial_failure")
        self.assertFalse(partial.json.get("url"))
        with self.app.app_context():
            self.assertEqual(db.session.get(RbacRegistrationRequest, ids[0]).status, "approved")
            self.assertTrue(all(db.session.get(RbacRegistrationRequest, i).status == "rejected" for i in ids[1:]))

    def test_c_tags_real_create_update_view_and_linked_delete_two_posts(self):
        from sqlalchemy import select

        from datas.model.tag import Tag
        from datas.model.task_tag import TaskTag

        client = self.client()
        headers = {"X-Request-Id": T, "X-Requested-With": "XMLHttpRequest"}
        created = client.post(
            "/rbac/tags/create",
            headers=headers,
            data={"csrf_token": "b3-csrf", "name": "B6-unit-tag", "group_id": self.group_id, "description": "initial"},
        )
        self.assertEqual(created.json["errcode"], 0)
        with self.app.app_context():
            tag = db.session.scalar(select(Tag).where(Tag.name == "B6-unit-tag"))
            tag_id = tag.id
            db.session.add(TaskTag(task_id=1, tag_id=tag_id))
            db.session.commit()
        viewed = client.get("/rbac/tags/tasks?tag_id=" + str(tag_id), headers=headers)
        self.assertEqual(viewed.json["errcode"], 0)
        self.assertEqual(viewed.json["data"]["tag_name"], "B6-unit-tag")
        updated = client.post(
            "/rbac/tags/update",
            headers=headers,
            data={"csrf_token": "b3-csrf", "tag_id": tag_id, "new_name": "B6-unit-renamed", "description": "updated"},
        )
        self.assertEqual(updated.json["errcode"], 0)
        pending = client.post(
            "/rbac/tags/delete", headers=headers, data={"csrf_token": "b3-csrf", "tag_id": tag_id, "force": ""}
        )
        self.assertEqual(pending.json["errcode"], 2)
        self.assertTrue(pending.json["data"]["need_confirm"])
        with self.app.app_context():
            self.assertIsNotNone(db.session.get(Tag, tag_id))
        final = client.post(
            "/rbac/tags/delete", headers=headers, data={"csrf_token": "b3-csrf", "tag_id": tag_id, "force": "1"}
        )
        self.assertEqual(final.json["errcode"], 0)
        for response in (created, viewed, updated, pending, final):
            self.assertEqual(response.headers["X-Request-Id"], T)
        with self.app.app_context():
            self.assertIsNone(db.session.get(Tag, tag_id))
            self.assertIsNone(db.session.scalar(select(TaskTag).where(TaskTag.tag_id == tag_id)))

    def test_c_partial_query_routes_and_old_410_stay_independent_and_denied(self):
        import uuid

        client = self.client()
        seen = []
        for path in (
            "/cron_list",
            "/rbac/users",
            "/rbac/audit-logs",
            "/operation_log_list",
            "/job_log_all_list",
            "/job_log_list?id=1",
        ):
            rid = str(uuid.uuid4())
            response = client.get(path + ("&" if "?" in path else "?") + "partial=1", headers={"X-Request-Id": rid})
            self.assertEqual(response.status_code, 200, (path, response.data[:200]))
            self.assertEqual(response.headers["X-Request-Id"], rid)
            self.assertIsInstance(response.json, dict)
            seen.append(rid)
        self.assertEqual(len(set(seen)), 6)
        for path in ("/job_log_delete", "/cron_del"):
            response = client.post(path, data={"id": 1, "csrf_token": "b3-csrf"})
            self.assertEqual(response.status_code, 410)
        for role in ("viewer", "operator"):
            denied = self.client(role).post(
                "/rbac/tags/delete", data={"tag_id": 1, "force": "1", "csrf_token": "b3-csrf"}
            )
            self.assertEqual(denied.status_code, 403)

    def test_d_missing_optional_template_context_preserves_native_disable_page(self):
        from unittest.mock import patch

        processors = self.app.template_context_processors
        without_trace = [fn for fn in processors[None] if fn.__name__ != "request_trace_form_context"]
        with patch.dict(processors, {None: without_trace}):
            page = self.client().get("/rbac/users/set_active?id=%s&is_active=0" % self.target_id)
        self.assertEqual(page.status_code, 200)
        form = BeautifulSoup(page.data, "html.parser").select_one("form.js-ajax-form")
        self.assertEqual(form["action"], "/rbac/users/set_active")
        self.assertNotIn("data-cp-trace-id", form.attrs)
