from flask import Blueprint, jsonify
from db import get_db_connection

bp = Blueprint('categories', __name__, url_prefix='/api/categories')

@bp.route('/', methods=['GET'])
def get_categories():
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        cur.execute("""
            SELECT c.*, COUNT(p.id) as product_count
            FROM categories c
            LEFT JOIN products p ON c.id = p.category_id AND p.is_active = true
            GROUP BY c.id
            ORDER BY c.name
        """)
        
        categories = cur.fetchall()
        
        cur.close()
        conn.close()
        
        return jsonify(categories)
    except Exception as e:
        return jsonify({'error': str(e)}), 500