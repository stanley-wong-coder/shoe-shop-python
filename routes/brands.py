from flask import Blueprint, jsonify
from db import get_db_connection

bp = Blueprint('brands', __name__, url_prefix='/api/brands')

@bp.route('/', methods=['GET'])
def get_brands():
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        cur.execute("""
            SELECT b.*, COUNT(p.id) as product_count
            FROM brands b
            LEFT JOIN products p ON b.id = p.brand_id AND p.is_active = true
            GROUP BY b.id
            ORDER BY b.name
        """)
        
        brands = cur.fetchall()
        
        cur.close()
        conn.close()
        
        return jsonify(brands)
    except Exception as e:
        return jsonify({'error': str(e)}), 500