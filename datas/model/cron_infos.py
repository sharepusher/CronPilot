#!/usr/bin/python3
# -*- coding:utf-8 -*-

from typing import Optional

from sqlalchemy.orm import Mapped, mapped_column

from app import db


class CronInfos(db.Model):
    __tablename__ = 'cron_infos'
    edit_revision: Mapped[int] = mapped_column(
        db.BigInteger, nullable=False, default=0, server_default='0',
        doc='任务配置/状态/关系的并发版本；不是更新时间或调度版本',
    )
    __mapper_args__ = {
        'version_id_col': edit_revision,
        'version_id_generator': lambda previous: 0 if previous is None else previous + 1,
    }
    id: Mapped[int] = mapped_column(
        db.BigInteger().with_variant(db.Integer, 'sqlite'),
        primary_key=True,
        autoincrement=True,
    )
    task_name: Mapped[str] = mapped_column(db.String(120), nullable=False)
    task_keyword: Mapped[str] = mapped_column(
        db.String(500), nullable=False, default=''
    )
    run_date: Mapped[Optional[str]] = mapped_column(
        db.String(25), default='', doc='执行时间'
    )
    schedule_is_utc: Mapped[Optional[bool]] = mapped_column(
        db.Boolean, nullable=True, default=True, doc='本版本确认的 UTC 调度定义',
    )
    schedule_generation: Mapped[Optional[str]] = mapped_column(db.String(32), nullable=True)
    one_shot_claim: Mapped[Optional[str]] = mapped_column(db.String(32), nullable=True)
    day_of_week: Mapped[Optional[str]] = mapped_column(
        db.String(10), default='', doc='星期几'
    )
    day: Mapped[Optional[str]] = mapped_column(db.String(20), default='', doc='号(日)')
    hour: Mapped[Optional[str]] = mapped_column(db.String(10), default='', doc='小时')
    minute: Mapped[Optional[str]] = mapped_column(db.String(10), default='', doc='分钟')
    second: Mapped[Optional[str]] = mapped_column(db.String(10), default='', doc='秒')
    req_url: Mapped[Optional[str]] = mapped_column(db.String(200), default='')
    req_method: Mapped[Optional[str]] = mapped_column(
        db.String(10), default='GET', doc='触发请求方式: GET/POST'
    )
    req_body: Mapped[Optional[str]] = mapped_column(
        db.TEXT, default='', doc='POST 时的 JSON body'
    )
    status: Mapped[Optional[int]] = mapped_column(
        db.SMALLINT, default=True, doc='运行状态，0停止1运行中-1结束任务'
    )
    created_at: Mapped[Optional[int]] = mapped_column(
        db.BigInteger, default=None, index=True, doc='创建时间'
    )
    updated_at: Mapped[Optional[int]] = mapped_column(
        db.BigInteger, default=None, index=True, doc='最后配置编辑时间'
    )
    retire_reason: Mapped[Optional[str]] = mapped_column(
        db.String(500), default='', doc='下线原因'
    )
    retired_at: Mapped[Optional[int]] = mapped_column(
        db.BigInteger, default=None, doc='下线时刻'
    )
    scope_type: Mapped[str] = mapped_column(
        db.String(16),
        nullable=False,
        default='GLOBAL',
        server_default='GLOBAL',
        doc='GLOBAL=全局共享；GROUP=业务组隔离',
    )
    # group_id 已迁移至 task_groups 表（OPT-P1-11），此列已从模型删除
    last_operator_name: Mapped[str] = mapped_column(
        db.String(120),
        nullable=False,
        default='',
        doc='最近发布/编辑/下线操作人展示名',
    )
    last_operated_at: Mapped[int] = mapped_column(
        db.BigInteger,
        nullable=False,
        default=0,
        doc='最近发布/编辑/下线时间',
    )
    timeout_sec: Mapped[Optional[int]] = mapped_column(
        db.Integer,
        nullable=True,
        default=None,
        doc='单任务 HTTP 超时（秒）；NULL = 系统默认 5s；有效范围 1–120',
    )
