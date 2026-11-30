

import math
import re
from collections import Counter

from config import get_db_connection


# ==========================================
# 1. LOAD PRODUCTS FROM MYSQL
# ==========================================

def load_products():

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT product_id, product_name, category,
               description, price, image_url
        FROM products
    """)

    products = cursor.fetchall()

    cursor.close()
    connection.close()

    for product in products:
        product["features"] = (
            str(product["product_name"] or "") + " " +
            str(product["category"] or "") + " " +
            str(product["description"] or "")
        )

    return products


# ==========================================
# 2. TEXT TOKENIZATION
# ==========================================

def tokenize(text):

    return re.findall(r"\b[a-z0-9]+\b", text.lower())


# ==========================================
# 3. BUILD TF-IDF SIMILARITY MATRIX
# ==========================================

def build_similarity_matrix(products):

    documents = [tokenize(p["features"]) for p in products]

    document_frequency = Counter()

    for words in documents:
        document_frequency.update(set(words))

    total_documents = len(documents)
    vectors = []

    for words in documents:

        word_counts = Counter(words)
        vector = {}

        for word, count in word_counts.items():

            tf = count / len(words) if words else 0

            idf = math.log(
                (total_documents + 1) /
                (document_frequency[word] + 1)
            ) + 1

            vector[word] = tf * idf

        vectors.append(vector)

    return vectors


# ==========================================
# 4. COSINE SIMILARITY
# ==========================================

def cosine_similarity(vector_a, vector_b):

    common_words = set(vector_a) & set(vector_b)

    dot_product = sum(
        vector_a[word] * vector_b[word]
        for word in common_words
    )

    norm_a = math.sqrt(
        sum(value ** 2 for value in vector_a.values())
    )

    norm_b = math.sqrt(
        sum(value ** 2 for value in vector_b.values())
    )

    if norm_a == 0 or norm_b == 0:
        return 0.0

    return dot_product / (norm_a * norm_b)


# ==========================================
# 5. CONTENT-BASED RECOMMENDATIONS
# ==========================================

def get_similar_products(product_id, top_n=5):

    products = load_products()

    if not products:
        return []

    vectors = build_similarity_matrix(products)

    matching = [
        i for i, product in enumerate(products)
        if product["product_id"] == product_id
    ]

    if not matching:
        return []

    selected_index = matching[0]
    scores = []

    for index, vector in enumerate(vectors):

        if index == selected_index:
            continue

        score = cosine_similarity(
            vectors[selected_index],
            vector
        )

        scores.append((index, score))

    scores.sort(key=lambda item: item[1], reverse=True)

    recommendations = []

    for index, score in scores[:top_n]:

        product = products[index].copy()
        product["similarity_score"] = float(score)

        recommendations.append(product)

    return recommendations


# ==========================================
# 6. COLLABORATIVE FILTERING
# ==========================================

def get_collaborative_recommendations(user_id, top_n=5):

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT user_id, product_id, interaction_type
        FROM interactions
    """)

    interactions = cursor.fetchall()

    cursor.close()
    connection.close()

    # Assign weights to user interactions
    weights = {
        "view": 1,
        "cart": 3,
        "purchase": 5
    }

    # Create user-product interaction vectors
    user_vectors = {}

    for interaction in interactions:

        current_user = interaction["user_id"]
        product_id = interaction["product_id"]
        interaction_type = interaction["interaction_type"]

        weight = weights.get(interaction_type, 1)

        if current_user not in user_vectors:
            user_vectors[current_user] = {}

        user_vectors[current_user][product_id] = (
            user_vectors[current_user].get(product_id, 0)
            + weight
        )

    # Check whether the user has interaction history
    if user_id not in user_vectors:
        return []

    target_vector = user_vectors[user_id]

    # Find similar users
    similar_users = {}

    norm_a = math.sqrt(
        sum(value ** 2 for value in target_vector.values())
    )

    for other_user, other_vector in user_vectors.items():

        if other_user == user_id:
            continue

        dot_product = sum(
            target_vector.get(product, 0) * other_vector.get(product, 0)
            for product in target_vector
        )

        norm_b = math.sqrt(
            sum(value ** 2 for value in other_vector.values())
        )

        if norm_a == 0 or norm_b == 0:
            continue

        similarity = dot_product / (norm_a * norm_b)

        if similarity > 0:
            similar_users[other_user] = similarity

    # Recommend products from similar users
    product_scores = {}

    for other_user, similarity in similar_users.items():

        for product_id, weight in user_vectors[other_user].items():

            # Skip products already interacted with
            if product_id in target_vector:
                continue

            product_scores[product_id] = (
                product_scores.get(product_id, 0)
                + similarity * weight
            )

    # Load product information
    products = load_products()

    product_lookup = {
        product["product_id"]: product
        for product in products
    }

    recommendations = []

    sorted_products = sorted(
        product_scores.items(),
        key=lambda item: item[1],
        reverse=True
    )

    for product_id, score in sorted_products[:top_n]:

        if product_id in product_lookup:

            product = product_lookup[product_id].copy()

            product["similarity_score"] = float(score)

            recommendations.append(product)

    return recommendations

# ==========================================
# 7. HYBRID AI RECOMMENDATION SYSTEM
# ==========================================

def get_hybrid_recommendations(user_id, product_id, top_n=5):

    # Get Content-Based recommendations
    content_results = get_similar_products(
        product_id,
        top_n=top_n * 2
    )

    # Get Collaborative Filtering recommendations
    collaborative_results = get_collaborative_recommendations(
        user_id,
        top_n=top_n * 2
    )

    # If Collaborative Filtering has no results,
    # use Content-Based recommendations
    if not collaborative_results:
        return content_results[:top_n]

    # Combine both recommendation scores
    hybrid_scores = {}

    for product in content_results:

        pid = product["product_id"]

        hybrid_scores[pid] = {
            "product": product,
            "score": 0.5 * product["similarity_score"]
        }

    for product in collaborative_results:

        pid = product["product_id"]

        if pid not in hybrid_scores:

            hybrid_scores[pid] = {
                "product": product,
                "score": 0
            }

        hybrid_scores[pid]["score"] += (
            0.5 * product["similarity_score"]
        )

    # Sort products by combined score
    sorted_results = sorted(
        hybrid_scores.values(),
        key=lambda item: item["score"],
        reverse=True
    )

    recommendations = []

    for item in sorted_results[:top_n]:

        product = item["product"].copy()

        product["similarity_score"] = item["score"]

        recommendations.append(product)

    return recommendations

