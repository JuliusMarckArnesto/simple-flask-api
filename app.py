from flask import Flask, jsonify, request, send_file, make_response
from flask_cors import CORS
import sqlite3
import os
from flasgger import Swagger
# http://localhost:5000/apidocs

# Init app
app = Flask(__name__)
CORS(app)
swagger = Swagger(app)
# App interface
@app.route('/admin', methods=['GET'])
def user_interface():
    return send_file('book_profile.html')  # Fixed: removed variable reference
    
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
    """
    Get All Books
    ---
    tags:
      - Books
    responses:
      200:
        description: A list of all books
        schema:
          type: array
          items:
            type: object
            properties:
              id:
                type: integer
              title:
                type: string
              author:
                type: string
              published:
                type: string
              first_sentence:
                type: string
    """
    conn = db_connection()
    cur = conn.cursor()
    all_books = cur.execute('SELECT * FROM books').fetchall()
    conn.close()
    return make_response(jsonify(all_books), 200)
    
# Authors name sort
@app.route('/authors', methods=['GET'])
def filter_authors():
    """
    Get All Books Sorted by Author
    ---
    tags:
      - Books
    summary: List all books ordered by author name
    description: Returns a list of books with their author, title, first sentence, and published year, sorted alphabetically by author.
    responses:
      200:
        description: A list of books sorted by author
        schema:
          type: array
          items:
            type: object
            properties:
              author:
                type: string
              title:
                type: string
              first_sentence:
                type: string
              published:
                type: string
      500:
        description: Internal server error
    """
    conn = db_connection()
    cur = conn.cursor()
    authors = cur.execute(
        'SELECT author, title, first_sentence, published FROM books ORDER BY author ASC'
    ).fetchall()
    conn.close()
    return make_response(jsonify(authors), 200)

    
# For query search with partial matching
@app.route('/books/find/', methods=['GET'])
def search_arg():
    """
    Search Books
    ---
    tags:
      - Books
    parameters:
      - name: title
        in: query
        type: string
        required: false
        description: Filter by book title (partial match)
      - name: author
        in: query
        type: string
        required: false
        description: Filter by author name (partial match)
      - name: published
        in: query
        type: string
        required: false
        description: Filter by exact published year or date
    responses:
      200:
        description: A list of books matching the filters
        schema:
          type: array
          items:
            type: object
            properties:
              id:
                type: integer
              title:
                type: string
              author:
                type: string
              published:
                type: string
              first_sentence:
                type: string
      400:
        description: Missing required filter parameters
      500:
        description: Internal server error
    """
    query_parameters = request.args
    
    title = query_parameters.get('title')
    author = query_parameters.get('author')
    published = query_parameters.get('published')
    
    if not(title or published or author):
        return jsonify({"error": "At least one filter parameter is required"}), 400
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
    """
    Add a New Book
    ---
    tags:
      - Books
    consumes:
      - application/json
    parameters:
      - in: body
        name: book
        schema:
          type: object
          required:
            - title
            - author
            - published
            - first_sentence
          properties:
            title:
              type: string
            author:
              type: string
            published:
              type: string
            first_sentence:
              type: string
    responses:
      201:
        description: Book added successfully
      400:
        description: Invalid input
    """
    # ... (same logic)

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
    """
    Delete a Book
    ---
    tags:
      - Books
    parameters:
      - name: id
        in: path
        type: integer
        required: true
        description: ID of the book to delete
    responses:
      200:
        description: Book deleted successfully
      404:
        description: Book not found
    """
    # ... (same logic)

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
    """
    Update a Book
    ---
    tags:
      - Books
    consumes:
      - application/json
    parameters:
      - name: id
        in: path
        type: integer
        required: true
        description: ID of the book to update
      - in: body
        name: body
        required: true
        description: Fields to update (at least one)
        schema:
          type: object
          properties:
            title:
              type: string
            author:
              type: string
            published:
              type: string
            first_sentence:
              type: string
    responses:
      200:
        description: Book updated successfully
        schema:
          type: object
          properties:
            message:
              type: string
            book:
              type: object
              properties:
                id:
                  type: integer
                title:
                  type: string
                author:
                  type: string
                published:
                  type: string
                first_sentence:
                  type: string
      400:
        description: Bad request (no valid fields or wrong content type)
      404:
        description: Book not found
      500:
        description: Internal server error
    """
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
    """
    Search Books with Multiple Filters
    ---
    tags:
      - Books
    summary: Search for books by title, author, published year, or a year range
    description: >
      Returns books that match one or more of the following filters:
      partial match on title and author, exact published year, or a range between year_from and year_to.
    parameters:
      - name: title
        in: query
        type: string
        required: false
        description: Partial match for book title
      - name: author
        in: query
        type: string
        required: false
        description: Partial match for author name
      - name: published
        in: query
        type: string
        required: false
        description: Exact published year
      - name: year_from
        in: query
        type: string
        required: false
        description: Start of published year range (inclusive)
      - name: year_to
        in: query
        type: string
        required: false
        description: End of published year range (inclusive)
    responses:
      200:
        description: A list of books that match the filter criteria
        schema:
          type: object
          properties:
            count:
              type: integer
              example: 2
            results:
              type: array
              items:
                type: object
                properties:
                  id:
                    type: integer
                  title:
                    type: string
                  author:
                    type: string
                  published:
                    type: string
                  first_sentence:
                    type: string
      400:
        description: No filter parameters were provided
      500:
        description: Internal server error
    """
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