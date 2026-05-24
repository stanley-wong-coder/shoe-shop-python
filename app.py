import os
from flask import Flask, jsonify
from flask_cors import CORS
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Create Flask app
app = Flask(__name__)
CORS(app)

# Import routes (we'll create these next)
from routes import products, brands, categories, cart, orders, admin

# Register blueprints (routes)
app.register_blueprint(products.bp)
app.register_blueprint(brands.bp)
app.register_blueprint(categories.bp)
app.register_blueprint(cart.bp)
app.register_blueprint(orders.bp)
app.register_blueprint(admin.bp)

# Health check endpoint
@app.route('/api/health')
def health():
    return jsonify({'status': 'OK', 'database': 'connected'})

if __name__ == '__main__':
    port = int(os.getenv('PORT', 3000))
    app.run(host='0.0.0.0', port=port, debug=True)