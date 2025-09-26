"""
Database Management Module for AI Diary
Handles all database operations including initialization, CRUD operations, and data validation.
"""

import sqlite3
import json
from datetime import datetime
from pathlib import Path
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DatabaseManager:
    """Manages SQLite database operations for the AI diary application"""
    
    def __init__(self, db_path="ai_diary.db"):
        """
        Initialize database manager with proper path handling
        
        Args:
            db_path (str): Path to the SQLite database file
        """
        # Ensure we have an absolute path
        self.db_path = Path(db_path).resolve()
        logger.info(f"Database path: {self.db_path}")
        
        # Create directory if it doesn't exist
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        
        self.init_database()
        self.verify_connection()
    
    def init_database(self):
        """Initialize the SQLite database with required tables"""
        try:
            with sqlite3.connect(str(self.db_path)) as conn:
                cursor = conn.cursor()
                
                # Enable foreign key support
                cursor.execute('PRAGMA foreign_keys = ON')
                
                # Create entries table with proper constraints
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS entries (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        date TEXT NOT NULL,
                        title TEXT,
                        content TEXT NOT NULL,
                        mood INTEGER CHECK(mood >= 1 AND mood <= 10),
                        tags TEXT,
                        word_count INTEGER DEFAULT 0,
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL,
                        UNIQUE(date)
                    )
                ''')
                
                # Create analysis table with foreign key constraint
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS analysis (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        entry_id INTEGER NOT NULL,
                        sentiment_label TEXT,
                        sentiment_score REAL CHECK(sentiment_score >= 0 AND sentiment_score <= 1),
                        sentiment_confidence REAL CHECK(sentiment_confidence >= 0 AND sentiment_confidence <= 1),
                        primary_emotion TEXT,
                        emotion_confidence REAL CHECK(emotion_confidence >= 0 AND emotion_confidence <= 1),
                        topics TEXT,
                        readability TEXT,
                        patterns TEXT,
                        suggestions TEXT,
                        embeddings TEXT,
                        analyzed_at TEXT NOT NULL,
                        FOREIGN KEY (entry_id) REFERENCES entries (id) ON DELETE CASCADE
                    )
                ''')
                
                # Create indexes for better performance
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_entries_date ON entries(date)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_entries_created_at ON entries(created_at)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_analysis_entry_id ON analysis(entry_id)')
                
                conn.commit()
                logger.info("Database initialized successfully")
                
        except sqlite3.Error as e:
            logger.error(f"Database initialization error: {e}")
            raise
    
    def verify_connection(self):
        """Verify database connection and log basic info"""
        try:
            with sqlite3.connect(str(self.db_path)) as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT COUNT(*) FROM entries')
                entry_count = cursor.fetchone()[0]
                cursor.execute('SELECT COUNT(*) FROM analysis')
                analysis_count = cursor.fetchone()[0]
                
                logger.info(f"Database connected. Entries: {entry_count}, Analyses: {analysis_count}")
                return True
        except sqlite3.Error as e:
            logger.error(f"Database connection error: {e}")
            return False
    
    def save_entry(self, date_str, title, content, mood, tags):
        """
        Save or update a diary entry
        
        Args:
            date_str (str): Date in YYYY-MM-DD format
            title (str): Entry title
            content (str): Entry content
            mood (int): Mood rating 1-10
            tags (list): List of tags
            
        Returns:
            int: Entry ID or None if failed
        """
        if not content or not content.strip():
            logger.warning("Cannot save empty entry")
            return None
        
        try:
            with sqlite3.connect(str(self.db_path)) as conn:
                cursor = conn.cursor()
                
                now = datetime.now().isoformat()
                word_count = len(content.split()) if content else 0
                tags_json = json.dumps(tags) if tags else json.dumps([])
                
                # Use INSERT OR REPLACE to handle duplicate dates
                cursor.execute('''
                    INSERT OR REPLACE INTO entries 
                    (date, title, content, mood, tags, word_count, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, 
                           COALESCE((SELECT created_at FROM entries WHERE date = ?), ?),
                           ?)
                ''', (date_str, title, content, mood, tags_json, word_count, 
                      date_str, now, now))
                
                entry_id = cursor.lastrowid
                
                # If this was an update (REPLACE), get the actual entry_id
                if cursor.rowcount == 0:  # No rows were inserted (shouldn't happen with OR REPLACE)
                    cursor.execute('SELECT id FROM entries WHERE date = ?', (date_str,))
                    result = cursor.fetchone()
                    entry_id = result[0] if result else None
                
                conn.commit()
                logger.info(f"Entry saved successfully: ID={entry_id}, Date={date_str}, Words={word_count}")
                return entry_id
                
        except sqlite3.Error as e:
            logger.error(f"Error saving entry: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error saving entry: {e}")
            return None
    
    def get_entries(self, limit=50, offset=0):
        """
        Retrieve diary entries with pagination
        
        Args:
            limit (int): Maximum number of entries to retrieve
            offset (int): Number of entries to skip
            
        Returns:
            list: List of entry tuples or empty list
        """
        try:
            with sqlite3.connect(str(self.db_path)) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT id, date, title, content, mood, tags, word_count, created_at, updated_at
                    FROM entries
                    ORDER BY date DESC, created_at DESC
                    LIMIT ? OFFSET ?
                ''', (limit, offset))
                
                entries = cursor.fetchall()
                logger.info(f"Retrieved {len(entries)} entries")
                return entries
                
        except sqlite3.Error as e:
            logger.error(f"Error retrieving entries: {e}")
            return []
    
    def get_entry_by_date(self, date_str):
        """
        Get entry for a specific date
        
        Args:
            date_str (str): Date in YYYY-MM-DD format
            
        Returns:
            tuple: Entry data or None if not found
        """
        try:
            with sqlite3.connect(str(self.db_path)) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT id, date, title, content, mood, tags, word_count, created_at, updated_at
                    FROM entries
                    WHERE date = ?
                ''', (date_str,))
                
                entry = cursor.fetchone()
                if entry:
                    logger.info(f"Found entry for date: {date_str}")
                return entry
                
        except sqlite3.Error as e:
            logger.error(f"Error retrieving entry for date {date_str}: {e}")
            return None
    
    def get_entry_by_id(self, entry_id):
        """
        Get entry by ID
        
        Args:
            entry_id (int): Entry ID
            
        Returns:
            tuple: Entry data or None if not found
        """
        try:
            with sqlite3.connect(str(self.db_path)) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT id, date, title, content, mood, tags, word_count, created_at, updated_at
                    FROM entries
                    WHERE id = ?
                ''', (entry_id,))
                
                return cursor.fetchone()
                
        except sqlite3.Error as e:
            logger.error(f"Error retrieving entry by ID {entry_id}: {e}")
            return None
    
    def delete_entry(self, entry_id):
        """
        Delete an entry and its analysis
        
        Args:
            entry_id (int): Entry ID to delete
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            with sqlite3.connect(str(self.db_path)) as conn:
                cursor = conn.cursor()
                
                # Check if entry exists
                cursor.execute('SELECT id FROM entries WHERE id = ?', (entry_id,))
                if not cursor.fetchone():
                    logger.warning(f"Entry {entry_id} not found for deletion")
                    return False
                
                # Delete analysis first (foreign key will handle this with CASCADE, but explicit is better)
                cursor.execute('DELETE FROM analysis WHERE entry_id = ?', (entry_id,))
                analysis_deleted = cursor.rowcount
                
                # Delete entry
                cursor.execute('DELETE FROM entries WHERE id = ?', (entry_id,))
                entry_deleted = cursor.rowcount
                
                conn.commit()
                
                if entry_deleted > 0:
                    logger.info(f"Deleted entry {entry_id} and {analysis_deleted} analysis records")
                    return True
                else:
                    logger.warning(f"No entry deleted for ID {entry_id}")
                    return False
                
        except sqlite3.Error as e:
            logger.error(f"Error deleting entry {entry_id}: {e}")
            return False
    
    def clear_all_entries(self):
        """
        Delete all entries and analysis data
        
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            with sqlite3.connect(str(self.db_path)) as conn:
                cursor = conn.cursor()
                
                cursor.execute('DELETE FROM analysis')
                analysis_count = cursor.rowcount
                
                cursor.execute('DELETE FROM entries')
                entry_count = cursor.rowcount
                
                conn.commit()
                
                logger.info(f"Cleared all data: {entry_count} entries, {analysis_count} analyses")
                return True
                
        except sqlite3.Error as e:
            logger.error(f"Error clearing all entries: {e}")
            return False
    
    def save_analysis(self, entry_id, analysis_data):
        """
        Save AI analysis results for an entry
        
        Args:
            entry_id (int): Entry ID
            analysis_data (dict): Analysis results
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            with sqlite3.connect(str(self.db_path)) as conn:
                cursor = conn.cursor()
                
                # Verify entry exists
                cursor.execute('SELECT id FROM entries WHERE id = ?', (entry_id,))
                if not cursor.fetchone():
                    logger.error(f"Cannot save analysis: Entry {entry_id} not found")
                    return False
                
                now = datetime.now().isoformat()
                sentiment = analysis_data.get('sentiment', {})
                emotions = analysis_data.get('emotions', {})
                
                # Delete existing analysis for this entry (keep only latest)
                cursor.execute('DELETE FROM analysis WHERE entry_id = ?', (entry_id,))
                
                cursor.execute('''
                    INSERT INTO analysis (
                        entry_id, sentiment_label, sentiment_score, sentiment_confidence,
                        primary_emotion, emotion_confidence, topics, readability, 
                        patterns, suggestions, embeddings, analyzed_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    entry_id,
                    sentiment.get('label', 'Unknown'),
                    sentiment.get('score', 0.0),
                    sentiment.get('confidence', 0.0),
                    emotions.get('primary', 'neutral'),
                    emotions.get('confidence', 0.0),
                    json.dumps(analysis_data.get('topics', [])),
                    analysis_data.get('readability', 'Unknown'),
                    json.dumps(analysis_data.get('patterns', {})),
                    json.dumps(analysis_data.get('suggestions', [])),
                    json.dumps(analysis_data.get('embeddings', [])),
                    now
                ))
                
                conn.commit()
                logger.info(f"Analysis saved for entry {entry_id}")
                return True
                
        except sqlite3.Error as e:
            logger.error(f"Error saving analysis for entry {entry_id}: {e}")
            return False
    
    def get_analysis(self, entry_id):
        """
        Get analysis data for an entry
        
        Args:
            entry_id (int): Entry ID
            
        Returns:
            tuple: Analysis data or None if not found
        """
        try:
            with sqlite3.connect(str(self.db_path)) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT sentiment_label, sentiment_score, sentiment_confidence,
                           primary_emotion, emotion_confidence, topics, readability,
                           patterns, suggestions, analyzed_at
                    FROM analysis
                    WHERE entry_id = ?
                    ORDER BY analyzed_at DESC
                    LIMIT 1
                ''', (entry_id,))
                
                return cursor.fetchone()
                
        except sqlite3.Error as e:
            logger.error(f"Error retrieving analysis for entry {entry_id}: {e}")
            return None
    
    def get_statistics(self):
        """
        Get database statistics
        
        Returns:
            dict: Statistics about entries and analyses
        """
        try:
            with sqlite3.connect(str(self.db_path)) as conn:
                cursor = conn.cursor()
                
                stats = {}
                
                # Entry statistics
                cursor.execute('SELECT COUNT(*), SUM(word_count), AVG(mood) FROM entries')
                result = cursor.fetchone()
                stats['total_entries'] = result[0] or 0
                stats['total_words'] = result[1] or 0
                stats['avg_mood'] = result[2] or 0
                
                # Analysis statistics
                cursor.execute('SELECT COUNT(*) FROM analysis')
                stats['total_analyses'] = cursor.fetchone()[0] or 0
                
                # Recent entries
                cursor.execute('SELECT COUNT(*) FROM entries WHERE date >= date("now", "-30 days")')
                stats['entries_last_30_days'] = cursor.fetchone()[0] or 0
                
                return stats
                
        except sqlite3.Error as e:
            logger.error(f"Error retrieving statistics: {e}")
            return {}
    
    def search_entries(self, query, limit=20):
        """
        Search entries by content, title, or tags
        
        Args:
            query (str): Search query
            limit (int): Maximum results to return
            
        Returns:
            list: Matching entries
        """
        if not query or not query.strip():
            return []
        
        try:
            with sqlite3.connect(str(self.db_path)) as conn:
                cursor = conn.cursor()
                
                search_term = f"%{query.strip()}%"
                
                cursor.execute('''
                    SELECT id, date, title, content, mood, tags, word_count, created_at
                    FROM entries
                    WHERE content LIKE ? OR title LIKE ? OR tags LIKE ?
                    ORDER BY date DESC
                    LIMIT ?
                ''', (search_term, search_term, search_term, limit))
                
                results = cursor.fetchall()
                logger.info(f"Search for '{query}' returned {len(results)} results")
                return results
                
        except sqlite3.Error as e:
            logger.error(f"Error searching entries: {e}")
            return []
    
    def close(self):
        """Close database connections (cleanup method)"""
        logger.info("Database manager closed")