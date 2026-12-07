"""실험용 데이터 고르기: 이름 붙인 그룹에 SAgoge 문항을 담는다 (SQLite, data/select/select.sqlite).
고른 문항은 내용까지 함께 저장하므로 표본을 다시 뽑아도 사라지지 않는다. SArena 는 평가 전용이라 다루지 않는다."""
import json, os, re, sqlite3, time
from contextlib import contextmanager

from common.paths import MEDIA, SELECT
from server.sagoge import by_id

SCHEMA = """create table if not exists groups(gid integer primary key autoincrement, name text not null, created text not null, deleted text);
create unique index if not exists live_name on groups(name) where deleted is null;
create table if not exists picks(gid integer not null, id text not null, at text not null, item text not null, primary key(gid, id));"""


@contextmanager
def db():
    os.makedirs(SELECT, exist_ok=True); c = sqlite3.connect(f"{SELECT}/select.sqlite", timeout=10); c.executescript(SCHEMA)
    try:
        with c: yield c
    finally: c.close()


def now(): return time.strftime("%Y-%m-%d %H:%M:%S")


def clean(name):
    name = " ".join(str(name or "").split())
    if not name or len(name) > 60: raise ValueError("그룹 이름은 1–60자로 적어 주세요")
    return name


def live(c, gid):
    r = c.execute("select name from groups where gid=? and deleted is null", (gid,)).fetchone()
    if not r: raise ValueError("없는 그룹입니다")
    return r[0]


def groups():
    with db() as c:
        return [dict(zip(("gid", "name", "created", "n"), r)) for r in c.execute(
            "select g.gid, g.name, g.created, count(p.id) from groups g left join picks p on p.gid=g.gid where g.deleted is null group by g.gid order by g.gid")]


def create(name):
    name = clean(name)
    with db() as c:
        try: return {"gid": c.execute("insert into groups(name, created) values(?,?)", (name, now())).lastrowid}
        except sqlite3.IntegrityError: raise ValueError("같은 이름의 그룹이 있습니다")


def rename(gid, name):
    name = clean(name)
    with db() as c:
        live(c, gid)
        try: c.execute("update groups set name=? where gid=?", (name, gid))
        except sqlite3.IntegrityError: raise ValueError("같은 이름의 그룹이 있습니다")
    return {"ok": True}


def delete(gid):
    """목록에서만 감춘다. 고른 기록은 DB 에 남는다."""
    with db() as c: live(c, gid); c.execute("update groups set deleted=? where gid=?", (now(), gid))
    return {"ok": True}


def pick(gid, ids, on):
    with db() as c:
        live(c, gid)
        if on:
            pool = by_id(); miss = [i for i in ids if i not in pool]
            if miss: raise ValueError(f"표본에 없는 문항입니다: {miss[0]}")
            c.executemany("insert or ignore into picks values(?,?,?,?)", [(gid, i, now(), json.dumps(pool[i], ensure_ascii=False)) for i in ids])
        else: c.executemany("delete from picks where gid=? and id=?", [(gid, i) for i in ids])
        return {"n": c.execute("select count(*) from picks where gid=?", (gid,)).fetchone()[0]}


def picked_ids(gid):
    with db() as c: return {r[0] for r in c.execute("select id from picks where gid=?", (gid,))}


def picked(gid):
    """고른 순서대로. 표본에 아직 있으면 최신 내용 (학습 여부 표시 등) 을 쓴다."""
    pool = by_id()
    with db() as c: return [pool.get(i) or json.loads(t) for i, t in c.execute("select id, item from picks where gid=? order by at, rowid", (gid,))]


def save(gid):
    """그룹 → data/select/<이름>_<번호>.jsonl. 실험 코드가 바로 읽는 파일."""
    with db() as c: name = live(c, gid)
    items = picked(gid)
    if not items: raise ValueError("고른 문항이 없습니다")
    path = os.path.realpath(SELECT) + "/" + re.sub(r"[^\w-]+", "_", name) + f"_{gid}.jsonl"
    with open(path + ".tmp", "w") as f:
        for x in items:
            f.write(json.dumps({"group": name, "id": x["id"], "task": f"{x['bench']}/{x['task']}", "stage": x["stage"], "line": x["line"], "split": {True: "SAgoge-train", False: "SAgoge-others"}.get(x["used"]),
                                "n_el": x["n_el"], "instruction": x["instruction"], "image": f"{MEDIA}/{x['image']}" if x.get("image") else None, "svg": x["svg"]}, ensure_ascii=False) + "\n")
    os.replace(path + ".tmp", path); return {"path": path, "n": len(items)}
