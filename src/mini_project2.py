import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).parent / "mini_project.db"
DATA_PATH = Path(__file__).parent.parent /"data" / "data.csv"

#Connecting to the database
def get_connection():
    conn = sqlite3.connect(DB_PATH)
    return conn



#Step 1
# Extract unique regions from the data file
def extract_unique_regions(data_path):
    regions = set()

    with open(data_path, 'r', encoding = "utf-8") as fh:   # reading the data file
        header_line = fh.readline()                      #reads 1st line of the dataset -->OrderID,OrderDate,Region,Country,...
        if not header_line:
            raise ValueError("The data file is empty." + str(data_path))
        header = [h.strip() for h in header_line.strip().split("\t")]     #splitting the header line into columns eg: ['Region', 'Country' etc]
        header_lower = [h.lower() for h in header]
        if "region" not in header_lower:
            raise ValueError(f" Region column not found in the dataset. Header Columns : {header}")
        
        region_idx = header_lower.index("region")     #getting the index of the region column
        for line in fh:                               # reads each row excluding the header
            if not line.strip():
                continue                             #skips the empty lines
            cols = [c.strip() for c in line.strip().split("\t")]    #splitting each row into columns
            # eg: ["1", "2020-01-01", "Asia", "India", ...]
            if region_idx >= len(cols):
                continue
            region_value = cols[region_idx]

            if region_value:
                regions.add(region_value)
        return sorted(regions)

# Creating the Region Table
def create_region_table(conn):
    """
    Create the Region table.
    If a Region table already exists, drop it and recreate it.
    """
    create_sql = """
    DROP TABLE IF EXISTS Region;
    CREATE TABLE Region (
        Region_id INTEGER PRIMARY KEY AUTOINCREMENT,
        Region TEXT NOT NULL UNIQUE
    );
        """
    with conn:
        cur = conn.cursor()
        cur.executescript(create_sql)


# Inserting regions into the Region Table
def insert_regions(conn, regions):
    """
    Insert all unique regions into the Region Table
    Uses executemany for speed and INSERT OR IGNORE to avoid duplicates.
    """

    rows = [(r,) for r in regions]

    with conn:
        cur = conn.cursor()
        cur.executemany('INSERT OR IGNORE INTO Region (Region) VALUES (?);', rows)

        cur.execute('SELECT COUNT(*) FROM Region;')
        count = cur.fetchone()[0]
    return count

# Performing Step 1: Population of Region Table
def step1_population_region(conn, data_path):
    """
    Complete Step 1:
    1. Extract unique regions from CSV
    2. Create Region table
    3. Insert regions into table
    4. Return regions and count
    """

    #1. Extract unique regions from CSV.
    regions = extract_unique_regions(data_path)

    #2. Create Region Table.
    create_region_table(conn)

    #3. Insert regions into table.
    insert_count = insert_regions(conn, regions)

    #4. Return regions and count.
    return regions, insert_count




#Step 2:
def create_region_name_to_id_map(conn):
    """
    Step 2:
    Create a dictionary mapping region name -> region_id
    Example: {"Asia": 1, "Europe": 2}
    """
    cur = conn.cursor()
    cur.execute('SELECT Region_id, Region FROM Region;')
    rows = cur.fetchall()

    #Build Dictionary.
    region_map = {name : rid for rid, name in rows}
    return region_map



#Step 3:
def extract_unique_countries(data_path):
    """
    Read the TSV file and return a sorted list of unique (country, region) pairs.
    Returns list of tuples: [("India", "Asia"), ("France", "Europe"), ...]
    """
    pairs = set()

    with open(data_path,'r', encoding = "utf-8") as fh:
        header_line = fh.readline()
        if not header_line:
            raise ValueError("the data file is empty." + str(data_path))
        header = [h.strip() for h in header_line.strip().split("\t")]
        header_lower = [h.lower() for h in header]

        if "country" not in header_lower or "region" not in header_lower:
            raise ValueError(f"Country or Region column not found in the dataset. Header Columns : {header}")
        
        country_idx = header_lower.index("country")
        region_idx = header_lower.index("region")
        for line in fh:
            if not line.strip():
                continue
            cols = [c.strip() for c in line.strip().split("\t")]
            if country_idx >= len(cols) or region_idx >= len(cols):
                continue
            country_value = cols[country_idx]
            region_value = cols[region_idx]

            if country_value and region_value:
                pairs.add((country_value,region_value))
        return sorted(pairs, key=lambda x: (x[1].lower(),x[0].lower()))  #sort by region then country
    
