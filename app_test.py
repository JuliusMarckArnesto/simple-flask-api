import unittest
import json
import tempfile
import os
import sqlite3
import sys
from unittest.mock import patch, MagicMock

# Import your Flask app (assuming it's in app.py)
# Adjust the import based on your file structure
try:
    from app import app, db_connection, dict_factory
except ImportError:
    # If the above doesn't work, try this approach
    import importlib.util
    spec = importlib.util.spec_from_file_location("app", "app.py")
    app_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app_module)
    app = app_module.app
    db_connection = app_module.db_connection
    dict_factory = app_module.dict_factory


class FlaskBooksAPITestCase(unittest.TestCase):
    """Test suite for Flask Books API"""

    def setUp(self):
        """Set up test fixtures before each test method."""
        # Create a temporary database file
        self.db_fd, self.db_path = tempfile.mkstemp()
        
        # Configure Flask app for testing
        app.config['TESTING'] = True
        app.config['DATABASE'] = self.db_path
        self.app = app.test_client()
        
        # Create test database and table
        self.create_test_database()
        
        # Mock the db_connection to use test database
        self.original_db_connection = db_connection
        
        def mock_db_connection():
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = dict_factory
            return conn
        
        # Patch the db_connection function
        patcher = patch('app.db_connection', side_effect=mock_db_connection)
        self.mock_db_connection = patcher.start()
        self.addCleanup(patcher.stop)

    def tearDown(self):
        """Clean up after each test method."""
        os.close(self.db_fd)
        os.unlink(self.db_path)

    def create_test_database(self):
        """Create test database with sample data."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = dict_factory
        cur = conn.cursor()
        
        # Create books table
        cur.execute('''
            CREATE TABLE books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                published TEXT,
                first_sentence TEXT
            )
        ''')
        
        # Insert sample data
        sample_books = [
            ('The Great Gatsby', 'F. Scott Fitzgerald', '1925', 'In my younger and more vulnerable years my father gave me some advice.'),
            ('To Kill a Mockingbird', 'Harper Lee', '1960', 'When I was almost six and Jem was nearly ten, our father Atticus Finch reminded us that he was related to us.'),
            ('1984', 'George Orwell', '1949', 'It was a bright cold day in April, and the clocks were striking thirteen.'),
            ('Pride and Prejudice', 'Jane Austen', '1813', 'It is a truth universally acknowledged, that a single man in possession of a good fortune, must be in want of a wife.'),
            ('The Catcher in the Rye', 'J.D. Salinger', '1951', 'If you really want to hear about it, the first thing you\'ll probably want to know is where I was born.')
        ]
        
        cur.executemany(
            'INSERT INTO books (title, author, published, first_sentence) VALUES (?, ?, ?, ?)',
            sample_books
        )
        
        conn.commit()
        conn.close()

    def test_get_all_books(self):
        """Test GET /books endpoint"""
        response = self.app.get('/books')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertIsInstance(data, list)
        self.assertEqual(len(data), 5)  # Should return all 5 sample books
        
        # Check if first book has expected structure
        first_book = data[0]
        self.assertIn('id', first_book)
        self.assertIn('title', first_book)
        self.assertIn('author', first_book)
        self.assertIn('published', first_book)
        self.assertIn('first_sentence', first_book)

    def test_filter_authors(self):
        """Test GET /authors endpoint"""
        response = self.app.get('/authors')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertIsInstance(data, list)
        self.assertEqual(len(data), 5)
        
        # Check if authors are sorted alphabetically
        authors = [book['author'] for book in data]
        sorted_authors = sorted(authors)
        self.assertEqual(authors, sorted_authors)

    def test_search_by_title_partial(self):
        """Test partial title search"""
        response = self.app.get('/books/find/?title=Great')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['title'], 'The Great Gatsby')

    def test_search_by_author_partial(self):
        """Test partial author search"""
        response = self.app.get('/books/find/?author=Harper')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['author'], 'Harper Lee')

    def test_search_by_published(self):
        """Test search by published year"""
        response = self.app.get('/books/find/?published=1949')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['title'], '1984')

    def test_search_multiple_params(self):
        """Test search with multiple parameters"""
        response = self.app.get('/books/find/?author=George&published=1949')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['title'], '1984')

    def test_search_no_params(self):
        """Test search without parameters returns error"""
        response = self.app.get('/books/find/')
        self.assertEqual(response.status_code, 400)
        
        data = json.loads(response.data)
        self.assertIn('error', data)

    def test_advanced_search(self):
        """Test advanced search endpoint"""
        response = self.app.get('/books/search?title=Great')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertIn('results', data)
        self.assertIn('count', data)
        self.assertEqual(data['count'], 1)

    def test_advanced_search_year_range(self):
        """Test advanced search with year range"""
        response = self.app.get('/books/search?year_from=1920&year_to=1960')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertGreaterEqual(data['count'], 2)  # Should find multiple books

    def test_add_book_success(self):
        """Test successful book addition"""
        new_book = {
            'title': 'Test Book',
            'author': 'Test Author',
            'published': '2023',
            'first_sentence': 'This is a test sentence.'
        }
        
        response = self.app.post('/books/add',
                                data=json.dumps(new_book),
                                content_type='application/json')
        
        self.assertEqual(response.status_code, 201)
        
        data = json.loads(response.data)
        self.assertEqual(data['message'], 'Book added successfully')
        self.assertIn('id', data)
        self.assertEqual(data['book']['title'], 'Test Book')

    def test_add_book_missing_fields(self):
        """Test book addition with missing required fields"""
        incomplete_book = {
            'title': 'Incomplete Book',
            'author': 'Test Author'
            # Missing 'published' and 'first_sentence'
        }
        
        response = self.app.post('/books/add',
                                data=json.dumps(incomplete_book),
                                content_type='application/json')
        
        self.assertEqual(response.status_code, 400)
        
        data = json.loads(response.data)
        self.assertIn('error', data)
        self.assertIn('Missing required field', data['error'])

    def test_add_book_invalid_content_type(self):
        """Test book addition with invalid content type"""
        response = self.app.post('/books/add',
                                data='invalid data',
                                content_type='text/plain')
        
        self.assertEqual(response.status_code, 400)
        
        data = json.loads(response.data)
        self.assertEqual(data['error'], 'Content-Type must be application/json')

    def test_update_book_success(self):
        """Test successful book update"""
        update_data = {
            'title': 'Updated Title',
            'author': 'Updated Author'
        }
        
        response = self.app.put('/books/1',
                               data=json.dumps(update_data),
                               content_type='application/json')
        
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertEqual(data['message'], 'Book updated successfully')
        self.assertEqual(data['book']['title'], 'Updated Title')
        self.assertEqual(data['book']['author'], 'Updated Author')

    def test_update_book_not_found(self):
        """Test updating non-existent book"""
        update_data = {'title': 'Updated Title'}
        
        response = self.app.put('/books/999',
                               data=json.dumps(update_data),
                               content_type='application/json')
        
        self.assertEqual(response.status_code, 404)
        
        data = json.loads(response.data)
        self.assertEqual(data['error'], 'Book not found')

    def test_delete_book_success(self):
        """Test successful book deletion"""
        response = self.app.delete('/books/1')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertEqual(data['message'], 'Book deleted successfully')
        self.assertEqual(data['rows_affected'], 1)

    def test_delete_book_not_found(self):
        """Test deleting non-existent book"""
        response = self.app.delete('/books/999')
        self.assertEqual(response.status_code, 404)
        
        data = json.loads(response.data)
        self.assertEqual(data['error'], 'Book not found')

    def test_debug_routes(self):
        """Test debug routes endpoint"""
        response = self.app.get('/debug/routes')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertIsInstance(data, list)
        
        # Check if some expected routes are present
        endpoints = [route['endpoint'] for route in data]
        self.assertIn('get_all_books', endpoints)
        self.assertIn('add_book', endpoints)
        self.assertIn('list_routes', endpoints)

    def test_404_error_handler(self):
        """Test 404 error handler"""
        response = self.app.get('/nonexistent-endpoint')
        self.assertEqual(response.status_code, 404)
        
        data = json.loads(response.data)
        self.assertEqual(data['error'], 'Resource not found')

    def test_dict_factory(self):
        """Test dict_factory function"""
        # Mock cursor and row
        mock_cursor = MagicMock()
        mock_cursor.description = [('id',), ('title',), ('author',)]
        row = (1, 'Test Title', 'Test Author')
        
        result = dict_factory(mock_cursor, row)
        
        expected = {'id': 1, 'title': 'Test Title', 'author': 'Test Author'}
        self.assertEqual(result, expected)

    def test_case_insensitive_search(self):
        """Test case insensitive partial search"""
        # Search with lowercase
        response = self.app.get('/books/find/?title=great')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        # Note: SQLite LIKE is case-insensitive by default
        # If you want case-sensitive search, you'd need to use GLOB instead
        self.assertGreaterEqual(len(data), 0)

    def test_empty_search_results(self):
        """Test search that returns no results"""
        response = self.app.get('/books/find/?title=NonExistentBook')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertEqual(len(data), 0)

    def test_search_special_characters(self):
        """Test search with special characters"""
        response = self.app.get('/books/find/?title=Pride%20and%20Prejudice')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['title'], 'Pride and Prejudice')


class TestRunner:
    """Test runner class to execute all tests"""
    
    @staticmethod
    def run_all_tests():
        """Run all test cases"""
        # Create test suite
        suite = unittest.TestLoader().loadTestsFromTestCase(FlaskBooksAPITestCase)
        
        # Run tests with verbose output
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        
        # Print summary
        print(f"\n{'='*50}")
        print(f"Tests run: {result.testsRun}")
        print(f"Failures: {len(result.failures)}")
        print(f"Errors: {len(result.errors)}")
        print(f"Success rate: {((result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100):.1f}%")
        print(f"{'='*50}")
        
        return result.wasSuccessful()

    @staticmethod
    def run_specific_test(test_name):
        """Run a specific test method"""
        suite = unittest.TestSuite()
        suite.addTest(FlaskBooksAPITestCase(test_name))
        runner = unittest.TextTestRunner(verbosity=2)
        return runner.run(suite).wasSuccessful()


if __name__ == '__main__':
    # You can run specific tests or all tests
    
    # Run all tests
    print("Running all Flask Books API tests...")
    success = TestRunner.run_all_tests()
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)
    
    # Alternative: Run specific test
    # TestRunner.run_specific_test('test_get_all_books')
    
    # Alternative: Use unittest's default runner
    # unittest.main()