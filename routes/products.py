from flask import Blueprint, request, jsonify
from db import get_db_connection

bp = Blueprint('products', __name__, url_prefix='/api/products')

# Get all products (with filters)
@bp.route('/', methods=['GET'])
def get_products():
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        query = """
            SELECT 
                p.*,
                json_build_object('id', b.id, 'name', b.name, 'slug', b.slug) as brand,
                json_build_object('id', c.id, 'name', c.name, 'slug', c.slug) as category
            FROM products p
            JOIN brands b ON p.brand_id = b.id
            JOIN categories c ON p.category_id = c.id
            WHERE p.is_active = true
            ORDER BY p.created_at DESC
        """
        
        cur.execute(query)
        products = cur.fetchall()
        
        cur.close()
        conn.close()
        
        return jsonify(products)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Get single product with variants
@bp.route('/<id>', methods=['GET'])
def get_product(id):
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        # Get product
        cur.execute("""
            SELECT 
                p.*,
                json_build_object('id', b.id, 'name', b.name, 'slug', b.slug) as brand,
                json_build_object('id', c.id, 'name', c.name, 'slug', c.slug) as category
            FROM products p
            JOIN brands b ON p.brand_id = b.id
            JOIN categories c ON p.category_id = c.id
            WHERE p.slug = %s OR p.id::text = %s
        """, (id, id))
        
        product = cur.fetchone()
        
        if not product:
            return jsonify({'error': 'Product not found'}), 404
        
        # Get variants
        cur.execute("""
            SELECT id, size, color, sku, stock
            FROM variants
            WHERE product_id = %s
            ORDER BY size, color
        """, (product['id'],))
        
        variants = cur.fetchall()
        product['variants'] = variants
        
        cur.close()
        conn.close()
        
        return jsonify(product)
    except Exception as e:
        return jsonify({'error': str(e)}), 500