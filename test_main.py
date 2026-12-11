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


def test_scaled_recipe_doubles_quantities():
    rid = client.post(
        "/recipes",
        json={
            "title": "ScaleCake",
            "ingredients": ["200 g flour", "2 eggs", "1/2 cup milk", "salt", "1.5 tsp vanilla"],
            "tags": ["dessert"],
        },
    ).json()["id"]
    r = client.get(f"/recipes/{rid}/scaled", params={"factor": 2})
    assert r.status_code == 200
    body = r.json()
    assert body["id"] == rid
    assert body["title"] == "ScaleCake"
    assert body["tags"] == ["dessert"]
    assert body["ingredients"] == ["400 g flour", "4 eggs", "1 cup milk", "salt", "3 tsp vanilla"]
    # the stored recipe is not modified
    assert client.get(f"/recipes/{rid}").json()["ingredients"][0] == "200 g flour"


def test_scaled_recipe_fractional_factor():
    rid = _mk("ScaleHalf", ["200 g flour", "3 eggs"])
    r = client.get(f"/recipes/{rid}/scaled", params={"factor": 0.5})
    assert r.status_code == 200
    assert r.json()["ingredients"] == ["100 g flour", "1.5 eggs"]


def test_scaled_recipe_keeps_non_quantity_ingredients():
    rid = _mk("ScaleSalt", ["salt", "  pinch of pepper", "2x butter"])
    r = client.get(f"/recipes/{rid}/scaled", params={"factor": 3})
    assert r.json()["ingredients"] == ["salt", "  pinch of pepper", "2x butter"]


def test_scaled_recipe_unknown_404():
    assert client.get("/recipes/99999/scaled", params={"factor": 2}).status_code == 404


def test_scaled_recipe_bad_factor_422():
    rid = _mk("ScaleBad", ["1 egg"])
    for bad in ["0", "-1", "abc", "inf", "nan", "1e-9", "0.001", "1001", "1e308"]:
        assert client.get(f"/recipes/{rid}/scaled", params={"factor": bad}).status_code == 422
    assert client.get(f"/recipes/{rid}/scaled").status_code == 422


def test_scaled_recipe_mixed_number():
    rid = _mk("ScaleMixed", ["1 1/2 cups flour", "2 1/4 tsp salt"])
    body = client.get(f"/recipes/{rid}/scaled", params={"factor": 2}).json()
    assert body["ingredients"] == ["3 cups flour", "4.5 tsp salt"]
    body = client.get(f"/recipes/{rid}/scaled", params={"factor": 0.1}).json()
    assert body["ingredients"][0] == "0.15 cups flour"


def test_scaled_recipe_tiny_quantity_not_zero():
    rid = _mk("ScaleTiny", ["1 egg", "200 g flour"])
    body = client.get(f"/recipes/{rid}/scaled", params={"factor": 0.01}).json()
    assert body["ingredients"] == ["0.01 egg", "2 g flour"]


def test_scaled_recipe_decimal_at_fractional_factor():
    rid = _mk("ScaleDec", ["1.5 cups milk"])
    body = client.get(f"/recipes/{rid}/scaled", params={"factor": 0.5}).json()
    assert body["ingredients"] == ["0.75 cups milk"]


def test_scaled_recipe_huge_quantity_left_unchanged():
    huge = "9" * 400 + " g flour"  # float() overflows to inf, so the scaled value is not finite
    rid = _mk("ScaleHuge", [huge])
    body = client.get(f"/recipes/{rid}/scaled", params={"factor": 2}).json()
    assert body["ingredients"] == [huge]


def test_scaled_recipe_leaves_stored_recipe_unchanged():
    ings = ["200 g flour", "1 1/2 cups milk", "2 eggs", "salt"]
    rid = _mk("ScaleStored", ings)
    client.get(f"/recipes/{rid}/scaled", params={"factor": 3})
    assert client.get(f"/recipes/{rid}").json()["ingredients"] == ings


def test_scaled_recipe_factor_one_keeps_text():
    ings = ["2.675 g salt", "1/3 cup water", "1 1/2 cups flour"]
    rid = _mk("ScaleOne", ings)
    body = client.get(f"/recipes/{rid}/scaled", params={"factor": 1}).json()
    assert body["ingredients"] == ings


def test_scaled_recipe_spaced_slash_left_unchanged():
    rid = _mk("ScaleSlash", ["1 / 2 cup sugar"])
    body = client.get(f"/recipes/{rid}/scaled", params={"factor": 2}).json()
    assert body["ingredients"] == ["1 / 2 cup sugar"]


def test_scaled_recipe_zero_denominator_left_unchanged():
    rid = _mk("ScaleZeroDen", ["1 1/0 cup milk", "1/0 cup water"])
    body = client.get(f"/recipes/{rid}/scaled", params={"factor": 2}).json()
    assert body["ingredients"] == ["1 1/0 cup milk", "1/0 cup water"]


def test_scaled_recipe_factor_boundaries_accepted():
    rid = _mk("ScaleBounds", ["1 egg"])
    assert client.get(f"/recipes/{rid}/scaled", params={"factor": 0.01}).json()["ingredients"] == ["0.01 egg"]
    assert client.get(f"/recipes/{rid}/scaled", params={"factor": 1000}).json()["ingredients"] == ["1000 egg"]
