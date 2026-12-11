import csv
import json
import re
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA = BASE / "food_order_data"
DATA.mkdir(exist_ok=True)
MENU_FILE = DATA / "menu.csv"
ORDERS_FILE = DATA / "orders.csv"

DEFAULT_MENU = [
    {"name":"Бешбармак","category":"Горячие блюда","price":3500,"time":35,"available":"Да"},
    {"name":"Плов","category":"Горячие блюда","price":2200,"time":25,"available":"Да"},
    {"name":"Курица с рисом","category":"Горячие блюда","price":2400,"time":25,"available":"Да"},
    {"name":"Стейк из говядины","category":"Горячие блюда","price":5200,"time":30,"available":"Да"},
    {"name":"Паста карбонара","category":"Горячие блюда","price":2800,"time":20,"available":"Да"},
    {"name":"Цезарь","category":"Салаты","price":1900,"time":15,"available":"Да"},
    {"name":"Греческий салат","category":"Салаты","price":1700,"time":12,"available":"Да"},
    {"name":"Овощной салат","category":"Салаты","price":1300,"time":10,"available":"Да"},
    {"name":"Борщ","category":"Супы","price":1600,"time":20,"available":"Да"},
    {"name":"Куриный суп","category":"Супы","price":1400,"time":18,"available":"Да"},
    {"name":"Том ям","category":"Супы","price":3200,"time":25,"available":"Да"},
    {"name":"Кола","category":"Напитки","price":600,"time":2,"available":"Да"},
    {"name":"Морс","category":"Напитки","price":500,"time":2,"available":"Да"},
    {"name":"Чай","category":"Напитки","price":400,"time":3,"available":"Да"},
    {"name":"Чизкейк","category":"Десерты","price":1200,"time":5,"available":"Да"},
    {"name":"Шоколадный фондан","category":"Десерты","price":1500,"time":10,"available":"Да"},
]
ADDONS = {"Дополнительный сыр":300, "Соус":200, "Овощи":250, "Мясо":700, "Хлеб":150}
CATEGORIES = ["Все","Горячие блюда","Салаты","Супы","Напитки","Десерты"]
PAYMENTS = ["Наличные","Банковская карта","Перевод","Оплата при получении"]
RECEIVING = ["Доставка курьером","Самовывоз","Заказ в заведении"]
STATUSES = ["Новый","Готовится","Готов","Передан курьеру","Доставлен","Отменён"]
ORDER_FIELDS = ["number","created","customer","phone","email","address","comment","items",
                "receiving","payment","food_total","addons_total","delivery","discount","total","status"]

def load_menu():
    if not MENU_FILE.exists():
        save_menu(DEFAULT_MENU)
        return [x.copy() for x in DEFAULT_MENU]
    try:
        with MENU_FILE.open("r", newline="", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        for x in rows:
            x["price"], x["time"] = int(float(x["price"])), int(float(x["time"]))
        return rows or [x.copy() for x in DEFAULT_MENU]
    except (OSError, ValueError, csv.Error, KeyError) as e:
        messagebox.showwarning("Меню", f"Не удалось загрузить меню. Используется стандартное.\n{e}")
        return [x.copy() for x in DEFAULT_MENU]

def save_menu(rows):
    with MENU_FILE.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["name","category","price","time","available"])
        w.writeheader()
        w.writerows(rows)

def load_orders():
    if not ORDERS_FILE.exists():
        return []
    result = []
    try:
        with ORDERS_FILE.open("r", newline="", encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                row["items"] = json.loads(row["items"])
                for k in ["food_total","addons_total","delivery","discount","total"]:
                    row[k] = float(row[k])
                result.append(row)
    except (OSError, ValueError, csv.Error, KeyError) as e:
        messagebox.showwarning("Заказы", f"Не удалось полностью загрузить заказы:\n{e}")
    return result

def save_orders(rows):
    with ORDERS_FILE.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=ORDER_FIELDS)
        w.writeheader()
        for row in rows:
            r = row.copy()
            r["items"] = json.dumps(r["items"], ensure_ascii=False)
            w.writerow(r)

class FoodOrderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Система заказа еды")
        self.root.geometry("1200x780")
        self.root.minsize(900, 650)
        self.menu = load_menu()
        self.orders = load_orders()
        self.cart = []
        self.selected_menu_item = None
        self.editing_order = None
        self.build_ui()
        self.refresh_menu()
        self.refresh_orders()
        self.update_totals()

    def build_ui(self):
        self.tabs = ttk.Notebook(self.root)
        self.tabs.pack(fill="both", expand=True, padx=8, pady=8)
        self.shop_tab = ttk.Frame(self.tabs, padding=8)
        self.orders_tab = ttk.Frame(self.tabs, padding=8)
        self.tabs.add(self.shop_tab, text="Меню и оформление")
        self.tabs.add(self.orders_tab, text="Заказы")
        self.build_shop()
        self.build_orders()

    def tree_with_scroll(self, parent, columns, widths=None, height=10):
        wrap = ttk.Frame(parent)
        tree = ttk.Treeview(wrap, columns=columns, show="headings", height=height)
        sy = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview)
        sx = ttk.Scrollbar(wrap, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        tree.grid(row=0, column=0, sticky="nsew")
        sy.grid(row=0, column=1, sticky="ns")
        sx.grid(row=1, column=0, sticky="ew")
        wrap.rowconfigure(0, weight=1)
        wrap.columnconfigure(0, weight=1)
        for i, c in enumerate(columns):
            tree.heading(c, text=c)
            tree.column(c, width=(widths[i] if widths else 120), minwidth=75, anchor="center")
        return wrap, tree

    def build_shop(self):
        left = ttk.Frame(self.shop_tab)
        left.pack(side="left", fill="both", expand=True, padx=(0,7))
        right = ttk.Frame(self.shop_tab, width=390)
        right.pack(side="right", fill="y")
        right.pack_propagate(False)

        search = ttk.LabelFrame(left, text="Поиск и фильтры", padding=7)
        search.pack(fill="x")
        self.search_var = tk.StringVar()
        self.cat_var = tk.StringVar(value="Все")
        self.max_price_var = tk.StringVar()
        self.available_var = tk.BooleanVar(value=False)
        ttk.Label(search, text="Название:").grid(row=0,column=0,sticky="w")
        ent = ttk.Entry(search,textvariable=self.search_var,width=20)
        ent.grid(row=0,column=1,padx=4)
        ent.bind("<KeyRelease>",lambda e:self.refresh_menu())
        ttk.Label(search,text="Категория:").grid(row=0,column=2,padx=3)
        cat = ttk.Combobox(search,textvariable=self.cat_var,values=CATEGORIES,state="readonly",width=17)
        cat.grid(row=0,column=3,padx=3)
        cat.bind("<<ComboboxSelected>>",lambda e:self.refresh_menu())
        ttk.Label(search,text="Цена до:").grid(row=1,column=0,sticky="w",pady=5)
        price = ttk.Entry(search,textvariable=self.max_price_var,width=10)
        price.grid(row=1,column=1,sticky="w")
        price.bind("<KeyRelease>",lambda e:self.refresh_menu())
        ttk.Checkbutton(search,text="Только доступные",variable=self.available_var,command=self.refresh_menu).grid(row=1,column=2,columnspan=2,sticky="w")
        ttk.Button(search,text="Показать всё",command=self.reset_filters).grid(row=1,column=4,padx=4)

        ttk.Label(left,text="Меню ресторана",font=("Segoe UI",12,"bold")).pack(anchor="w",pady=(8,2))
        wrap,self.menu_tree = self.tree_with_scroll(left,["Название","Категория","Цена (₸)","Время (мин)","Наличие"],[190,125,90,100,90],13)
        wrap.pack(fill="both",expand=True)
        self.menu_tree.bind("<<TreeviewSelect>>",self.on_menu_select)

        options = ttk.LabelFrame(left,text="Параметры выбранного блюда",padding=8)
        options.pack(fill="x",pady=7)
        ttk.Label(options,text="Количество порций:").grid(row=0,column=0,sticky="w")
        self.qty_var=tk.StringVar(value="1")
        ttk.Entry(options,textvariable=self.qty_var,width=7).grid(row=0,column=1,padx=5,sticky="w")
        ttk.Label(options,text="Размер порции:").grid(row=0,column=2,padx=5)
        self.size_var=tk.StringVar(value="Стандартная")
        ttk.Combobox(options,textvariable=self.size_var,values=["Стандартная","Большая"],state="readonly",width=13).grid(row=0,column=3)
        self.addon_vars={}
        for idx,(name,cost) in enumerate(ADDONS.items()):
            var=tk.BooleanVar()
            self.addon_vars[name]=var
            ttk.Checkbutton(options,text=f"{name} (+{cost} ₸)",variable=var).grid(row=1+idx//3,column=idx%3,sticky="w",padx=3)
        ttk.Label(options,text="Пожелания к приготовлению:").grid(row=3,column=0,sticky="w",pady=4)
        self.wish_var=tk.StringVar()
        ttk.Entry(options,textvariable=self.wish_var,width=42).grid(row=3,column=1,columnspan=3,sticky="ew")
        ttk.Button(options,text="Добавить в корзину",command=self.add_to_cart).grid(row=4,column=0,columnspan=4,pady=7)

        ttk.Label(right,text="Корзина",font=("Segoe UI",13,"bold")).pack(anchor="w")
        cw,self.cart_tree=self.tree_with_scroll(right,["Блюдо","Кол-во","Добавки","Цена/шт.","Сумма"],[115,55,100,75,85],10)
        cw.pack(fill="both",expand=True,pady=4)
        cart_buttons=ttk.Frame(right);cart_buttons.pack(fill="x")
        ttk.Button(cart_buttons,text="Изменить кол-во",command=self.change_cart_qty).pack(side="left",padx=2)
        ttk.Button(cart_buttons,text="Удалить",command=self.remove_cart_item).pack(side="left",padx=2)
        ttk.Button(cart_buttons,text="Очистить",command=self.clear_cart).pack(side="left",padx=2)

        client=ttk.LabelFrame(right,text="Данные клиента и заказ",padding=7)
        client.pack(fill="x",pady=6)
        self.client_vars={}
        for idx,(label,key) in enumerate([("Ф. И. О.","name"),("Телефон","phone"),("Email","email"),("Адрес доставки","address")]):
            ttk.Label(client,text=label).grid(row=idx,column=0,sticky="w",pady=2)
            v=tk.StringVar();self.client_vars[key]=v
            ttk.Entry(client,textvariable=v,width=29).grid(row=idx,column=1,sticky="ew",pady=2)
        ttk.Label(client,text="Комментарий:").grid(row=4,column=0,sticky="nw")
        self.comment=tk.Text(client,height=3,width=27)
        self.comment.grid(row=4,column=1,sticky="ew",pady=3)
        ttk.Label(client,text="Получение:").grid(row=5,column=0,sticky="w")
        self.receiving=tk.StringVar(value=RECEIVING[0])
        for j,val in enumerate(RECEIVING):
            ttk.Radiobutton(client,text=val,variable=self.receiving,value=val,command=self.update_totals).grid(row=5+j,column=1,sticky="w")
        ttk.Label(client,text="Оплата:").grid(row=8,column=0,sticky="w")
        self.payment=ttk.Combobox(client,values=PAYMENTS,state="readonly",width=26)
        self.payment.grid(row=8,column=1,sticky="w");self.payment.set(PAYMENTS[0])
        ttk.Label(client,text="Промокод:").grid(row=9,column=0,sticky="w",pady=3)
        self.promo_var=tk.StringVar()
        ttk.Entry(client,textvariable=self.promo_var,width=15).grid(row=9,column=1,sticky="w")
        ttk.Button(client,text="Применить",command=self.apply_promo).grid(row=9,column=1,sticky="e")
        self.promo_valid=False
        self.total_var=tk.StringVar()
        ttk.Label(client,textvariable=self.total_var,justify="left",font=("Segoe UI",9,"bold")).grid(row=10,column=0,columnspan=2,sticky="w",pady=6)
        ttk.Button(client,text="ОФОРМИТЬ ЗАКАЗ",command=self.place_order).grid(row=11,column=0,columnspan=2,sticky="ew",pady=5)

    def build_orders(self):
        bar=ttk.Frame(self.orders_tab);bar.pack(fill="x",pady=4)
        ttk.Label(bar,text="Управление заказами",font=("Segoe UI",13,"bold")).pack(side="left")
        ttk.Button(bar,text="Подробности",command=self.order_details).pack(side="right",padx=3)
        ttk.Button(bar,text="Изменить статус",command=self.change_status).pack(side="right",padx=3)
        ttk.Button(bar,text="Изменить заказ",command=self.edit_order).pack(side="right",padx=3)
        ttk.Button(bar,text="Отменить",command=self.cancel_order).pack(side="right",padx=3)
        ttk.Button(bar,text="Удалить запись",command=self.delete_order).pack(side="right",padx=3)
        cols=["Номер","Дата","Клиент","Состав заказа","Получение","Оплата","Сумма (₸)","Статус"]
        wrap,self.orders_tree=self.tree_with_scroll(self.orders_tab,cols,[100,145,150,260,145,140,100,140],20)
        wrap.pack(fill="both",expand=True)
        self.orders_tree.bind("<Double-1>",lambda e:self.order_details())

    def reset_filters(self):
        self.search_var.set("");self.cat_var.set("Все");self.max_price_var.set("");self.available_var.set(False)
        self.refresh_menu()

    def refresh_menu(self):
        self.menu_tree.delete(*self.menu_tree.get_children())
        q=self.search_var.get().lower()
        maxp=self.max_price_var.get().strip()
        try: limit=float(maxp) if maxp else None
        except ValueError: limit=None
        for idx,item in enumerate(self.menu):
            if q and q not in item["name"].lower():continue
            if self.cat_var.get()!="Все" and item["category"]!=self.cat_var.get():continue
            if limit is not None and item["price"]>limit:continue
            if self.available_var.get() and item["available"]!="Да":continue
            self.menu_tree.insert("","end",iid=str(idx),values=(item["name"],item["category"],item["price"],item["time"],item["available"]))

    def on_menu_select(self,_event=None):
        sel=self.menu_tree.selection()
        self.selected_menu_item=int(sel[0]) if sel else None

    def add_to_cart(self):
        if self.selected_menu_item is None:
            messagebox.showerror("Выбор блюда","Сначала выберите блюдо в меню.");return
        item=self.menu[self.selected_menu_item]
        if item["available"]!="Да":
            messagebox.showerror("Нет в наличии","Это блюдо сейчас недоступно.");return
        try:
            qty=int(self.qty_var.get())
            if qty<=0:raise ValueError
        except ValueError:
            messagebox.showerror("Количество","Количество порций должно быть целым положительным числом.");return
        addons=[{"name":n,"price":p} for n,p in ADDONS.items() if self.addon_vars[n].get()]
        size=self.size_var.get()
        size_factor=1.3 if size=="Большая" else 1
        unit=int(round(item["price"]*size_factor))+sum(a["price"] for a in addons)
        key=(item["name"],size,tuple(a["name"] for a in addons),self.wish_var.get().strip())
        existing=next((x for x in self.cart if x["key"]==key),None)
        if existing:existing["qty"]+=qty
        else:self.cart.append({"key":key,"name":item["name"],"qty":qty,"size":size,"addons":addons,
                               "unit":unit,"wish":self.wish_var.get().strip(),"base":item["price"]})
        for v in self.addon_vars.values():v.set(False)
        self.wish_var.set("")
        self.refresh_cart()

    def refresh_cart(self):
        self.cart_tree.delete(*self.cart_tree.get_children())
        for idx,x in enumerate(self.cart):
            names=", ".join(a["name"] for a in x["addons"]) or "—"
            self.cart_tree.insert("","end",iid=str(idx),values=(x["name"],x["qty"],names,x["unit"],x["unit"]*x["qty"]))
        self.update_totals()

    def change_cart_qty(self):
        sel=self.cart_tree.selection()
        if not sel:return
        idx=int(sel[0]);x=self.cart[idx]
        from tkinter.simpledialog import askinteger
        n=askinteger("Количество", "Новое количество порций:", initialvalue=x["qty"], minvalue=1)
        if n is not None:x["qty"]=n;self.refresh_cart()

    def remove_cart_item(self):
        sel=self.cart_tree.selection()
        if sel:self.cart.pop(int(sel[0]));self.refresh_cart()

    def clear_cart(self):
        if not self.cart:return
        if messagebox.askyesno("Очистка корзины","Удалить все позиции из корзины?"):
            self.cart.clear();self.refresh_cart()

    def calculate(self):
        food=sum(x["base"]*(1.3 if x["size"]=="Большая" else 1)*x["qty"] for x in self.cart)
        addons=sum(sum(a["price"] for a in x["addons"])*x["qty"] for x in self.cart)
        subtotal=food+addons
        rate=0.10 if subtotal>=20000 else 0.05 if subtotal>=10000 else 0
        discount=subtotal*rate
        if self.promo_valid:discount+=subtotal*0.05
        delivery=1000 if self.receiving.get()==RECEIVING[0] else 0
        return food,addons,delivery,discount,subtotal+delivery-discount

    def update_totals(self):
        if not hasattr(self,"total_var"):return
        food,addons,delivery,discount,total=self.calculate()
        self.total_var.set(f"Блюда: {food:.0f} ₸ | Добавки: {addons:.0f} ₸\n"
                           f"Доставка: {delivery:.0f} ₸ | Скидка: {discount:.0f} ₸\nИТОГО: {total:.0f} ₸")

    def apply_promo(self):
        self.promo_valid=self.promo_var.get().strip().upper()=="STUDENT"
        if self.promo_valid:messagebox.showinfo("Промокод","Промокод STUDENT применён: дополнительная скидка 5%.")
        else:messagebox.showerror("Промокод","Промокод неверный.")
        self.update_totals()

    def validate_order(self):
        name=self.client_vars["name"].get().strip()
        phone=self.client_vars["phone"].get().strip()
        email=self.client_vars["email"].get().strip()
        address=self.client_vars["address"].get().strip()
        if len(name.split())<2:raise ValueError("Введите Ф. И. О. (минимум имя и фамилию).")
        if not re.fullmatch(r"[+0-9()\- ]{7,20}",phone):raise ValueError("Введите корректный номер телефона.")
        if email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+",email):raise ValueError("Проверьте электронную почту.")
        if not self.cart:raise ValueError("Корзина пуста.")
        if not self.receiving.get() or not self.payment.get():raise ValueError("Выберите способ получения и оплаты.")
        if self.receiving.get()==RECEIVING[0] and not address:raise ValueError("Для доставки укажите адрес.")
        return name,phone,email,address

    def place_order(self):
        try:name,phone,email,address=self.validate_order()
        except ValueError as e:messagebox.showerror("Проверка данных",str(e));return
        food,addons,delivery,discount,total=self.calculate()
        number=f"ORD-{datetime.now():%Y%m%d}-{len(self.orders)+1:04d}"
        items=[{k:v for k,v in x.items() if k!="key"} for x in self.cart]
        order={"number":number,"created":datetime.now().strftime("%Y-%m-%d %H:%M"),
               "customer":name,"phone":phone,"email":email,"address":address,
               "comment":self.comment.get("1.0","end").strip(),"items":items,
               "receiving":self.receiving.get(),"payment":self.payment.get(),
               "food_total":food,"addons_total":addons,"delivery":delivery,
               "discount":discount,"total":total,"status":"Новый"}
        if self.editing_order is not None:
            old=self.orders[self.editing_order]
            order["number"]=old["number"];order["created"]=old["created"];order["status"]=old["status"]
            self.orders[self.editing_order]=order
            self.editing_order=None
            message="Заказ успешно обновлён."
        else:
            self.orders.append(order);message=f"Заказ {number} успешно оформлен!"
        self.persist()
        self.show_receipt(order)
        messagebox.showinfo("Заказ",message)
        self.cart.clear();self.refresh_cart()
        for v in self.client_vars.values():v.set("")
        self.comment.delete("1.0","end");self.promo_var.set("");self.promo_valid=False
        self.refresh_orders()

    def persist(self):
        try:save_menu(self.menu);save_orders(self.orders)
        except OSError as e:messagebox.showerror("Сохранение",f"Не удалось сохранить данные:\n{e}")

    def show_receipt(self,order):
        win=tk.Toplevel(self.root);win.title("Электронный чек");win.geometry("480x550")
        txt=tk.Text(win,wrap="word",font=("Consolas",10))
        txt.pack(fill="both",expand=True,padx=10,pady=10)
        lines=["             ЭЛЕКТРОННЫЙ ЧЕК","="*38,f"Заказ: {order['number']}",f"Дата: {order['created']}",
               f"Клиент: {order['customer']}",f"Телефон: {order['phone']}","-"*38]
        for x in order["items"]:
            adds=", ".join(a["name"] for a in x["addons"]) or "без добавок"
            lines.append(f"{x['name']} ({x['size']}) x{x['qty']}")
            lines.append(f"  {adds} — {x['unit']*x['qty']:.0f} ₸")
            if x["wish"]:lines.append(f"  Пожелание: {x['wish']}")
        lines += ["-"*38,f"Блюда: {order['food_total']:.0f} ₸",f"Добавки: {order['addons_total']:.0f} ₸",
                  f"Доставка: {order['delivery']:.0f} ₸",f"Скидка: {order['discount']:.0f} ₸",
                  f"ИТОГО: {order['total']:.0f} ₸",f"Получение: {order['receiving']}",
                  f"Оплата: {order['payment']}",f"Адрес: {order['address'] or '—'}",
                  f"Комментарий: {order['comment'] or '—'}","="*38,"Спасибо за заказ!"]
        txt.insert("end","\n".join(lines));txt.config(state="disabled")
        ttk.Button(win,text="Закрыть",command=win.destroy).pack(pady=5)

    def refresh_orders(self):
        self.orders_tree.delete(*self.orders_tree.get_children())
        for idx,o in enumerate(self.orders):
            composition=", ".join(f'{x["name"]} x{x["qty"]}' for x in o["items"])
            self.orders_tree.insert("","end",iid=str(idx),values=(o["number"],o["created"],o["customer"],
                composition,o["receiving"],o["payment"],f'{o["total"]:.0f}',o["status"]))

    def selected_order(self):
        sel=self.orders_tree.selection()
        if not sel:
            messagebox.showwarning("Заказ","Выберите заказ в таблице.");return None
        return int(sel[0])

    def order_details(self):
        idx=self.selected_order()
        if idx is not None:self.show_receipt(self.orders[idx])

    def change_status(self):
        idx=self.selected_order()
        if idx is None:return
        win=tk.Toplevel(self.root);win.title("Статус заказа");win.geometry("300x140")
        var=tk.StringVar(value=self.orders[idx]["status"])
        ttk.Label(win,text="Новый статус:").pack(pady=10)
        cb=ttk.Combobox(win,textvariable=var,values=STATUSES,state="readonly",width=25);cb.pack()
        def save():
            self.orders[idx]["status"]=var.get();self.persist();self.refresh_orders();win.destroy()
        ttk.Button(win,text="Сохранить",command=save).pack(pady=12)

    def cancel_order(self):
        idx=self.selected_order()
        if idx is None:return
        if messagebox.askyesno("Отмена заказа","Отменить выбранный заказ?"):
            self.orders[idx]["status"]="Отменён";self.persist();self.refresh_orders()

    def delete_order(self):
        idx=self.selected_order()
        if idx is None:return
        if messagebox.askyesno("Удаление","Удалить запись о заказе без возможности восстановления?"):
            self.orders.pop(idx);self.persist();self.refresh_orders()

    def edit_order(self):
        idx=self.selected_order()
        if idx is None:return
        o=self.orders[idx]
        self.editing_order=idx
        for k in ["name","phone","email","address"]:
            self.client_vars[k].set(o[{"name":"customer","phone":"phone","email":"email","address":"address"}[k]])
        self.comment.delete("1.0","end");self.comment.insert("1.0",o["comment"])
        self.receiving.set(o["receiving"]);self.payment.set(o["payment"])
        self.cart=[{**x,"key":(x["name"],x["size"],tuple(a["name"] for a in x["addons"]),x["wish"])} for x in o["items"]]
        self.promo_valid=False;self.promo_var.set("")
        self.refresh_cart();self.tabs.select(self.shop_tab)
        messagebox.showinfo("Редактирование","Измените корзину или данные клиента и нажмите «Оформить заказ».")

if __name__=="__main__":
    root=tk.Tk()
    app=FoodOrderApp(root)
    root.mainloop()