#Creating the Country Table:
def create_country_table(conn):
    """
    Create the Country Table.
    If a Country table already exists, drop it and recreate it.
    """
    create_sql = """
    DROP TABLE IF EXISTS Country;
    CREATE TABLE Country (
        COUNTRY_ID INTEGER PRIMARY KEY AUTOINCREMENT,
        COUNTRY_NAME TEXT NOT NULL UNIQUE,
        REGION_ID INTEGER NOT NULL,
        FOREIGN KEY (REGION_ID) REFERENCES Region(Region_id)
        );
        """
    with conn:
        cur = conn.cursor()
        cur.executescript(create_sql)

#Inserting Countries into the Country Table:
def insert_countries(conn, country_region_pairs):
    """
    Insert countries into Country table.
    Return {countryName: countryID} mapping and count.
    """
    
    #Regionname -> Region id map
    cur = conn.cursor()
    cur.execute('SELECT Region_id, Region from Region;')
    rows =cur.fetchall()
    region_name_to_id = {name : rid for rid, name in rows}
    
    insert_rows = []
    for country, region in country_region_pairs:
        rid = region_name_to_id.get(region)

        if rid is None:                    ## make sure region exists.
            for r_name, rv in region_name_to_id.items():  # compare r_name with regions in lower case just in case.
                if r_name.lower() == region.lower():
                    rid = rv
                    break
        if rid is None:
            continue    # skip if region not found.
        insert_rows.append((country, rid))

    with conn:
        cur.executemany('INSERT OR IGNORE INTO Country (COUNTRY_NAME, REGION_ID) VALUES (?, ?);', insert_rows)

        cur.execute('SELECT COUNTRY_ID, COUNTRY_NAME FROM Country;')
        country_rows = cur.fetchall()
    count = len(country_rows)
    return count

#region -> country mapping:
def build_region_to_countries_map(conn):
    """
    regionName -> list of countryNames
    """
    cur = conn.cursor()
    cur.execute("""
        SELECT R.Region, C.COUNTRY_NAME
        FROM COUNTRY C
        JOIN Region R ON C.REGION_ID = R.Region_id
        ORDER BY R.Region COLLATE NOCASE, C.COUNTRY_NAME COLLATE NOCASE;
        """)
    rows = cur.fetchall()

    result = {}
    for region, country in rows:
        result.setdefault(region, []).append(country)    #{'Asia': ['India', 'China'], 'Europe': ['France', 'Germany']}
    return result


def step_3_population_country(conn, data_path):
    """
        Orchestrator for Step 3:
      1- extract unique countries
      2- create Country table
      3- insert
      4- return countryMap, count, region->countries
      """
    #1. Extract unique countries
    pairs = extract_unique_countries(data_path)

    #2. Create Country Table
    create_country_table(conn)

    #3. Insert countries
    count = insert_countries(conn, pairs)
    #4. Build region -> countries map
    region_country_map = build_region_to_countries_map(conn)

    return count, region_country_map


#Step 4:
def country_to_countryid_dict(conn):
    """
    Create a dict mapping country name -> country ID
    EX : {"India": 1, "France": 2}
    """

    cur = conn.cursor()
    cur.execute('SELECT COUNTRY_ID, COUNTRY_NAME FROM Country ORDER BY COUNTRY_NAME;')
    rows = cur.fetchall()   # [(1, 'France'), (2, 'India'), ...]

    #flip to create dict
    country_map = {name : cid for cid, name in rows}
    return country_map


