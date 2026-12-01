"""B6 owned memory fixture for CUA; sanitized HTTP and completion-event evidence."""

import argparse
import json
import logging
import sys
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def require(value, reason):
    if not value:
        raise ValueError(reason)


def verify(output, phase):
    rows = [json.loads(s) for s in (output / "http.jsonl").read_text().splitlines()]
    logs = [json.loads(s) for s in (output / "request-events.jsonl").read_text().splitlines()]
    if phase == "a":
        roots = [r for r in rows if r["path"] == "/rbac/users/set_active" and r["method"] == "POST"]
        require(len(roots) == 1, "disable_action_missing")
        require(roots[0]["status"] == 302, "disable_not_redirected")
        chain = [r for r in rows if r["id"] == roots[0]["id"]]
        require([r["path"] for r in chain] == ["/rbac/users/set_active", "/rbac/users"], "disable_result_missing")
        require(chain[-1]["states"]["users"].get("b6-target") == 0, "disable_not_persisted")
        require(all(r["navigation_ids"] == [roots[0]["id"]] for r in chain), "native_carrier_mismatch")
    elif phase == "b":
        roots = [
            r
            for r in rows
            if r["method"] == "POST"
            and r["path"] in ("/rbac/registration_review/reject", "/rbac/registration_review/batch_reject")
        ]
        require(len(roots) == 2, "review_actions_missing")
        for r in roots:
            chain = [x for x in rows if x["id"] == r["id"]]
            require(
                len(chain) == 2 and chain[-1]["path"] == "/rbac/registration_review" and chain[-1]["status"] == 200,
                "review_result_missing",
            )
            require(r["status"] == 302 or r.get("errcode") == 0, "review_not_success")
            calls = [x for x in chain[-1]["review_calls"] if x["id"] == r["id"]]
            require(len(calls) == (2 if "batch_" in r["path"] else 1), "review_internal_loop_mismatch")
        require(all(s == "rejected" for s in rows[-1]["states"]["registrations"].values()), "review_not_persisted")
    else:
        roots = [r for r in rows if r["path"] in ("/rbac/tags/create", "/rbac/tags/update", "/rbac/tags/tasks")]
        delete = [r for r in rows if r["path"] == "/rbac/tags/delete"]
        require(len(roots) == 3 and len(delete) == 2, "tag_actions_missing")
        require(
            delete[0]["id"] == delete[1]["id"] and delete[0].get("errcode") == 2 and delete[1].get("errcode") == 0,
            "delete_chain_broken",
        )
        require("B6-linked" not in rows[-1]["states"]["tags"], "delete_not_persisted")
        for root in roots:
            require(root.get("errcode") == 0, "tag_business_failure")
            chain = [r for r in rows if r["id"] == root["id"]]
            wanted = [root["path"]] if root["path"].endswith("/tasks") else [root["path"], "/rbac/tags"]
            require([r["path"] for r in chain] == wanted, "tag_result_chain_missing")
            if len(chain) > 1:
                require(chain[-1]["navigation_ids"] == [root["id"]], "tag_result_carrier_mismatch")
        chain = [r for r in rows if r["id"] == delete[0]["id"]]
        require(
            [r["path"] for r in chain] == ["/rbac/tags/delete", "/rbac/tags/delete", "/rbac/tags"],
            "delete_result_missing",
        )
        require(chain[-1]["navigation_ids"] == [delete[0]["id"]], "delete_result_carrier_mismatch")
        roots.append(delete[0])
        queries = [r for r in rows if r.get("partial") and r["incoming_id"]]
        require(
            set("/cron_list" if r["path"] == "/" else r["path"] for r in queries)
            >= {
                "/cron_list",
                "/rbac/users",
                "/rbac/audit-logs",
                "/operation_log_list",
                "/job_log_all_list",
                "/job_log_list",
            },
            "query_callers_missing",
        )
        roots.extend(queries)
    require(len({r["id"] for r in roots}) == len(roots), "independent_actions_reused_id")
    for root in roots:
        chain = [r for r in rows if r["id"] == root["id"]]
        require(all(r["response_id"] == root["id"] for r in chain), "response_id_mismatch")
        require(all(r["status"] in (200, 302) for r in chain), "action_http_failure")
        if phase == "c" or "batch_" in root["path"]:
            require(root["incoming_id"] == root["id"], "action_header_mismatch")
        expected = Counter((r["method"], r["endpoint"], r["status"]) for r in chain)
        actual = Counter(
            (r["method"], r["endpoint"], r["status_code"])
            for r in logs
            if r.get("event") == "request.completed" and r.get("request_id") == root["id"]
        )
        require(expected == actual, "completion_event_mismatch")
    return {
        "status": "PASS",
        "phase": phase,
        "actions": len(roots),
        "http_observations": len(rows),
        "boundary": "real factory/auth/CSRF/scope/DB/services; scheduler startup and outbound forbidden; UI via CUA",
    }


