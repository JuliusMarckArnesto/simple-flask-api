from flask import Flask, jsonify, request, send_file, make_response
from flask_cors import CORS
import sqlite3
import os

# Init app
app = Flask(__name__)
CORS(app)

# App interface
@app.route('/admin', methods=['GET'])
def admin_interface():
    return send_file('library.html')  # Fixed: removed variable reference
    
def dict_factory(cursor, row):
    d = {}
    for idx, col in enumerate(cursor.description):  # Fixed: typo in 'description'
        d[col[0]] = row[idx]
    return d

# Database connection
def db_connection():
    db_path = os.path.join('db', 'books.db')
    conn = sqlite3.connect(db_path)
    conn.row_factory = dict_factory
    return conn

# Get all books
@app.route('/books', methods=['GET'])
def get_all_books():
    conn = db_connection()
    cur = conn.cursor()
    all_books = cur.execute('SELECT * FROM books').fetchall()
    conn.close()
    return make_response(jsonify(all_books), 200)
    
# Authors name sort
@app.route('/authors', methods=['GET'])
def filter_authors():
    conn = db_connection()
    cur = conn.cursor()
    authors = cur.execute('SELECT author, title, first_sentence, published FROM books ORDER BY author ASC').fetchall()
    conn.close()  # Fixed: typo in 'conn.close()'
    return make_response(jsonify(authors), 200)
    
# For query search with partial matching
@app.route('/books/find/', methods=['GET'])
def search_arg():
    query_parameters = request.args  # Fixed: typo in 'request.args'
    
    title = query_parameters.get('title')
    author = query_parameters.get('author')
    published = query_parameters.get('published')
    
    # Fixed: check for actual variables instead of 'id'
    if not(title or published or author):
        return jsonify({"error": "At least one filter parameter is required"}), 400

    query = 'SELECT * FROM books WHERE'
    to_filter = []

    # Fixed: Use LIKE operator for partial matching and correct variable names
    if title:
        query += ' title LIKE ? AND'
        to_filter.append(f'%{title}%')  # Add wildcards for partial matching
    
    if published:
        query += ' published=? AND'
        to_filter.append(published)

    if author:
        query += ' author LIKE ? AND'  # Use LIKE for partial author matching
        to_filter.append(f'%{author}%')

    query = query[:-4] + ';'  # Remove last ' AND'

    try:
        conn = db_connection()  # Fixed: use correct function name
        cur = conn.cursor()
        results = cur.execute(query, to_filter).fetchall()
        conn.close()
        return jsonify(results)
    except Exception as e:
        return jsonify({"error": str(e)}), 500
        
# Insert book profile
@app.route('/books/add', methods=['POST'])
def add_book():
    # Check if request contains JSON
    if not request.is_json:
        return jsonify({"error": "Content-Type must be application/json"}), 400

    content = request.get_json()
    
    # Validate required fields
    required_fields = ['title', 'author', 'published', 'first_sentence']
    for field in required_fields:
        if not content.get(field):
            return jsonify({"error": f"Missing required field: {field}"}), 400

    title = content.get('title')
    author = content.get('author')
    published = content.get('published')
    first_sentence = content.get('first_sentence')

    try:
        conn = db_connection()  # Fixed: use correct function name
        cur = conn.cursor()
        
        # SECURE - Using parameterized query
        query = '''INSERT INTO books (title, author, published, first_sentence) 
                   VALUES (?, ?, ?, ?) '''
        
        cur.execute(query, (title, author, published, first_sentence))
        
        # Get the ID of the inserted record
        new_id = cur.lastrowid
        conn.commit()
        conn.close()
        
        return jsonify({
            "message": "Book added successfully",
            "id": new_id,
            "book": content
        }), 201
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# Fixed delete book endpoint
@app.route("/books/<int:id>", methods=["DELETE"])
def delete_book(id):
    try:
        conn = db_connection()
        cur = conn.cursor()
        
        # Check if book exists
        existing = cur.execute("SELECT id FROM books WHERE id = ?", (id,)).fetchone()
        if not existing:
            conn.close()
            return jsonify({"error": "Book not found"}), 404
        
        # Delete the book
        cur.execute("DELETE FROM books WHERE id = ?", (id,))
        conn.commit()
        rows_affected = cur.rowcount
        conn.close()
        
        return make_response(jsonify({
            "message": "Book deleted successfully", 
            "rows_affected": rows_affected
        }), 200)
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# Update book endpoint
@app.route("/books/<int:id>", methods=["PUT"])
def update_book(id):
    if not request.is_json:
        return jsonify({"error": "Content-Type must be application/json"}), 400

    content = request.get_json()
    
    try:
        conn = db_connection()
        cur = conn.cursor()
        
        # Check if book exists
        existing = cur.execute("SELECT * FROM books WHERE id = ?", (id,)).fetchone()
        if not existing:
            conn.close()
            return jsonify({"error": "Book not found"}), 404
        
        # Build update query dynamically
        update_fields = []
        values = []
        
        for field in ['title', 'author', 'published', 'first_sentence']:
            if field in content:
                update_fields.append(f"{field} = ?")
                values.append(content[field])
        
        if not update_fields:
            conn.close()
            return jsonify({"error": "No valid fields to update"}), 400
        
        values.append(id)  # Add id for WHERE clause
        query = f"UPDATE books SET {', '.join(update_fields)} WHERE id = ?"
        
        cur.execute(query, values)
        conn.commit()
        
        # Get updated record
        updated_book = cur.execute("SELECT * FROM books WHERE id = ?", (id,)).fetchone()
        conn.close()
        
        return jsonify({
            "message": "Book updated successfully",
            "book": updated_book
        }), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# Advanced search endpoint with multiple options
@app.route('/books/search', methods=['GET'])
def advanced_search():
    query_parameters = request.args
    
    title = query_parameters.get('title')
    author = query_parameters.get('author')
    published = query_parameters.get('published')
    year_from = query_parameters.get('year_from')
    year_to = query_parameters.get('year_to')
    
    if not any([title, author, published, year_from, year_to]):
        return jsonify({"error": "At least one search parameter is required"}), 400

    query = 'SELECT * FROM books WHERE 1=1'
    to_filter = []

    if title:
        query += ' AND title LIKE ?'
        to_filter.append(f'%{title}%')
    
    if author:
        query += ' AND author LIKE ?'
        to_filter.append(f'%{author}%')
        
    if published:
        query += ' AND published = ?'
        to_filter.append(published)
        
    if year_from:
        query += ' AND published >= ?'
        to_filter.append(year_from)
        
    if year_to:
        query += ' AND published <= ?'
        to_filter.append(year_to)

    query += ' ORDER BY title ASC;'

    try:
        conn = db_connection()
        cur = conn.cursor()
        results = cur.execute(query, to_filter).fetchall()
        conn.close()
        return jsonify({
            "results": results,
            "count": len(results)
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# Add this route to your Flask app for debugging
@app.route('/debug/routes', methods=['GET'])
def list_routes():
    routes = []
    for rule in app.url_map.iter_rules():
        routes.append({
            'endpoint': rule.endpoint,
            'methods': list(rule.methods),
            'url': str(rule)
        })
    return jsonify(routes)

# Error handlers
@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Resource not found"}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({"error": "Internal server error"}), 500
    

if __name__ == "__main__":  # Fixed: syntax error
    app.run(debug=False, threaded=True, port=5000)  # Fixed: typo in 'debug'