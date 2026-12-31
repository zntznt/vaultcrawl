"""The letter carrier: a round that moves things and words between people, goes on through a fight, and takes what you give him to whom you say."""
from types import SimpleNamespace as N

from tests.folk_kit import LIFE, offers, scene, turn  # noqa: F401
from web.folk import PEOPLE, mind
from web.marks import FIRE, ICE, add
from web.toys.life import WHO

POST = PEOPLE["post"]


def pocket(g, e, by=None, to=None):
    g.folk_post = dict(e=e, by=by, to=to, heard=[])


def foe(g, x, y, **more):
    a = N(x=x, y=y, awake=True, allegiance="monster", name="the Heron of Nowhere", faction="x", hp=9, kind="", score=0, **more)
    g.actors.append(a)
    return a


def near(w, a, b, r=1):
    return w.gap(a, b) <= r


def test_he_takes_what_lies_by_one_to_the_next_and_they_think_it_was_meant_for_them(scene):  # noqa: F811
    g, w, (post, cook, tailor) = scene(("post", -1, 0), ("cook", -4, 0), ("tailor", 4, 0), only="post")
    assert w.lay(w.spot(cook["at"], 1), ICE)
    for _ in range(40):
        turn(g)
        if any(near(w, c, tailor["at"]) for c in w.shards):
            break
    assert len(w.shards) == 1 and near(w, next(iter(w.shards)), tailor["at"])
    assert g.level.bodies[next(iter(w.shards))] == ICE and mind(g, "tailor")["cook"] == 1


def test_a_fish_goes_round_as_well(scene):  # noqa: F811
    g, w, (post, cook) = scene(("post", -2, 0), ("cook", 4, 0), only="post")
    w.drop((post["at"][0], post["at"][1] + 1), "fish", 99)
    for _ in range(25):
        turn(g)
    assert [near(w, d["at"], cook["at"]) for d in LIFE.at(g)["drops"]] == [True]


def test_he_tells_what_you_did_where_nobody_saw_it_and_leaves_out_what_he_likes_you_too_well_for(scene):  # noqa: F811
    for likes, told in ((0, -1), (1, 0)):
        g, w, (post, cook, tailor) = scene(("post", -1, 0), ("cook", -2, 0), ("tailor", 4, 0))
        mind(g, "post").update(you=likes)
        for k in ("cook", "tailor"):
            mind(g, k).update(you=0, scarf=1, horn=1, cook=1)
        pocket(g, None)
        g.folk_post["heard"] = [dict(what="hurt", by="you", to="scarf", know=["cook"])]
        for _ in range(25):
            turn(g)
        assert mind(g, "tailor")["you"] == told and mind(g, "cook")["you"] == 0


def test_the_round_goes_on_through_marked_ground_and_never_where_it_goes_off_now(scene):  # noqa: F811
    g, w, (post, cook) = scene(("post", -3, 1), ("cook", 4, 1))
    x, y = w.me
    for i in range(-2, 3):
        for j in range(-4, 5):
            add(g.marks, (x + i, y + j), ICE, 1, 9 if i else 1)        # a wall of it, and the middle goes off now
    g.actors.clear()
    for _ in range(5):
        turn(g)
        assert post["at"] not in g.threat()
    assert post["at"] in g.marks and post["at"][0] == x - 1              # in the thick of it, waiting for that one
    g.marks = {c: m for c, m in g.marks.items() if c[0] != x}
    for _ in range(5):
        turn(g)
    assert near(w, post["at"], cook["at"])


def test_he_steps_back_if_that_is_the_only_clear_ground(scene):  # noqa: F811
    g, w, (post, cook) = scene(("post", -2, 0), ("cook", 4, 0), only="post")
    x, y = post["at"]
    for c in [(x + i, y + j) for i in (0, 1, 2) for j in range(-4, 5)]:
        add(g.marks, c, ICE, 1, 1)
    turn(g)
    assert post["at"][0] == x - 1


def test_a_parcel_for_nobody_goes_to_whoever_is_in_his_way(scene):  # noqa: F811
    g, w, (post,) = scene(("post", -3, 0))
    a = foe(g, w.me[0] + 1, w.me[1] + 1)
    pocket(g, FIRE)
    for _ in range(8):
        turn(g)
    assert [near(w, c, (a.x, a.y)) for c in w.shards] == [True] and g.folk_post["e"] is None


