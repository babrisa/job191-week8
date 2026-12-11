from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_create_and_get_recipe():
    r = client.post(
        "/recipes",
        json={"title": "Pancakes", "ingredients": ["flour", "milk"], "tags": ["breakfast"]},
    )
    assert r.status_code == 200
    rid = r.json()["id"]
    r2 = client.get(f"/recipes/{rid}")
    assert r2.status_code == 200
    assert r2.json()["title"] == "Pancakes"
    assert r2.json()["tags"] == ["breakfast"]


def test_list_recipes():
    client.post("/recipes", json={"title": "Toast"})
    r = client.get("/recipes")
    assert r.status_code == 200
    assert any(rec["title"] == "Toast" for rec in r.json())


def test_unknown_recipe_404():
    r = client.get("/recipes/99999")
    assert r.status_code == 404


def test_tag_filter():
    client.post("/recipes", json={"title": "TagFilterSoup", "tags": ["tfdinner"]})
    client.post("/recipes", json={"title": "TagFilterEggs", "tags": ["tfbreakfast", "quick"]})
    r = client.get("/recipes", params={"tag": "tfbreakfast"})
    assert r.status_code == 200
    titles = [rec["title"] for rec in r.json()]
    assert "TagFilterEggs" in titles
    assert "TagFilterSoup" not in titles
    assert all("tfbreakfast" in rec["tags"] for rec in r.json())
    assert client.get("/recipes", params={"tag": "nosuchtag"}).json() == []
    all_titles = [rec["title"] for rec in client.get("/recipes").json()]
    assert "TagFilterSoup" in all_titles and "TagFilterEggs" in all_titles


def _mk(title, ingredients):
    return client.post("/recipes", json={"title": title, "ingredients": ingredients}).json()["id"]


def test_shopping_list_merges_and_dedupes():
    a = _mk("A", ["flour", "Milk", "eggs"])
    b = _mk("B", ["milk", " flour ", "sugar"])
    r = client.get(f"/shopping-list?ids={a},{b},{a}")
    assert r.status_code == 200
    assert r.json()["ingredients"] == ["flour", "Milk", "eggs", "sugar"]


def test_shopping_list_unknown_id_404():
    a = _mk("A", ["flour"])
    assert client.get(f"/shopping-list?ids={a},99999").status_code == 404


def test_shopping_list_malformed_ids_400():
    for bad in ["abc", "1,,2", "1,x", ""]:
        assert client.get("/shopping-list", params={"ids": bad}).status_code == 400


def test_shopping_list_missing_ids_422():
    assert client.get("/shopping-list").status_code == 422
