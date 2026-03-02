import hashlib
import sqlite3
from datetime import date, timedelta
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox

try:
    from PIL import Image, ImageTk
except Exception:
    Image = None
    ImageTk = None

APP_DIR = Path(__file__).resolve().parent
DB_PATH = APP_DIR / "shop_v3.db"
RES_DIR = APP_DIR / "resources"
PLACEHOLDER = RES_DIR / "picture.png"

GREEN_DISCOUNT = "#2E8B57"
BLUE_EMPTY = "#ADD8E6"
BG = "#efefef"


def sha256(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys = ON;")
    return c


def init_db():
    RES_DIR.mkdir(parents=True, exist_ok=True)
    with conn() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            login TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('guest','client','manager','admin'))
        );

        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS manufacturers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS suppliers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS units (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            article TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            category_id INTEGER NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            manufacturer_id INTEGER NOT NULL,
            supplier_id INTEGER NOT NULL,
            price REAL NOT NULL CHECK(price >= 0),
            unit_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL CHECK(quantity >= 0),
            discount REAL NOT NULL DEFAULT 0 CHECK(discount >= 0 AND discount <= 100),
            image_path TEXT,
            FOREIGN KEY(category_id) REFERENCES categories(id),
            FOREIGN KEY(manufacturer_id) REFERENCES manufacturers(id),
            FOREIGN KEY(supplier_id) REFERENCES suppliers(id),
            FOREIGN KEY(unit_id) REFERENCES units(id)
        );

        CREATE TABLE IF NOT EXISTS order_statuses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            article TEXT UNIQUE NOT NULL,
            client_name TEXT NOT NULL,
            status_id INTEGER NOT NULL,
            order_date TEXT NOT NULL,
            delivery_date TEXT NOT NULL,
            FOREIGN KEY(status_id) REFERENCES order_statuses(id)
        );

        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL CHECK(quantity > 0),
            price_at_order REAL NOT NULL CHECK(price_at_order >= 0),
            FOREIGN KEY(order_id) REFERENCES orders(id) ON DELETE CASCADE,
            FOREIGN KEY(product_id) REFERENCES products(id)
        );
        """)

        c.executemany("INSERT OR IGNORE INTO categories(name) VALUES(?)",
                      [("Женская обувь",), ("Мужская обувь",), ("Кроссовки",)])
        c.executemany("INSERT OR IGNORE INTO manufacturers(name) VALUES(?)",
                      [("Rieker",), ("Kari",), ("CROSBY",)])
        c.executemany("INSERT OR IGNORE INTO suppliers(name) VALUES(?)",
                      [("ООО Поставка-1",), ("ООО Поставка-2",)])
        c.executemany("INSERT OR IGNORE INTO units(name) VALUES(?)", [("пара",), ("шт.",)])
        c.executemany("INSERT OR IGNORE INTO order_statuses(name) VALUES(?)",
                      [("Новый",), ("В обработке",), ("Готов к выдаче",)])

        c.executemany(
            "INSERT OR IGNORE INTO users(login,password_hash,full_name,role) VALUES(?,?,?,?)",
            [
                ("admin3", sha256("admin123"), "Холодков Валерий Антонович", "admin"),
                ("manager3", sha256("manager123"), "Петров Петр Петрович", "manager"),
                ("client3", sha256("client123"), "Сидорова Анна Сергеевна", "client"),
            ],
        )

        c.execute(
            "UPDATE users SET full_name=? WHERE login='admin3'",
            ("Холодков Валерий Антонович",),
        )

        c.executemany(
            """
            INSERT OR IGNORE INTO products(article,name,category_id,description,manufacturer_id,supplier_id,price,unit_id,quantity,discount,image_path)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)
            """,
            [
                ("A-100", "Кроссовки Street", 3, "Легкие повседневные кроссовки", 1, 1, 5990, 1, 12, 10, ""),
                ("A-101", "Туфли Classic", 1, "Классическая модель", 2, 2, 7990, 1, 0, 20, ""),
                ("A-102", "Ботинки Winter", 2, "Теплые зимние ботинки", 3, 1, 9990, 1, 8, 0, ""),
                ("A-103", "Сандалии Breeze", 1, "Летние сандалии", 1, 2, 3590, 1, 18, 5, ""),
                ("A-104", "Полуботинки Loft", 2, "Кожаные полуботинки", 2, 1, 8690, 1, 6, 12, ""),
                ("A-105", "Кеды Basic", 3, "Кеды на каждый день", 3, 2, 4490, 1, 22, 0, ""),
                ("A-106", "Лоферы Prime", 1, "Элегантные лоферы", 1, 1, 7390, 1, 4, 8, ""),
                ("A-107", "Ботильоны Nova", 1, "Осенние ботильоны", 2, 2, 9290, 1, 3, 16, ""),
                ("A-108", "Кроссовки Track", 3, "Спортивная серия", 3, 1, 6790, 1, 14, 7, ""),
                ("A-109", "Ботинки Ranger", 2, "Усиленная подошва", 1, 2, 10490, 1, 5, 0, ""),
                ("A-110", "Тапочки Home", 1, "Домашние тапочки", 2, 1, 1290, 1, 30, 3, ""),
                ("A-111", "Кроссовки Aero", 3, "Легкая сетка", 3, 2, 7290, 1, 9, 18, ""),
            ],
        )

        c.executemany(
            """
            INSERT OR IGNORE INTO orders(article,client_name,status_id,order_date,delivery_date)
            VALUES (?,?,?,?,?)
            """,
            [
                ("ORD-3001", "Смирнов Алексей", 1, date.today().isoformat(), (date.today() + timedelta(days=3)).isoformat()),
                ("ORD-3002", "Кузнецова Марина", 2, (date.today() - timedelta(days=1)).isoformat(), (date.today() + timedelta(days=2)).isoformat()),
                ("ORD-3003", "Орлов Денис", 3, (date.today() - timedelta(days=4)).isoformat(), (date.today() - timedelta(days=1)).isoformat()),
                ("ORD-3004", "Егорова Ольга", 1, date.today().isoformat(), (date.today() + timedelta(days=4)).isoformat()),
                ("ORD-3005", "Сергеев Илья", 2, (date.today() - timedelta(days=2)).isoformat(), (date.today() + timedelta(days=1)).isoformat()),
            ],
        )
        c.commit()

        order_map = {
            x["article"]: x["id"]
            for x in c.execute("SELECT id, article FROM orders").fetchall()
        }
        product_map = {
            x["article"]: (x["id"], x["price"])
            for x in c.execute("SELECT id, article, price FROM products").fetchall()
        }

        seed_order_rows = [
            ("ORD-3001", "A-100", 1),
            ("ORD-3001", "A-103", 2),
            ("ORD-3002", "A-104", 1),
            ("ORD-3002", "A-111", 1),
            ("ORD-3003", "A-105", 2),
            ("ORD-3003", "A-110", 1),
            ("ORD-3004", "A-107", 1),
            ("ORD-3004", "A-108", 1),
            ("ORD-3005", "A-102", 1),
            ("ORD-3005", "A-106", 1),
        ]

        for order_article, prod_article, qty in seed_order_rows:
            oid = order_map.get(order_article)
            prod = product_map.get(prod_article)
            if not oid or not prod:
                continue
            pid, price = prod
            c.execute(
                "INSERT OR IGNORE INTO order_items(order_id,product_id,quantity,price_at_order) VALUES(?,?,?,?)",
                (oid, pid, qty, price),
            )
        c.commit()


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("ООО Обувь — Вариант 3")
        self.geometry("1200x760")
        self.configure(bg=BG)
        self.user = None
        self._img_cache = []
        self.show_login()

    def clear(self):
        for w in self.winfo_children():
            w.destroy()

    def show_login(self):
        self.clear()
        root = ttk.Frame(self, padding=20)
        root.pack(fill="both", expand=True)

        ttk.Label(root, text="ООО Обувь", font=("Times New Roman", 24, "bold")).pack(pady=(20, 10))
        ttk.Label(root, text="Вход в систему", font=("Times New Roman", 14, "bold")).pack(pady=(0, 20))

        form = ttk.Frame(root)
        form.pack()

        ttk.Label(form, text="Логин").grid(row=0, column=0, sticky="w", pady=6)
        self.e_login = ttk.Entry(form, width=35)
        self.e_login.grid(row=1, column=0, pady=4)

        ttk.Label(form, text="Пароль").grid(row=2, column=0, sticky="w", pady=6)
        self.e_pwd = ttk.Entry(form, width=35, show="*")
        self.e_pwd.grid(row=3, column=0, pady=4)

        btns = ttk.Frame(root)
        btns.pack(pady=15)
        ttk.Button(btns, text="Войти", width=28, command=self.login).pack(pady=4)
        ttk.Button(btns, text="Войти как гость", width=28, command=self.guest).pack(pady=4)
        ttk.Button(btns, text="Инициализировать БД", width=28, command=self.reinit).pack(pady=4)

    def reinit(self):
        init_db()
        messagebox.showinfo("Готово", "База данных инициализирована.")

    def login(self):
        login = self.e_login.get().strip()
        pwd = sha256(self.e_pwd.get().strip())
        with conn() as c:
            row = c.execute(
                "SELECT id, full_name, role FROM users WHERE login=? AND password_hash=?",
                (login, pwd),
            ).fetchone()
        if not row:
            messagebox.showerror("Ошибка", "Неверный логин или пароль.")
            return
        self.user = {"id": row["id"], "full_name": row["full_name"], "role": row["role"]}
        self.show_main()

    def guest(self):
        self.user = {"id": 0, "full_name": "Гость", "role": "guest"}
        self.show_main()

    def show_main(self):
        self.clear()
        top = ttk.Frame(self, padding=(10, 8))
        top.pack(fill="x")
        ttk.Label(top, text="ООО Обувь", font=("Times New Roman", 18, "bold")).pack(side="left")
        ttk.Label(top, text=f"Пользователь: {self.user['full_name']}").pack(side="right", padx=12)
        ttk.Button(top, text="Выход", command=self.show_login).pack(side="right")

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=10, pady=10)

        tab_products = ttk.Frame(nb)
        nb.add(tab_products, text="Товары")
        self.build_products_tab(tab_products)

        if self.user["role"] in ("manager", "admin"):
            tab_orders = ttk.Frame(nb)
            nb.add(tab_orders, text="Заказы")
            self.build_orders_tab(tab_orders)

    def load_img(self, path_str: str, size=(110, 110)):
        p = Path(path_str) if path_str else PLACEHOLDER
        if not p.exists():
            p = PLACEHOLDER
        if not p.exists() or Image is None:
            return None
        img = Image.open(p).convert("RGB").resize(size)
        tk_img = ImageTk.PhotoImage(img)
        self._img_cache.append(tk_img)
        return tk_img

    def product_rows(self, search=""):
        q = """
        SELECT p.*, c.name as category, m.name as manufacturer, s.name as supplier, u.name as unit
        FROM products p
        JOIN categories c ON c.id=p.category_id
        JOIN manufacturers m ON m.id=p.manufacturer_id
        JOIN suppliers s ON s.id=p.supplier_id
        JOIN units u ON u.id=p.unit_id
        WHERE p.name LIKE ? OR p.article LIKE ?
        ORDER BY p.id DESC
        """
        with conn() as c:
            return c.execute(q, (f"%{search}%", f"%{search}%")).fetchall()

    def build_products_tab(self, parent):
        tools = ttk.Frame(parent, padding=8)
        tools.pack(fill="x")
        self.srch = ttk.Entry(tools, width=40)
        self.srch.pack(side="left", padx=6)
        ttk.Button(tools, text="Найти", command=self.refresh_products).pack(side="left", padx=4)
        ttk.Button(tools, text="Сброс", command=lambda: (self.srch.delete(0, tk.END), self.refresh_products())).pack(side="left", padx=4)

        if self.user["role"] == "admin":
            ttk.Button(tools, text="Добавить товар", command=self.add_product_dialog).pack(side="right", padx=4)

        wrap = ttk.Frame(parent)
        wrap.pack(fill="both", expand=True, padx=8, pady=8)

        self.canvas = tk.Canvas(wrap, bg=BG, highlightthickness=0)
        yscroll = ttk.Scrollbar(wrap, orient="vertical", command=self.canvas.yview)
        self.list_frame = ttk.Frame(self.canvas)

        self.list_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.create_window((0, 0), window=self.list_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=yscroll.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        yscroll.pack(side="right", fill="y")

        self.refresh_products()

    def refresh_products(self):
        for w in self.list_frame.winfo_children():
            w.destroy()

        rows = self.product_rows(self.srch.get().strip() if hasattr(self, "srch") else "")
        for r in rows:
            bg = BLUE_EMPTY if r["quantity"] == 0 else (GREEN_DISCOUNT if r["discount"] > 15 else "white")
            card = tk.Frame(self.list_frame, bg=bg, bd=2, relief="solid")
            card.pack(fill="x", padx=6, pady=6)

            left = tk.Frame(card, bg=bg, width=130, height=130)
            left.pack(side="left", padx=8, pady=8)
            left.pack_propagate(False)

            img = self.load_img(r["image_path"], (100, 100))
            if img:
                tk.Label(left, image=img, bg=bg).pack(expand=True)
            else:
                tk.Label(left, text="Фото", bg=bg).pack(expand=True)

            center = tk.Frame(card, bg=bg)
            center.pack(side="left", fill="both", expand=True, padx=8, pady=8)
            tk.Label(center, text=f"{r['category']} | {r['name']}", font=("Times New Roman", 12, "bold"), bg=bg).pack(anchor="w")
            tk.Label(center, text=f"Описание: {r['description']}", bg=bg).pack(anchor="w")
            tk.Label(center, text=f"Производитель: {r['manufacturer']}", bg=bg).pack(anchor="w")
            tk.Label(center, text=f"Поставщик: {r['supplier']}", bg=bg).pack(anchor="w")

            price_line = tk.Frame(center, bg=bg)
            price_line.pack(anchor="w")
            if r["discount"] > 0:
                final_price = round(r["price"] * (1 - r["discount"] / 100), 2)
                tk.Label(price_line, text=f"{r['price']} ₽", fg="red",
                         font=("Times New Roman", 11, "overstrike"), bg=bg).pack(side="left", padx=(0, 8))
                tk.Label(price_line, text=f"{final_price} ₽", fg="black", bg=bg).pack(side="left")
            else:
                tk.Label(price_line, text=f"Цена: {r['price']} ₽", bg=bg).pack(side="left")

            tk.Label(center, text=f"Ед. изм.: {r['unit']}", bg=bg).pack(anchor="w")
            tk.Label(center, text=f"Количество на складе: {r['quantity']}", bg=bg).pack(anchor="w")

            right = tk.Frame(card, bg=bg, width=130, height=130, bd=1, relief="solid")
            right.pack(side="right", padx=8, pady=8)
            right.pack_propagate(False)
            tk.Label(right, text=f"Действующая\nскидка\n\n{r['discount']}%", bg=bg,
                     font=("Times New Roman", 11, "bold")).pack(expand=True)

    def add_product_dialog(self):
        d = tk.Toplevel(self)
        d.title("Добавление товара")
        d.geometry("500x520")
        frm = ttk.Frame(d, padding=10)
        frm.pack(fill="both", expand=True)

        fields = [
            ("Артикул", "article"), ("Наименование", "name"), ("Описание", "description"),
            ("Цена", "price"), ("Количество", "quantity"), ("Скидка %", "discount"),
            ("Путь к фото", "image_path")
        ]
        e = {}
        for i, (lbl, key) in enumerate(fields):
            ttk.Label(frm, text=lbl).grid(row=i, column=0, sticky="w", pady=4)
            ent = ttk.Entry(frm, width=45)
            ent.grid(row=i, column=1, pady=4)
            e[key] = ent

        def names(tbl):
            with conn() as c:
                return [x["name"] for x in c.execute(f"SELECT name FROM {tbl} ORDER BY name").fetchall()]

        ttk.Label(frm, text="Категория").grid(row=7, column=0, sticky="w", pady=4)
        cb_cat = ttk.Combobox(frm, values=names("categories"), state="readonly", width=42); cb_cat.grid(row=7, column=1)
        ttk.Label(frm, text="Производитель").grid(row=8, column=0, sticky="w", pady=4)
        cb_man = ttk.Combobox(frm, values=names("manufacturers"), state="readonly", width=42); cb_man.grid(row=8, column=1)
        ttk.Label(frm, text="Поставщик").grid(row=9, column=0, sticky="w", pady=4)
        cb_sup = ttk.Combobox(frm, values=names("suppliers"), state="readonly", width=42); cb_sup.grid(row=9, column=1)
        ttk.Label(frm, text="Ед. изм.").grid(row=10, column=0, sticky="w", pady=4)
        cb_unit = ttk.Combobox(frm, values=names("units"), state="readonly", width=42); cb_unit.grid(row=10, column=1)

        def save():
            try:
                price = float(e["price"].get().strip())
                qty = int(e["quantity"].get().strip())
                disc = float(e["discount"].get().strip() or "0")
                if price < 0 or qty < 0 or not (0 <= disc <= 100):
                    raise ValueError
            except ValueError:
                messagebox.showerror("Ошибка", "Проверьте цену/количество/скидку.")
                return

            with conn() as c:
                def id_by_name(tbl, val):
                    return c.execute(f"SELECT id FROM {tbl} WHERE name=?", (val,)).fetchone()["id"]

                c.execute("""
                INSERT INTO products(article,name,category_id,description,manufacturer_id,supplier_id,price,unit_id,quantity,discount,image_path)
                VALUES (?,?,?,?,?,?,?,?,?,?,?)
                """, (
                    e["article"].get().strip(), e["name"].get().strip(),
                    id_by_name("categories", cb_cat.get()),
                    e["description"].get().strip(),
                    id_by_name("manufacturers", cb_man.get()),
                    id_by_name("suppliers", cb_sup.get()),
                    price, id_by_name("units", cb_unit.get()), qty, disc,
                    e["image_path"].get().strip()
                ))
                c.commit()

            d.destroy()
            self.refresh_products()

        ttk.Button(frm, text="Сохранить", command=save).grid(row=11, column=1, sticky="e", pady=12)

    def build_orders_tab(self, parent):
        top = ttk.Frame(parent, padding=8)
        top.pack(fill="x")
        if self.user["role"] == "admin":
            ttk.Button(top, text="Создать заказ", command=self.add_order_dialog).pack(side="right")

        self.tv = ttk.Treeview(parent, columns=("article", "client", "status", "order_date", "delivery_date"), show="headings")
        for c, t, w in [
            ("article", "Артикул", 130), ("client", "Клиент", 250),
            ("status", "Статус", 160), ("order_date", "Дата заказа", 130), ("delivery_date", "Дата доставки", 130)
        ]:
            self.tv.heading(c, text=t)
            self.tv.column(c, width=w, anchor="center")
        self.tv.pack(fill="both", expand=True, padx=10, pady=10)
        self.refresh_orders()

    def refresh_orders(self):
        if not hasattr(self, "tv"):
            return
        for i in self.tv.get_children():
            self.tv.delete(i)
        with conn() as c:
            rows = c.execute("""
            SELECT o.article, o.client_name, s.name as status, o.order_date, o.delivery_date
            FROM orders o
            JOIN order_statuses s ON s.id=o.status_id
            ORDER BY o.id DESC
            """).fetchall()
        for r in rows:
            self.tv.insert("", "end", values=(r["article"], r["client_name"], r["status"], r["order_date"], r["delivery_date"]))

    def add_order_dialog(self):
        d = tk.Toplevel(self)
        d.title("Создание заказа")
        d.geometry("470x330")
        frm = ttk.Frame(d, padding=12)
        frm.pack(fill="both", expand=True)

        ttk.Label(frm, text="Артикул заказа").grid(row=0, column=0, sticky="w", pady=4)
        e_article = ttk.Entry(frm, width=35); e_article.grid(row=0, column=1, pady=4)
        ttk.Label(frm, text="ФИО клиента").grid(row=1, column=0, sticky="w", pady=4)
        e_client = ttk.Entry(frm, width=35); e_client.grid(row=1, column=1, pady=4)

        with conn() as c:
            statuses = [x["name"] for x in c.execute("SELECT name FROM order_statuses").fetchall()]

        ttk.Label(frm, text="Статус").grid(row=2, column=0, sticky="w", pady=4)
        cb_st = ttk.Combobox(frm, values=statuses, state="readonly", width=32); cb_st.grid(row=2, column=1, pady=4)
        cb_st.current(0)

        ttk.Label(frm, text="Дата заказа").grid(row=3, column=0, sticky="w", pady=4)
        e_od = ttk.Entry(frm, width=35); e_od.insert(0, date.today().isoformat()); e_od.grid(row=3, column=1, pady=4)
        ttk.Label(frm, text="Дата доставки").grid(row=4, column=0, sticky="w", pady=4)
        e_dd = ttk.Entry(frm, width=35); e_dd.insert(0, (date.today() + timedelta(days=3)).isoformat()); e_dd.grid(row=4, column=1, pady=4)

        def save():
            with conn() as c:
                st_id = c.execute("SELECT id FROM order_statuses WHERE name=?", (cb_st.get(),)).fetchone()["id"]
                c.execute("""INSERT INTO orders(article,client_name,status_id,order_date,delivery_date)
                             VALUES(?,?,?,?,?)""",
                          (e_article.get().strip(), e_client.get().strip(), st_id, e_od.get().strip(), e_dd.get().strip()))
                c.commit()
            d.destroy()
            self.refresh_orders()

        ttk.Button(frm, text="Сохранить", command=save).grid(row=6, column=1, sticky="e", pady=14)


if __name__ == "__main__":
    init_db()
    App().mainloop()