#Step 5:
# Extract unique customers from the data file
def extract_unique_customers(data_path):
    """
    Extract unique customers with first name and last name.
    Each customer: (firstName, lastName, address, city, country, region)
    """
    customers = set()

    with open(data_path, 'r', encoding = 'utf-8') as fh:
        header_line = fh.readline()
        if not header_line:
            raise ValueError("the data file is empty." + str(data_path))
        header = [h.strip() for h in header_line.strip().split("\t")]
        header_lower = [h.lower() for h in header]

        name_idx = header_lower.index("name")
        address_idx = header_lower.index("address")
        city_idx = header_lower.index("city")
        country_idx = header_lower.index("country")
        region_idx = header_lower.index("region")

        for line in fh:
            if not line.strip():
                continue
            cols = [c.strip() for c in line.strip().split("\t")]

            full_name = cols[name_idx]
            address = cols[address_idx]
            city = cols[city_idx]
            country = cols[country_idx]
            region = cols[region_idx]

       # ---------NAME SPLIT PART -------------
            name_parts = full_name.split()
            if len(name_parts) == 1:
                first_name = name_parts[0]
                last_name = ""
            else:
                first_name = name_parts[0]
                last_name = " ".join(name_parts[1:]) 
            
            customers.add((first_name, last_name, address, city, country, region))
    
    return sorted(customers)


#Creating the Customer Table:
def create_customer_table(conn):
    """
    Create customer table with necessary fields and foreign keys.
    """
    create_sql = """
    DROP TABLE IF EXISTS Customer;
    CREATE TABLE Customer (
        CUSTOMER_ID INTEGER PRIMARY KEY AUTOINCREMENT,
        FIRST_NAME TEXT NOT NULL,
        LAST_NAME TEXT,
        ADDRESS TEXT,
        CITY TEXT,
        COUNTRY_ID INTEGER,
        REGION_ID INTEGER,
        FOREIGN KEY (COUNTRY_ID) REFERENCES Country(COUNTRY_ID),
        FOREIGN KEY (REGION_ID) REFERENCES Region(Region_id)
        );
        """
    cur = conn.cursor()
    cur.executescript(create_sql)

#Inserting Customers into the Customer Table
def insert_customers(conn, customers, country_map, region_map):
    """
    Insert customers into Customer table.
    customers = list of (firstName, lastName, address, city, country, region)
    """
    insert_rows = []
    for first_name, last_name, address, city, country, region in customers:
        country_id = country_map.get(country)
        region_id = region_map.get(region)

        if country_id is None or region_id is None:
            continue

        insert_rows.append((first_name, last_name, address, city, country_id, region_id))
    
    with conn:
        cur = conn.cursor()
        cur.executemany("""
            INSERT INTO Customer (FIRST_NAME, LAST_NAME, ADDRESS, CITY, COUNTRY_ID, REGION_ID)
            VALUES (?, ?, ?, ?, ?, ?);
            """, insert_rows)
        cur.execute('SELECT COUNT(*) FROM Customer;')
        count = cur.fetchone()[0]
    return count

# Performing Step 5: Population of Customer Table (Orchestrator)
def step_5_population_customer(conn, data_path, country_map, region_map):
    print("\nSTEP 5::")

    customers = extract_unique_customers(data_path)
    create_customer_table(conn)
    count = insert_customers(conn, customers, country_map, region_map)

    print(f"Inserted {count} unique customers into the Customer Table")
    return count

#Step 6: Mapping Name to Customer ID - dict
def create_customer_name_to_id(conn):
    """
    Create a dict mapping (firstName, lastName) -> customerID
    EX : {("John", "Doe"): 1, ("Jane", "Smith"): 2}
    """

    cur = conn.cursor()
    cur.execute("""SELECT CUSTOMER_ID, FIRST_NAME, LAST_NAME
                FROM Customer
                ORDER BY FIRST_NAME, LAST_NAME;
                """)
    rows = cur.fetchall()   # [(1, 'John', 'Doe'), (2, 'Jane', 'Smith'), ...]

    customer_map = {}

    for cid, first, last in rows:
        #Build full name:
        if last and last.strip():
            full_name = f"{first} {last}"
        else:
            full_name = first
        
        customer_map[full_name] = cid
    return customer_map


