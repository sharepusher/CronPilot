#!/usr/bin/python3
# -*- coding:utf-8 -*-

from typing import Optional

from sqlalchemy.orm import Mapped, mapped_column

from app import db
from app.auth.password import hash_password, verify_login_password


class RbacUser(db.Model):
    __tablename__ = 'rbac_users'
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(
        db.String(64), nullable=False, unique=True, index=True
    )
    display_timezone: Mapped[Optional[str]] = mapped_column(db.String(128), nullable=True)
    password_hash: Mapped[str] = mapped_column(db.String(255), nullable=False)
    role: Mapped[str] = mapped_column(db.String(20), nullable=False, default='viewer')
    is_active: Mapped[int] = mapped_column(db.SMALLINT, nullable=False, default=1)
    auth_version: Mapped[int] = mapped_column(
        db.Integer, nullable=False, default=0, server_default='0'
    )
    must_reset_password: Mapped[int] = mapped_column(
        db.SMALLINT, nullable=False, default=0
    )
    status_reason: Mapped[str] = mapped_column(
        db.String(500), nullable=False, default=''
    )
    # S6：用户级 API Token（按用户所属组隔离 + 自动过期）
    api_token: Mapped[str] = mapped_column(
        db.String(64), nullable=True, unique=True, index=True, default=None
    )
    api_token_expires_at: Mapped[Optional[int]] = mapped_column(
        db.BigInteger, nullable=True, default=None
    )
    email: Mapped[Optional[str]] = mapped_column(
        db.String(128), nullable=True, index=True, default=None
    )
    # OPT-P1-10：岗位类型（tech/ops/qa/pm/proj_mgr/strategy/operation/other:xxx）
    job_title: Mapped[Optional[str]] = mapped_column(
        db.String(64), nullable=True, default=None
    )
    # OPT-P1-10：花名
    nickname: Mapped[Optional[str]] = mapped_column(
        db.String(64), nullable=True, default=None
    )
    create_time: Mapped[int] = mapped_column(db.BigInteger, nullable=False, default=0, index=True)
    # B3：最近登录时间（登录成功时更新）
    last_login_at: Mapped[Optional[int]] = mapped_column(
        db.BigInteger, nullable=True, default=None
    )

    def set_password(self, plain):
        self.password_hash = hash_password(plain)

    def check_password(self, plain):
        return verify_login_password(plain, self.password_hash)
