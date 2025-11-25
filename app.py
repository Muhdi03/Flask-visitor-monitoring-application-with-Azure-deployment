"""
Azure Visitor Monitor - Flask Application
==========================================
This Flask application tracks website visitors and provides real-time analytics.
It uses SQLite to store visitor data and provides a dashboard with statistics and charts.

Key Features:
- Automatic visitor tracking on every request
- Real-time statistics API
- SQLite database for data persistence
- Thread-safe database operations
- Health check endpoint for monitoring
"""

# Import required libraries
from flask import Flask, render_template, jsonify, request, Response  # Flask framework for web application
from datetime import datetime, timedelta  # For handling dates and time calculations
import json  # For JSON data handling
import os  # For environment variable access
from collections import defaultdict  # For default dictionary (imported but not actively used)
import sqlite3  # SQLite database for storing visitor data
import threading  # For thread-safe database access
import time  # For time operations (imported but not actively used)
import csv  # For CSV export functionality
from io import StringIO  # For creating in-memory string buffers

# Initialize Flask application instance
app = Flask(__name__)

# Database Configuration
# Path to SQLite database file where visitor data is stored
DB_PATH = 'visitors.db'

# Thread lock to ensure database operations are thread-safe
# This prevents race conditions when multiple requests try to write to the database simultaneously
lock = threading.Lock()

def init_db():
    """
    Initialize the database and create the visitors table if it doesn't exist.
    
    This function:
    1. Connects to the SQLite database (creates it if it doesn't exist)
    2. Creates a 'visitors' table with the following columns:
       - id: Auto-incrementing primary key
       - ip_address: The visitor's IP address
       - user_agent: Browser/client information
       - path: The URL path that was visited
       - timestamp: When the visit occurred (automatically set to current time)
    3. Commits changes and closes the connection
    
    This is called when the application starts to ensure the database schema is ready.
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS visitors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ip_address TEXT,
            user_agent TEXT,
            path TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

def log_visitor(ip_address, user_agent, path):
    """
    Log a visitor to the database with thread-safe operations.
    
    Args:
        ip_address (str): The visitor's IP address (from request.remote_addr)
        user_agent (str): The visitor's browser/client information
        path (str): The URL path that was accessed
    
    This function:
    1. Acquires a thread lock to ensure safe concurrent database access
    2. Inserts a new record into the visitors table
    3. Commits the transaction
    4. Closes the connection and releases the lock
    
    The lock ensures that multiple simultaneous requests don't corrupt the database.
    """
    with lock:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO visitors (ip_address, user_agent, path) VALUES (?, ?, ?)',
            (ip_address, user_agent, path)
        )
        conn.commit()
        conn.close()

def get_visitor_stats():
    """
    Retrieve comprehensive visitor statistics from the database.
    
    Returns:
        dict: A dictionary containing:
            - total_visitors: Total count of all visits
            - today_visitors: Count of visits today
            - week_visitors: Count of visits in the last 7 days
            - unique_visitors: Count of unique IP addresses
            - hourly_data: List of tuples (hour, count) for last 24 hours
            - daily_data: List of tuples (date, count) for last 7 days
            - top_pages: List of tuples (path, count) for top 5 most visited pages
    
    This function performs multiple SQL queries to gather different analytics:
    1. Total visits across all time
    2. Today's visits (filtered by current date)
    3. Weekly visits (last 7 days)
    4. Unique visitor count (distinct IP addresses)
    5. Hourly breakdown for traffic patterns
    6. Daily breakdown for trend analysis
    7. Most popular pages
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Query 1: Total visitors - count all records in the visitors table
    cursor.execute('SELECT COUNT(*) FROM visitors')
    total_visitors = cursor.fetchone()[0]
    
    # Query 2: Visitors today - filter by current date
    # Get today's date in 'YYYY-MM-DD' format for comparison
    today = datetime.now().strftime('%Y-%m-%d')
    cursor.execute('SELECT COUNT(*) FROM visitors WHERE DATE(timestamp) = ?', (today,))
    today_visitors = cursor.fetchone()[0]
    
    # Query 3: Visitors this week - count visitors from the last 7 days
    # Calculate the timestamp from 7 days ago
    week_ago = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d %H:%M:%S')
    cursor.execute('SELECT COUNT(*) FROM visitors WHERE timestamp >= ?', (week_ago,))
    week_visitors = cursor.fetchone()[0]
    
    # Query 4: Unique visitors - count distinct IP addresses to identify unique users
    cursor.execute('SELECT COUNT(DISTINCT ip_address) FROM visitors')
    unique_visitors = cursor.fetchone()[0]
    
    # Query 5: Hourly data for last 24 hours - used for hourly traffic chart
    # Groups visits by hour and counts them, useful for identifying peak hours
    cursor.execute('''
        SELECT strftime('%H', timestamp) as hour, COUNT(*) as count
        FROM visitors
        WHERE timestamp >= datetime('now', '-24 hours')
        GROUP BY hour
        ORDER BY hour
    ''')
    hourly_data = cursor.fetchall()
    
    # Query 6: Daily data for last 7 days - used for weekly trend chart
    # Groups visits by date and counts them, useful for tracking daily trends
    cursor.execute('''
        SELECT DATE(timestamp) as date, COUNT(*) as count
        FROM visitors
        WHERE timestamp >= datetime('now', '-7 days')
        GROUP BY date
        ORDER BY date
    ''')
    daily_data = cursor.fetchall()
    
    # Query 7: Top 5 most visited pages - helps identify popular content
    # Groups by path and sorts by visit count
    cursor.execute('''
        SELECT path, COUNT(*) as count
        FROM visitors
        GROUP BY path
        ORDER BY count DESC
        LIMIT 5
    ''')
    top_pages = cursor.fetchall()
    
    # Close database connection
    conn.close()
    
    # Return all statistics as a dictionary
    return {
        'total_visitors': total_visitors,
        'today_visitors': today_visitors,
        'week_visitors': week_visitors,
        'unique_visitors': unique_visitors,
        'hourly_data': hourly_data,
        'daily_data': daily_data,
        'top_pages': top_pages
    }