#Step 7: Creating ProductCategory Table.
def split_semicolon_items(cell):
    """
    Split a semincolon seperated cell into cleaned items.
    Example: "A;B;C;" -> ["A","B","C"]
    """
    if cell is None:
        return []
    items = [s.strip() for s in cell.split(";")]
    return [s for s in items if s] #filter out empty strings

#Extract unique product categories
def extract_uniques_product_categories(data_path):
    """
    Read TSV file and return a sorted list - (cateogory_name, description)
    Handles semicolon-separated lists in the ProductCategory and ProductCategoryDescription columns.
    If description list exists, pairs descriptions by index with categories; otherwise description = "".
    """

    cats = {} #category_name -> description
    with open(data_path, 'r', encoding = 'utf-8') as fh:
        header_line = fh.readline()
        if not header_line:
            raise ValueError("the data file is empty" + str(data_path))
        
        header = [h.strip() for h in header_line.strip().split("\t")]
        header_lower = [h.lower() for h in header]
        if "productcategory" not in header_lower:
            raise ValueError(f"ProductCategory column not found in the dataset. Header Columns : {header}")
        
        cat_idx = header_lower.index("productcategory")
        desc_idx = header_lower.index("productcategorydescription") if "productcategorydescription" in header_lower else None

        for line in fh:
            if not line.strip():
                continue
            cols = [c.strip() for c in line.strip().split("\t")]

            if cat_idx >= len(cols):
                continue
            cat_cell = cols[cat_idx]
            desc_cell = cols[desc_idx] if desc_idx is not None and desc_idx < len(cols) else ""  # same terminology of cat_idx

            #Split both cells by semicolon into lists
            cat_items = split_semicolon_items(cat_cell)
            desc_items = split_semicolon_items(desc_cell)
            
            #If there is only one desscription for multiple cate, resuse it for all cate
            if desc_items and len(desc_items) == 1 and len(cat_items)>1:
                desc_items = desc_items * len(cat_items)
            
            #fewr descriptions than categories; pad with empty strings
            if desc_items and len(desc_items) < len(cat_items):
                desc_items = desc_items + [""] * (len(cat_items) - len(desc_items))
            
            ##iterate category in this row and pair with description by index
            for i, category in enumerate(cat_items):
                desc =desc_items[i] if i < len(desc_items) else ""
                if not category:
                    continue
                # Add to dict if not already present
                if category not in cats or (not cats[category] and desc):
                    cats[category] = desc or ""
    
    #Return Sorted list (case_insensitive) of name, description tuples.
    result = sorted([(name, cats[name]) for name in cats], key = lambda x: x[0].lower())
    return result

#Creating ProductCategory Table
def create_productcategory_table(conn):
    """
    [ProductCategoryID] integer not null Primary Key
    [ProductCategory] Text not null
    [ProductCategoryDescription] Text not null
    """

    create_sql = """
    DROP TABLE IF EXISTS ProductCategory;
    CREATE TABLE ProductCategory (
        ProductCategoryID INTEGER PRIMARY KEY AUTOINCREMENT,
        ProductCategory TEXT NOT NULL UNIQUE,
        ProductCategoryDescription TEXT NOT NULL
    );
    """
    cur = conn.cursor()
    cur.executescript(create_sql)

#Inserting Product Categories into ProductCategory Table
def insert_product_categories(conn, category_description_pairs):
    """
    Insert the sorted list of categories into ProductCategory.
    categories: list of (name, description)
    Returns count of rows after insertion.
    """
    
    rows = [(name, desc if desc is not None else "") for (name, desc) in category_description_pairs]

    with conn:
        cur = conn.cursor()
        cur.executemany('INSERT OR IGNORE INTO ProductCategory (ProductCategory, ProductCategoryDescription) VALUES (?, ?);', rows)
        cur.execute('SELECT COUNT(*) FROM ProductCategory;')
        count = cur.fetchone()[0]
    return count

# Orchestrator for Step 7
def step7_populate_productcategories(conn, data_path):
    """
    Step 7 Orchestrator:
    1- extract unique product categories
    2- create ProductCategory table
    3- insert categories
    4- return category->id map and count
    """
    #1. Extract unique product categories
    category_description_pairs = extract_uniques_product_categories(data_path)

    #2. Create ProductCategory table
    create_productcategory_table(conn)

    #3. Insert categories
    count = insert_product_categories(conn, category_description_pairs)

    return count

