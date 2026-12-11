"""Recipe Box — starter app for Week 8.

A tiny FastAPI service for recipes and tags, with a static frontend. Use it as the
playground for concurrent multi-agent work and a generator-critic loop.

Run:
    pip install -r requirements.txt
    uvicorn main:app --reload
    # open http://localhost:8000/
Test:
    pytest
"""
import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel

BASE = Path(__file__).parent
DB_PATH = BASE / "recipes.db"

app = FastAPI(title="Recipe Box")


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with closing(get_db()) as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS recipes (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                title       TEXT NOT NULL,
                ingredients TEXT NOT NULL,  -- JSON list of strings
                tags        TEXT NOT NULL   -- JSON list of strings
            )"""
        )
        conn.commit()


init_db()


class RecipeIn(BaseModel):
    title: str
    ingredients: list[str] = []
    tags: list[str] = []


def _row_to_recipe(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "title": row["title"],
        "ingredients": json.loads(row["ingredients"]),
        "tags": json.loads(row["tags"]),
    }


@app.get("/")
def index():
    return FileResponse(BASE / "static" / "index.html")


@app.post("/recipes")
def create_recipe(recipe: RecipeIn):
    with closing(get_db()) as conn:
        cur = conn.execute(
            "INSERT INTO recipes (title, ingredients, tags) VALUES (?, ?, ?)",
            (recipe.title, json.dumps(recipe.ingredients), json.dumps(recipe.tags)),
        )
        conn.commit()
        rid = cur.lastrowid
    return {"id": rid, **recipe.model_dump()}


@app.get("/recipes")
def list_recipes(tag: str | None = None):
    with closing(get_db()) as conn:
        rows = conn.execute("SELECT * FROM recipes ORDER BY id").fetchall()
    recipes = [_row_to_recipe(r) for r in rows]
    if tag is not None:
        recipes = [r for r in recipes if tag in r["tags"]]
    return recipes


@app.get("/recipes/{recipe_id}")
def get_recipe(recipe_id: int):
    with closing(get_db()) as conn:
        row = conn.execute("SELECT * FROM recipes WHERE id = ?", (recipe_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="unknown recipe")
    return _row_to_recipe(row)


@app.get("/shopping-list")
def shopping_list(ids: str):
    """Merge ingredients of the given recipes (comma-separated ids), de-duplicated
    case-insensitively, in first-seen order. Malformed ids -> 400, unknown ids -> 404."""
    try:
        id_list = [int(p) for p in ids.split(",")]
    except ValueError:
        raise HTTPException(status_code=400, detail="ids must be comma-separated integers")
    id_list = list(dict.fromkeys(id_list))
    with closing(get_db()) as conn:
        marks = ",".join("?" * len(id_list))
        rows = conn.execute(
            f"SELECT * FROM recipes WHERE id IN ({marks})", id_list
        ).fetchall()
    by_id = {r["id"]: _row_to_recipe(r) for r in rows}
    missing = [i for i in id_list if i not in by_id]
    if missing:
        raise HTTPException(status_code=404, detail=f"unknown recipe ids: {missing}")
    seen: dict[str, str] = {}
    for i in id_list:
        for ing in by_id[i]["ingredients"]:
            name = ing.strip()
            if name:
                seen.setdefault(name.casefold(), name)
    return {"ids": id_list, "ingredients": list(seen.values())}


_LEADING_QTY = re.compile(r"^(\s*)(\d+/\d+|\d+(?:\.\d+)?)(?=\s|$)")


def _format_qty(value: float) -> str:
    text = f"{value:.2f}".rstrip("0").rstrip(".")
    return text or "0"


def _scale_ingredient(ing: str, factor: float) -> str:
    """Scale a leading quantity such as "200 g flour" or "1/2 cup milk".
    Ingredients without a leading number are returned unchanged."""
    m = _LEADING_QTY.match(ing)
    if m is None:
        return ing
    tok = m.group(2)
    if "/" in tok:
        num, den = tok.split("/")
        if float(den) == 0:
            return ing
        value = float(num) / float(den)
    else:
        value = float(tok)
    return m.group(1) + _format_qty(value * factor) + ing[m.end(2):]


@app.get("/recipes/{recipe_id}/scaled")
def scaled_recipe(
    recipe_id: int,
    factor: float = Query(..., gt=0, allow_inf_nan=False),
):
    """Return the recipe with leading ingredient quantities multiplied by factor."""
    recipe = get_recipe(recipe_id)
    recipe["ingredients"] = [_scale_ingredient(i, factor) for i in recipe["ingredients"]]
    return recipe
