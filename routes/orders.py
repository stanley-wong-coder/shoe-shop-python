from flask import Blueprint, request, jsonify
from db import get_db_connection
from routes.cart import token_required
import os

bp = Blueprint('orders', __name__, url_prefix='/api/orders')

# Create order from cart
@bp.route('/', methods=['POST'])
@token_required
def create_order():
    conn = get_db_connection()
    cur = conn.cursor()
    
    try:
        # Get cart
        cur.execute("SELECT id FROM carts WHERE user_id = %s", (request.user_id,))
        cart = cur.fetchone()
        
        if not cart:
            return jsonify({'error': 'Cart is empty'}), 400
        
        cart_id = cart['id']
        
        # Get cart items
        cur.execute("""
            SELECT ci.*, v.stock
            FROM cart_items ci
            JOIN variants v ON ci.variant_id = v.id
            WHERE ci.cart_id = %s
        """, (cart_id,))
        
        items = cur.fetchall()
        
        if not items:
            return jsonify({'error': 'Cart is empty'}), 400
        
        # Check stock and calculate subtotal
        subtotal = 0
        for item in items:
            if item['stock'] < item['quantity']:
                return jsonify({'error': 'Insufficient stock'}), 400
            subtotal += item['price'] * item['quantity']
        
        # Reduce stock
        for item in items:
            cur.execute("UPDATE variants SET stock = stock - %s WHERE id = %s", (item['quantity'], item['variant_id']))
        
        # Create order number
        import random
        order_number = f"ORD-{int(os.urandom(4).hex(), 16)}"
        
        shipping_cost = 9.99
        tax = 0
        total = subtotal + shipping_cost + tax
        
        # Create order
        cur.execute("""
            INSERT INTO orders (order_number, user_id, subtotal, shipping_cost, tax, total, status)
            VALUES (%s, %s, %s, %s, %s, %s, 'pending')
            RETURNING id
        """, (order_number, request.user_id, subtotal, shipping_cost, tax, total))
        
        order = cur.fetchone()
        order_id = order['id']
        
        # Create order items
        for item in items:
            cur.execute("""
                INSERT INTO order_items (order_id, variant_id, quantity, price)
                VALUES (%s, %s, %s, %s)
            """, (order_id, item['variant_id'], item['quantity'], item['price']))
        
        # Clear cart
        cur.execute("DELETE FROM cart_items WHERE cart_id = %s", (cart_id,))
        
        conn.commit()
        
        return jsonify({
            'success': True,
            'orderId': order_id,
            'orderNumber': order_number,
            'total': float(total)
        })
    except Exception as e:
        conn.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        cur.close()
        conn.close()

# Get user's orders
@bp.route('/', methods=['GET'])
@token_required
def get_orders():
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        cur.execute("""
            SELECT id, order_number, total, status, created_at
            FROM orders
            WHERE user_id = %s
            ORDER BY created_at DESC
        """, (request.user_id,))
        
        orders = cur.fetchall()
        
        cur.close()
        conn.close()
        
        return jsonify(orders)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Get single order details
@bp.route('/<order_id>', methods=['GET'])
@token_required
def get_order(order_id):
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        cur.execute("""
            SELECT o.*, a.street, a.city, a.postal_code, a.country
            FROM orders o
            LEFT JOIN addresses a ON o.shipping_address_id = a.id
            WHERE o.id = %s AND o.user_id = %s
        """, (order_id, request.user_id))
        
        order = cur.fetchone()
        
        if not order:
            return jsonify({'error': 'Order not found'}), 404
        
        cur.execute("""
            SELECT oi.quantity, oi.price, v.size, v.color, p.name
            FROM order_items oi
            JOIN variants v ON oi.variant_id = v.id
            JOIN products p ON v.product_id = p.id
            WHERE oi.order_id = %s
        """, (order_id,))
        
        items = cur.fetchall()
        order['items'] = items
        
        cur.close()
        conn.close()
        
        return jsonify(order)
    except Exception as e:
        return jsonify({'error': str(e)}), 500