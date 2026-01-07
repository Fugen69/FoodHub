import streamlit as st
import sqlite3
import pandas as pd
import datetime 

try:
    import graphviz
    HAS_GRAPHVIZ = True
except ImportError:
    HAS_GRAPHVIZ = False

# Page Config
st.set_page_config(page_title="FoodHub Manager", layout="wide", page_icon="🍔")

# Custom CSS
st.markdown("""
    <style>
    .main-header { font-size: 2.5rem; color: #FF4B4B; text-align: center; margin-bottom: 2rem; }
    .section-header { color: #333; border-bottom: 2px solid #FF4B4B; padding-bottom: 10px; margin-bottom: 20px; }
    .stButton>button { width: 100%; background-color: #FF4B4B; color: white; }
    .metric-card { background-color: #f0f2f6; padding: 20px; border-radius: 10px; text-align: center; }
    </style>
""", unsafe_allow_html=True)

# Database File
DB_FILE = "foodhub_v2.db"

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("PRAGMA foreign_keys = ON;")
    
    # 1. CUSTOMER
    c.execute('''CREATE TABLE IF NOT EXISTS Customer (
        CustomerID TEXT PRIMARY KEY,
        CustomerName TEXT,
        NIC TEXT,
        DateOfBirth DATE,
        ContactNo TEXT,
        Address TEXT,
        LocationNo TEXT,
        Lane TEXT,
        StreetCity TEXT
    )''')
    
    # 2. RIDER
    c.execute('''CREATE TABLE IF NOT EXISTS Rider (
        RiderID TEXT PRIMARY KEY,
        RiderName TEXT,
        NIC TEXT,
        DateOfBirth DATE,
        ContactNo TEXT,
        Age INTEGER
    )''')
    
    # 3. DEPENDANT
    c.execute('''CREATE TABLE IF NOT EXISTS Dependant (
        DependantID TEXT PRIMARY KEY,
        DependantName TEXT,
        DateOfBirth DATE,
        ContactNo TEXT,
        Address TEXT,
        Support TEXT,
        RiderID TEXT,
        FOREIGN KEY (RiderID) REFERENCES Rider(RiderID)
    )''')
    
    # 4. MOTORBIKE
    c.execute('''CREATE TABLE IF NOT EXISTS Motorbike (
        MotorbikeModel TEXT PRIMARY KEY,
        MotorbikePlate TEXT,
        RegDate DATE,
        RegBrand TEXT
    )''')
    
    # 5. BIKECOLOUR
    c.execute('''CREATE TABLE IF NOT EXISTS BikeColour (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        MotorbikeModel TEXT,
        Colour TEXT,
        RegColour TEXT,
        FOREIGN KEY (MotorbikeModel) REFERENCES Motorbike(MotorbikeModel) ON DELETE CASCADE
    )''')
    
    # 6. ITEM
    c.execute('''CREATE TABLE IF NOT EXISTS Item (
        ItemNumber TEXT PRIMARY KEY,
        ItemName TEXT,
        ItemSubset TEXT,
        ItemPrice REAL
    )''')
    
    # 7. ORDER
    c.execute('''CREATE TABLE IF NOT EXISTS Orders (
        OrderID TEXT PRIMARY KEY,
        OrderNumber TEXT,
        OrderName TEXT,
        PaymentMethod TEXT,
        CustomerID TEXT,
        EmployeeNo TEXT,
        FOREIGN KEY (CustomerID) REFERENCES Customer(CustomerID)
    )''')
    
    # 8. INGREDIENT
    c.execute('''CREATE TABLE IF NOT EXISTS Ingredient (
        IngredientID TEXT PRIMARY KEY,
        IngredientName TEXT,
        IngredientRecipe TEXT,
        IngredientPrice REAL,
        ItemNo TEXT,
        FOREIGN KEY (ItemNo) REFERENCES Item(ItemNumber) ON DELETE CASCADE
    )''')
    
    conn.commit()
    conn.close()

