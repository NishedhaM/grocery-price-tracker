"""
Store-specific configuration, pulled out of code so you can add or
refresh categories without touching the scraper logic.

IMPORTANT — two different kinds of Cargills IDs:

* CARGILLS_CATALOG_CATEGORIES are stable product departments
  (Vegetables, Fruits, ...). These rarely change.
* CARGILLS_PROMO_COLLECTIONS are seasonal marketing banners
  (Mega Discount, Super Cart Savings, ...). Cargills rotates these
  every few weeks, so the CollectionId values below WILL go stale.
  When a collection stops returning items, open the corresponding
  banner on cargillsonline.com, open your browser's dev tools
  Network tab, click the banner, and copy the fresh CI/SI/CN values
  out of the request URL the same way the original research scripts
  did (see Figure 1 / Figure 3 style captures in the proposal).
"""

CARGILLS_BASE_URL = "https://cargillsonline.com/Web/GetMenuCategoryItemsPagingV3/"
# Tried in order; V2 is the endpoint used in the proposal's Figure 1 script.
CARGILLS_ENDPOINTS = [CARGILLS_BASE_URL, "https://cargillsonline.com/Web/GetMenuCategoryItemsPagingV2/"]
CARGILLS_HOME_URL = "https://cargillsonline.com/"

# Cargills departments (stable category ids). All of them are downloaded every day
# because the website search stopped working in December 2026 (every search term
# returns "No Products Found"), so basket items are now picked from these lists
# by src/scrapers/cargills.py. "store_rows" True = every product is saved as a
# catalog row; False = only products that are basket candidates are saved.
CARGILLS_CATALOG_CATEGORIES = [
    {
        "key": "vegetables",
        "category_id": "MjM=",
        "referer": "https://cargillsonline.com/Product/Vegetables?IC=MjM=&NC=VmVnZXRhYmxlcw==",
        "store_rows": True,
    },
    {
        "key": "fruits",
        "category_id": "OQ==",
        "referer": "https://cargillsonline.com/Product/Fruits?IC=OQ==&NC=RnJ1aXRz",
        "store_rows": True,
    },
    {
        "key": "baby_products",
        "category_id": "Mg==",
        "referer": "https://cargillsonline.com/Product/Baby-Products?IC=Mg==&NC=QmFieSBQcm9kdWN0cw==",
        "store_rows": False,
    },
    {
        "key": "dairy",
        "category_id": "Ng==",
        "referer": "https://cargillsonline.com/Product/Dairy?IC=Ng==&NC=RGFpcnk=",
        "store_rows": False,
    },
    {
        "key": "beverages",
        "category_id": "Mw==",
        "referer": "https://cargillsonline.com/Product/Beverages?IC=Mw==&NC=QmV2ZXJhZ2Vz",
        "store_rows": False,
    },
    {
        "key": "food_cupboard",
        "category_id": "Nw==",
        "referer": "https://cargillsonline.com/Product/Food-Cupboard?IC=Nw==&NC=Rm9vZCBDdXBib2FyZA==",
        "store_rows": False,
    },
    {
        "key": "household",
        "category_id": "MTA=",
        "referer": "https://cargillsonline.com/Product/Household?IC=MTA=&NC=SG91c2Vob2xk",
        "store_rows": False,
    },
    {
        "key": "cooking_essentials",
        "category_id": "NA==",
        "referer": "https://cargillsonline.com/Product/Cooking-Essentials?IC=NA==&NC=Q29va2luZyBFc3NlbnRpYWxz",
        "store_rows": False,
    },
    {
        "key": "bakery",
        "category_id": "MQ==",
        "referer": "https://cargillsonline.com/Product/Bakery?IC=MQ==&NC=QmFrZXJ5",
        "store_rows": False,
    },
    {
        "key": "frozen_food",
        "category_id": "OA==",
        "referer": "https://cargillsonline.com/Product/Frozen-Food?IC=OA==&NC=RnJvemVuIEZvb2Q=",
        "store_rows": False,
    },
    {
        "key": "meats",
        "category_id": "MTE=",
        "referer": "https://cargillsonline.com/Product/Meats?IC=MTE=&NC=TWVhdHM=",
        "store_rows": False,
    },
    {
        "key": "seafood",
        "category_id": "MTk=",
        "referer": "https://cargillsonline.com/Product/Seafood?IC=MTk=&NC=U2VhZm9vZA==",
        "store_rows": False,
    },
    {
        "key": "snacks_and_confectionery",
        "category_id": "MTg=",
        "referer": "https://cargillsonline.com/Product/Snacks-And-Confectionery?IC=MTg=&NC=U25hY2tzICYgQ29uZmVjdGlvbmVyeQ==",
        "store_rows": False,
    },
    {
        "key": "rice",
        "category_id": "MTc=",
        "referer": "https://cargillsonline.com/Product/Rice?IC=MTc=&NC=UmljZQ==",
        "store_rows": False,
    },
    {
        "key": "seeds_and_spices",
        "category_id": "MjA=",
        "referer": "https://cargillsonline.com/Product/Seeds-And-Spices?IC=MjA=&NC=U2VlZHMgJiBTcGljZXM=",
        "store_rows": False,
    },
    {
        "key": "desserts_and_ingredients",
        "category_id": "NQ==",
        "referer": "https://cargillsonline.com/Product/Desserts-And-Ingredients?IC=NQ==&NC=RGVzc2VydHMgJiBJbmdyZWRpZW50cw==",
        "store_rows": False,
    },
    {
        "key": "tea_and_coffee",
        "category_id": "MjE=",
        "referer": "https://cargillsonline.com/Product/Tea-And-Coffee?IC=MjE=&NC=VGVhICYgQ29mZmVl",
        "store_rows": False,
    },
    {
        "key": "health_and_beauty",
        "category_id": "NDI=",
        "referer": "https://cargillsonline.com/Product/Health-And-Beauty?IC=NDI=&NC=SGVhbHRoICYgQmVhdXR5",
        "store_rows": False,
    },
]

