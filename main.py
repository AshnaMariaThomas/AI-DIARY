"""
Main Application File for AI Diary
Brings together all modules and creates the main window.
"""

import sys
import logging
from pathlib import Path
from PyQt6.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QLabel
from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtGui import QIcon

# Import our modules
from database import DatabaseManager
from ai_processor import CUDAManager, AIModelManager
from ui_components import EntryTab, HistoryTab, InsightsTab, get_app_stylesheet

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('ai_diary.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class MainWindow(QMainWindow):
    """Main application window"""
    
    def __init__(self):
        super().__init__()
        
        # Initialize components
        logger.info("Initializing AI Diary application...")
        self.init_managers()
        self.init_ui()
        self.setup_auto_save()
        
        logger.info("AI Diary initialized successfully!")
    
    def init_managers(self):
        """Initialize all manager components"""
        try:
            # Initialize CUDA and AI systems
            logger.info("Initializing CUDA manager...")
            self.cuda_manager = CUDAManager()
            
            logger.info("Loading AI models...")
            self.ai_manager = AIModelManager(self.cuda_manager)
            
            logger.info("Initializing database...")
            self.db_manager = DatabaseManager()
            
        except Exception as e:
            logger.error(f"Error initializing managers: {e}")
            # Continue with basic functionality even if AI fails
            self.cuda_manager = None
            self.ai_manager = None
            raise
    
    def init_ui(self):
        """Initialize the user interface"""
        # Window properties
        self.setWindowTitle("AI Diary - Personal Journal with AI Analysis")
        self.setGeometry(100, 100, 1400, 900)
        
        # Try to set icon if available
        try:
            icon_path = Path("assets/icon.png")
            if icon_path.exists():
                self.setWindowIcon(QIcon(str(icon_path)))
        except:
            pass  # Icon not critical
        
        # Create central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        layout = QVBoxLayout()
        
        # Status bar
        self.create_status_bar(layout)
        
        # Tab widget
        self.create_tabs(layout)
        
        central_widget.setLayout(layout)
    
    def create_status_bar(self, layout):
        """Create status bar with system information"""
        status_layout = QHBoxLayout()
        
        # System information
        try:
            import torch
            
            # CUDA status
            if torch.cuda.is_available():
                gpu_name = torch.cuda.get_device_name()
                cuda_status = f"CUDA: {gpu_name}"
            else:
                cuda_status = "CUDA: Not Available"
            
            # PyTorch version
            pytorch_version = f"PyTorch: {torch.__version__}"
            
            # Models status
            if self.ai_manager and self.ai_manager.is_available():
                models_status = "AI Models: Ready"
            else:
                models_status = "AI Models: Basic Mode"
            
        except ImportError:
            cuda_status = "CUDA: Not Available"
            pytorch_version = "PyTorch: Not Installed"
            models_status = "AI Models: Not Available"
        
        # Add status labels
        status_layout.addWidget(QLabel(cuda_status))
        status_layout.addWidget(QLabel(" | "))
        status_layout.addWidget(QLabel(pytorch_version))
        status_layout.addWidget(QLabel(" | "))
        status_layout.addWidget(QLabel(models_status))
        status_layout.addStretch()
        
        # Database info
        try:
            stats = self.db_manager.get_statistics()
            db_info = f"Entries: {stats.get('total_entries', 0)} | Words: {stats.get('total_words', 0):,}"
            status_layout.addWidget(QLabel(db_info))
        except:
            status_layout.addWidget(QLabel("Database: Error"))
        
        layout.addLayout(status_layout)
    
    def create_tabs(self, layout):
        """Create main tab widget"""
        self.tab_widget = QTabWidget()
        
        # Create tabs
        try:
            self.entry_tab = EntryTab(self.db_manager, self.ai_manager)
            self.history_tab = HistoryTab(self.db_manager)
            self.insights_tab = InsightsTab(self.db_manager, self.ai_manager)
            
            # Add tabs
            self.tab_widget.addTab(self.entry_tab, "New Entry")
            self.tab_widget.addTab(self.history_tab, "History")
            self.tab_widget.addTab(self.insights_tab, "Insights")
            
            # Connect signals between tabs
            self.connect_tab_signals()
            
        except Exception as e:
            logger.error(f"Error creating tabs: {e}")
            # Add a basic error tab
            error_widget = QWidget()
            error_layout = QVBoxLayout()
            error_layout.addWidget(QLabel(f"Error initializing application: {str(e)}"))
            error_widget.setLayout(error_layout)
            self.tab_widget.addTab(error_widget, "Error")
        
        layout.addWidget(self.tab_widget)
    
    def connect_tab_signals(self):
        """Connect signals between different tabs"""
        # When entry is saved, refresh history
        self.entry_tab.entry_saved.connect(self.history_tab.refresh_entries)
        
        # When entries are deleted, refresh insights
        self.history_tab.entry_deleted.connect(self.refresh_insights)
        self.history_tab.entries_cleared.connect(self.refresh_insights)
    
    def refresh_insights(self):
        """Refresh insights when data changes"""
        # Auto-refresh insights if that tab is active
        if self.tab_widget.currentWidget() == self.insights_tab:
            self.insights_tab.generate_insights()
    
    def setup_auto_save(self):
        """Setup auto-save functionality"""
        self.auto_save_timer = QTimer()
        self.auto_save_timer.timeout.connect(self.auto_save_check)
        self.auto_save_timer.start(300000)  # Check every 5 minutes
    
    def auto_save_check(self):
        """Check if auto-save is needed"""
        try:
            if hasattr(self, 'entry_tab') and hasattr(self.entry_tab, 'text_editor'):
                content = self.entry_tab.text_editor.toPlainText()
                if content.strip() and len(content.strip()) > 20:
                    logger.info("Auto-save check: Content detected but not implemented yet")
                    # Could implement draft saving here
        except Exception as e:
            logger.error(f"Auto-save check error: {e}")
    
    def closeEvent(self, event):
        """Handle application close event"""
        logger.info("Application closing...")
        
        try:
            # Clean up CUDA resources
            if hasattr(self, 'cuda_manager') and self.cuda_manager:
                if hasattr(self.cuda_manager, 'device') and self.cuda_manager.device.type == 'cuda':
                    import torch
                    torch.cuda.empty_cache()
                    logger.info("CUDA resources cleaned up")
            
            # Close database connections
            if hasattr(self, 'db_manager') and self.db_manager:
                self.db_manager.close()
                logger.info("Database connections closed")
            
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")
        
        event.accept()
        logger.info("Application closed successfully")

def main():
    """Main application entry point"""
    # Create QApplication
    app = QApplication(sys.argv)
    
    # Set application properties
    app.setApplicationName("AI Diary")
    app.setApplicationDisplayName("AI Diary - Personal Journal with AI Analysis")
    app.setApplicationVersion("2.1.0")
    app.setOrganizationName("AI Diary Project")
    
    # Set style
    app.setStyle('Fusion')
    
    # Apply stylesheet
    app.setStyleSheet(get_app_stylesheet())
    
    try:
        # Create main window
        window = MainWindow()
        window.show()
        
        # Start event loop
        sys.exit(app.exec())
        
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        
        # Show error dialog
        from PyQt6.QtWidgets import QMessageBox
        error_box = QMessageBox()
        error_box.setIcon(QMessageBox.Icon.Critical)
        error_box.setWindowTitle("Fatal Error")
        error_box.setText("A fatal error occurred while starting the application.")
        error_box.setDetailedText(str(e))
        error_box.exec()
        
        sys.exit(1)

if __name__ == "__main__":
    main()