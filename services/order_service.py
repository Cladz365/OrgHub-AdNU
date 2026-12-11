from collections    import defaultdict
from extensions     import db
from models         import Order, OrderItem, Product

class OrderService:
    @staticmethod
    def create_order(student_id, product_id, quantity=1):
        product = Product.query.get(product_id)
        if not product or not product.organization or not product.organization.is_approved:
            return False, "Organization is not active or item is unavailable."
        if product.stock < quantity:
            return False, "Item is out of stock or unavailable."

        new_order = Order(
            student_id=student_id,
            org_id=product.org_id,
            status="Pending"
        )
        db.session.add(new_order)
        db.session.flush()

        order_item = OrderItem(
            order_id=new_order.id,
            product_id=product.id,
            quantity=quantity,
            price_at_time=product.price
        )
        db.session.add(order_item)
        product.stock -= quantity

        db.session.commit()
        return True, new_order

    @staticmethod
    def checkout_cart(student_id, cart):
        """
        cart format: {'product_id_str': quantity_int, ...}
        Groups items by org_id and creates separate orders per organization.
        """
        if not cart:
            return False, "Your cart is empty."

        items_by_org = defaultdict(list)

# this one validates stock aand groups the products based on organizatin
        for prod_id_str, qty in cart.items():
            product = Product.query.get(int(prod_id_str))
            if not product:
                return False, "One of the items in your cart no longer exists."
            if qty <= 0:
                return False, f"Invalid quantity for {product.name}."
            if product.stock < qty:
                return False, f"Insufficient stock for {product.name} (Only {product.stock} left)."
            items_by_org[product.org_id].append((product, qty))
            
# this createss an order per org
        try:
            for org_id, org_items in items_by_org.items():
                new_order = Order(
                    student_id=student_id,
                    org_id=org_id,
                    status="Pending"
                )
                db.session.add(new_order)
                db.session.flush()

                for product, qty in org_items:
                    order_item = OrderItem(
                        order_id=new_order.id,
                        product_id=product.id,
                        quantity=qty,
                        price_at_time=product.price
                    )
                    db.session.add(order_item)
                    product.stock -= qty

            db.session.commit()
            return True, "All orders placed successfully!"
        except Exception as e:
            db.session.rollback()
            return False, f"Checkout failed: {str(e)}"

    @staticmethod
    def update_order_status(order_id, org_id, new_status, instructions=None):
        order = Order.query.filter_by(id=order_id, org_id=org_id).first()
        if order:
            order.status = new_status
            if instructions is not None:
                order.pickup_instructions = instructions
            db.session.commit()
            return True
        return False
