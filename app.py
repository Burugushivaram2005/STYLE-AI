

from flask import (
    Flask, render_template, request,
    session, redirect, url_for, jsonify
)

from werkzeug.security import (
    generate_password_hash, check_password_hash
)

from decimal import Decimal, InvalidOperation

from config import get_db_connection

from models.recommendation import (
    get_similar_products,
    get_hybrid_recommendations
)


app = Flask(__name__)

# Development secret key
app.secret_key = "style-ai-development-key"


# ==========================================
# SHOPPING CART PAGE
# ==========================================

@app.route("/cart")
def cart():
    return render_template("cart.html")


# ==========================================
# CHECKOUT PAGE
# ==========================================

@app.route("/checkout")
def checkout():

    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template("checkout.html")


# ==========================================
# PLACE ORDER
# ==========================================

@app.route("/place-order", methods=["POST"])
def place_order():

    if "user_id" not in session:
        return jsonify({
            "success": False,
            "message": "Please login before placing an order."
        }), 401

    data = request.get_json(silent=True) or {}
    items = data.get("items")

    if not isinstance(items, list) or not items or len(items) > 50:
        return jsonify({
            "success": False,
            "message": "Your cart is empty or invalid."
        }), 400

    quantities = {}

    try:

        for item in items:

            if not isinstance(item, dict):
                raise ValueError()

            product_id = item.get("product_id")
            quantity = item.get("quantity")

            if isinstance(product_id, bool) or isinstance(quantity, bool):
                raise ValueError()

            product_id = int(product_id)
            quantity = int(quantity)

            if product_id <= 0 or quantity <= 0:
                raise ValueError()

            quantities[product_id] = (
                quantities.get(product_id, 0) + quantity
            )

            if quantities[product_id] > 20:
                raise ValueError()

    except (ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "Invalid product or quantity."
        }), 400

    connection = None
    cursor = None

    try:

        connection = get_db_connection()
        connection.start_transaction()

        cursor = connection.cursor(dictionary=True)

        verified_items = []
        total_amount = Decimal("0.00")

        for product_id, quantity in quantities.items():

            cursor.execute(
                """
                SELECT product_id, product_name, price
                FROM products
                WHERE product_id = %s
                """,
                (product_id,)
            )

            product = cursor.fetchone()

            if not product:

                connection.rollback()

                return jsonify({
                    "success": False,
                    "message": "A product in your cart is unavailable."
                }), 400

            price = Decimal(str(product["price"]))

            if not price.is_finite() or price < 0:
                raise ValueError("Invalid product price.")

            total_amount += price * quantity

            verified_items.append({
                "product_id": product_id,
                "quantity": quantity,
                "price": price
            })

        cursor.execute(
            """
            INSERT INTO orders
            (user_id, total_amount, order_status)
            VALUES (%s, %s, %s)
            """,
            (
                session["user_id"],
                total_amount,
                "Pending"
            )
        )

        order_id = cursor.lastrowid

        for item in verified_items:

            cursor.execute(
                """
                INSERT INTO order_items
                (order_id, product_id, quantity, price)
                VALUES (%s, %s, %s, %s)
                """,
                (
                    order_id,
                    item["product_id"],
                    item["quantity"],
                    item["price"]
                )
            )

            cursor.execute(
                """
                INSERT INTO interactions
                (user_id, product_id, interaction_type)
                VALUES (%s, %s, %s)
                """,
                (
                    session["user_id"],
                    item["product_id"],
                    "purchase"
                )
            )

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Your demo order was placed successfully!",
            "order_id": order_id,
            "total_amount": str(total_amount)
        })

    except Exception:

        if connection:
            connection.rollback()

        app.logger.exception("Order placement failed")

        return jsonify({
            "success": False,
            "message": "Unable to place your order. Please try again."
        }), 500

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


# ==========================================
# HOME PAGE
# ==========================================

@app.route("/")
def home():

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        cursor.execute("SELECT * FROM products")
        products = cursor.fetchall()

        return render_template(
            "index.html",
            username=session.get("username"),
            products=products
        )

    finally:
        cursor.close()
        connection.close()