#Step 8 : mapping product category name to id
def build_productcategory_map(conn):
    """
    Return dict mapping ProductCategory name -> ProductCategoryID
    """

    cur =conn.cursor()
    cur.execute('SELECT ProductCategoryID, ProductCategory FROM ProductCategory;')
    rows = cur.fetchall()

    return {name : pid for (pid, name) in rows}

        
#Step 9 : Creating Product Table:

# def _to_float_(s):
#     """
#     Convert a string to float safely.
#     Removes common currency symbols and thousands separators.
#     Returns a float or None if conversion fails or empty.
#     """
#     if s is None:
#         return None
#     raw = str(s).strip()
#     if raw == "":
#         return None
#     #remove currency symbols, comas .
#     cleaned = raw.replace(",","").replace("₹","").replace("$","").replace("€").strip()
#     try:
#         return float(cleaned)
#     except Exception:
#         return None


# #Extract unique products:
# def extract_unique_products(data_path):
#     """
#     Read TSV and return a sorted list of unique product tuples:
#     (product_name, product_category_name, product_description, unit_price_str)
#     """
#     products = {}
#     with open(data_path, 'r', encoding = 'utf -8') as fh:
#         header_line =fh.readline()
#         if not header_line:
#             raise ValueError("the data file is empty." + str(data_path))
#         header = [h.strip() for h in header_line.strip().split("\t")]
#         header_lower = [h.lower() for h in header]
#         if "productname" not in header_lower or "productunitprice" not in header_lower or "productcategory" not in header_lower:
#             raise ValueError(f"ProductName or ProductUnitPrice column not found in the dataset. Header Columns : {header}")
        
#         product_idx = header_lower.index("productname")
#         cat_idx = header_lower.index("productcategory")
#         price_idx = header_lower.index("productunitprice")

#         for line in fh:
#             if not line.strip():
#                 continue
#             cols = [c.strip() for c in line.strip().split("\t")]
#             if product_idx >= len(cols) or cat_idx >= len(cols):
#                 continue
#             product_cell = cols[product_idx]
#             cat_cell = cols[cat_idx]
#             price_cell = cols[price_idx] if price_idx < len(cols) else ""

#             #Split semicolon separated values:
#             product_names = split_semicolon_items(product_cell)
#             cat_names = split_semicolon_items(cat_cell)
#             price_strs = split_semicolon_items(price_cell) if price_cell else []

#             #Price handling:
#             # - if single price given and multiple names, reuse it
#             # - if fewer prices than names, pad with empty strings
#             if price_strs and len(product_names) == 1 and len(price_strs)>1:
#                 price_strs = price_strs *len(product_names)
#             if price_strs and len(price_strs) < len(product_names):
#                 price_strs = price_strs + [""]*(len(product_names)-len(price_strs))
            
#             #convert price strng to float:
#             price_f = [_to_float_(p) for p in price_strs] if price_strs else []

# -----------------------------
# Step 9: Product table + populate (Step-7 style)
# -----------------------------

