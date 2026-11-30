

import sys
import os

# Add the main project folder to Python's import path
sys.path.insert(
    0,
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)

from models.recommendation import (
    get_similar_products,
    get_collaborative_recommendations
)


# TEST 1: CONTENT-BASED RECOMMENDATIONS

print("\nCONTENT-BASED RECOMMENDATIONS")
print("-----------------------------")

content_results = get_similar_products(1)

for product in content_results:
    print(
        product["product_name"],
        "-",
        product["category"],
        "- Score:",
        round(product["similarity_score"], 2)
    )


# TEST 2: COLLABORATIVE FILTERING

print("\nCOLLABORATIVE FILTERING RECOMMENDATIONS")
print("---------------------------------------")

collaborative_results = get_collaborative_recommendations(1)

if collaborative_results:
    for product in collaborative_results:
        print(
            product["product_name"],
            "-",
            product["category"],
            "- Score:",
            round(product["similarity_score"], 2)
        )
else:
    print("No recommendations yet. More user interaction data is needed.")

# TEST 3: HYBRID AI RECOMMENDATIONS

from models.recommendation import get_hybrid_recommendations

print("\nHYBRID AI RECOMMENDATIONS")
print("-------------------------")

hybrid_results = get_hybrid_recommendations(
    user_id=1,
    product_id=1
)

if hybrid_results:
    for product in hybrid_results:
        print(
            product["product_name"],
            "-",
            product["category"],
            "- Score:",
            round(product["similarity_score"], 2)
        )
else:
    print("No hybrid recommendations available.")

