"""
UI Components Module for AI Diary
Contains all GUI components including tabs, widgets, and styling.
"""

import json
from datetime import datetime, date
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTextEdit, 
                             QPushButton, QLabel, QSlider, QLineEdit, QListWidget,
                             QSplitter, QDateEdit, QProgressBar, QComboBox,
                             QMessageBox, QListWidgetItem, QFrame)
from PyQt6.QtCore import Qt, QDate, pyqtSignal
from PyQt6.QtGui import QFont, QTextCharFormat, QColor

import logging
logger = logging.getLogger(__name__)

class EntryTab(QWidget):
    """Main entry creation and editing tab"""
    
    # Signals
    entry_saved = pyqtSignal(int)  # entry_id
    analysis_requested = pyqtSignal(str, str)  # content, analysis_type
    
    def __init__(self, db_manager, ai_manager):
        super().__init__()
        self.db_manager = db_manager
        self.ai_manager = ai_manager
        self.current_entry_id = None
        self.ai_processor = None
        self.init_ui()
        
        # Connect signals
        self.connect_signals()
    
    def init_ui(self):
        """Initialize the user interface"""
        layout = QVBoxLayout()
        
        # Header section
        self.create_header_section(layout)
        
        # Mood section
        self.create_mood_section(layout)
        
        # Main text editor
        self.create_text_editor_section(layout)
        
        # Controls section
        self.create_controls_section(layout)
        
        # Buttons section
        self.create_buttons_section(layout)
        
        # Progress section
        self.create_progress_section(layout)
        
        # Analysis results section
        self.create_analysis_section(layout)
        
        self.setLayout(layout)
    
    def create_header_section(self, layout):
        """Create header with date and title inputs"""
        header_layout = QHBoxLayout()
        
        # Date picker
        header_layout.addWidget(QLabel("Date:"))
        self.date_edit = QDateEdit()
        self.date_edit.setDate(QDate.currentDate())
        self.date_edit.setCalendarPopup(True)
        header_layout.addWidget(self.date_edit)
        
        # Title input
        header_layout.addWidget(QLabel("Title:"))
        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText("Entry title (optional)")
        header_layout.addWidget(self.title_edit)
        
        layout.addLayout(header_layout)
    
    def create_mood_section(self, layout):
        """Create mood slider and status indicators"""
        mood_layout = QHBoxLayout()
        
        # Mood slider
        mood_layout.addWidget(QLabel("Mood:"))
        self.mood_slider = QSlider(Qt.Orientation.Horizontal)
        self.mood_slider.setRange(1, 10)
        self.mood_slider.setValue(5)
        self.mood_label = QLabel("5")
        self.mood_slider.valueChanged.connect(self.update_mood_label)
        
        mood_layout.addWidget(self.mood_slider)
        mood_layout.addWidget(self.mood_label)
        mood_layout.addWidget(QLabel("(1=Very Bad, 10=Excellent)"))
        
        # AI status
        cuda_status = "CUDA Ready" if self.ai_manager.device.type == 'cuda' else "CPU Mode"
        mood_layout.addStretch()
        self.status_label = QLabel(cuda_status)
        mood_layout.addWidget(self.status_label)
        
        layout.addLayout(mood_layout)
    
    def create_text_editor_section(self, layout):
        """Create main text editor"""
        # Text editor
        self.text_editor = QTextEdit()
        self.text_editor.setPlaceholderText(
            "Write about your day... The AI will analyze your emotions, topics, and provide insights!"
        )
        font = QFont("Arial", 12)
        self.text_editor.setFont(font)
        self.text_editor.textChanged.connect(self.update_word_count)
        layout.addWidget(self.text_editor)
        
        # Word count
        self.word_count_label = QLabel("Words: 0")
        layout.addWidget(self.word_count_label)
    
    def create_controls_section(self, layout):
        """Create tags and analysis controls"""
        controls_layout = QHBoxLayout()
        
        # Tags section
        tags_layout = QVBoxLayout()
        tags_layout.addWidget(QLabel("Tags:"))
        self.tags_edit = QLineEdit()
        self.tags_edit.setPlaceholderText("work, personal, health, goals")
        tags_layout.addWidget(self.tags_edit)
        
        # Analysis type selection
        analysis_layout = QVBoxLayout()
        analysis_layout.addWidget(QLabel("AI Analysis:"))
        self.analysis_type = QComboBox()
        self.analysis_type.addItems([
            "Comprehensive Analysis",
            "Quick Analysis", 
            "Mood Focus", 
            "Pattern Analysis",
            "Topic Focus"
        ])
        analysis_layout.addWidget(self.analysis_type)
        
        controls_layout.addLayout(tags_layout)
        controls_layout.addLayout(analysis_layout)
        layout.addLayout(controls_layout)
    
    def create_buttons_section(self, layout):
        """Create action buttons"""
        button_layout = QHBoxLayout()
        
        # Primary buttons
        self.save_btn = QPushButton("💾 Save Entry")
        self.analyze_btn = QPushButton("🧠 Analyze with AI")
        self.load_btn = QPushButton("📖 Load Today's Entry")
        self.clear_btn = QPushButton("🗑️ Clear")
        self.export_btn = QPushButton("📤 Export")
        
        # Connect button signals
        self.save_btn.clicked.connect(self.save_entry)
        self.analyze_btn.clicked.connect(self.analyze_entry)
        self.load_btn.clicked.connect(self.load_today_entry)
        self.clear_btn.clicked.connect(self.clear_form)
        self.export_btn.clicked.connect(self.export_entry)
        
        button_layout.addWidget(self.save_btn)
        button_layout.addWidget(self.analyze_btn)
        button_layout.addWidget(self.load_btn)
        button_layout.addWidget(self.clear_btn)
        button_layout.addWidget(self.export_btn)
        button_layout.addStretch()
        
        layout.addLayout(button_layout)
    
    def create_progress_section(self, layout):
        """Create progress indicators"""
        self.progress_label = QLabel()
        self.progress_label.setVisible(False)
        layout.addWidget(self.progress_label)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
    
    def create_analysis_section(self, layout):
        """Create analysis results display"""
        layout.addWidget(QLabel("🔍 AI Analysis Results:"))
        
        self.analysis_widget = QTextEdit()
        self.analysis_widget.setMaximumHeight(250)
        self.analysis_widget.setPlaceholderText(
            "AI analysis results will appear here with sentiment, emotions, topics, and personalized suggestions..."
        )
        self.analysis_widget.setReadOnly(True)
        layout.addWidget(self.analysis_widget)
    
    def connect_signals(self):
        """Connect internal signals"""
        pass  # Signals are connected in init methods
    
    def update_mood_label(self, value):
        """Update mood label when slider changes"""
        self.mood_label.setText(str(value))
    
    def update_word_count(self):
        """Update word count in real-time"""
        text = self.text_editor.toPlainText()
        word_count = len(text.split()) if text.strip() else 0
        self.word_count_label.setText(f"Words: {word_count}")
    
    def save_entry(self):
        """Save the current entry"""
        try:
            date_str = self.date_edit.date().toString("yyyy-MM-dd")
            title = self.title_edit.text().strip()
            content = self.text_editor.toPlainText().strip()
            mood = self.mood_slider.value()
            tags = [tag.strip() for tag in self.tags_edit.text().split(',') if tag.strip()]
            
            if not content:
                self.show_message("Please write something first!", "warning")
                return
            
            # Save to database
            entry_id = self.db_manager.save_entry(date_str, title, content, mood, tags)
            
            if entry_id:
                self.current_entry_id = entry_id
                word_count = len(content.split())
                message = f"✅ Entry saved successfully!\nID: {entry_id} | Words: {word_count} | Mood: {mood}/10"
                self.show_message(message, "success")
                self.entry_saved.emit(entry_id)
                logger.info(f"Entry saved: ID={entry_id}, Date={date_str}")
            else:
                self.show_message("❌ Failed to save entry. Please try again.", "error")
                
        except Exception as e:
            logger.error(f"Error saving entry: {e}")
            self.show_message(f"❌ Error saving entry: {str(e)}", "error")
    
    def analyze_entry(self):
        """Start AI analysis of the current entry"""
        content = self.text_editor.toPlainText().strip()
        
        if not content:
            self.show_message("Please write something first!", "warning")
            return
        
        if not self.ai_manager.is_available():
            self.show_message("⚠️ AI models not available. Using basic analysis.", "warning")
        
        # Show progress
        self.show_progress("Initializing analysis...", 0)
        self.analyze_btn.setEnabled(False)
        
        # Get analysis type
        analysis_type = self.analysis_type.currentText().lower()
        
        # Start AI processing
        from ai_processor import AdvancedAIProcessor
        
        # Get historical entries for pattern analysis
        historical_entries = self.db_manager.get_entries(10)
        
        self.ai_processor = AdvancedAIProcessor(
            content, 
            self.ai_manager, 
            analysis_type,
            historical_entries
        )
        
        # Connect signals
        self.ai_processor.analysis_complete.connect(self.display_analysis)
        self.ai_processor.progress_update.connect(self.update_progress)
        self.ai_processor.error_occurred.connect(self.handle_analysis_error)
        
        # Start processing
        self.ai_processor.start()
    
    def display_analysis(self, analysis):
        """Display comprehensive AI analysis results"""
        self.hide_progress()
        self.analyze_btn.setEnabled(True)
        
        # Save analysis if entry exists
        if self.current_entry_id:
            success = self.db_manager.save_analysis(self.current_entry_id, analysis)
            if not success:
                logger.warning("Failed to save analysis to database")
        
        # Format and display results
        formatted_result = self.format_analysis_result(analysis)
        self.analysis_widget.setText(formatted_result)
    
    def format_analysis_result(self, analysis):
        """Format analysis results for display"""
        sentiment = analysis.get('sentiment', {})
        emotions = analysis.get('emotions', {})
        stats = analysis.get('word_stats', {})
        patterns = analysis.get('patterns', {})
        suggestions = analysis.get('suggestions', [])
        topics = analysis.get('topics', [])
        
        # Build formatted result
        result = []
        
        # Header
        result.append("🎯 ANALYSIS SUMMARY")
        result.append("=" * 50)
        
        # Sentiment and emotion
        sentiment_display = sentiment.get('label', 'Unknown')
        sentiment_confidence = sentiment.get('confidence', 0)
        emotion_display = emotions.get('primary', 'neutral').title()
        emotion_confidence = emotions.get('confidence', 0)
        
        result.append(f"😊 Sentiment: {sentiment_display} ({sentiment_confidence:.1%} confidence)")
        result.append(f"💭 Primary Emotion: {emotion_display} ({emotion_confidence:.1%})")
        result.append("")
        
        # Writing statistics
        result.append("📊 WRITING STATISTICS")
        result.append(f"• Words: {stats.get('word_count', 0)}")
        result.append(f"• Sentences: {stats.get('sentence_count', 0)}")
        result.append(f"• Paragraphs: {stats.get('paragraph_count', 0)}")
        result.append(f"• Average words per sentence: {stats.get('avg_words_per_sentence', 0):.1f}")
        result.append(f"• Readability: {analysis.get('readability', 'Unknown')}")
        result.append("")
        
        # Topics
        if topics:
            result.append("🏷️ KEY TOPICS")
            result.append(f"• {', '.join(topics[:6])}")
            result.append("")
        
        # Patterns
        result.append("🔍 PATTERNS DETECTED")
        activities = patterns.get('activities', [])
        emotions_mentioned = patterns.get('emotions_mentioned', [])
        time_refs = patterns.get('time_references', [])
        
        if activities:
            result.append(f"• Activities: {', '.join(activities)}")
        if emotions_mentioned:
            result.append(f"• Emotions mentioned: {', '.join(emotions_mentioned)}")
        if time_refs:
            result.append(f"• Time references: {', '.join(time_refs)}")
        
        if not activities and not emotions_mentioned and not time_refs:
            result.append("• No specific patterns detected")
        result.append("")
        
        # Suggestions
        if suggestions:
            result.append("💡 AI SUGGESTIONS")
            for i, suggestion in enumerate(suggestions, 1):
                result.append(f"{i}. {suggestion}")
            result.append("")
        
        # Footer
        processing_type = "GPU-accelerated" if self.ai_manager.device.type == 'cuda' else "CPU-based"
        result.append(f"⚡ Processing: {processing_type}")
        result.append(f"🕒 Generated: {datetime.now().strftime('%H:%M:%S')}")
        
        return "\n".join(result)
    
    def load_today_entry(self):
        """Load today's entry if it exists"""
        try:
            today = date.today().strftime("%Y-%m-%d")
            entry = self.db_manager.get_entry_by_date(today)
            
            if entry:
                entry_id, date_str, title, content, mood, tags, word_count, created_at, updated_at = entry
                
                self.current_entry_id = entry_id
                self.title_edit.setText(title or "")
                self.text_editor.setText(content)
                self.mood_slider.setValue(mood or 5)
                
                if tags:
                    try:
                        tag_list = json.loads(tags)
                        self.tags_edit.setText(", ".join(tag_list))
                    except:
                        self.tags_edit.setText("")
                
                message = f"📖 Loaded today's entry\nWords: {word_count} | Created: {created_at}"
                self.show_message(message, "success")
                
            else:
                self.show_message("📝 No entry found for today. Ready for new entry!", "info")
                
        except Exception as e:
            logger.error(f"Error loading today's entry: {e}")
            self.show_message(f"❌ Error loading entry: {str(e)}", "error")
    
    def clear_form(self):
        """Clear the form"""
        reply = QMessageBox.question(
            self,
            "Clear Form",
            "Are you sure you want to clear all fields?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.title_edit.clear()
            self.text_editor.clear()
            self.tags_edit.clear()
            self.mood_slider.setValue(5)
            self.analysis_widget.clear()
            self.current_entry_id = None
            self.date_edit.setDate(QDate.currentDate())
    
    def export_entry(self):
        """Export current entry"""
        content = self.text_editor.toPlainText()
        if content.strip():
            self.show_message("📤 Export feature coming soon! Entry ready for export.", "info")
        else:
            self.show_message("❌ Nothing to export - write something first!", "warning")
    
    def show_progress(self, message, value):
        """Show progress indicator"""
        self.progress_label.setText(message)
        self.progress_bar.setValue(value)
        self.progress_label.setVisible(True)
        self.progress_bar.setVisible(True)
    
    def update_progress(self, message, value):
        """Update progress indicator"""
        self.progress_label.setText(message)
        self.progress_bar.setValue(value)
    
    def hide_progress(self):
        """Hide progress indicator"""
        self.progress_label.setVisible(False)
        self.progress_bar.setVisible(False)
    
    def handle_analysis_error(self, error_message):
        """Handle analysis errors"""
        self.hide_progress()
        self.analyze_btn.setEnabled(True)
        self.show_message(f"❌ Analysis error: {error_message}", "error")
    
    def show_message(self, message, msg_type="info"):
        """Show message in analysis widget"""
        colors = {
            "info": "#3498db",
            "success": "#2ecc71", 
            "warning": "#f39c12",
            "error": "#e74c3c"
        }
        
        color = colors.get(msg_type, colors["info"])
        formatted_message = f'<span style="color: {color};">{message}</span>'
        self.analysis_widget.setText(formatted_message)

class HistoryTab(QWidget):
    """Tab for viewing and managing entry history"""
    
    # Signals
    entry_deleted = pyqtSignal(int)  # entry_id
    entries_cleared = pyqtSignal()
    
    def __init__(self, db_manager):
        super().__init__()
        self.db_manager = db_manager
        self.entries_data = []
        self.filtered_entries = []
        self.current_entry_id = None
        self.init_ui()
        self.load_entries()
    
    def init_ui(self):
        """Initialize the user interface"""
        layout = QHBoxLayout()
        
        # Left panel - entry list
        left_panel = self.create_left_panel()
        
        # Right panel - entry display
        right_panel = self.create_right_panel()
        
        # Create splitter
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setSizes([400, 700])
        
        layout.addWidget(splitter)
        self.setLayout(layout)
    
    def create_left_panel(self):
        """Create left panel with entry list and controls"""
        left_widget = QWidget()
        layout = QVBoxLayout()
        
        # Search and filter controls
        controls_layout = QHBoxLayout()
        
        # Action buttons
        self.delete_btn = QPushButton("🗑️ Delete")
        self.delete_btn.clicked.connect(self.delete_selected_entry)
        self.clear_all_btn = QPushButton("🗑️ Clear All")
        self.clear_all_btn.clicked.connect(self.clear_all_entries)
        
        controls_layout.addWidget(self.delete_btn)
        controls_layout.addWidget(self.clear_all_btn)
        
        # Search box
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("🔍 Search entries...")
        self.search_edit.textChanged.connect(self.filter_entries)
        
        # Mood filter
        self.mood_filter = QComboBox()
        self.mood_filter.addItems(["All Moods", "😢 1-3", "😐 4-6", "😊 7-10"])
        self.mood_filter.currentTextChanged.connect(self.filter_entries)
        
        controls_layout.addWidget(self.search_edit)
        controls_layout.addWidget(self.mood_filter)
        
        layout.addLayout(controls_layout)
        
        # Entry list
        self.entry_list = QListWidget()
        self.entry_list.itemClicked.connect(self.load_selected_entry)
        layout.addWidget(self.entry_list)
        
        # Statistics
        self.stats_label = QLabel()
        layout.addWidget(self.stats_label)
        
        left_widget.setLayout(layout)
        return left_widget
    
    def create_right_panel(self):
        """Create right panel with entry display"""
        right_widget = QWidget()
        layout = QVBoxLayout()
        
        # Entry display
        self.entry_display = QTextEdit()
        self.entry_display.setReadOnly(True)
        self.entry_display.setPlaceholderText("Select an entry from the list to view its contents...")
        layout.addWidget(self.entry_display)
        
        # Analysis display
        layout.addWidget(QLabel("🧠 Historical Analysis:"))
        self.historical_analysis = QTextEdit()
        self.historical_analysis.setMaximumHeight(200)
        self.historical_analysis.setReadOnly(True)
        self.historical_analysis.setPlaceholderText("Analysis data will appear here when available...")
        layout.addWidget(self.historical_analysis)
        
        right_widget.setLayout(layout)
        return right_widget
    
    def load_entries(self):
        """Load entries from database"""
        try:
            self.entries_data = self.db_manager.get_entries(100)  # Load last 100 entries
            self.filtered_entries = self.entries_data.copy()
            self.display_entries(self.filtered_entries)
            self.update_statistics()
            logger.info(f"Loaded {len(self.entries_data)} entries")
        except Exception as e:
            logger.error(f"Error loading entries: {e}")
    
    def display_entries(self, entries):
        """Display entries in the list widget"""
        self.entry_list.clear()
        
        for entry in entries:
            entry_id, date_str, title, content, mood, tags, word_count, created_at, updated_at = entry
            
            # Create display text
            display_title = title if title else content[:40] + "..." if len(content) > 40 else content
            mood_emoji = self.get_mood_emoji(mood)
            
            # Format tags
            tag_display = ""
            if tags and tags != 'null':
                try:
                    tag_list = json.loads(tags)
                    if tag_list:
                        tag_display = f" [{','.join(tag_list[:2])}]"
                except:
                    pass
            
            list_item = f"{date_str} {mood_emoji} [{word_count}w] - {display_title}{tag_display}"
            item = QListWidgetItem(list_item)
            item.setData(Qt.ItemDataRole.UserRole, entry_id)
            self.entry_list.addItem(item)
    
    def get_mood_emoji(self, mood):
        """Get emoji representation for mood"""
        if mood is None:
            return "❓"
        elif mood <= 3:
            return "😢"
        elif mood <= 6:
            return "😐"
        else:
            return "😊"
    
    def filter_entries(self):
        """Filter entries based on search and mood criteria"""
        search_text = self.search_edit.text().lower()
        mood_filter = self.mood_filter.currentText()
        
        filtered = []
        
        for entry in self.entries_data:
            entry_id, date_str, title, content, mood, tags, word_count, created_at, updated_at = entry
            
            # Search filter
            search_match = True
            if search_text:
                search_content = f"{title or ''} {content} {tags or ''}".lower()
                search_match = search_text in search_content
            
            # Mood filter
            mood_match = True
            if mood_filter != "All Moods" and mood:
                if mood_filter == "😢 1-3" and not (1 <= mood <= 3):
                    mood_match = False
                elif mood_filter == "😐 4-6" and not (4 <= mood <= 6):
                    mood_match = False
                elif mood_filter == "😊 7-10" and not (7 <= mood <= 10):
                    mood_match = False
            
            if search_match and mood_match:
                filtered.append(entry)
        
        self.filtered_entries = filtered
        self.display_entries(filtered)
        self.update_statistics()
    
    def load_selected_entry(self, item):
        """Load and display selected entry with analysis"""
        entry_id = item.data(Qt.ItemDataRole.UserRole)
        self.current_entry_id = entry_id
        
        # Find the entry in our data
        selected_entry = None
        for entry in self.entries_data:
            if entry[0] == entry_id:
                selected_entry = entry
                break
        
        if not selected_entry:
            return
        
        entry_id, date_str, title, content, mood, tags, word_count, created_at, updated_at = selected_entry
        
        # Format entry display
        self.display_entry_details(selected_entry)
        
        # Load analysis if available
        self.load_analysis(entry_id)
    
    def display_entry_details(self, entry):
        """Display entry details in the right panel"""
        entry_id, date_str, title, content, mood, tags, word_count, created_at, updated_at = entry
        
        # Format tags for display
        tags_display = "None"
        if tags and tags != 'null':
            try:
                tag_list = json.loads(tags)
                if tag_list:
                    tags_display = ', '.join(tag_list)
            except:
                pass
        
        # Create formatted display
        display_text = f"""Date: {date_str}
Title: {title or 'Untitled'}
Mood: {mood}/10 {self.get_mood_emoji(mood)}
Words: {word_count}
Tags: {tags_display}
Created: {created_at}
Updated: {updated_at}

Content:
{'-' * 50}
{content}
        """
        
        self.entry_display.setText(display_text.strip())
    
    def load_analysis(self, entry_id):
        """Load historical analysis for the entry"""
        try:
            analysis = self.db_manager.get_analysis(entry_id)
            
            if analysis:
                (sentiment_label, sentiment_score, sentiment_confidence,
                 primary_emotion, emotion_confidence, topics, readability,
                 patterns, suggestions, analyzed_at) = analysis
                
                # Parse JSON fields safely
                topics_list = []
                suggestions_list = []
                
                try:
                    topics_list = json.loads(topics) if topics else []
                    suggestions_list = json.loads(suggestions) if suggestions else []
                except json.JSONDecodeError:
                    pass
                
                analysis_text = f"""AI Analysis Results:
Sentiment: {sentiment_label} ({sentiment_confidence:.1%} confidence)
Primary Emotion: {primary_emotion.title()} ({emotion_confidence:.1%})
Readability: {readability}
Topics: {', '.join(topics_list[:3]) if topics_list else 'None'}

AI Suggestions:
{chr(10).join(f"• {suggestion}" for suggestion in suggestions_list[:3])}

Analyzed: {analyzed_at}
                """
                
                self.historical_analysis.setText(analysis_text.strip())
                
            else:
                self.historical_analysis.setText("No AI analysis available for this entry")
                
        except Exception as e:
            logger.error(f"Error loading analysis for entry {entry_id}: {e}")
            self.historical_analysis.setText(f"Error loading analysis: {str(e)}")
    
    def delete_selected_entry(self):
        """Delete the currently selected entry"""
        current_item = self.entry_list.currentItem()
        if not current_item:
            QMessageBox.warning(self, "Warning", "Please select an entry to delete.")
            return
        
        entry_id = current_item.data(Qt.ItemDataRole.UserRole)
        if not entry_id:
            QMessageBox.warning(self, "Warning", "Could not identify entry to delete.")
            return
        
        # Confirm deletion
        reply = QMessageBox.question(
            self, 
            "Confirm Deletion", 
            "Are you sure you want to delete this entry? This action cannot be undone.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            success = self.db_manager.delete_entry(entry_id)
            if success:
                self.load_entries()  # Refresh the list
                self.entry_display.setText("Entry deleted successfully.")
                self.historical_analysis.setText("")
                self.entry_deleted.emit(entry_id)
                QMessageBox.information(self, "Success", "Entry deleted successfully.")
            else:
                QMessageBox.critical(self, "Error", "Failed to delete entry.")
    
    def clear_all_entries(self):
        """Clear all entries with confirmation"""
        if not self.entries_data:
            QMessageBox.information(self, "Info", "No entries to clear.")
            return
        
        reply = QMessageBox.question(
            self,
            "Confirm Clear All",
            "Are you sure you want to delete ALL entries? This action cannot be undone!",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            # Double confirmation for this destructive action
            final_reply = QMessageBox.question(
                self,
                "Final Confirmation", 
                f"This will permanently delete ALL {len(self.entries_data)} diary entries and analysis data. Are you absolutely sure?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            
            if final_reply == QMessageBox.StandardButton.Yes:
                success = self.db_manager.clear_all_entries()
                if success:
                    self.load_entries()  # Refresh the list
                    self.entry_display.setText("All entries have been cleared.")
                    self.historical_analysis.setText("")
                    self.entries_cleared.emit()
                    QMessageBox.information(self, "Success", "All entries cleared successfully.")
                else:
                    QMessageBox.critical(self, "Error", "Failed to clear entries.")
    
    def update_statistics(self):
        """Update statistics display"""
        total = len(self.entries_data)
        filtered = len(self.filtered_entries)
        
        if total == 0:
            self.stats_label.setText("No entries found")
        elif filtered == total:
            self.stats_label.setText(f"Total entries: {total}")
        else:
            self.stats_label.setText(f"Showing {filtered} of {total} entries")
    
    def refresh_entries(self):
        """Refresh entries from database"""
        self.load_entries()

class InsightsTab(QWidget):
    """Tab for displaying AI-powered insights and trends"""
    
    def __init__(self, db_manager, ai_manager):
        super().__init__()
        self.db_manager = db_manager
        self.ai_manager = ai_manager
        self.init_ui()
    
    def init_ui(self):
        """Initialize the user interface"""
        layout = QVBoxLayout()
        
        # Header with controls
        header_layout = QHBoxLayout()
        header_layout.addWidget(QLabel("AI-Powered Insights & Trends"))
        
        self.refresh_btn = QPushButton("🔄 Refresh Insights")
        self.refresh_btn.clicked.connect(self.generate_insights)
        header_layout.addWidget(self.refresh_btn)
        
        # Time period filter
        self.time_filter = QComboBox()
        self.time_filter.addItems(["Last 30 days", "Last 7 days", "All time", "Last 90 days"])
        header_layout.addWidget(self.time_filter)
        
        header_layout.addStretch()
        layout.addLayout(header_layout)
        
        # Insights display area
        self.insights_display = QTextEdit()
        self.insights_display.setReadOnly(True)
        self.insights_display.setPlaceholderText(
            "Click 'Refresh Insights' to generate AI-powered analysis of your journal patterns..."
        )
        layout.addWidget(self.insights_display)
        
        # Progress bar
        self.insights_progress = QProgressBar()
        self.insights_progress.setVisible(False)
        layout.addWidget(self.insights_progress)
        
        self.setLayout(layout)
    
    def generate_insights(self):
        """Generate comprehensive insights from entries"""
        self.refresh_btn.setEnabled(False)
        self.insights_progress.setVisible(True)
        self.insights_progress.setValue(0)
        
        try:
            # Get entries based on time filter
            entries = self.get_filtered_entries()
            
            if not entries:
                self.insights_display.setText("No entries found for the selected time period. Start writing to see insights!")
                self.refresh_btn.setEnabled(True)
                self.insights_progress.setVisible(False)
                return
            
            self.insights_progress.setValue(25)
            
            # Calculate statistics
            stats = self.calculate_statistics(entries)
            self.insights_progress.setValue(50)
            
            # Analyze trends
            trends = self.analyze_trends(entries)
            self.insights_progress.setValue(75)
            
            # Generate recommendations
            recommendations = self.generate_recommendations(stats, trends)
            self.insights_progress.setValue(100)
            
            # Display results
            insights_text = self.format_insights(stats, trends, recommendations)
            self.insights_display.setText(insights_text)
            
        except Exception as e:
            logger.error(f"Error generating insights: {e}")
            self.insights_display.setText(f"Error generating insights: {str(e)}")
        finally:
            self.refresh_btn.setEnabled(True)
            self.insights_progress.setVisible(False)
    
    def get_filtered_entries(self):
        """Get entries based on time filter"""
        time_filter = self.time_filter.currentText()
        
        if time_filter == "All time":
            return self.db_manager.get_entries(1000)  # Get many entries
        else:
            # For now, just return recent entries
            return self.db_manager.get_entries(100)
    
    def calculate_statistics(self, entries):
        """Calculate basic statistics from entries"""
        total_entries = len(entries)
        total_words = sum(entry[6] for entry in entries if entry[6])
        avg_words = total_words / total_entries if total_entries > 0 else 0
        
        # Mood analysis
        moods = [entry[4] for entry in entries if entry[4]]
        avg_mood = sum(moods) / len(moods) if moods else 0
        
        # Tag analysis
        all_tags = []
        for entry in entries:
            if entry[5] and entry[5] != 'null':
                try:
                    tags = json.loads(entry[5])
                    all_tags.extend(tags)
                except:
                    pass
        
        # Count tag frequency
        tag_counts = {}
        for tag in all_tags:
            tag_counts[tag] = tag_counts.get(tag, 0) + 1
        
        top_tags = sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        
        # Writing patterns
        word_counts = [entry[6] for entry in entries if entry[6]]
        min_words = min(word_counts) if word_counts else 0
        max_words = max(word_counts) if word_counts else 0
        
        return {
            'total_entries': total_entries,
            'total_words': total_words,
            'avg_words': avg_words,
            'avg_mood': avg_mood,
            'top_tags': top_tags,
            'min_words': min_words,
            'max_words': max_words,
            'mood_distribution': self.analyze_mood_distribution(moods)
        }
    
    def analyze_mood_distribution(self, moods):
        """Analyze mood distribution"""
        if not moods:
            return {'low': 0, 'medium': 0, 'high': 0}
        
        low = sum(1 for mood in moods if mood <= 3)
        medium = sum(1 for mood in moods if 4 <= mood <= 6)
        high = sum(1 for mood in moods if mood >= 7)
        
        total = len(moods)
        return {
            'low': (low / total) * 100,
            'medium': (medium / total) * 100,
            'high': (high / total) * 100
        }
    
    def analyze_trends(self, entries):
        """Analyze trends in the data"""
        if len(entries) < 10:
            return {'mood_trend': 'insufficient_data'}
        
        # Simple trend analysis - compare first and last half
        mid_point = len(entries) // 2
        recent_entries = entries[:mid_point]
        older_entries = entries[mid_point:]
        
        recent_moods = [entry[4] for entry in recent_entries if entry[4]]
        older_moods = [entry[4] for entry in older_entries if entry[4]]
        
        recent_avg = sum(recent_moods) / len(recent_moods) if recent_moods else 0
        older_avg = sum(older_moods) / len(older_moods) if older_moods else 0
        
        if recent_avg > older_avg + 0.5:
            mood_trend = 'improving'
        elif recent_avg < older_avg - 0.5:
            mood_trend = 'declining'
        else:
            mood_trend = 'stable'
        
        return {
            'mood_trend': mood_trend,
            'recent_avg': recent_avg,
            'older_avg': older_avg
        }
    
    def generate_recommendations(self, stats, trends):
        """Generate personalized recommendations"""
        recommendations = []
        
        # Writing consistency
        if stats['total_entries'] > 50:
            recommendations.append("Great consistency! Keep up the regular journaling habit.")
        elif stats['total_entries'] > 20:
            recommendations.append("Good progress! Try to write a bit more regularly.")
        else:
            recommendations.append("Consider writing more frequently to build better insights.")
        
        # Writing depth
        if stats['avg_words'] > 150:
            recommendations.append("Excellent detail in your entries! You capture experiences well.")
        elif stats['avg_words'] > 75:
            recommendations.append("Good depth in your writing. Consider adding more emotional reflection.")
        else:
            recommendations.append("Try writing more detailed entries to capture richer experiences.")
        
        # Mood trends
        mood_trend = trends.get('mood_trend', 'unknown')
        if mood_trend == 'improving':
            recommendations.append("Your mood trend is positive! Keep doing what's working.")
        elif mood_trend == 'declining':
            recommendations.append("Consider focusing on gratitude and positive aspects in entries.")
        else:
            recommendations.append("Your mood appears stable - great emotional consistency!")
        
        # Tag usage
        if stats['top_tags']:
            recommendations.append("Good use of tags for organization! This helps track patterns.")
        else:
            recommendations.append("Consider using tags to categorize and track themes.")
        
        return recommendations
    
    def format_insights(self, stats, trends, recommendations):
        """Format insights for display"""
        lines = []
        
        # Header
        lines.append("YOUR JOURNALING INSIGHTS")
        lines.append("=" * 50)
        lines.append("")
        
        # Writing Statistics
        lines.append("WRITING STATISTICS")
        lines.append(f"• Total Entries: {stats['total_entries']}")
        lines.append(f"• Total Words Written: {stats['total_words']:,}")
        lines.append(f"• Average Words per Entry: {stats['avg_words']:.0f}")
        lines.append(f"• Shortest Entry: {stats['min_words']} words")
        lines.append(f"• Longest Entry: {stats['max_words']} words")
        lines.append("")
        
        # Mood Analysis
        lines.append("MOOD ANALYSIS")
        lines.append(f"• Overall Average Mood: {stats['avg_mood']:.1f}/10")
        
        mood_dist = stats['mood_distribution']
        lines.append(f"• Low Mood (1-3): {mood_dist['low']:.1f}%")
        lines.append(f"• Medium Mood (4-6): {mood_dist['medium']:.1f}%") 
        lines.append(f"• High Mood (7-10): {mood_dist['high']:.1f}%")
        
        mood_trend = trends.get('mood_trend', 'unknown')
        if mood_trend != 'insufficient_data':
            lines.append(f"• Trend: {mood_trend.title()}")
        lines.append("")
        
        # Top Topics
        if stats['top_tags']:
            lines.append("TOP TOPICS")
            for tag, count in stats['top_tags']:
                lines.append(f"• {tag}: {count} entries")
            lines.append("")
        
        # Recommendations
        if recommendations:
            lines.append("AI RECOMMENDATIONS")
            for i, rec in enumerate(recommendations, 1):
                lines.append(f"{i}. {rec}")
            lines.append("")
        
        # Footer
        processing_type = "GPU-accelerated" if self.ai_manager.device.type == 'cuda' else "CPU-based"
        lines.append(f"Processing: {processing_type}")
        lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        return "\n".join(lines)
    
def get_app_stylesheet():
    return """
/* Main Application Styling - Sunny, warm, cheerful diary vibes */
QMainWindow {
    background-color: #fff8e7;   /* Warm cream */
    color: #4a3f35;              /* Soft chocolate for text */
    font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', system-ui, sans-serif;
}

/* Tab Widget with warm rounded corners */
QTabWidget::pane {
    border: none;
    background-color: #fff1d6;
    border-radius: 16px;
    margin-top: 8px;
}

QTabBar::tab {
    background-color: transparent;
    color: #a67c52;  /* Soft tan */
    padding: 12px 20px;
    margin-right: 4px;
    border-radius: 12px;
    min-width: 80px;
    font-weight: 500;
    font-size: 13px;
    border: none;
}

QTabBar::tab:selected {
    background-color: #ffb74d;  /* Sunny orange */
    color: #ffffff;
    font-weight: 600;
}

QTabBar::tab:hover:!selected {
    background-color: #ffe0b2;  /* Light peach */
    color: #4a3f35;
}

/* Button Styling - warm friendly buttons */
QPushButton {
    background-color: #ffb74d;
    color: #ffffff;
    border: none;
    padding: 10px 20px;
    border-radius: 12px;
    font-weight: 600;
    font-size: 13px;
    min-height: 20px;
    font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', system-ui, sans-serif;
}

QPushButton:hover {
    background-color: #ffa726;
    transform: scale(1.02);
}

QPushButton:pressed {
    background-color: #fb8c00;
    transform: scale(0.98);
}

QPushButton:disabled {
    background-color: #ffd180;
    color: #fff3e0;
}

/* Text Edit with cheerful focus states */
QTextEdit {
    border: 1px solid #ffd180;
    border-radius: 12px;
    padding: 16px;
    font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Text', system-ui, sans-serif;
    font-size: 14px;
    line-height: 1.5;
    background-color: #fff8e7;
    color: #4a3f35;
    selection-background-color: #ffb74d;
    selection-color: #ffffff;
}

QTextEdit:focus {
    border-color: #ffb74d;
    outline: none;
    box-shadow: 0 0 0 3px rgba(255, 183, 77, 0.2);
}

QTextEdit[readOnly="true"] {
    background-color: #fff3e0;
    color: #7a5a3a;
    border-color: #ffe0b2;
}

/* Line Edit */
QLineEdit {
    border: 1px solid #ffd180;
    border-radius: 10px;
    padding: 8px 14px;
    font-size: 14px;
    background-color: #fff8e7;
    color: #4a3f35;
    font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Text', system-ui, sans-serif;
    selection-background-color: #ffb74d;
    selection-color: #ffffff;
}

QLineEdit:focus {
    border-color: #ffb74d;
    outline: none;
}

/* ComboBox */
QComboBox {
    border: 1px solid #ffd180;
    border-radius: 10px;
    padding: 8px 14px;
    background-color: #fff8e7;
    color: #4a3f35;
    min-width: 120px;
    font-size: 14px;
    font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Text', system-ui, sans-serif;
}

QComboBox:focus {
    border-color: #ffb74d;
}

QComboBox::drop-down {
    border: none;
    width: 30px;
    padding-right: 10px;
}

QComboBox::down-arrow {
    image: none;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 6px solid #a67c52;
    margin-top: 2px;
}

QComboBox QAbstractItemView {
    border: 1px solid #ffd180;
    border-radius: 10px;
    background-color: #fff8e7;
    selection-background-color: #ffb74d;
    selection-color: #ffffff;
    padding: 4px;
}

/* List Widget */
QListWidget {
    border: 1px solid #ffd180;
    border-radius: 12px;
    background-color: #fff8e7;
    alternate-background-color: #fff3e0;
    selection-background-color: #ffb74d;
    selection-color: #ffffff;
    outline: none;
    font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Text', system-ui, sans-serif;
    font-size: 13px;
}

QListWidget::item {
    padding: 12px 16px;
    border-bottom: 1px solid #fff3e0;
    border-radius: 8px;
    margin: 2px;
}

QListWidget::item:hover {
    background-color: #fff3e0;
}

QListWidget::item:selected {
    background-color: #ffb74d;
    color: #ffffff;
    border-radius: 8px;
}

/* Slider */
QSlider::groove:horizontal {
    border: none;
    height: 4px;
    background: #ffe0b2;
    margin: 2px 0;
    border-radius: 2px;
}

QSlider::handle:horizontal {
    background: #fff3e0;
    border: 2px solid #ffb74d;
    width: 20px;
    height: 20px;
    margin: -8px 0;
    border-radius: 10px;
}

QSlider::handle:horizontal:hover {
    border: 2px solid #ffa726;
}

QSlider::sub-page:horizontal {
    background: #ffb74d;
    border-radius: 2px;
}

/* Progress Bar */
QProgressBar {
    border: none;
    border-radius: 8px;
    text-align: center;
    font-weight: 500;
    font-size: 12px;
    background-color: #ffe0b2;
    color: #4a3f35;
    height: 16px;
}

QProgressBar::chunk {
    background-color: #ffb74d;
    border-radius: 8px;
}

/* Labels */
QLabel {
    color: #4a3f35;
    font-size: 13px;
    font-weight: 400;
    font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Text', system-ui, sans-serif;
}

/* Date Edit */
QDateEdit {
    border: 1px solid #ffd180;
    border-radius: 10px;
    padding: 8px 14px;
    background-color: #fff8e7;
    color: #4a3f35;
    min-width: 120px;
    font-size: 14px;
    font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Text', system-ui, sans-serif;
}

QDateEdit:focus {
    border-color: #ffb74d;
}

QDateEdit::drop-down {
    border: none;
    width: 30px;
    padding-right: 10px;
}

QDateEdit::down-arrow {
    image: none;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 6px solid #a67c52;
}

/* Scrollbars */
QScrollBar:vertical, QScrollBar:horizontal {
    background-color: transparent;
}

QScrollBar::handle {
    background-color: #ffd180;
    border-radius: 5px;
}

QScrollBar::handle:hover {
    background-color: #ffa726;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0;
    height: 0;
}

/* Specialized button colors */
QPushButton[objectName="save_btn"] {
    background-color: #ffcc80;
}

QPushButton[objectName="save_btn"]:hover {
    background-color: #ffb74d;
}

QPushButton[objectName="analyze_btn"] {
    background-color: #ff8a65;
}

QPushButton[objectName="analyze_btn"]:hover {
    background-color: #ff7043;
}

QPushButton[objectName="delete_btn"] {
    background-color: #ff6e40;
}

QPushButton[objectName="delete_btn"]:hover {
    background-color: #ff3d00;
}

QPushButton[objectName="clear_btn"] {
    background-color: #ffd54f;
}

QPushButton[objectName="clear_btn"]:hover {
    background-color: #ffca28;
}

QPushButton[objectName="export_btn"] {
    background-color: #ffb74d;
}

QPushButton[objectName="export_btn"]:hover {
    background-color: #ffa726;
}

QPushButton[objectName="refresh_btn"] {
    background-color: #ffd54f;
}

QPushButton[objectName="refresh_btn"]:hover {
    background-color: #ffca28;
}
"""