# section_id "MTA4MQ==" is the generic banner section; collection_id
# identifies the specific promotional campaign.
CARGILLS_PROMO_COLLECTIONS = [
    {
        "key": "mega_discount",
        "section_id": "MTA4MQ==",
        "collection_id": "MzQzNQ==",
        "referer": "https://cargillsonline.com/Product/Mega-Discount?CI=MzQzNQ==&CN=TWVnYSBEaXNjb3VudA==&SI=MTA4MQ==&ST=QmFubmVy&DT=Q29sbGVjdGlvbg==",
    },
    {
        "key": "super_cart_savings",
        "section_id": "MTA4MQ==",
        "collection_id": "MzQ0Mg==",
        "referer": "https://cargillsonline.com/Product/SUPER-CART-SAVINGS?CI=MzQ0Mg==&CN=U1VQRVIgQ0FSVCBTQVZJTkdT&SI=MTA4MQ==&ST=QmFubmVy&DT=Q29sbGVjdGlvbg==",
    },
    {
        "key": "super_baby_shop",
        "section_id": "MTA4MQ==",
        "collection_id": "MzQ0NQ==",
        "referer": "https://cargillsonline.com/Product/Super-Baby-Shop?CI=MzQ0NQ==&CN=U3VwZXIgQmFieSBTaG9w&SI=MTA4MQ==&ST=QmFubmVy&DT=Q29sbGVjdGlvbg==",
    },
    {
        # NOTE: the file in the original zip was named "fathers day.xlsx"
        # but its own referer URL is FOOTBALL-FEVER — the two campaigns
        # got mixed up when the script was saved. Rename/verify against
        # the live site before trusting this one.
        "key": "football_fever",
        "section_id": "MTA4MQ==",
        "collection_id": "MzQ0MA==",
        "referer": "https://cargillsonline.com/Product/FOOTBALL-FEVER?CI=MzQ0MA==&CN=Rk9PVEJBTEwgIEZFVkVS&SI=MTA4MQ==&ST=QmFubmVy&DT=Q29sbGVjdGlvbg==",
    },
]

