import re

# activity group filter keywords
activity_groups = {
    "Food & Drink": [
        "restaurant",
        "steakhouse", 
        "deli",
        "bagel",
        "bistro", 
        "diner",
        "pizzaria",
        "buffet",
        "food truck"

        "cafe",
        "bakery",
        "donut",
        "dessert",
        "ice cream",
        "gelato",
        "frozen yogurt",

        "coffee",
        "tea",
        "juice", 
        "smoothie",
        
        "bar",
        "winery",
        "brewery",
        "pub"
    ],

    "Arts & Culture": [
        "museum",
        "gallery",
        "exhibit",
        
        "movie",
        "theater",
        "theatre",
        "opera",
        "auditorium",
        "performing arts",

        "historical landmark",
        "historical site"
        "heritage",
        "moument",
        "cultural",
        "theater company"
    ],

    "Outdoor & Nature": [
        "park",
        "beach",

        "botanical garden",
        "community garden",
        "nature preserve",
        "nature reserve"
        "state park"

        "hiking area",
        "trail"
        "scenic spot"
    ],

    "Sports & Recreation": [
        "tennis court",
        "basketball court",
        "soccer field",
        "baseball field",
        "volleyball court", 
        "pickleball court",
        "swimming pool",
        "golf course",
        "golf club",
        "skating rink",
        "sports complex"
        
        "yoga studio",
        "pilates studio", 
        "boxing gym", 
        "climbing gym",
        "rock climbing"
        "dance studio",
        "hiking"
    ],

    "Games & Activities": [
        "bowling alley",
        "escape room",
        "arcade",
        "video arcade",
        "billards", 
        "billard"
        "pool hall", 
        "miniature golf", 
        "mini golf", 
        "laser tag", 
        "trampoline park", 
        "indoor playground"

        "amusement park",
        "amusement center",
        "playground"
    ],

    "Nightlife & Live Entertainment": [
        "night club",
        "nightclub",
        "comedy club",
        "dance club",
        "jazz club",

        "live music venue",
        "music venue",
        "concert hall",
        "karaoke", 
        "lounge",
        "music "
    ],

    "Sightseeing & Attractions": [
        "tourist attraction",
        "scenic spot",
        "observation deck",
        "monument",
        "landmark",
        "fountain",
        "historical landmark",
        "historic house", 
        "viewpoint",
        "lookout",
        "observation point",
        
        "zoo",
        "aquarium",
        "botanical garden",
        "theme park",
    ],

    "Shopping & Leisure": [
    "shopping mall",
    "shopping center",
    "bookstore",
    "book store",
    "antique store",
    "flea market",
    "farmers market",
    "boutique"
],

"Wellness & Relaxation": [
    "spa",
    "day spa",
    "massage spa",
    "wellness center",
    "meditation center",
    "hot spring",
    "sauna"
]
}

exclusions = [
    "gym",
    "fitness center",
    "boxing gym",
    "gymnastics center",
    "personal trainer",
    "martial arts school",
    "fitness equipment supplier",
    "rv park",
    "recreational vehicle park",
    "mobile home park",
    "trailer park",
    "apartment complex",
    "apartment building",
    "housing development",
    "supermarket",
    "grocery store",
    "convenience store",
    "department store",
    "hardware store",
    "discount store",
    "dollar store",
    "wholesale store",
    "office supply store",
    "building materials store",
    "auto parts store",
    "furniture store",
    "appliance store",
    "pet supply store",
    "liquor store",
    "tobacco shop",
    "vape shop",
    "pharmacy",
    "drug store",
    "repair",
    "contractor",
    "supplier",
    "wholesaler",
    "dealer",
    "manufacturer",
    "distributor",
    "factory",
    "industrial park",
    "warehouse",
    "storage",
    "distribution center",
    "equipment rental agency",
    "commercial real estate agency",
    "parking",
    "parking garage",
    "parking lot",
    "park and ride",
    "gas station",
    "truck stop",
    "bus station",
    "train station",
    "subway station",
    "transit station",
    "car rental agency",
    "car wash",
    "auto repair shop",
    "office",
    "coworking",
    "business center",
    "conference center",
    "corporate campus",
    "corporate headquarters",
    "employment agency",
    "insurance agency",
    "real estate agency",
    "bank",
    "atm",
    "accountant",
    "law firm",
    "consulting agency",
    "post office",
    "hospital",
    "medical center",
    "medical clinic",
    "dental clinic",
    "dentist",
    "urgent care center",
    "nursing home",
    "rehabilitation center",
    "physical therapy clinic",
    "medical spa",
    "veterinarian",
    "animal hospital",
    "wedding venue",
    "banquet hall",
    "catering service",
    "event planner",
    "wedding planner",
    "fast food restaurant",
    "meal delivery",
    "meal takeaway",
    "food delivery service",
    "food manufacturing supply",
    "laundromat",
    "dry cleaner",
    "cleaning service",
    "funeral home",
    "moving company",
    "pet groomer",
    "barber shop",
    "elementary school",
    "middle school",
    "high school",
    "preschool",
    "day care center",
    "tutoring service",
    "driving school",
    "government office",
    "police station",
    "fire station",
    "beach clothing store",
    "beach equipment store",
    "outdoor clothing and equipment shop",
    "garden center",
    "plant nursery",
    "landscaper",
    "landscape designer",
    "swimming pool contractor",
    "swimming pool supply store",
    "mobile home dealer",
    "amusement machine supplier",
    "playground equipment supplier"
]