@app.before_request
def track_visitor():
    """
    Automatically track every visitor before processing each request.
    
    This function is a Flask hook that runs before every request is processed.
    It captures visitor information and logs it to the database.
    
    The function:
    1. Checks if the request is NOT to '/api/stats' (to avoid tracking API polling)
    2. Extracts the visitor's IP address from the request
    3. Extracts the User-Agent string (browser/client information)
    4. Gets the requested URL path
    5. Calls log_visitor() to store this information in the database
    
    By excluding '/api/stats', we prevent the dashboard's auto-refresh from
    inflating visitor counts artificially.
    """
    if request.path != '/api/stats':  # Don't track API calls
        ip_address = request.remote_addr
        user_agent = request.headers.get('User-Agent', 'Unknown')
        path = request.path
        log_visitor(ip_address, user_agent, path)

@app.route('/')
def index():
    """
    Render the main dashboard page.
    
    Returns:
        Rendered HTML template for the visitor analytics dashboard
    
    This is the home route that displays the Azure-themed monitoring dashboard
    with real-time charts and statistics.
    """
    return render_template('index.html')

@app.route('/api/stats')
def stats():
    """
    API endpoint that returns visitor statistics in JSON format.
    
    Returns:
        JSON response with visitor statistics or error message
        
    This endpoint:
    1. Calls get_visitor_stats() to fetch all analytics data
    2. Returns the data as JSON for the dashboard to consume
    3. Handles errors gracefully by returning error details with 500 status
    
    The dashboard's JavaScript polls this endpoint every 5 seconds to update
    statistics and charts in real-time.
    """
    try:
        stats = get_visitor_stats()
        return jsonify(stats)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/health')
def health():
    """
    Health check endpoint for monitoring and deployment systems.
    
    Returns:
        JSON response with health status and current timestamp
    
    This endpoint is used by:
    - Docker's HEALTHCHECK to verify the container is running properly
    - Azure App Service to monitor application health
    - Load balancers to determine if the instance should receive traffic
    
    A successful response (200 OK) indicates the application is healthy.
    """
    return jsonify({'status': 'healthy', 'timestamp': datetime.now().isoformat()})

@app.route('/test')
def test():
    """
    Render a test page for generating traffic.
    
    Returns:
        Rendered HTML template for the test page
    
    This page can be used to generate test visitor data by repeatedly
    accessing it, helping to verify that tracking and analytics are working.
    """
    return render_template('test.html')

@app.route('/export/csv')
def export_csv():
    """
    Export all visitor data as a CSV file.
    
    Returns:
        CSV file download with all visitor records
        
    This endpoint queries all visitor data from the database and formats it as CSV.
    The browser will prompt the user to download the file.
    
    CSV columns: ID, IP Address, User Agent, Path, Timestamp
    Useful for importing into Excel, Google Sheets, or data analysis tools.
    """
    # Query all visitor data from the database
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT id, ip_address, user_agent, path, timestamp FROM visitors ORDER BY timestamp DESC')
    visitors = cursor.fetchall()
    conn.close()
    
    # Create an in-memory string buffer to write CSV data
    output = StringIO()
    writer = csv.writer(output)
    
    # Write CSV header row
    writer.writerow(['ID', 'IP Address', 'User Agent', 'Path', 'Timestamp'])
    
    # Write all visitor records
    writer.writerows(visitors)
    
    # Get the CSV content as a string
    csv_content = output.getvalue()
    output.close()
    
    # Create a Response object with CSV content
    # Set headers to trigger browser download
    response = Response(
        csv_content,
        mimetype='text/csv',
        headers={
            'Content-Disposition': f'attachment; filename=visitors_export_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
        }
    )
    
    return response

