"""Curated Indian and World Cuisine catalog with verified local food photography."""

from __future__ import annotations

WORLD_DISHES = [
    # --- INDIAN CUISINE (Veg & Non-Veg) ---
    {
        "id": "indian-paneer-butter-masala",
        "name": "Paneer Butter Masala & Butter Naan",
        "cuisine": "Indian",
        "region": "South Asia",
        "category": "Main Course",
        "dietary_type": "veg",
        "price": 320.00,
        "image": "indian_paneer_butter_masala.jpg",
        "is_recommended": True,
        "description": "Soft cottage cheese simmered in a velvety spiced tomato-cashew butter gravy, served with blistered butter naan.",
    },
    {
        "id": "indian-masala-dosa",
        "name": "Crispy Masala Dosa",
        "cuisine": "Indian",
        "region": "South Asia",
        "category": "Starters",
        "dietary_type": "veg",
        "price": 180.00,
        "image": "indian_masala_dosa.jpg",
        "is_recommended": True,
        "description": "Golden fermented rice-lentil crepe stuffed with spiced potato masala, paired with coconut chutney and hot sambar.",
    },
    {
        "id": "indian-samosa",
        "name": "Punjabi Aloo Samosa (2 pcs)",
        "cuisine": "Indian",
        "region": "South Asia",
        "category": "Starters",
        "dietary_type": "veg",
        "price": 90.00,
        "image": "indian_samosa.jpg",
        "is_recommended": False,
        "description": "Flaky golden pastry triangles filled with cumin-spiced potatoes and green peas, served with mint & tamarind chutneys.",
    },
    {
        "id": "indian-gulab-jamun",
        "name": "Warm Gulab Jamun (2 pcs)",
        "cuisine": "Indian",
        "region": "South Asia",
        "category": "Desserts",
        "dietary_type": "veg",
        "price": 110.00,
        "image": "indian_gulab_jamun.jpg",
        "is_recommended": True,
        "description": "Melt-in-mouth milk-solid dumplings soaked in fragrant cardamom, saffron, and rosewater syrup.",
    },
    {
        "id": "indian-chicken-biryani",
        "name": "Hyderabadi Chicken Dum Biryani",
        "cuisine": "Indian",
        "region": "South Asia",
        "category": "Main Course",
        "dietary_type": "non_veg",
        "price": 380.00,
        "image": "indian_chicken_biryani.jpg",
        "is_recommended": True,
        "description": "Fragrant saffron basmati rice slow-cooked with marinated chicken, caramelized onions, mint, and cooling raita.",
    },
    {
        "id": "indian-butter-chicken",
        "name": "Tandoori Butter Chicken",
        "cuisine": "Indian",
        "region": "South Asia",
        "category": "Main Course",
        "dietary_type": "non_veg",
        "price": 390.00,
        "image": "indian_butter_chicken.jpg",
        "is_recommended": True,
        "description": "Char-grilled chicken tikka folded into a rich, smoky tomato fenugreek cream sauce with garlic naan.",
    },

    # --- ITALIAN CUISINE ---
    {
        "id": "italian-margherita-pizza",
        "name": "Wood-Fired Margherita Pizza",
        "cuisine": "Italian",
        "region": "Europe",
        "category": "Pizza & Pasta",
        "dietary_type": "veg",
        "price": 340.00,
        "image": "italian_margherita_pizza.jpg",
        "is_recommended": True,
        "description": "San Marzano tomato base, fresh buffalo mozzarella, fragrant basil leaves, and extra-virgin olive oil on blistered crust.",
    },
    {
        "id": "italian-chicken-alfredo",
        "name": "Creamy Chicken Alfredo Pasta",
        "cuisine": "Italian",
        "region": "Europe",
        "category": "Pizza & Pasta",
        "dietary_type": "non_veg",
        "price": 380.00,
        "image": "italian_chicken_alfredo.jpg",
        "is_recommended": True,
        "description": "Al dente pasta tossed in aged parmesan garlic cream sauce topped with herb-seared chicken breast.",
    },

    # --- MEXICAN CUISINE ---
    {
        "id": "mexican-veggie-tacos",
        "name": "Roasted Veggie & Avocado Tacos",
        "cuisine": "Mexican",
        "region": "Americas",
        "category": "Starters",
        "dietary_type": "veg",
        "price": 260.00,
        "image": "mexican_veggie_tacos.jpg",
        "is_recommended": True,
        "description": "Soft corn tortillas loaded with spiced black beans, roasted bell peppers, ripe avocado, pico de gallo, and lime.",
    },
    {
        "id": "mexican-chicken-burrito",
        "name": "Grilled Chipotle Chicken Burrito Bowl",
        "cuisine": "Mexican",
        "region": "Americas",
        "category": "Main Course",
        "dietary_type": "non_veg",
        "price": 360.00,
        "image": "mexican_chicken_burrito.jpg",
        "is_recommended": True,
        "description": "Smoky chipotle-grilled chicken over cilantro-lime rice, charred sweet corn, black beans, salsa, and sour cream.",
    },

    # --- CHINESE CUISINE ---
    {
        "id": "chinese-veg-noodles",
        "name": "Veg Hakka Noodles & Steamed Dim Sum",
        "cuisine": "Chinese",
        "region": "East Asia",
        "category": "Noodles & Bowls",
        "dietary_type": "veg",
        "price": 270.00,
        "image": "chinese_veg_noodles_dimsum.jpg",
        "is_recommended": True,
        "description": "Wok-tossed crunchy vegetable noodles paired with pleated steamed dumplings and aromatic chili oil.",
    },
    {
        "id": "chinese-kung-pao-chicken",
        "name": "Kung Pao Chicken",
        "cuisine": "Chinese",
        "region": "East Asia",
        "category": "Main Course",
        "dietary_type": "non_veg",
        "price": 350.00,
        "image": "chinese_kung_pao_chicken.jpg",
        "is_recommended": True,
        "description": "Wok-seared diced chicken tossed with roasted peanuts, dried red chilies, bell peppers, and savory Sichuan glaze.",
    },

    # --- JAPANESE CUISINE ---
    {
        "id": "japanese-veg-sushi",
        "name": "Avocado & Cucumber Sushi Maki",
        "cuisine": "Japanese",
        "region": "East Asia",
        "category": "Starters",
        "dietary_type": "veg",
        "price": 340.00,
        "image": "japanese_veg_sushi.jpg",
        "is_recommended": True,
        "description": "Hand-rolled seasoned sushi rice with creamy avocado and crisp cucumber, served with pickled ginger and wasabi.",
    },
    {
        "id": "japanese-chicken-ramen",
        "name": "Crispy Chicken Katsu Ramen",
        "cuisine": "Japanese",
        "region": "East Asia",
        "category": "Noodles & Bowls",
        "dietary_type": "non_veg",
        "price": 420.00,
        "image": "japanese_ramen.jpg",
        "is_recommended": True,
        "description": "Slow-simmered golden broth with springy ramen noodles, crispy chicken katsu, soft-boiled egg, nori, and scallions.",
    },

    # --- THAI CUISINE ---
    {
        "id": "thai-green-curry",
        "name": "Thai Green Vegetable Curry",
        "cuisine": "Thai",
        "region": "Southeast Asia",
        "category": "Main Course",
        "dietary_type": "veg",
        "price": 330.00,
        "image": "thai_green_curry.jpg",
        "is_recommended": True,
        "description": "Aromatic coconut green curry simmered with sweet basil, zucchini, baby corn, and steamed jasmine rice.",
    },
    {
        "id": "thai-pad-thai",
        "name": "Classic Prawn Pad Thai",
        "cuisine": "Thai",
        "region": "Southeast Asia",
        "category": "Noodles & Bowls",
        "dietary_type": "non_veg",
        "price": 410.00,
        "image": "thai_pad_thai.jpg",
        "is_recommended": True,
        "description": "Tangy tamarind stir-fried rice noodles with juicy prawns, bean sprouts, crushed peanuts, and fresh lime.",
    },

    # --- KOREAN CUISINE ---
    {
        "id": "korean-bibimbap",
        "name": "Vegetable & Tofu Bibimbap",
        "cuisine": "Korean",
        "region": "East Asia",
        "category": "Noodles & Bowls",
        "dietary_type": "veg",
        "price": 340.00,
        "image": "korean_bibimbap.jpg",
        "is_recommended": False,
        "description": "Warm rice bowl topped with seasoned sautéed vegetables, crispy tofu, sesame oil, and sweet-spicy gochujang.",
    },
    {
        "id": "korean-fried-chicken",
        "name": "Sweet & Spicy Korean Fried Chicken",
        "cuisine": "Korean",
        "region": "East Asia",
        "category": "Starters",
        "dietary_type": "non_veg",
        "price": 360.00,
        "image": "korean_fried_chicken.jpg",
        "is_recommended": True,
        "description": "Double-fried extra-crispy chicken glazed in glossy gochujang honey sauce with toasted sesame seeds.",
    },

    # --- MIDDLE EASTERN CUISINE ---
    {
        "id": "middle-eastern-falafel",
        "name": "Falafel & Creamy Hummus Mezze",
        "cuisine": "Middle Eastern",
        "region": "Middle East",
        "category": "Starters",
        "dietary_type": "veg",
        "price": 270.00,
        "image": "middle_eastern_falafel.jpg",
        "is_recommended": True,
        "description": "Herb-packed crispy chickpea falafel served with silky tahini hummus, olives, pickles, and warm pita bread.",
    },
    {
        "id": "middle-eastern-shawarma",
        "name": "Grilled Chicken Shawarma Plate",
        "cuisine": "Middle Eastern",
        "region": "Middle East",
        "category": "Main Course",
        "dietary_type": "non_veg",
        "price": 340.00,
        "image": "middle_eastern_shawarma.jpg",
        "is_recommended": True,
        "description": "Spiced rotisserie-style chicken carved thin with whipped garlic toum, pickled turnips, and warm flatbread.",
    },

    # --- AMERICAN CUISINE ---
    {
        "id": "american-veggie-burger",
        "name": "Crispy Herb Veggie Burger",
        "cuisine": "American",
        "region": "Americas",
        "category": "Burgers & Wraps",
        "dietary_type": "veg",
        "price": 240.00,
        "image": "american_veggie_burger.jpg",
        "is_recommended": False,
        "description": "Crunchy garden-vegetable patty with melted cheddar, crisp lettuce, vine tomato, and house sauce on brioche.",
    },
    {
        "id": "american-cheeseburger",
        "name": "Classic Flame-Grilled Burger",
        "cuisine": "American",
        "region": "Americas",
        "category": "Burgers & Wraps",
        "dietary_type": "non_veg",
        "price": 310.00,
        "image": "american_cheeseburger.jpg",
        "is_recommended": True,
        "description": "Juicy flame-grilled patty topped with aged cheddar, caramelized onions, pickles, and seasoned fries.",
    },

    # --- FRENCH CUISINE ---
    {
        "id": "french-ratatouille",
        "name": "Provençal Vegetable Ratatouille",
        "cuisine": "French",
        "region": "Europe",
        "category": "Main Course",
        "dietary_type": "veg",
        "price": 320.00,
        "image": "french_ratatouille.jpg",
        "is_recommended": False,
        "description": "Slow-roasted medallions of zucchini, eggplant, sweet peppers, and heirloom tomatoes in herbed tomato coulis.",
    },
    {
        "id": "french-croissant",
        "name": "Flaky French Butter Croissant",
        "cuisine": "French",
        "region": "Europe",
        "category": "Desserts",
        "dietary_type": "veg",
        "price": 150.00,
        "image": "french_croissant.jpg",
        "is_recommended": True,
        "description": "Golden laminated French pastry baked fresh with cultured butter—crisp layers outside, tender honeycomb inside.",
    },

    # --- GREEK CUISINE ---
    {
        "id": "greek-salad",
        "name": "Authentic Greek Feta Salad",
        "cuisine": "Greek",
        "region": "Europe",
        "category": "Starters",
        "dietary_type": "veg",
        "price": 250.00,
        "image": "greek_salad.jpg",
        "is_recommended": False,
        "description": "Crisp cucumbers, ripe tomatoes, Kalamata olives, red onion, oregano, and creamy Greek feta with olive oil.",
    },
    {
        "id": "greek-souvlaki",
        "name": "Grilled Chicken Souvlaki Skewers",
        "cuisine": "Greek",
        "region": "Europe",
        "category": "Main Course",
        "dietary_type": "non_veg",
        "price": 360.00,
        "image": "greek_souvlaki.jpg",
        "is_recommended": True,
        "description": "Lemon-oregano marinated chicken skewers flame-grilled and served with cool cucumber tzatziki and pita.",
    },

    # --- SPANISH CUISINE ---
    {
        "id": "spanish-patatas-bravas",
        "name": "Crispy Patatas Bravas",
        "cuisine": "Spanish",
        "region": "Europe",
        "category": "Starters",
        "dietary_type": "veg",
        "price": 220.00,
        "image": "spanish_patatas_bravas.jpg",
        "is_recommended": False,
        "description": "Golden crispy potato cubes drizzled with smoky Spanish paprika tomato sauce and velvety garlic aioli.",
    },
    {
        "id": "spanish-paella",
        "name": "Classic Spanish Seafood Paella",
        "cuisine": "Spanish",
        "region": "Europe",
        "category": "Main Course",
        "dietary_type": "non_veg",
        "price": 490.00,
        "image": "spanish_paella.jpg",
        "is_recommended": True,
        "description": "Saffron-infused Bomba rice cooked in a traditional paella pan with shrimp, mussels, sweet peas, and lemon.",
    },

    # --- TURKISH CUISINE ---
    {
        "id": "turkish-baklava",
        "name": "Pistachio Honey Baklava",
        "cuisine": "Turkish",
        "region": "Middle East",
        "category": "Desserts",
        "dietary_type": "veg",
        "price": 190.00,
        "image": "turkish_baklava.jpg",
        "is_recommended": True,
        "description": "Crisp layers of golden phyllo pastry filled with crushed green pistachios and glazed with aromatic blossom syrup.",
    },
    {
        "id": "turkish-kebab",
        "name": "Turkish Doner Kebab Platter",
        "cuisine": "Turkish",
        "region": "Middle East",
        "category": "Main Course",
        "dietary_type": "non_veg",
        "price": 370.00,
        "image": "turkish_kebab.jpg",
        "is_recommended": False,
        "description": "Savory seasoned spit-roasted meat served over warm flatbread with roasted tomatoes, sumac onions, and yogurt sauce.",
    },

    # --- VIETNAMESE CUISINE ---
    {
        "id": "vietnamese-pho",
        "name": "Hanoi Aromatic Pho Noodle Soup",
        "cuisine": "Vietnamese",
        "region": "Southeast Asia",
        "category": "Noodles & Bowls",
        "dietary_type": "non_veg",
        "price": 350.00,
        "image": "vietnamese_pho.jpg",
        "is_recommended": True,
        "description": "Clear star-anise and ginger slow-simmered broth with silky rice noodles, tender slices, Thai basil, and lime.",
    },

    # --- BRITISH CUISINE ---
    {
        "id": "british-fish-chips",
        "name": "Crispy Beer-Battered Fish & Chips",
        "cuisine": "British",
        "region": "Europe",
        "category": "Main Course",
        "dietary_type": "non_veg",
        "price": 410.00,
        "image": "british_fish_and_chips.jpg",
        "is_recommended": False,
        "description": "Flaky white fish fillet in a crisp golden batter served with thick-cut chips, mushy peas, and tartar sauce.",
    },

    # --- BRAZILIAN CUISINE ---
    {
        "id": "brazilian-feijoada",
        "name": "Traditional Brazilian Feijoada",
        "cuisine": "Brazilian",
        "region": "Americas",
        "category": "Main Course",
        "dietary_type": "non_veg",
        "price": 430.00,
        "image": "brazilian_feijoada.jpg",
        "is_recommended": False,
        "description": "Hearty slow-simmered Brazilian black bean and smoked meat stew served with steamed rice and citrus slices.",
    },

    # --- AFRICAN & MOROCCAN CUISINES ---
    {
        "id": "african-moroccan-tagine",
        "name": "Moroccan Chickpea & Veggie Tagine",
        "cuisine": "African",
        "region": "Africa",
        "category": "Main Course",
        "dietary_type": "veg",
        "price": 320.00,
        "image": "african_moroccan_tagine.jpg",
        "is_recommended": True,
        "description": "Warm cinnamon-cumin stewed chickpeas and roasted root vegetables with toasted almonds over fluffy couscous.",
    },
    {
        "id": "african-ethiopian-injera",
        "name": "Ethiopian Injera & Veggie Beyaynetu",
        "cuisine": "African",
        "region": "Africa",
        "category": "Main Course",
        "dietary_type": "veg",
        "price": 330.00,
        "image": "ethiopian_injera_veg.jpg",
        "is_recommended": False,
        "description": "Spongy fermented teff injera flatbread topped with colorful spiced red lentils, chickpeas, and greens.",
    },
    {
        "id": "african-jollof-rice",
        "name": "West African Smoky Jollof Rice",
        "cuisine": "African",
        "region": "Africa",
        "category": "Main Course",
        "dietary_type": "non_veg",
        "price": 360.00,
        "image": "african_jollof_rice.jpg",
        "is_recommended": True,
        "description": "Vibrant party-style West African tomato-pepper rice served with spiced grilled chicken and sweet fried plantains.",
    },
]

CUISINE_LIST = sorted({dish["cuisine"] for dish in WORLD_DISHES})
# Put Indian first so Indian + World Cuisines lead clearly
if "Indian" in CUISINE_LIST:
    CUISINE_LIST.remove("Indian")
    CUISINE_LIST.insert(0, "Indian")


def get_recommended_dishes(
    cuisine: str = "",
    dietary: str = "",
    recommended_only: bool = False,
) -> list[dict]:
    """Filter world cuisine dishes by cuisine, dietary type, or Chef Basil picks."""
    results = WORLD_DISHES
    if cuisine and cuisine.lower() != "all":
        results = [d for d in results if d["cuisine"].lower() == cuisine.lower()]
    if dietary in ("veg", "non_veg"):
        results = [d for d in results if d["dietary_type"] == dietary]
    if recommended_only:
        results = [d for d in results if d["is_recommended"]]
    return results


def get_dish_by_id(dish_id: str) -> dict | None:
    """Lookup a curated world dish by ID."""
    for dish in WORLD_DISHES:
        if dish["id"] == dish_id:
            return dish
    return None