excluded_chains = [
    "mcdonald's",
    "mcdonalds",
    "burger king",
    "wendy's",
    "wendys",
    "taco bell",
    "subway",
    "kfc",
    "popeyes",
    "chick-fil-a",
    "chick fil a",
    "checkers",
    "white castle",
    "five guys",
    "sonic drive-in",
    "arby's",
    "arbys",
    "jack in the box",
    "raising cane's",
    "wingstop",
    "chipotle",
    "qdoba",
    "panda express",
    "panera bread",
    "jersey mike's",
    "jimmy john's",
    "firehouse subs",
    "sweetgreen",
    "just salad",
    "pret a manger",
    "domino's",
    "dominos",
    "pizza hut",
    "little caesars",
    "papa john's",
    "sbarro",
    "dunkin",
    "starbucks",
    "tim hortons",
    "caribou coffee",
    "jamba juice",
    "smoothie king",
    "7-eleven",
    "7 eleven",
    "cvs",
    "walgreens",
    "rite aid",
    "duane reade",
    "speedway",
    "wawa",
    "walmart",
    "target",
    "costco",
    "aldi",
    "trader joe's",
    "whole foods",
    "family dollar",
    "dollar tree",
    "dollar general",
    "home depot",
    "lowe's",
    "barnes & noble",
    "barnes and noble",
    "books-a-million",
    "half price books",
    "hollister",
    "abercrombie & fitch",
    "american eagle",
    "aerie",
    "forever 21",
    "h&m",
    "zara",
    "uniqlo",
    "urban outfitters",
    "old navy",
    "gap",
    "primark",
    "express",
    "j.crew",
    "banana republic",
    "victoria's secret",
    "foot locker",
    "nike",
    "adidas",
    "skechers",
    "finish line",
    "champion",
    "sephora",
    "ulta beauty",
    "bath & body works",
    "lush",
    "the body shop",
    "macy's",
    "bloomingdale's",
    "nordstrom",
    "tj maxx",
    "t.j. maxx",
    "marshalls",
    "burlington",
    "jcpenney",
    "saks fifth avenue",
    "five below",
    "miniso",
    "muji",
    "best buy",
    "apple store",
    "gamestop",
    "olive garden",
    "applebee's",
    "chili's",
    "tgi fridays",
    "the cheesecake factory",
    "red lobster",
    "outback steakhouse",
    "buffalo wild wings",
    "ihop",
    "denny's",
    "baskin-robbins",
    "dairy queen",
    "cold stone creamery",
    "ben & jerry's",
    "krispy kreme",
    "crumbl",
    "insomnia cookies"
    "amc theatres",
    "regal cinemas",
    "regal cinema",
    "cinemark",
    "dave & buster's",
    "dave and buster's",
    "bowlero",
    "topgolf",
    "sky zone",
    "chuck e. cheese",
    "round1",
    "urban air"
]

# checks for a matching keyword between local label and our keywords

def matches_keyword(text, keyword):
    text = text.lower()
    keyword = keyword.lower()

    pattern = r"\b" + re.escape(keyword) + r"\b"

    return re.search(pattern, text) is not None

# checks for excluded words
def has_exclusion(categories):

    if not isinstance(categories, list):
        return False

    for category in categories:
        for term in exclusions:
            if matches_keyword(category, term):
                return True

    return False

def is_excluded_chain(name):

    if not isinstance(name, str):
        return False

    return any(
        matches_keyword(name, chain)
        for chain in excluded_chains
    )

def get_activity_groups(categories):

    if not isinstance(categories, list):
        return []

    matched_groups = []

    for group, keywords in activity_groups.items():

        for category in categories:

            if any(
                matches_keyword(category, keyword)
                for keyword in keywords
            ):
                matched_groups.append(group)
                break

    return matched_groups

# confidence level is determined by how many of the place's keywords match with our list 
def get_confidence(categories):

    if not is_activity(categories):
        return "Not activity"

    match_count = 0

    for category in categories:
        matched = False

        for keywords in activity_groups.values():
            if any(
                matches_keyword(category, keyword)
                for keyword in keywords
            ):
                matched = True
                break

        if matched:
            match_count += 1
    # high confidence if 2 or more keywords matches
    if match_count >= 2:
        return "High"
    # medium confidence if at least 1 keyword matches 
    elif match_count == 1:
        return "Medium"
    # low confidence if no matches, but passed filter
    else:
        return "Low"

def is_activity(categories, name=None):

    if not isinstance(categories, list):
        return False

    if is_excluded_chain(name):
        return False

    if has_exclusion(categories):
        return False

    return len(get_activity_groups(categories)) > 0