# ==========================================
# USER REGISTRATION
# ==========================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        username = request.form["username"]
        email = request.form["email"]
        password = request.form["password"]

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        try:

            cursor.execute(
                "SELECT user_id FROM users WHERE email = %s",
                (email,)
            )

            existing_user = cursor.fetchone()

            if existing_user:
                return "Email already registered. Please login."

            hashed_password = generate_password_hash(password)

            cursor.execute(
                """
                INSERT INTO users (username, email, password)
                VALUES (%s, %s, %s)
                """,
                (username, email, hashed_password)
            )

            connection.commit()

            return render_template("success.html")

        finally:
            cursor.close()
            connection.close()

    return render_template("register.html")


# ==========================================
# USER LOGIN
# ==========================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        try:

            cursor.execute(
                """
                SELECT user_id, username, email, password
                FROM users
                WHERE email = %s
                """,
                (email,)
            )

            user = cursor.fetchone()

            if user and check_password_hash(
                user["password"], password
            ):

                session["user_id"] = user["user_id"]
                session["username"] = user["username"]
                session["email"] = user["email"]

                return redirect(url_for("home"))

            return "Invalid email or password. Please try again."

        finally:
            cursor.close()
            connection.close()

    return render_template("login.html")


# ==========================================
# USER LOGOUT
# ==========================================

@app.route("/logout")
def logout():

    session.pop("user_id", None)
    session.pop("username", None)
    session.pop("email", None)

    return redirect(url_for("home"))


# ==========================================
# RECORD PRODUCT INTERACTIONS
# ==========================================

@app.route("/track_interaction", methods=["POST"])
def track_interaction():

    if "user_id" not in session:
        return jsonify({
            "message": "Please login first"
        }), 401

    data = request.get_json(silent=True)

    if not data:
        return jsonify({
            "message": "Invalid request"
        }), 400

    product_id = data.get("product_id")
    interaction_type = data.get("interaction_type")

    allowed_types = ["view", "cart", "purchase"]

    if interaction_type not in allowed_types:
        return jsonify({
            "message": "Invalid interaction type"
        }), 400

    try:

        product_id = int(product_id)

        if product_id <= 0:
            raise ValueError()

    except (TypeError, ValueError):
        return jsonify({
            "message": "Invalid product ID"
        }), 400

    connection = get_db_connection()
    cursor = connection.cursor()

    try:

        cursor.execute(
            """
            INSERT INTO interactions
            (user_id, product_id, interaction_type)
            SELECT %s, product_id, %s
            FROM products
            WHERE product_id = %s
            """,
            (
                session["user_id"],
                interaction_type,
                product_id
            )
        )

        if cursor.rowcount == 0:
            return jsonify({
                "message": "Product not found"
            }), 404

        connection.commit()

        return jsonify({
            "message": "Interaction recorded successfully"
        })

    finally:
        cursor.close()
        connection.close()


# ==========================================
# AI PRODUCT RECOMMENDATIONS
# ==========================================

@app.route("/recommendations/<int:product_id>")
def recommendations(product_id):

    similar_products = get_similar_products(product_id)

    return render_template(
        "recommendations.html",
        products=similar_products,
        username=session.get("username"),
        product_id=product_id
    )


# ==========================================
# PERSONALIZED AI DASHBOARD
# ==========================================

@app.route("/personalized")
def personalized():

    if "user_id" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        user_id = session["user_id"]

        cursor.execute(
            """
            SELECT product_id
            FROM interactions
            WHERE user_id = %s
            ORDER BY interaction_time DESC
            LIMIT 1
            """,
            (user_id,)
        )

        recent_interaction = cursor.fetchone()

        if recent_interaction:

            product_id = recent_interaction["product_id"]

        else:

            cursor.execute(
                """
                SELECT product_id
                FROM products
                ORDER BY product_id
                LIMIT 1
                """
            )

            first_product = cursor.fetchone()

            product_id = (
                first_product["product_id"]
                if first_product else None
            )

    finally:
        cursor.close()
        connection.close()

    if product_id is None:
        products = []

    else:

        products = get_hybrid_recommendations(
            user_id=user_id,
            product_id=product_id,
            top_n=5
        )

    return render_template(
        "personalized.html",
        products=products,
        username=session.get("username")
    )


