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
