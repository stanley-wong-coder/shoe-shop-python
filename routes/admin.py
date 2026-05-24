from flask import Blueprint, request, jsonify
from db import get_db_connection
from functools import wraps
import jwt
import os

bp = Blueprint('admin', __name__, url_prefix='/api/admin')

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization')
        
        if not token:
            return jsonify({'error': 'Token is missing'}), 401
        
        try:
            token = token.split(' ')[1]
            data = jwt.decode(token, os.getenv('JWT_SECRET'), algorithms=['HS256'])
            if data.get('role') != 'admin':
                return jsonify({'error': 'Admin access required'}), 403
            request.user_id = data['user_id']
        except:
            return jsonify({'error': 'Invalid token'}), 401
        
        return f(*args, **kwargs)
    return decorated

# Dashboard stats
@bp.route('/stats', methods=['GET'])
@admin_required
def get_stats():
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        cur.execute("SELECT COUNT(*) FROM products")
        total_products = cur.fetchone()['count']
        
        cur.execute("SELECT COUNT(*) FROM orders")
        total_orders = cur.fetchone()['count']
        
        cur.execute("SELECT SUM(total) FROM orders WHERE status != 'cancelled'")
        result = cur.fetchone()
        total_revenue = float(result['sum']) if result['sum'] else 0
        
        cur.close()
        conn.close()
        
        return jsonify({
            'totalProducts': total_products,
            'totalOrders': total_orders,
            'totalRevenue': total_revenue
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500