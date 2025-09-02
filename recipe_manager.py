
#!/usr/bin/env python3
import argparse, sqlite3, csv, os

def connect(db_path):
    return sqlite3.connect(db_path)

def init_db(conn):
    cur = conn.cursor()
    cur.execute("CREATE TABLE IF NOT EXISTS recipes (id INTEGER PRIMARY KEY AUTOINCREMENT, code TEXT UNIQUE, name TEXT, active INTEGER)")
    cur.execute("CREATE TABLE IF NOT EXISTS ingredients (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE, unit TEXT)")
    cur.execute("CREATE TABLE IF NOT EXISTS recipe_items (id INTEGER PRIMARY KEY AUTOINCREMENT, recipe_id INTEGER, ingredient_id INTEGER, qty REAL, FOREIGN KEY(recipe_id) REFERENCES recipes(id), FOREIGN KEY(ingredient_id) REFERENCES ingredients(id))")
    conn.commit()

def add_recipe(conn, code, name, active):
    cur = conn.cursor()
    cur.execute("INSERT INTO recipes(code,name,active) VALUES (?,?,?)", (code,name,active))
    conn.commit()

def add_item(conn, recipe_code, ingredient, unit, qty):
    cur = conn.cursor()
    r = cur.execute("SELECT id FROM recipes WHERE code=?",(recipe_code,)).fetchone()
    if not r: raise ValueError("Recipe not found")
    rid = r[0]
    ing = cur.execute("SELECT id FROM ingredients WHERE name=?",(ingredient,)).fetchone()
    if not ing:
        cur.execute("INSERT INTO ingredients(name,unit) VALUES(?,?)",(ingredient,unit))
        iid = cur.lastrowid
    else:
        iid = ing[0]
    cur.execute("INSERT INTO recipe_items(recipe_id,ingredient_id,qty) VALUES(?,?,?)",(rid,iid,qty))
    conn.commit()

def totals(conn, active_only=False, recipes=None):
    cur = conn.cursor()
    sql = "SELECT i.name,i.unit,SUM(ri.qty) FROM recipe_items ri JOIN ingredients i ON ri.ingredient_id=i.id JOIN recipes r ON ri.recipe_id=r.id"
    where, params = [], []
    if active_only:
        where.append("r.active=1")
    if recipes:
        qs = ",".join("?"*len(recipes))
        where.append(f"r.code IN ({qs})")
        params.extend(recipes)
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " GROUP BY i.name,i.unit ORDER BY i.name"
    return cur.execute(sql, params).fetchall()

def set_active(conn, recipe_code, active):
    cur = conn.cursor()
    cur.execute("UPDATE recipes SET active=? WHERE code=?",(active,recipe_code))
    conn.commit()

def delete_recipe(conn, recipe_code):
    cur = conn.cursor()
    r = cur.execute("SELECT id FROM recipes WHERE code=?",(recipe_code,)).fetchone()
    if not r: return
    rid = r[0]
    cur.execute("DELETE FROM recipe_items WHERE recipe_id=?",(rid,))
    cur.execute("DELETE FROM recipes WHERE id=?",(rid,))
    conn.commit()

def export_csv(conn, path):
    cur = conn.cursor()
    cur.execute("SELECT r.code,r.name,r.active,i.name,i.unit,ri.qty FROM recipe_items ri JOIN recipes r ON ri.recipe_id=r.id JOIN ingredients i ON ri.ingredient_id=i.id")
    rows = cur.fetchall()
    with open(path,"w",newline="") as f:
        w = csv.writer(f)
        w.writerow(["RecipeCode","RecipeName","Active","Ingredient","Unit","Qty"])
        w.writerows(rows)

def import_csv(conn, path, replace=False):
    if replace:
        cur = conn.cursor()
        cur.execute("DELETE FROM recipe_items")
        cur.execute("DELETE FROM ingredients")
        cur.execute("DELETE FROM recipes")
        conn.commit()
    with open(path) as f:
        r = csv.DictReader(f)
        for row in r:
            cur = conn.cursor()
            rc = row["RecipeCode"]; rn = row["RecipeName"]; act=int(row["Active"]); ing=row["Ingredient"]; unit=row["Unit"]; qty=float(row["Qty"])
            cur.execute("INSERT OR IGNORE INTO recipes(code,name,active) VALUES(?,?,?)",(rc,rn,act))
            cur.execute("INSERT OR IGNORE INTO ingredients(name,unit) VALUES(?,?)",(ing,unit))
            rid = cur.execute("SELECT id FROM recipes WHERE code=?",(rc,)).fetchone()[0]
            iid = cur.execute("SELECT id FROM ingredients WHERE name=?",(ing,)).fetchone()[0]
            cur.execute("INSERT INTO recipe_items(recipe_id,ingredient_id,qty) VALUES(?,?,?)",(rid,iid,qty))
            conn.commit()

def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd")

    p_init = sub.add_parser("init")
    p_init.add_argument("--db",required=True)

    p_addr = sub.add_parser("add-recipe")
    p_addr.add_argument("--db",required=True); p_addr.add_argument("--code",required=True); p_addr.add_argument("--name",required=True); p_addr.add_argument("--active",type=int,default=1)

    p_addi = sub.add_parser("add-item")
    p_addi.add_argument("--db",required=True); p_addi.add_argument("--recipe",required=True); p_addi.add_argument("--ingredient",required=True); p_addi.add_argument("--unit",required=True); p_addi.add_argument("--qty",type=float,required=True)

    p_tot = sub.add_parser("totals")
    p_tot.add_argument("--db",required=True); p_tot.add_argument("--active-only",type=int,default=0); p_tot.add_argument("--recipes",nargs="*")

    p_act = sub.add_parser("activate")
    p_act.add_argument("--db",required=True); p_act.add_argument("--recipe",required=True)
    p_deact = sub.add_parser("deactivate")
    p_deact.add_argument("--db",required=True); p_deact.add_argument("--recipe",required=True)

    p_del = sub.add_parser("delete-recipe")
    p_del.add_argument("--db",required=True); p_del.add_argument("--recipe",required=True)

    p_exp = sub.add_parser("export-csv")
    p_exp.add_argument("--db",required=True); p_exp.add_argument("--path",required=True)

    p_imp = sub.add_parser("import-csv")
    p_imp.add_argument("--db",required=True); p_imp.add_argument("--path",required=True); p_imp.add_argument("--replace",type=int,default=0)

    args = p.parse_args()
    if not args.cmd: return
    conn = connect(args.db)

    if args.cmd=="init":
        init_db(conn); print("DB initialized",args.db)
    elif args.cmd=="add-recipe":
        add_recipe(conn,args.code,args.name,args.active); print("Recipe added")
    elif args.cmd=="add-item":
        add_item(conn,args.recipe,args.ingredient,args.unit,args.qty); print("Item added")
    elif args.cmd=="totals":
        rows = totals(conn,args.active_only,args.recipes)
        for n,u,q in rows:
            print(f"{n}\t{u}\t{q}")
    elif args.cmd=="activate":
        set_active(conn,args.recipe,1); print("Activated")
    elif args.cmd=="deactivate":
        set_active(conn,args.recipe,0); print("Deactivated")
    elif args.cmd=="delete-recipe":
        delete_recipe(conn,args.recipe); print("Deleted")
    elif args.cmd=="export-csv":
        export_csv(conn,args.path); print("Exported")
    elif args.cmd=="import-csv":
        import_csv(conn,args.path,args.replace); print("Imported")

if __name__=="__main__": main()