def serve(output, port):
    from flask import g, request, session
    from sqlalchemy import select
    from werkzeug.serving import make_server

    from app import db
    from app.logging_config import _ContextInjectFilter, _CronPilotJsonFormatter
    from app.request_tracking import _STATE_KEY
    from config import TestingConfig
    from datas.model.rbac_registration_request import RbacRegistrationRequest
    from datas.model.rbac_registration_request_group import RbacRegistrationRequestGroup
    from datas.model.rbac_user import RbacUser
    from datas.model.tag import Tag
    from datas.model.task_tag import TaskTag
    from datas.utils.times import utc_now_hms
    from tests.test_request_trace_management import TestManagementTrace as Fixture

    require(not any(output.iterdir()), "refuse_nonempty_fixture_directory")
    with patch.object(
        TestingConfig, "SQLALCHEMY_ENGINE_OPTIONS", dict(TestingConfig.SQLALCHEMY_ENGINE_OPTIONS, pool_recycle=-1)
    ):
        Fixture.setUpClass()
    handler = None
    try:
        app = Fixture.app
        app.config["TESTING"] = False
        with app.app_context():
            admin = db.session.get(RbacUser, Fixture.user_ids["admin"])
            admin.api_token = "B6-isolated-test-token-not-valid-outside-fixture"
            for index in range(1, 4):
                user = "b6-applicant-" + str(index)
                row = RbacRegistrationRequest(
                    email=user + "@example.invalid",
                    username=user,
                    role="viewer",
                    group_ids=str(Fixture.group_id),
                    status="pending",
                    pending_username=user,
                    job_title="tech",
                    nickname="B6 applicant",
                    create_time=utc_now_hms(),
                )
                row.set_password("b6-isolated-registration")
                db.session.add(row)
                db.session.flush()
                db.session.add(RbacRegistrationRequestGroup(registration_request_id=row.id, group_id=Fixture.group_id))
            tag = Tag(name="B6-linked", group_id=Fixture.group_id)
            db.session.add(tag)
            db.session.flush()
            db.session.add(TaskTag(task_id=1, tag_id=tag.id))
            db.session.commit()
        import app.rbac.views as views

        original = views.reject_registration
        calls = []

        def review(*args, **kwargs):
            calls.append({"application_id": args[0], "id": g.request_id})
            return original(*args, **kwargs)

        with patch.object(views, "reject_registration", side_effect=review):
            handler = logging.FileHandler(output / "request-events.jsonl", encoding="utf-8")
            handler.addFilter(_ContextInjectFilter())
            handler.setFormatter(_CronPilotJsonFormatter("%(message)s"))
            logger = logging.getLogger("cronpilot.request")
            old = (logger.handlers, logger.level, logger.propagate)
            logger.handlers, logger.level, logger.propagate = [handler], logging.INFO, False

            @app.after_request
            def observation(response):
                request.environ["b6.observation"] = {
                    "role": session.get("role"),
                    "states": {
                        "users": {u.username: u.is_active for u in db.session.scalars(select(RbacUser)).all()},
                        "registrations": {
                            str(r.id): r.status for r in db.session.scalars(select(RbacRegistrationRequest)).all()
                        },
                        "tags": [t.name for t in db.session.scalars(select(Tag)).all()],
                    },
                }
                return response

            inner = app.wsgi_app

            def observe(environ, start_response):
                row = {}

                def accept(status, headers, exc_info=None):
                    row.update(
                        status=int(status.split()[0]),
                        response_id=next((v for k, v in headers if k.lower() == "x-request-id"), None),
                    )
                    return start_response(status, headers, exc_info)

                body = inner(environ, accept)
                if not row.get("response_id"):
                    return body
                try:
                    chunks = list(body)
                finally:
                    if hasattr(body, "close"):
                        body.close()
                state = environ.get(_STATE_KEY) or {}
                query = parse_qs(environ.get("QUERY_STRING", ""))
                row.update(environ.get("b6.observation", {}))
                row.update(
                    id=state.get("id"),
                    method=environ["REQUEST_METHOD"],
                    path=environ["PATH_INFO"],
                    endpoint=state.get("endpoint"),
                    incoming_id=environ.get("HTTP_X_REQUEST_ID"),
                    navigation_ids=query.get("_cp_trace", []),
                    partial=query.get("partial") == ["1"],
                    review_calls=list(calls),
                )
                try:
                    row["errcode"] = json.loads(b"".join(chunks)).get("errcode")
                except (ValueError, UnicodeError, AttributeError):
                    pass
                with (output / "http.jsonl").open("a") as stream:
                    stream.write(json.dumps(row) + "\n")
                return chunks

            app.wsgi_app = observe
            (output / "fixture.json").write_text(
                json.dumps(
                    {
                        "memory_only": True,
                        "owned_port": port,
                        "target_user": Fixture.target_id,
                        "scheduler_start_and_outbound_forbidden": True,
                    }
                )
                + "\n"
            )
            print("B6_FIXTURE_READY 127.0.0.1:%s" % port, flush=True)
            make_server("127.0.0.1", port, app).serve_forever()
    finally:
        if handler:
            logger.handlers, logger.level, logger.propagate = old
            handler.close()
        Fixture.tearDownClass()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serve", action="store_true")
    parser.add_argument("--phase", choices=["a", "b", "c"], default="a")
    parser.add_argument("--port", type=int, default=51003)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    if args.serve:
        serve(args.output_dir, args.port)
    else:
        print(json.dumps(verify(args.output_dir, args.phase), indent=2))