def extract_unique_products(data_path):
    """
    Extract unique products from the TSV file.
    Returns a sorted list of tuples:
      (product_name, product_category_name, price_float_or_None)

    Behavior:
    - Splits ProductName, ProductCategory, ProductUnitPrice by semicolon.
    - Pairs items by index (dataset assumed to have aligned lists).
    - For duplicates (same name+category) keep the first non-None price,
      but if first was None and later a price appears, fill it.
    - Return list sorted by product_name (case-insensitive).
    """
    products = {}  # key: (prod_name, prod_cat) -> price_float_or_None

    with open(data_path, "r", encoding="utf-8") as fh:
        header_line = fh.readline()
        if not header_line:
            raise ValueError("The data file is empty: " + str(data_path))

        header = [h.strip() for h in header_line.strip().split("\t")]
        header_lower = [h.lower() for h in header]

        # require columns
        if "productname" not in header_lower or "productcategory" not in header_lower:
            raise ValueError("ProductName and ProductCategory columns required in header")

        name_idx = header_lower.index("productname")
        cat_idx  = header_lower.index("productcategory")
        price_idx = header_lower.index("productunitprice") if "productunitprice" in header_lower else None

        for line in fh:
            if not line.strip():
                continue
            cols = [c.strip() for c in line.strip().split("\t")]
            if name_idx >= len(cols) or cat_idx >= len(cols):
                continue

            name_cell = cols[name_idx]
            cat_cell  = cols[cat_idx]
            price_cell = cols[price_idx] if (price_idx is not None and price_idx < len(cols)) else ""

            # split semicolon lists
            name_items  = split_semicolon_items(name_cell)
            cat_items   = split_semicolon_items(cat_cell)
            price_items = split_semicolon_items(price_cell) if price_cell else []

            # If a single price string is provided for multiple names, reuse it.
            if price_items and len(price_items) == 1 and len(name_items) > 1:
                price_items = price_items * len(name_items)

            # Convert price strings to floats where possible, else None.
            price_floats = []
            for p in price_items:
                try:
                    price_floats.append(float(p) if p != "" else None)
                except:
                    # if conversion fails, store None (we'll fill fallback at insert time)
                    price_floats.append(None)

            # Pair by index (assume dataset alignment). We iterate over names and index into categories/prices.
            for i, prod_name in enumerate(name_items):
                if not prod_name:
                    continue
                prod_cat = cat_items[i] if i < len(cat_items) else ""   # safe check
                price_val = price_floats[i] if i < len(price_floats) else None

                key = (prod_name, prod_cat)

                # Step-7 rule: keep first non-None price; if existing is None and new is not None, fill it.
                if key in products:
                    existing_price = products[key]
                    if existing_price is None and price_val is not None:
                        products[key] = price_val
                else:
                    products[key] = price_val

    # convert dict -> sorted list by product name
    out = [(pname, pcat, price) for (pname, pcat), price in products.items()]
    out.sort(key=lambda x: x[0].lower())
    return out


def create_product_table(conn):
    """
    Create Product table with required schema:
      ProductID INTEGER PRIMARY KEY AUTOINCREMENT
      ProductName TEXT NOT NULL UNIQUE
      ProductUnitPrice REAL NOT NULL
      ProductCategoryID INTEGER NOT NULL (FK -> ProductCategory)
    """
    create_sql = """
    DROP TABLE IF EXISTS Product;
    CREATE TABLE Product (
        ProductID INTEGER PRIMARY KEY AUTOINCREMENT,
        ProductName TEXT NOT NULL UNIQUE,
        ProductUnitPrice REAL NOT NULL,
        ProductCategoryID INTEGER NOT NULL,
        FOREIGN KEY (ProductCategoryID) REFERENCES ProductCategory(ProductCategoryID)
    );
    """
    cur = conn.cursor()
    cur.executescript(create_sql)


def insert_products(conn, products_list, productcategory_map, price_fallback=0.0):
    """
    Insert products into Product table.
    products_list: list of (product_name, product_category_name, price_float_or_None)
    productcategory_map: dict {category_name: ProductCategoryID}
    price_fallback: float used when price is None (default 0.0)

    Returns total count of rows in Product.
    """
    insert_rows = []
    for prod_name, prod_cat, price in products_list:
        # Look up category id; allow case-insensitive fallback
        category_id = productcategory_map.get(prod_cat)
        if category_id is None:
            match = next((v for k, v in productcategory_map.items() if k.lower() == (prod_cat or "").lower()), None)
            category_id = match

        if category_id is None:
            # If category still not found, skip this product (or optionally log)
            continue

        # price fallback for NOT NULL constraint
        if price is None:
            price_val = float(price_fallback)
        else:
            price_val = float(price)

        insert_rows.append((prod_name, price_val, category_id))

    with conn:
        cur = conn.cursor()
        cur.executemany(
            "INSERT OR IGNORE INTO Product (ProductName, ProductUnitPrice, ProductCategoryID) VALUES (?, ?, ?);",
            insert_rows
        )
        cur.execute("SELECT COUNT(*) FROM Product;")
        count = cur.fetchone()[0]
    return count


