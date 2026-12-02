"""D0：隔离数据库验证独立连接的新鲜读取不提交/刷新调用者事务。"""
import argparse
import json
import sys
from pathlib import Path

from sqlalchemy import Integer, create_engine, select, text
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.backend_test_resources import (
    OwnedDockerService,
    OwnedSQLiteDirectory,
    require_owned_mysql,
    require_owned_sqlite,
)


class Base(DeclarativeBase):
    pass


class Probe(Base):
    __tablename__ = 'fresh_read_probe'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    revision: Mapped[int] = mapped_column(Integer, nullable=False)


def verify(url, owner=None):
    url = require_owned_mysql(url, owner) if isinstance(owner, OwnedDockerService) else require_owned_sqlite(url, owner)
    engine = create_engine(url)
    try:
        Base.metadata.create_all(engine)
        with engine.begin() as connection:
            connection.execute(Probe.__table__.insert().values(id=1, revision=0))
        with Session(engine) as caller:
            old = caller.get(Probe, 1)
            assert old.revision == 0
            with engine.begin() as other:
                other.execute(Probe.__table__.update().where(Probe.id == 1).values(revision=1))
            assert caller.get(Probe, 1).revision == 0  # identity map 不是最新事实
            pending = Probe(id=2, revision=5)
            caller.add(pending)
            with engine.connect() as fresh:
                assert fresh.scalar(select(Probe.revision).where(Probe.id == 1)) == 1
                assert fresh.scalar(select(Probe.id).where(Probe.id == 2)) is None
            assert pending in caller.new
            assert caller.in_transaction()
            caller.rollback()
        return {'identity_map_stale': True, 'independent_read_current': True,
                'caller_pending_work_untouched': True}
    finally:
        engine.dispose()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--backend', choices=['sqlite'], required=True)
    parser.parse_args()
    with OwnedSQLiteDirectory() as owner:
        result = {'sqlite': verify(owner.url('probe.sqlite'), owner)}
    result['isolated_cleanup'] = True
    print(json.dumps(result))


if __name__ == '__main__':
    main()