# ==========================================
# ADMIN LOGIN
# ==========================================

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        try:

            cursor.execute(
                """
                SELECT admin_id, username, email, password
                FROM admins
                WHERE email = %s
                """,
                (email,)
            )

            admin = cursor.fetchone()

            if admin and check_password_hash(
                admin["password"], password
            ):

                session.pop("admin_id", None)
                session.pop("admin_username", None)

                session["admin_id"] = admin["admin_id"]
                session["admin_username"] = admin["username"]

                return redirect(url_for("admin_dashboard"))

            return render_template(
                "admin_login.html",
                error="Invalid admin email or password."
            )

        finally:
            cursor.close()
            connection.close()

    return render_template("admin_login.html")


# ==========================================
# ADMIN DASHBOARD
# ==========================================

@app.route("/admin")
def admin_dashboard():

    if "admin_id" not in session:
        return redirect(url_for("admin_login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        cursor.execute(
            "SELECT COUNT(*) AS total_users FROM users"
        )
        total_users = cursor.fetchone()["total_users"]

        cursor.execute(
            "SELECT COUNT(*) AS total_products FROM products"
        )
        total_products = cursor.fetchone()["total_products"]

        cursor.execute(
            "SELECT COUNT(*) AS total_orders FROM orders"
        )
        total_orders = cursor.fetchone()["total_orders"]

        cursor.execute(
            "SELECT COUNT(*) AS total_interactions FROM interactions"
        )
        total_interactions = cursor.fetchone()["total_interactions"]

        return render_template(
            "admin_dashboard.html",
            admin_username=session.get("admin_username"),
            total_users=total_users,
            total_products=total_products,
            total_orders=total_orders,
            total_interactions=total_interactions
        )

    finally:
        cursor.close()
        connection.close()


# ==========================================
# ADMIN - VIEW ALL PRODUCTS
# ==========================================

@app.route("/admin/products")
def admin_products():

    if "admin_id" not in session:
        return redirect(url_for("admin_login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        cursor.execute(
            "SELECT * FROM products ORDER BY product_id DESC"
        )

        products = cursor.fetchall()

        return render_template(
            "admin_products.html",
            products=products,
            admin_username=session.get("admin_username")
        )

    finally:
        cursor.close()
        connection.close()


# ==========================================
# ADMIN - VIEW ALL ORDERS
# ==========================================

@app.route("/admin/orders")
def admin_orders():

    if "admin_id" not in session:
        return redirect(url_for("admin_login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        cursor.execute(
            """
            SELECT
                o.order_id,
                o.user_id,
                u.username,
                u.email,
                o.total_amount,
                o.order_status,
                o.order_date
            FROM orders o
            LEFT JOIN users u
                ON o.user_id = u.user_id
            ORDER BY o.order_date DESC
            """
        )

        orders = cursor.fetchall()

        return render_template(
            "admin_orders.html",
            orders=orders,
            admin_username=session.get("admin_username")
        )

    finally:
        cursor.close()
        connection.close()


# ==========================================
# ADMIN - UPDATE ORDER STATUS
# ==========================================

@app.route(
    "/admin/update-order-status/<int:order_id>",
    methods=["POST"]
)
def admin_update_order_status(order_id):

    if "admin_id" not in session:
        return redirect(url_for("admin_login"))

    new_status = request.form.get(
        "order_status", ""
    ).strip()

    allowed_statuses = [
        "Pending",
        "Shipped",
        "Delivered"
    ]

    if new_status not in allowed_statuses:
        return "Invalid order status.", 400

    connection = get_db_connection()
    cursor = connection.cursor()

    try:

        cursor.execute(
            """
            UPDATE orders
            SET order_status = %s
            WHERE order_id = %s
            """,
            (new_status, order_id)
        )

        if cursor.rowcount == 0:

            connection.rollback()
            return "Order not found.", 404

        connection.commit()

        return redirect(url_for("admin_orders"))

    except Exception:

        connection.rollback()
        app.logger.exception("Order status update failed")

        return "Could not update order status.", 500

    finally:
        cursor.close()
        connection.close()


# ==========================================
# ADMIN - ADD NEW PRODUCT
# ==========================================

@app.route("/admin/add-product", methods=["GET", "POST"])
def admin_add_product():

    if "admin_id" not in session:
        return redirect(url_for("admin_login"))

    if request.method == "POST":

        product_name = request.form.get(
            "product_name", ""
        ).strip()

        category = request.form.get(
            "category", ""
        ).strip()

        description = request.form.get(
            "description", ""
        ).strip()

        image_url = request.form.get(
            "image_url", ""
        ).strip()

        try:

            price = Decimal(
                request.form.get("price", "0")
            )

            if not product_name or not category or not description:
                raise ValueError("All required fields must be filled.")

            if not price.is_finite() or price <= 0:
                raise ValueError("Price must be greater than zero.")

        except (ValueError, InvalidOperation) as error:

            return render_template(
                "admin_add_product.html",
                error=str(error)
            )

        connection = get_db_connection()
        cursor = connection.cursor()

        try:

            cursor.execute(
                """
                INSERT INTO products
                (product_name, category, description, price, image_url)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    product_name,
                    category,
                    description,
                    price,
                    image_url
                )
            )

            connection.commit()

        except Exception:

            connection.rollback()

            return render_template(
                "admin_add_product.html",
                error="Could not add product. Please try again."
            )

        finally:
            cursor.close()
            connection.close()

        return redirect(url_for("admin_products"))

    return render_template("admin_add_product.html")


# ==========================================
# ADMIN - EDIT PRODUCT
# ==========================================

@app.route("/admin/edit-product/<int:product_id>", methods=["GET", "POST"])
def admin_edit_product(product_id):

    if "admin_id" not in session:
        return redirect(url_for("admin_login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    error = None

    try:

        if request.method == "POST":

            product_name = request.form.get(
                "product_name", ""
            ).strip()

            category = request.form.get(
                "category", ""
            ).strip()

            description = request.form.get(
                "description", ""
            ).strip()

            image_url = request.form.get(
                "image_url", ""
            ).strip()

            try:

                price = Decimal(
                    request.form.get("price", "0")
                )

                if not price.is_finite() or price <= 0:
                    raise ValueError()

            except (ValueError, InvalidOperation):
                price = Decimal("0")

            if not product_name or not category or not description:
                error = "Please fill in all required fields."

            elif price <= 0:
                error = "Please enter a valid price."

            else:

                cursor.execute(
                    """
                    UPDATE products
                    SET product_name = %s,
                        category = %s,
                        description = %s,
                        price = %s,
                        image_url = %s
                    WHERE product_id = %s
                    """,
                    (
                        product_name,
                        category,
                        description,
                        price,
                        image_url,
                        product_id
                    )
                )

                connection.commit()

                return redirect(url_for("admin_products"))

        cursor.execute(
            "SELECT * FROM products WHERE product_id = %s",
            (product_id,)
        )

        product = cursor.fetchone()

        if not product:
            return "Product not found", 404

        return render_template(
            "admin_edit_product.html",
            product=product,
            error=error
        )

    except Exception:

        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


# ==========================================
# ADMIN - DELETE PRODUCT
# ==========================================

@app.route("/admin/delete-product/<int:product_id>", methods=["POST"])
def admin_delete_product(product_id):

    if "admin_id" not in session:
        return redirect(url_for("admin_login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    try:

        cursor.execute(
            "DELETE FROM products WHERE product_id = %s",
            (product_id,)
        )

        connection.commit()

    except Exception:

        connection.rollback()

        return (
            "Could not delete this product. "
            "It may be linked to existing orders or interactions.",
            400
        )

    finally:
        cursor.close()
        connection.close()

    return redirect(url_for("admin_products"))


# ==========================================
# ADMIN LOGOUT
# ==========================================

@app.route("/admin/logout")
def admin_logout():

    session.pop("admin_id", None)
    session.pop("admin_username", None)

    return redirect(url_for("admin_login"))


# ==========================================
# RUN FLASK APPLICATION
# ==========================================

if __name__ == "__main__":

    app.run(debug=True)