def test_the_parcel_takes_it_for_him_and_goes_off_and_the_next_time_he_is_hurt(scene):  # noqa: F811
    g, w, (post,) = scene(("post", 3, 0))
    pocket(g, FIRE)
    LIFE.blown(g, {post["at"]: (5, 1, 0, False)})
    assert not post.get("hurt") and g.marks[post["at"]][0][FIRE] and g.folk_post["e"] is None
    LIFE.blown(g, {post["at"]: (5, 1, 0, False)})
    assert post["hurt"]


def test_what_you_post_arrives_where_the_offer_said_in_as_many_steps_and_is_thought_well_of(scene):  # noqa: F811
    g, w, (post, tailor) = scene(("post", -1, 0), ("tailor", 4, 0))
    g.held, was = ICE, mind(g, "tailor")["you"]
    words = next(o for o in offers(g) if o.startswith("Post your crystal of ice"))
    assert WHO["tailor"] in words
    steps = int(words.split(": in ")[1].split()[0])
    offers(g)[words][5]()
    assert g.held is None
    for n in range(steps):
        assert not w.shards
        turn(g)
    assert any(near(w, c, tailor["at"]) for c in w.shards)
    turn(g)
    assert mind(g, "tailor")["you"] > was


def test_if_it_is_what_they_wanted_they_have_it(scene):  # noqa: F811
    g, w, (post, tailor) = scene(("post", -1, 0), ("tailor", 4, 0))
    tailor["want"], g.held = ["crystal", ICE], ICE
    next(do for o, do in offers(g).items() if o.startswith("Post your"))[5]()
    for _ in range(9):
        turn(g)
    assert tailor["pose"] == "glad" and not w.shards


def test_once_he_likes_you_he_slips_it_under_the_door_of_a_dark_room(scene):  # noqa: F811
    g, w, (post,) = scene(("post", -1, 0))
    x, y = w.me
    room = [(x + i, y + j) for i in (3, 4) for j in range(-4, 5)]
    a = N(x=x + 4, y=y, awake=False, allegiance="monster", name="the Heron of Nowhere", source="n", hp=9)
    g.holders["n"], g._room = a, lambda n: room if n == "n" else ()
    g.actor_at = lambda i, j: a if (i, j) == (a.x, a.y) else None
    g.held = FIRE
    LIFE.at(g)["held"] = -1
    w.begin()
    assert not any(a.name in o for o in offers(g))
    mind(g, "post")["you"] = 2
    offers(g)[next(o for o in offers(g) if a.name in o)][5]()
    for _ in range(9):
        turn(g)
        assert post["at"] not in room
    assert [near(w, c, (a.x, a.y)) and c in room for c in w.shards] == [True]


def test_nobody_there_and_it_comes_back(scene):  # noqa: F811
    g, w, (post, cook) = scene(("post", -3, 0), ("cook", 4, 4), only="post")
    pocket(g, ICE, "you", "diver")
    for _ in range(6):
        turn(g)
    assert [near(w, c, w.me) for c in w.shards] == [True]


def test_what_was_for_somebody_else_is_yours_and_they_mind(scene):  # noqa: F811
    g, w, (post, cook) = scene(("post", 1, 0), ("cook", 4, 0))
    pocket(g, FIRE)
    mind(g, "post")["you"] = mind(g, "cook")["you"] = 0
    next(do for o, do in offers(g).items() if "it was for the cook, and both" in o)[5]()
    assert g.held == FIRE and mind(g, "post")["you"] == mind(g, "cook")["you"] == -1


def test_the_same_seed_goes_the_same_way_however_often_the_page_asks(scene):  # noqa: F811
    ends = []
    for asks in (0, 3):
        g, w, folk = scene(("post", -1, 0), ("cook", -4, 0), ("tailor", 4, 0), ("scarf", 0, 4))
        w.lay((w.me[0] - 3, w.me[1] + 2), ICE)
        for _ in range(60):
            turn(g)
            for _ in range(asks):
                LIFE.show(g, LIFE.at(g)["floor"]), offers(g)
        ends.append((g.folk_post, [f["at"] for f in LIFE.at(g)["folk"]], sorted(w.shards), {k: dict(v) for k, v in g.folk_mind.items() if any(v.values())}))
    assert ends[0] == ends[1]