init_db()

def get_connection():
    return sqlite3.connect(DB_FILE)

def run_query(query, params=None):
    with get_connection() as conn:
        try:
            if params:
                return pd.read_sql(query, conn, params=params)
            return pd.read_sql(query, conn)
        except Exception as e:
            st.error(f"Query Error: {e}")
            return None

def run_command(sql, params):
    try:
        with get_connection() as conn:
            conn.execute("PRAGMA foreign_keys = ON;")
            conn.execute(sql, params)
            conn.commit()
        return True
    except Exception as e:
        st.error(f"Database Error: {e}")
        return False

# ==========================================
# AUTHENTICATION
# ==========================================
if 'authenticated' not in st.session_state:
    st.session_state.authenticated = False

def check_password():
    if st.session_state.password == "FOODHUB@sl2025":
        st.session_state.authenticated = True
        del st.session_state.password  # don't store password
    else:
        st.error("Incorrect Password")

if not st.session_state.authenticated:
    # LOGIN PAGE
    st.markdown("<h1 style='text-align: center; color: #FF4B4B;'>🍔 FoodHub Login</h1>", unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        with st.form("login_form"):
            st.text_input("Password", type="password", key="password")
            st.form_submit_button("Login", on_click=check_password)
            
    st.info("System access is restricted to authorized personnel only.")

else:
    # ==========================================
    # APP NAVIGATION (LOGGED IN)
    # ==========================================
    st.markdown("<h1 class='main-header'>🍔 FoodHub Management System</h1>", unsafe_allow_html=True)

    with st.sidebar:
        st.image("https://cdn-icons-png.flaticon.com/512/706/706164.png", width=100)
        st.title("Navigation")
        menu = ["Home", "Customers", "Riders & Motorbikes", "Order Management", "Update & Delete", "Database Structure"]
        choice = st.radio("Go to", menu)
        st.markdown("---")
        st.caption("Branch: Sri Lanka")
        
        if st.button("Logout"):
            st.session_state.authenticated = False
            st.rerun()

    # ==========================================
    # HOME
    # ==========================================
    if choice == "Home":
        st.markdown("### Dashboard")
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Customers", run_query("SELECT Count(*) as C FROM Customer").iloc[0]['C'] if run_query("SELECT Count(*) as C FROM Customer") is not None else 0)
        with col2:
            st.metric("Riders", run_query("SELECT Count(*) as C FROM Rider").iloc[0]['C'] if run_query("SELECT Count(*) as C FROM Rider") is not None else 0)
        with col3:
            st.metric("Menu Items", run_query("SELECT Count(*) as C FROM Item").iloc[0]['C'] if run_query("SELECT Count(*) as C FROM Item") is not None else 0)
        with col4:
            st.metric("Orders", run_query("SELECT Count(*) as C FROM Orders").iloc[0]['C'] if run_query("SELECT Count(*) as C FROM Orders") is not None else 0)

    # ==========================================
    # CUSTOMERS (ADD ONLY + VIEW)
    # ==========================================
    elif choice == "Customers":
        st.markdown("<h3 class='section-header'>👥 Customer Management</h3>", unsafe_allow_html=True)
        with st.form("cust_add", clear_on_submit=True):
            st.write("#### Add New Customer")
            col1, col2 = st.columns(2)
            with col1:
                cid = st.text_input("CustomerID (PK)")
                cname = st.text_input("CustomerName")
                nic = st.text_input("NIC")
                dob = st.date_input("DateOfBirth")
                contact = st.text_input("Contact No")
            with col2:
                addr = st.text_input("Address")
                loc = st.text_input("Location No")
                lane = st.text_input("Lane")
                city = st.text_input("Street & City")
            if st.form_submit_button("Save Customer"):
                if run_command("INSERT INTO Customer VALUES (?,?,?,?,?,?,?,?,?)", 
                            (cid, cname, nic, dob, contact, addr, loc, lane, city)):
                    st.success(f"Customer {cname} Saved!")
        st.divider()
        st.dataframe(run_query("SELECT * FROM Customer"), use_container_width=True)

    # ==========================================
    # RIDERS & MOTORBIKES (ADD ONLY + VIEW)
    # ==========================================
    elif choice == "Riders & Motorbikes":
        st.markdown("<h3 class='section-header'>🛵 Riders & Motorbikes</h3>", unsafe_allow_html=True)
        tab1, tab2, tab3 = st.tabs(["Add Rider", "Assign Dependant", "Add Motorbike"])
        
        with tab1:
            with st.form("rider_add", clear_on_submit=True):
                col1, col2 = st.columns(2)
                with col1:
                    rid = st.text_input("RiderID (PK)")
                    rname = st.text_input("RiderName")
                    nic = st.text_input("NIC")
                with col2:
                    dob = st.date_input("DateOfBirth")
                    contact = st.text_input("Contact No")
                    age = st.number_input("Age", 18, 100)
                if st.form_submit_button("Save Rider"):
                    if run_command("INSERT INTO Rider VALUES (?,?,?,?,?,?)", (rid, rname, nic, dob, contact, age)):
                        st.success("Rider Saved!")
            st.dataframe(run_query("SELECT * FROM Rider"))

        with tab2:
            riders = run_query("SELECT RiderID, RiderName FROM Rider")
            r_opts = [f"{r['RiderID']} - {r['RiderName']}" for i, r in riders.iterrows()] if riders is not None else []
            with st.form("dep_add", clear_on_submit=True):
                r_sel = st.selectbox("Select Rider", r_opts)
                col1, col2 = st.columns(2)
                with col1:
                    did = st.text_input("DependantID (PK)")
                    dname = st.text_input("DependantName")
                    dob = st.date_input("DateOfBirth")
                with col2:
                    contact = st.text_input("Contact No")
                    addr = st.text_input("Address")
                    sup = st.text_input("Support")
                if st.form_submit_button("Save Dependant"):
                    if r_sel:
                        rid_val = r_sel.split(" - ")[0]
                        if run_command("INSERT INTO Dependant VALUES (?,?,?,?,?,?,?)", (did, dname, dob, contact, addr, sup, rid_val)):
                            st.success("Dependant Saved!")
            st.dataframe(run_query("SELECT * FROM Dependant"))

        with tab3:
            with st.form("bike_add", clear_on_submit=True):
                col1, col2 = st.columns(2)
                with col1:
                    model = st.text_input("MotorbikeModel (PK)")
                    plate = st.text_input("MotorbikePlate")
                    colour = st.text_input("Colour")
                with col2:
                    regdate = st.date_input("RegDate")
                    brand = st.text_input("RegBrand")
                    reg_colour = st.text_input("RegColour")
                if st.form_submit_button("Save Motorbike"):
                    if model:
                        r1 = run_command("INSERT INTO Motorbike VALUES (?,?,?,?)", (model, plate, regdate, brand))
                        r2 = run_command("INSERT INTO BikeColour (MotorbikeModel, Colour, RegColour) VALUES (?,?,?)", (model, colour, reg_colour))
                        if r1 and r2: st.success("Motorbike Saved!")
            st.dataframe(run_query("SELECT * FROM Motorbike"))

    # ==========================================
    # ORDER MANAGEMENT (ADD ONLY + VIEW)
    # ==========================================
    elif choice == "Order Management":
        st.markdown("<h3 class='section-header'>🛒 Order Management System</h3>", unsafe_allow_html=True)
        tab1, tab2, tab3 = st.tabs(["Add Item", "Add Ingredient", "Create Order"])
        
        with tab1:
            with st.form("item_add", clear_on_submit=True):
                col1, col2 = st.columns(2)
                with col1:
                    inum = st.text_input("ItemNumber (PK)")
                    iname = st.text_input("ItemName")
                with col2:
                    subset = st.text_input("ItemSubset")
                    price = st.number_input("ItemPrice", 0.0)
                if st.form_submit_button("Save Item"):
                    if run_command("INSERT INTO Item VALUES (?,?,?,?)", (inum, iname, subset, price)):
                        st.success("Item Added!")
            st.dataframe(run_query("SELECT * FROM Item"))

        with tab2:
            items = run_query("SELECT ItemNumber, ItemName FROM Item")
            i_opts = [f"{r['ItemNumber']} - {r['ItemName']}" for i, r in items.iterrows()] if items is not None else []
            with st.form("ing_add", clear_on_submit=True):
                item_sel = st.selectbox("Linked Item", i_opts)
                col1, col2 = st.columns(2)
                with col1:
                    ingid = st.text_input("IngredientID (PK)")
                    ingname = st.text_input("IngredientName")
                with col2:
                    recipe = st.text_area("IngredientRecipe")
                    price = st.number_input("IngredientPrice", 0.0)
                if st.form_submit_button("Save Ingredient"):
                    if item_sel:
                        ino = item_sel.split(" - ")[0]
                        if run_command("INSERT INTO Ingredient VALUES (?,?,?,?,?)", (ingid, ingname, recipe, price, ino)):
                            st.success("Ingredient Saved!")
            st.dataframe(run_query("SELECT * FROM Ingredient"))

        with tab3:
            custs = run_query("SELECT CustomerID, CustomerName FROM Customer")
            c_opts = [f"{c['CustomerID']} - {c['CustomerName']}" for i, c in custs.iterrows()] if custs is not None else []
            with st.form("order_create", clear_on_submit=True):
                c_sel = st.selectbox("Customer", c_opts)
                col1, col2 = st.columns(2)
                with col1:
                    oid = st.text_input("OrderID (PK)")
                    onum = st.text_input("OrderNumber")
                    oname = st.text_input("OrderName")
                with col2:
                    pay = st.selectbox("PaymentMethod", ["Cash", "Card", "Online"])
                    emp = st.text_input("EmployeeNo")
                if st.form_submit_button("Create Order"):
                    if c_sel:
                        cid = c_sel.split(" - ")[0]
                        if run_command("INSERT INTO Orders VALUES (?,?,?,?,?,?)", (oid, onum, oname, pay, cid, emp)):
                            st.success("Order Created!")
            st.dataframe(run_query("SELECT * FROM Orders"))

    # ==========================================
    # UPDATE & DELETE (CENTRALIZED)
    # ==========================================
    elif choice == "Update & Delete":
        st.markdown("<h3 class='section-header'>🛠️ Update / Delete Records</h3>", unsafe_allow_html=True)
        
        entity = st.selectbox("Select Entity to Manage", ["Customer", "Rider", "Dependant", "Motorbike", "Item", "Ingredient", "Orders"])
        
        st.divider()
        
        if entity == "Customer":
            custs = run_query("SELECT CustomerID, CustomerName FROM Customer")
            opts = [f"{r['CustomerID']} - {r['CustomerName']}" for i, r in custs.iterrows()] if custs is not None else []
            sel = st.selectbox("Search Customer", opts)
            if sel:
                id_val = sel.split(" - ")[0]
                data = run_query("SELECT * FROM Customer WHERE CustomerID=?", (id_val,)).iloc[0]
                with st.form("edit_c"):
                    n_name = st.text_input("Name", data['CustomerName'])
                    n_nic = st.text_input("NIC", data['NIC'])
                    n_con = st.text_input("Contact", data['ContactNo'])
                    c1, c2 = st.columns(2)
                    if c1.form_submit_button("Update"):
                        run_command("UPDATE Customer SET CustomerName=?, NIC=?, ContactNo=? WHERE CustomerID=?", (n_name, n_nic, n_con, id_val))
                        st.success("Updated!"); st.rerun()
                    if c2.form_submit_button("Delete", type="primary"):
                        run_command("DELETE FROM Customer WHERE CustomerID=?", (id_val,)); st.success("Deleted!"); st.rerun()

        elif entity == "Rider":
            riders = run_query("SELECT RiderID, RiderName FROM Rider")
            opts = [f"{r['RiderID']} - {r['RiderName']}" for i, r in riders.iterrows()] if riders is not None else []
            sel = st.selectbox("Search Rider", opts)
            if sel:
                id_val = sel.split(" - ")[0]
                data = run_query("SELECT * FROM Rider WHERE RiderID=?", (id_val,)).iloc[0]
                with st.form("edit_r"):
                    n_name = st.text_input("Name", data['RiderName'])
                    n_con = st.text_input("Contact", data['ContactNo'])
                    c1, c2 = st.columns(2)
                    if c1.form_submit_button("Update"):
                        run_command("UPDATE Rider SET RiderName=?, ContactNo=? WHERE RiderID=?", (n_name, n_con, id_val))
                        st.success("Updated!"); st.rerun()
                    if c2.form_submit_button("Delete", type="primary"):
                        run_command("DELETE FROM Rider WHERE RiderID=?", (id_val,)); st.success("Deleted!"); st.rerun()

        elif entity == "Dependant":
            deps = run_query("SELECT DependantID, DependantName FROM Dependant")
            opts = [f"{r['DependantID']} - {r['DependantName']}" for i, r in deps.iterrows()] if deps is not None else []
            sel = st.selectbox("Search Dependant", opts)
            if sel:
                id_val = sel.split(" - ")[0]
                with st.form("edit_d"):
                    if st.form_submit_button("Delete Dependant", type="primary"):
                        run_command("DELETE FROM Dependant WHERE DependantID=?", (id_val,)); st.success("Deleted!"); st.rerun()
        
        elif entity == "Motorbike":
            bikes = run_query("SELECT MotorbikeModel FROM Motorbike")
            opts = bikes['MotorbikeModel'].tolist() if bikes is not None else []
            sel = st.selectbox("Search Motorbike", opts)
            if sel:
                data = run_query("SELECT * FROM Motorbike WHERE MotorbikeModel=?", (sel,)).iloc[0]
                with st.form("edit_m"):
                    n_plate = st.text_input("Plate", data['MotorbikePlate'])
                    c1, c2 = st.columns(2)
                    if c1.form_submit_button("Update"):
                        run_command("UPDATE Motorbike SET MotorbikePlate=? WHERE MotorbikeModel=?", (n_plate, sel))
                        st.success("Updated!"); st.rerun()
                    if c2.form_submit_button("Delete", type="primary"):
                        run_command("DELETE FROM Motorbike WHERE MotorbikeModel=?", (sel,)); st.success("Deleted!"); st.rerun()

        elif entity == "Item":
            items = run_query("SELECT ItemNumber, ItemName FROM Item")
            opts = [f"{r['ItemNumber']} - {r['ItemName']}" for i, r in items.iterrows()] if items is not None else []
            sel = st.selectbox("Search Item", opts)
            if sel:
                id_val = sel.split(" - ")[0]
                data = run_query("SELECT * FROM Item WHERE ItemNumber=?", (id_val,)).iloc[0]
                with st.form("edit_i"):
                    n_name = st.text_input("Name", data['ItemName'])
                    n_price = st.number_input("Price", value=data['ItemPrice'])
                    c1, c2 = st.columns(2)
                    if c1.form_submit_button("Update"):
                        run_command("UPDATE Item SET ItemName=?, ItemPrice=? WHERE ItemNumber=?", (n_name, n_price, id_val))
                        st.success("Updated!"); st.rerun()
                    if c2.form_submit_button("Delete", type="primary"):
                        run_command("DELETE FROM Item WHERE ItemNumber=?", (id_val,)); st.success("Deleted!"); st.rerun()

        elif entity == "Ingredient":
            ings = run_query("SELECT IngredientID, IngredientName FROM Ingredient")
            opts = [f"{r['IngredientID']} - {r['IngredientName']}" for i, r in ings.iterrows()] if ings is not None else []
            sel = st.selectbox("Search Ingredient", opts)
            if sel:
                id_val = sel.split(" - ")[0]
                with st.form("edit_ing"):
                    if st.form_submit_button("Delete Ingredient", type="primary"):
                        run_command("DELETE FROM Ingredient WHERE IngredientID=?", (id_val,)); st.success("Deleted!"); st.rerun()

        elif entity == "Orders":
            ords = run_query("SELECT OrderID, OrderName FROM Orders")
            opts = [f"{r['OrderID']} - {r['OrderName']}" for i, r in ords.iterrows()] if ords is not None else []
            sel = st.selectbox("Search Order", opts)
            if sel:
                id_val = sel.split(" - ")[0]
                with st.form("edit_o"):
                    if st.form_submit_button("Delete Order", type="primary"):
                        run_command("DELETE FROM Orders WHERE OrderID=?", (id_val,)); st.success("Deleted!"); st.rerun()

    # ==========================================
    # DATABASE STRUCTURE
    # ==========================================
    elif choice == "Database Structure":
        st.markdown("<h3 class='section-header'>🗄️ Database Structure</h3>", unsafe_allow_html=True)
        if HAS_GRAPHVIZ:
            dot = graphviz.Digraph()
            dot.attr(rankdir='LR')
            dot.attr('node', shape='plain')
            def make_node(name, fields):
                label = f'''<<TABLE BORDER="0" CELLBORDER="1" CELLSPACING="0">
                            <TR><TD PORT="header" BGCOLOR="lightgrey"><B>{name}</B></TD></TR>
                            {''.join([f'<TR><TD>{f}</TD></TR>' for f in fields])}
                            </TABLE>>'''
                dot.node(name, label)
            make_node('Customer', ['CustomerID (PK)', 'CustomerName', 'NIC', 'DateOfBirth', 'Address', 'LocationNo', 'Lane', 'StreetCity'])
            make_node('Rider', ['RiderID (PK)', 'RiderName', 'NIC', 'ContactNo', 'Age'])
            make_node('Dependant', ['DependantID (PK)', 'DependantName', 'Support', 'RiderID (FK)'])
            make_node('Motorbike', ['MotorbikeModel (PK)', 'MotorbikePlate', 'RegBrand'])
            make_node('BikeColour', ['id (PK)', 'Colour', 'RegColour', 'MotorbikeModel (FK)'])
            make_node('Item', ['ItemNumber (PK)', 'ItemName', 'ItemPrice'])
            make_node('Ingredient', ['IngredientID (PK)', 'IngredientName', 'ItemNo (FK)'])
            make_node('Orders', ['OrderID (PK)', 'OrderNumber', 'PaymentMethod', 'CustomerID (FK)'])
            dot.edge('Customer', 'Orders', label='places')
            dot.edge('Rider', 'Dependant', label='has')
            dot.edge('Motorbike', 'BikeColour', label='has')
            dot.edge('Item', 'Ingredient', label='contains')
            st.graphviz_chart(dot)
        
        st.write("### Table Views")
        tbl = st.selectbox("Select Table", ["Customer", "Rider", "Dependant", "Motorbike", "BikeColour", "Item", "Ingredient", "Orders"])
        st.dataframe(run_query(f"SELECT * FROM {tbl}"), use_container_width=True)

    # ==========================================
    # FOOTER
    # ==========================================
    st.markdown("---")
    st.markdown(
        """
        <div style='text-align: center; color: #666; padding: 10px;'>
            <p>© 2025 K.A Sean Rashmika Dharmasena - Created the Foodhub management system for the database assignment of ESU Unit:04</p>
        </div>
        """, 
        unsafe_allow_html=True
    )