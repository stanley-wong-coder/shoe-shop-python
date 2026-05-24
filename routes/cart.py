from flask import Blueprint, request, jsonify
from db import get_db_connection
import jwt
import os
from functools import wraps

bp = Blueprint('cart', __name__, url_prefix='/api/cart')

# JWT decorator
def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization')
        
        if not token:
            return jsonify({'error': 'Token is missing'}), 401
        
        try:
            token = token.split(' ')[1]  # Remove 'Bearer '
            data = jwt.decode(token, os.getenv('JWT_SECRET'), algorithms=['HS256'])
            request.user_id = data['user_id']
        except:
            return jsonify({'error': 'Invalid token'}), 401
        
        return f(*args, **kwargs)
    return decorated

# Get cart
@bp.route('/', methods=['GET'])
@token_required
def get_cart():
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        # Get or create cart
        cur.execute("SELECT id FROM carts WHERE user_id = %s", (request.user_id,))
        cart = cur.fetchone()
        
        if not cart:
            cur.execute("INSERT INTO carts (user_id) VALUES (%s) RETURNING id", (request.user_id,))
            conn.commit()
            cart = cur.fetchone()
        
        cart_id = cart['id']
        
        # Get cart items
        cur.execute("""
            SELECT 
                ci.id,
                ci.quantity,
                ci.price,
                v.id as variant_id,
                v.size,
                v.color,
                p.id as product_id,
                p.name,
                p.images[1] as image
            FROM cart_items ci
            JOIN variants v ON ci.variant_id = v.id
            JOIN products p ON v.product_id = p.id
            WHERE ci.cart_id = %s
        """, (cart_id,))
        
        items = cur.fetchall()
        
        total = sum(item['price'] * item['quantity'] for item in items)
        
        cur.close()
        conn.close()
        
        return jsonify({
            'id': cart_id,
            'items': items,
            'total': float(total)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Add to cart
@bp.route('/add', methods=['POST'])
@token_required
def add_to_cart():
    try:
        data = request.json
        variant_id = data.get('variantId')
        quantity = data.get('quantity', 1)
        
        if not variant_id:
            return jsonify({'error': 'Variant ID required'}), 400
        
        conn = get_db_connection()
        cur = conn.cursor()
        
        # Get or create cart
        cur.execute("SELECT id FROM carts WHERE user_id = %s", (request.user_id,))
        cart = cur.fetchone()
        
        if not cart:
            cur.execute("INSERT INTO carts (user_id) VALUES (%s) RETURNING id", (request.user_id,))
            conn.commit()
            cart = cur.fetchone()
        
        cart_id = cart['id']
        
        # Get product price
        cur.execute("""
            SELECT p.price
            FROM products p
            JOIN variants v ON p.id = v.product_id
            WHERE v.id = %s
        """, (variant_id,))
        
        product = cur.fetchone()
        
        if not product:
            return jsonify({'error': 'Variant not found'}), 404
        
        price = float(product['price'])
        
        # Check if already in cart
        cur.execute("SELECT id, quantity FROM cart_items WHERE cart_id = %s AND variant_id = %s", (cart_id, variant_id))
        existing = cur.fetchone()
        
        if existing:
            new_qty = existing['quantity'] + quantity
            cur.execute("UPDATE cart_items SET quantity = %s WHERE id = %s", (new_qty, existing['id']))
        else:
            cur.execute("INSERT INTO cart_items (cart_id, variant_id, quantity, price) VALUES (%s, %s, %s, %s)",
                       (cart_id, variant_id, quantity, price))
        
        conn.commit()
        
        cur.close()
        conn.close()
        
        return jsonify({'success': True, 'message': 'Item added to cart'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Update cart item
@bp.route('/update/<item_id>', methods=['PUT'])
@token_required
def update_cart_item(item_id):
    try:
        data = request.json
        quantity = data.get('quantity')
        
        conn = get_db_connection()
        cur = conn.cursor()
        
        if quantity <= 0:
            cur.execute("DELETE FROM cart_items WHERE id = %s", (item_id,))
        else:
            cur.execute("UPDATE cart_items SET quantity = %s WHERE id = %s", (quantity, item_id))
        
        conn.commit()
        
        cur.close()
        conn.close()
        
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Remove from cart
@bp.route('/remove/<item_id>', methods=['DELETE'])
@token_required
def remove_from_cart(item_id):
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        cur.execute("DELETE FROM cart_items WHERE id = %s", (item_id,))
        conn.commit()
        
        cur.close()
        conn.close()
        
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500