def step9_populate_products(conn, data_path):
    """
    Orchestrator for Step 9:
      1. extract unique products
      2. create Product table
      3. get productcategory_map (Step 8)
      4. insert products (sorted)
      5. return count
    """
    products = extract_unique_products(data_path)   # [(name, category, price_or_None), ...]
    create_product_table(conn)
    productcategory_map = build_productcategory_map(conn)  # your Step 8 function
    count = insert_products(conn, products, productcategory_map, price_fallback=0.0)
    return count


#Step 10 : product - product id mapping:
def product_to_productid_dict(conn):
    """
    Create a dict mapping product name -> product ID.
    Example: {"Chai": 1, "Salmon": 2}
    """

    cur = conn.cursor()
    cur.execute("SELECT ProductID, ProductName FROM Product ORDER BY ProductName;")
    rows = cur.fetchall()    # [(1, "Chai"), (2, "Salmon"), ...]

    # Flip to {ProductName : ProductID}
    product_map = {name: pid for pid, name in rows}
    return product_map


#Step 11 : Create Order Detail Table.
def extract_order_details(data_path, customer_map, product_map):
    """
    Loop over TSV file and produce list of orders:
    Returns list of tuples:
    (CustomerID, ProductID, OrderDate(YYYY-MM-DD), Quantity)
    """

    orders = []

    with open(data_path, 'r', encoding = 'utf-8') as fh:
        header_line = fh.readline()
        if not header_line:
            raise ValueError("The data file is empty : " + str(data_path))
        
        header = [h.strip() for h in header_line.strip().split("\t")]
        header_lower = [h.lower() for h in header]

        name_idx = header_lower.index("name")
        prod_idx = header_lower.index("productname")
        qty_idx = header_lower.index("quantityorderded")
        date_idx = header_lower.index("orderdate")

        for line in fh:
            if not line.strip():
                continue

            cols = [c.strip() for c in line.strip().split("\t")]

            full_name = cols[name_idx]
            customer_id = customer_map.get(full_name)

            if customer_id is None:
                #Fallback : case sensitive match.
                customer_id = next((v for k,v in customer_map.items()
                                    if k.lower() == full_name.lower()), None)

            if customer_id is None:
                continue
            #split in list.
            product_items = split_semicolon_items(cols[prod_idx])
            qty_items = split_semicolon_items(cols[qty_idx])
            date_items = split_semicolon_items(cols[date_idx])

            #loop over each product in this row!
            for i, prod_name in enumerate(product_items):
                if not prod_name:
                    continue

                #product id lookup with fallback
                product_id = product_map.get(prod_name)
                if product_id is None:
                    product_id = next((v for k, v in product_map.items()
                                       if k.lower() == prod_name.lower()), None)
                
                if product_id is None:
                    continue

                # quantity
                if i < len(qty_items) and qty_items[i] != "":
                    try:
                        qty = int(qty_items[i])
                    except:
                        qty = 1
                else:
                    qty = 1

                # date: YYYYMMDD -> YYYY-MM-DD
                date_str = date_items[i] if i < len(date_items) else ""

                if not date_str:
                    continue

                try:
                    parsed_date = datetime.strptime(date_str, "%Y%m%d").strftime("%Y-%m-%d")
                except:
                    continue

                orders.append((customer_id, product_id, parsed_date, qty))

    return orders

#Creating the Order Table:
def create_orderdetail_table(conn):
    """
    Create OrderDetail table:
    OrderID INTEGER PRIMARY KEY AUTOINCREMENT
    CustomerID INTEGER NOT NULL
    ProductID INTEGER NOT NULL
    OrderDate TEXT NOT NULL    -- stored as 'YYYY-MM-DD'
    Quantity INTEGER NOT NULL
    """
    create_sql = """
    DROP TABLE IF EXISTS OrderDetail;
    CREATE TABLE OrderDetail (
        OrderID INTEGER PRIMARY KEY AUTOINCREMENT,
        CustomerID INTEGER NOT NULL,
        ProductID INTEGER NOT NULL,
        OrderDate TEXT NOT NULL,
        Quantity INTEGER NOT NULL,
        FOREIGN KEY (CustomerID) REFERENCES Customer(CustomerID),
        FOREIGN KEY (ProductID) REFERENCES Product(ProductID)
    );
    """
    cur = conn.cursor()
    cur.executescript(create_sql)


