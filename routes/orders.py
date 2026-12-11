from flask                      import Blueprint, render_template, request, redirect, url_for, flash, session
from utils.decorators           import login_required
from services.order_service     import OrderService
from models                     import Order, Product

orders_bp = Blueprint("orders", __name__, url_prefix="/orders")

@orders_bp.route("/cart")
@login_required
def view_cart():
    cart = session.get("cart", {})
    cart_items = []
    grand_total = 0

    for prod_id_str, qty in list(cart.items()):
        product = Product.query.get(int(prod_id_str))
        if product:
            subtotal = float(product.price) * qty
            grand_total += subtotal
            cart_items.append({
                "product": product,
                "quantity": qty,
                "subtotal": subtotal
            })
        else:
            # Clean up deleted products
            cart.pop(prod_id_str, None)
            session.modified = True

    return render_template("orders/cart.html", cart_items=cart_items, grand_total=grand_total)

@orders_bp.route("/cart/add/<int:product_id>", methods=["POST"])
@login_required
def add_to_cart(product_id):
    if session.get("role") == "org_admin":
        flash("Org admins cannot place student merch orders.")
        return redirect(request.referrer or url_for("home.index"))

    product = Product.query.get_or_404(product_id)
    quantity = int(request.form.get("quantity", 1))

    if quantity <= 0:
        flash("Quantity must be at least 1.")
        return redirect(request.referrer or url_for("home.index"))

    cart = session.get("cart", {})
    prod_key = str(product_id)
    new_qty = cart.get(prod_key, 0) + quantity

    if new_qty > product.stock:
        flash(f"Cannot add {quantity} more. Only {product.stock} in stock total.")
        return redirect(request.referrer or url_for("home.index"))

    cart[prod_key] = new_qty
    session["cart"] = cart
    session.modified = True

    flash(f"Added {quantity}x {product.name} to your cart!")
    return redirect(request.referrer or url_for("home.index"))

@orders_bp.route("/cart/update/<int:product_id>", methods=["POST"])
@login_required
def update_cart(product_id):
    product = Product.query.get_or_404(product_id)
    quantity = int(request.form.get("quantity", 1))
    cart = session.get("cart", {})
    prod_key = str(product_id)

    if quantity <= 0:
        cart.pop(prod_key, None)
        flash(f"Removed {product.name} from cart.")
    elif quantity > product.stock:
        flash(f"Only {product.stock} available for {product.name}.")
    else:
        cart[prod_key] = quantity
        flash("Cart updated.")

    session["cart"] = cart
    session.modified = True
    return redirect(url_for("orders.view_cart"))

@orders_bp.route("/cart/remove/<int:product_id>", methods=["POST"])
@login_required
def remove_from_cart(product_id):
    cart = session.get("cart", {})
    cart.pop(str(product_id), None)
    session["cart"] = cart
    session.modified = True
    flash("Item removed from cart.")
    return redirect(url_for("orders.view_cart"))

@orders_bp.route("/cart/checkout", methods=["POST"])
@login_required
def checkout_cart():
    cart = session.get("cart", {})
    success, message = OrderService.checkout_cart(session["user_id"], cart)

    if success:
        session.pop("cart", None)
        session.modified = True
        flash(message)
        return redirect(url_for("orders.my_orders"))
    else:
        flash(message)
        return redirect(url_for("orders.view_cart"))

@orders_bp.route("/checkout/<int:product_id>", methods=["POST"])
@login_required
def checkout(product_id):
    success, result = OrderService.create_order(
        student_id=session["user_id"],
        product_id=product_id,
        quantity=int(request.form.get("quantity", 1))
    )
    if success:
        flash("Order placed successfully! The org has been notified.")
        return redirect(url_for('orders.my_orders'))
    else:
        flash(result)
        return redirect(url_for('home.index'))

@orders_bp.route("/my-orders")
@login_required
def my_orders():
    student_orders = Order.query.filter_by(student_id=session["user_id"]).order_by(Order.created_at.desc()).all()
    return render_template("orders/my_orders.html", orders=student_orders)