@app.route('/export/json')
def export_json():
    """
    Export all visitor data as a JSON file.
    
    Returns:
        JSON file download with all visitor records
        
    This endpoint queries all visitor data from the database and formats it as JSON.
    Each record includes: id, ip_address, user_agent, path, and timestamp.
    
    Useful for:
    - API integrations
    - Data processing with Python/JavaScript
    - Backup purposes
    - Advanced analytics
    """
    # Query all visitor data from the database
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT id, ip_address, user_agent, path, timestamp FROM visitors ORDER BY timestamp DESC')
    visitors = cursor.fetchall()
    conn.close()
    
    # Convert query results to list of dictionaries for better JSON structure
    visitor_list = []
    for visitor in visitors:
        visitor_list.append({
            'id': visitor[0],
            'ip_address': visitor[1],
            'user_agent': visitor[2],
            'path': visitor[3],
            'timestamp': visitor[4]
        })
    
    # Create a Response object with JSON content
    # Set headers to trigger browser download
    response = Response(
        json.dumps(visitor_list, indent=2),
        mimetype='application/json',
        headers={
            'Content-Disposition': f'attachment; filename=visitors_export_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
        }
    )
    
    return response

@app.route('/export/filtered')
def export_filtered():
    """
    Export filtered visitor data based on query parameters.
    
    Query Parameters:
        format: 'csv' or 'json' (default: csv)
        start_date: Filter by start date (YYYY-MM-DD format)
        end_date: Filter by end date (YYYY-MM-DD format)
        path: Filter by specific path
        ip: Filter by specific IP address
        limit: Limit number of records (default: all)
    
    Returns:
        CSV or JSON file with filtered visitor data
        
    Examples:
        /export/filtered?format=csv&start_date=2025-01-01&end_date=2025-01-31
        /export/filtered?format=json&path=/&limit=100
        /export/filtered?format=csv&ip=192.168.1.1
    """
    # Get query parameters
    export_format = request.args.get('format', 'csv').lower()
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    path_filter = request.args.get('path')
    ip_filter = request.args.get('ip')
    limit = request.args.get('limit')
    
    # Build SQL query with filters
    query = 'SELECT id, ip_address, user_agent, path, timestamp FROM visitors WHERE 1=1'
    params = []
    
    if start_date:
        query += ' AND DATE(timestamp) >= ?'
        params.append(start_date)
    
    if end_date:
        query += ' AND DATE(timestamp) <= ?'
        params.append(end_date)
    
    if path_filter:
        query += ' AND path = ?'
        params.append(path_filter)
    
    if ip_filter:
        query += ' AND ip_address = ?'
        params.append(ip_filter)
    
    query += ' ORDER BY timestamp DESC'
    
    if limit:
        query += ' LIMIT ?'
        params.append(int(limit))
    
    # Execute query
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(query, params)
    visitors = cursor.fetchall()
    conn.close()
    
    # Generate filename with filters
    filename_parts = ['visitors']
    if start_date:
        filename_parts.append(f'from_{start_date}')
    if end_date:
        filename_parts.append(f'to_{end_date}')
    if path_filter:
        filename_parts.append(f'path_{path_filter.replace("/", "_")}')
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Export based on format
    if export_format == 'json':
        # JSON export
        visitor_list = []
        for visitor in visitors:
            visitor_list.append({
                'id': visitor[0],
                'ip_address': visitor[1],
                'user_agent': visitor[2],
                'path': visitor[3],
                'timestamp': visitor[4]
            })
        
        filename = '_'.join(filename_parts) + f'_{timestamp}.json'
        return Response(
            json.dumps(visitor_list, indent=2),
            mimetype='application/json',
            headers={'Content-Disposition': f'attachment; filename={filename}'}
        )
    else:
        # CSV export (default)
        output = StringIO()
        writer = csv.writer(output)
        writer.writerow(['ID', 'IP Address', 'User Agent', 'Path', 'Timestamp'])
        writer.writerows(visitors)
        csv_content = output.getvalue()
        output.close()
        
        filename = '_'.join(filename_parts) + f'_{timestamp}.csv'
        return Response(
            csv_content,
            mimetype='text/csv',
            headers={'Content-Disposition': f'attachment; filename={filename}'}
        )

if __name__ == '__main__':
    # Application entry point when running directly (not through gunicorn)
    
    # Initialize the database and create tables if they don't exist
    init_db()
    
    # Get the port from environment variable (for cloud deployments) or use 5000 as default
    port = int(os.environ.get('PORT', 5000))
    
    # Start the Flask development server
    # host='0.0.0.0' makes it accessible from outside the container/machine
    # debug=False for production safety (no auto-reload or debug info exposure)
    app.run(host='0.0.0.0', port=port, debug=False)