#Inserting order details into Order Table:
def insert_order_details(conn, orders):
    """
    Insert many order rows using executemany (fast).
    orders: list of tuples (CustomerID, ProductID, OrderDate (YYYY-MM-DD), Quantity)
    Returns total count of rows in OrderDetail after insertion.
    """
    if not orders:
        return 0

    with conn:
        cur = conn.cursor()
        # Use parameterized executemany for speed and safety
        cur.executemany(
            "INSERT INTO OrderDetail (CustomerID, ProductID, OrderDate, Quantity) VALUES (?, ?, ?, ?);",
            orders
        )
        cur.execute("SELECT COUNT(*) FROM OrderDetail;")
        count = cur.fetchone()[0]
    return count



def step11_populate_orderdetail(conn, data_path, customer_map, product_map):
    """
    Orchestrator for Step 11:
      1. extract order detail rows (product-by-product)
      2. create OrderDetail table
      3. insert all orders via executemany
      4. return inserted count
    """
    # 1. Extract orders (re-uses the extract_order_details function you already have)
    orders = extract_order_details(data_path, customer_map, product_map)

    # 2. Create the table (fresh)
    create_orderdetail_table(conn)

    # 3. Insert using executemany
    count = insert_order_details(conn, orders)
    return count







# Main function to test the setup
def main():
    print("Project about to start... Database at : ", DB_PATH)
    print("Data File : ", DATA_PATH)

    conn = get_connection()
    try:
        # runs entire Step 1 (extract, create table, insert).
        print("STEP 1:")
        regions, count = step1_population_region(conn, DATA_PATH)

        print(f"Inserted {count} unique regions into the Region table.")
        print("Regions:", regions)

        # runs Step 2 to create region name to id map.
        print("STEP 2 :")
        region_map = create_region_name_to_id_map(conn)
        print("\nRegion --> Region ID Mapping:")
        print(region_map)

        # runs entire Step 3 (extract, create table, insert).
        print("\nSTEP 3:")
        country_count, region_country_map = step_3_population_country(conn, DATA_PATH)
        print(f"Inserted {country_count} unique countries into the Country table.")
        print("\nRegion --> List of Countries Mapping : ", list(region_country_map.items())[:5])

        # runs Step 4 to create country name to id map.
        print("\nSTEP 4 :")
        country_map = country_to_countryid_dict(conn)
        print("Country --> Country ID Mapping:")
        print(list(country_map.items())[:5]) # print first 5 entries

        # runs Step 5 to populate Customer table.
        customer_count = step_5_population_customer(conn, DATA_PATH, country_map, region_map)
        print(f"Total Customers inserted: {customer_count}")

        # runs Step 6 to create customer name to id map.
        print("\nSTEP 6 :")
        customer_name_map = create_customer_name_to_id(conn)
        print("Customer Name --> Customer ID Mapping:")
        print(list(customer_name_map.items())[:5])

        #Step 7
        print("\nSTEP 7 :")
        pc_count = step7_populate_productcategories(conn, DATA_PATH)
        print(f"Inserted {pc_count} product categories.")

        #Step 8
        print("\nSTEP 8 :")
        pc_map = build_productcategory_map(conn)
        print("Product Category --> ProductCategoryID Mapping:")
        print(list(pc_map.items())[:5])
    
        #Step 9:
        print("\nStep 9")
        product_count = step9_populate_products(conn, DATA_PATH)
        print(f"Inserted {product_count} products into Product table.")

        #Step 10:
        print("STEP 10:")
        product_map = product_to_productid_dict(conn)
        print(list(product_map.items())[:5])

        #Step 11:
        print("STEP 11:")
        inserted = step11_populate_orderdetail(conn, DATA_PATH, customer_name_map, product_map)
        print(f"Inserted {inserted} rows into OrderDetail table.")

    finally:
        conn.close()

if __name__ == "__main__":
    main()