from flask import Flask, render_template, request, redirect, url_for
import sqlite3

app = Flask(__name__)

DB_NAME = "recipes.db"

def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

@app.route("/")
def index():
    conn = get_db_connection()
    recipes = conn.execute("SELECT * FROM recipes WHERE active = 1").fetchall()
    conn.close()
    return render_template("index.html", recipes=recipes)

@app.route("/add-recipe", methods=("GET", "POST"))
def add_recipe():
    if request.method == "POST":
        name = request.form["name"]
        conn = get_db_connection()
        conn.execute("INSERT INTO recipes (name, active) VALUES (?, ?)", (name, 1))
        conn.commit()
        conn.close()
        return redirect(url_for("index"))
    return render_template("add_recipe.html")

@app.route("/add-ingredients/<int:recipe_id>", methods=["POST"])
def add_ingredients(recipe_id):
    names = request.form.getlist("name[]")
    quantities = request.form.getlist("quantity[]")
    units = request.form.getlist("unit[]")

    conn = get_db_connection()
    for name, qty, unit in zip(names, quantities, units):
        conn.execute(
            "INSERT INTO ingredients (recipe_id, name, quantity, unit) VALUES (?, ?, ?, ?)",
            (recipe_id, name, float(qty), unit)
        )
    conn.commit()
    conn.close()
    return redirect(url_for("view_recipe", recipe_id=recipe_id))

@app.route("/totals")
def totals():
    conn = get_db_connection()
    totals = conn.execute("""
        SELECT ingredients.name, ingredients.unit, SUM(ingredients.quantity) as total_qty
        FROM ingredients
        JOIN recipes ON ingredients.recipe_id = recipes.id
        WHERE recipes.active = 1
        GROUP BY ingredients.name, ingredients.unit
    """).fetchall()
    conn.close()
    return render_template("totals.html", totals=totals)

@app.route("/view-recipe/<int:recipe_id>")
def view_recipe(recipe_id):
    conn = get_db_connection()
    recipe = conn.execute("SELECT * FROM recipes WHERE id = ?", (recipe_id,)).fetchone()
    ingredients = conn.execute(
        "SELECT * FROM ingredients WHERE recipe_id = ?", (recipe_id,)
    ).fetchall()
    conn.close()

    if recipe is None:
        return "<h1>Recipe not found</h1>", 404

    return render_template("view_recipe.html", recipe=recipe, ingredients=ingredients)


@app.route("/edit-ingredient/<int:ingredient_id>", methods=("GET", "POST"))
def edit_ingredient(ingredient_id):
    conn = get_db_connection()
    ingredient = conn.execute(
        "SELECT * FROM ingredients WHERE id = ?", (ingredient_id,)
    ).fetchone()

    if request.method == "POST":
        name = request.form["name"]
        qty = float(request.form["quantity"])
        unit = request.form["unit"]

        conn.execute(
            "UPDATE ingredients SET name = ?, quantity = ?, unit = ? WHERE id = ?",
            (name, qty, unit, ingredient_id)
        )
        conn.commit()
        conn.close()
        return redirect(f"/view-recipe/{ingredient['recipe_id']}")

    conn.close()
    return render_template("edit_ingredient.html", ingredient=ingredient)

@app.route("/delete-recipe/<int:recipe_id>", methods=("POST",))
def delete_recipe(recipe_id):
    conn = get_db_connection()
    # First delete all ingredients linked to the recipe
    conn.execute("DELETE FROM ingredients WHERE recipe_id = ?", (recipe_id,))
    # Then delete the recipe itself
    conn.execute("DELETE FROM recipes WHERE id = ?", (recipe_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("index"))

@app.route("/delete-ingredient/<int:ingredient_id>", methods=["POST"])
def delete_ingredient(ingredient_id):
    conn = get_db_connection()
    # Get the ingredient so we know its recipe_id
    ingredient = conn.execute("SELECT * FROM ingredients WHERE id = ?", (ingredient_id,)).fetchone()
    if ingredient:
        conn.execute("DELETE FROM ingredients WHERE id = ?", (ingredient_id,))
        conn.commit()
        recipe_id = ingredient['recipe_id']
        conn.close()
        # Redirect back to the recipe page
        return redirect(url_for('view_recipe', recipe_id=recipe_id))
    conn.close()
    # If ingredient not found, redirect to index
    return redirect(url_for('index'))


if __name__ == "__main__":
    app.run(debug=True)