# Non-secret store/location settings Cargills expects as cookies.
CARGILLS_STATIC_COOKIES = {
    "ASP.NET_Pincode": "Colombo",
    "ASP.NET_WebStoreType": "1",
    "Asp.Net_WebStoreId": "1031",
}

KEELLS_HOME_URL = "https://www.keellssuper.com/"
KEELLS_API_URL = "https://zebraliveback.keellssuper.com/2.0/WebV2/GetItemDetails"
# Department IDs seen in the original scripts; add more as you identify them
# from the site's own category menu.
KEELLS_DEPARTMENTS = [
    {"key": "vegetables_fruits", "department_id": 16},
]
KEELLS_OUTLET_CODE = "SCDR"
# Search endpoint used by the website's search box (itemDescription = search text).
KEELLS_SEARCH_URL = "https://zebraliveback.keellssuper.com/2.0/Web/GetItemDetails"

ARPICO_PROMOTIONS_URL = "https://myarpico.com/index.php"
ARPICO_STORE_COOKIES = {
    "selectedStoreId": "2",
    "selectedStoreName": "Kadawatha Super Centre",
    "currency": "LKR",
}
ARPICO_PROMO_PAGES = 5  # how many result pages of route=product/special to walk

# --- Credit card promotions (OBJ2) ---
#
# Seylan publishes one static page per merchant under
# /promotions/cards/supermarket/<slug> — this is the only bank whose
# promo pages the original project actually got usable data from
# (Commercial Bank, HNB, Sampath, BOC, DFCC are mostly JS-rendered or
# login-gated; see src/scrapers/creditcards.py's docstring). Only the
# Keells page is confirmed working below. To add Cargills/Arpico
# coverage, find their equivalent URL on seylan.lk the same way — visit
# the bank's supermarket promotions section and copy the merchant slug.
SEYLAN_PROMO_PAGES = [
    {"merchant": "Keells", "url": "https://www.seylan.lk/promotions/cards/supermarket/keells"},
    {"merchant": "Keells", "url": "https://www.seylan.lk/promotions/cards/supermarket/keells-seylan-premier-credit-cards"},
]

# Confirmed live 6 Sept 2026 by loading each page in a real browser.
# The URLs in the original credit_card.py (project root) were stale —
# combank.lk/promotions and sampath.lk/.../promotions both 404/403'd;
# these are the current ones.
COMBANK_PROMOTIONS_URL = "https://www.combank.lk/rewards-promotions"
HNB_PROMOTIONS_URL = "https://www.hnb.lk/card-promotion"
SAMPATH_URL = "https://www.sampath.lk"  # promos are in the homepage's "Latest Card Promotions" carousel

# Confirmed live 27 Sept 2026 by loading each page in a real browser.
# Both of these are plain server-rendered pages (no JS needed to see the
# offer cards), unlike ComBank/HNB/Sampath above, so their scrapers use
# a plain requests.get() rather than Selenium.
BOC_SUPERMARKETS_URL = "https://www.boc.lk/personal-banking/card-offers/supermarkets"
# ?cardType=credit_card filters out the separate debit-card list on the same page.
PEOPLESBANK_SUPERMARKETS_URL = "https://www.peoplesbank.lk/promotion-category/supermarkets/?cardType=credit_card"

# Pause between basket searches so each store sees a polite request rate.
SEARCH_DELAY_SECONDS = 1.5

GROCERY_KEYWORDS = ["cargills", "food city", "keells", "arpico", "glomark", "spar", "laugfs"]
