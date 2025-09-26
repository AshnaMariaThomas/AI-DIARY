"""
AI Processing Module for AI Diary
Handles CUDA management, model loading, and advanced text analysis.
"""

import torch
import torch.nn.functional as F
from transformers import (AutoTokenizer, AutoModelForSequenceClassification, 
                         AutoModel, pipeline)
from sentence_transformers import SentenceTransformer
from PyQt6.QtCore import QThread, pyqtSignal
import warnings
import logging

warnings.filterwarnings('ignore')
logger = logging.getLogger(__name__)

class CUDAManager:
    """Manages CUDA device and memory optimization"""
    
    def __init__(self):
        self.device = self.get_optimal_device()
        self.memory_fraction = 0.7  # Use 70% of GPU memory
        
    def get_optimal_device(self):
        """Determine the best available device for computation"""
        if torch.cuda.is_available():
            device = torch.device("cuda")
            gpu_name = torch.cuda.get_device_name()
            gpu_memory = torch.cuda.get_device_properties(0).total_memory / 1024**3
            logger.info(f"CUDA Available! Using GPU: {gpu_name}")
            logger.info(f"GPU Memory: {gpu_memory:.1f} GB")
            return device
        else:
            logger.info("CUDA not available, using CPU")
            return torch.device("cpu")
    
    def optimize_memory(self):
        """Optimize GPU memory usage"""
        if self.device.type == 'cuda':
            torch.cuda.empty_cache()
            torch.cuda.synchronize()
            logger.info("GPU memory optimized")
    
    def get_memory_info(self):
        """Get current GPU memory usage"""
        if self.device.type == 'cuda':
            allocated = torch.cuda.memory_allocated() / 1024**3
            cached = torch.cuda.memory_reserved() / 1024**3
            return {'allocated': allocated, 'cached': cached}
        return {'allocated': 0, 'cached': 0}

class AIModelManager:
    """Manages AI models with CUDA optimization"""
    
    def __init__(self, cuda_manager):
        self.cuda_manager = cuda_manager
        self.device = cuda_manager.device
        self.models_loaded = False
        self.models = {}
        self.tokenizers = {}
        self.load_models()
    
    def load_models(self):
        """Load AI models optimized for CUDA"""
        try:
            logger.info("Loading AI models...")
            
            # Sentiment Analysis Model (DistilBERT - fast and accurate)
            logger.info("Loading sentiment analysis model...")
            self.sentiment_tokenizer = AutoTokenizer.from_pretrained(
                'distilbert-base-uncased-finetuned-sst-2-english'
            )
            self.sentiment_model = AutoModelForSequenceClassification.from_pretrained(
                'distilbert-base-uncased-finetuned-sst-2-english'
            ).to(self.device)
            
            # Set to evaluation mode for inference
            self.sentiment_model.eval()
            
            # Embedding Model for similarity and clustering
            logger.info("Loading embedding model...")
            self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
            if self.device.type == 'cuda':
                self.embedding_model = self.embedding_model.to(self.device)
            
            # Emotion Analysis Model
            logger.info("Loading emotion analysis model...")
            self.emotion_classifier = pipeline(
                "text-classification",
                model="j-hartmann/emotion-english-distilroberta-base",
                device=0 if self.device.type == 'cuda' else -1,
                torch_dtype=torch.float16 if self.device.type == 'cuda' else torch.float32
            )
            
            self.models_loaded = True
            logger.info("All models loaded successfully!")
            self.cuda_manager.optimize_memory()
            
        except Exception as e:
            logger.error(f"Error loading models: {e}")
            logger.warning("Using fallback basic analysis")
            self.models_loaded = False
    
    def is_available(self):
        """Check if models are loaded and available"""
        return self.models_loaded
    
    def get_model_info(self):
        """Get information about loaded models"""
        info = {
            'device': str(self.device),
            'models_loaded': self.models_loaded,
            'sentiment_model': hasattr(self, 'sentiment_model'),
            'embedding_model': hasattr(self, 'embedding_model'),
            'emotion_classifier': hasattr(self, 'emotion_classifier')
        }
        return info

class AdvancedAIProcessor(QThread):
    """Advanced AI processing with CUDA acceleration"""
    
    analysis_complete = pyqtSignal(dict)
    progress_update = pyqtSignal(str, int)
    error_occurred = pyqtSignal(str)
    
    def __init__(self, text, ai_manager, analysis_type="comprehensive", historical_entries=None):
        super().__init__()
        self.text = text
        self.ai_manager = ai_manager
        self.analysis_type = analysis_type
        self.historical_entries = historical_entries or []
        
    def run(self):
        """Run comprehensive AI analysis"""
        try:
            self.progress_update.emit("Initializing analysis...", 5)
            
            if not self.text or not self.text.strip():
                self.error_occurred.emit("No text provided for analysis")
                return
            
            analysis = {}
            
            # Basic statistics (always computed)
            self.progress_update.emit("Computing basic statistics...", 10)
            analysis['word_stats'] = self.calculate_word_stats()
            analysis['readability'] = self.analyze_readability()
            
            # Pattern analysis
            self.progress_update.emit("Analyzing patterns...", 20)
            analysis['patterns'] = self.analyze_patterns()
            
            # Topic extraction
            self.progress_update.emit("Extracting topics...", 30)
            analysis['topics'] = self.extract_topics()
            
            # AI-powered analysis (if models are available)
            if self.ai_manager.is_available():
                self.progress_update.emit("Running sentiment analysis...", 50)
                analysis['sentiment'] = self.analyze_sentiment()
                
                self.progress_update.emit("Analyzing emotions...", 70)
                analysis['emotions'] = self.analyze_emotions()
                
                self.progress_update.emit("Generating embeddings...", 85)
                analysis['embeddings'] = self.generate_embeddings()
            else:
                # Fallback analysis
                logger.info("Using fallback analysis (models not available)")
                analysis['sentiment'] = self.basic_sentiment()
                analysis['emotions'] = {'primary': 'neutral', 'confidence': 0.5}
                analysis['embeddings'] = []
            
            # Generate suggestions
            self.progress_update.emit("Generating suggestions...", 95)
            analysis['suggestions'] = self.generate_smart_suggestions(analysis)
            
            self.progress_update.emit("Analysis complete!", 100)
            self.analysis_complete.emit(analysis)
            
        except Exception as e:
            error_msg = f"Error in AI processing: {str(e)}"
            logger.error(error_msg)
            self.error_occurred.emit(error_msg)
            
            # Emit fallback analysis
            fallback = self.fallback_analysis()
            self.analysis_complete.emit(fallback)
    
    def analyze_sentiment(self):
        """CUDA-accelerated sentiment analysis"""
        if not hasattr(self.ai_manager, 'sentiment_model'):
            return self.basic_sentiment()
        
        try:
            # Tokenize and process with CUDA
            inputs = self.ai_manager.sentiment_tokenizer(
                self.text, 
                return_tensors="pt", 
                truncation=True, 
                max_length=512,
                padding=True
            ).to(self.ai_manager.device)
            
            with torch.no_grad():
                outputs = self.ai_manager.sentiment_model(**inputs)
                predictions = F.softmax(outputs.logits, dim=-1)
                confidence = torch.max(predictions).item()
                predicted_class = torch.argmax(predictions).item()
            
            labels = ['Negative', 'Positive']
            return {
                'label': labels[predicted_class],
                'confidence': confidence,
                'score': predictions[0][1].item()  # Positive score
            }
            
        except Exception as e:
            logger.error(f"Sentiment analysis error: {e}")
            return self.basic_sentiment()
    
    def analyze_emotions(self):
        """Multi-emotion analysis with CUDA"""
        if not hasattr(self.ai_manager, 'emotion_classifier'):
            return {'primary': 'neutral', 'confidence': 0.5}
        
        try:
            # Split text into chunks for better processing
            max_length = 512
            chunks = [self.text[i:i+max_length] for i in range(0, len(self.text), max_length)]
            emotion_scores = {}
            
            for chunk in chunks:
                if chunk.strip():
                    result = self.ai_manager.emotion_classifier(chunk)
                    emotion = result[0]['label'].lower()
                    score = result[0]['score']
                    
                    if emotion in emotion_scores:
                        emotion_scores[emotion] += score
                    else:
                        emotion_scores[emotion] = score
            
            # Get primary emotion
            if emotion_scores:
                primary_emotion = max(emotion_scores, key=emotion_scores.get)
                confidence = emotion_scores[primary_emotion] / len(chunks)
                return {
                    'primary': primary_emotion,
                    'confidence': confidence,
                    'all_emotions': emotion_scores
                }
            
        except Exception as e:
            logger.error(f"Emotion analysis error: {e}")
        
        return {'primary': 'neutral', 'confidence': 0.5}
    
    def extract_topics(self):
        """Advanced topic extraction using word frequency"""
        try:
            # Simple but effective keyword extraction
            words = self.text.lower().split()
            
            # Expanded stop words list
            stop_words = {
                'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 
                'of', 'with', 'by', 'i', 'you', 'he', 'she', 'it', 'we', 'they', 'me',
                'my', 'your', 'his', 'her', 'its', 'our', 'their', 'this', 'that',
                'these', 'those', 'am', 'is', 'are', 'was', 'were', 'be', 'been',
                'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would',
                'could', 'should', 'may', 'might', 'must', 'can', 'shall'
            }
            
            # Filter and count words
            words = [w.strip('.,!?";:()[]') for w in words 
                    if len(w) > 2 and w.lower() not in stop_words and w.isalpha()]
            
            word_freq = {}
            for word in words:
                word_freq[word.lower()] = word_freq.get(word.lower(), 0) + 1
            
            # Get top topics (minimum frequency of 2 for longer texts)
            min_freq = 2 if len(words) > 50 else 1
            topics = sorted(
                [(word, count) for word, count in word_freq.items() if count >= min_freq],
                key=lambda x: x[1], 
                reverse=True
            )[:8]
            
            return [topic[0] for topic in topics]
            
        except Exception as e:
            logger.error(f"Topic extraction error: {e}")
            return []
    
    def calculate_word_stats(self):
        """Calculate comprehensive writing statistics"""
        words = self.text.split()
        sentences = max(1, self.text.count('.') + self.text.count('!') + self.text.count('?'))
        paragraphs = max(1, len([p for p in self.text.split('\n\n') if p.strip()]))
        
        # Additional statistics
        characters_no_spaces = len(self.text.replace(' ', ''))
        avg_word_length = sum(len(word) for word in words) / len(words) if words else 0
        
        return {
            'word_count': len(words),
            'character_count': len(self.text),
            'characters_no_spaces': characters_no_spaces,
            'sentence_count': sentences,
            'paragraph_count': paragraphs,
            'avg_words_per_sentence': len(words) / sentences,
            'avg_word_length': avg_word_length
        }
    
    def analyze_readability(self):
        """Basic readability analysis using multiple metrics"""
        stats = self.calculate_word_stats()
        avg_words = stats['avg_words_per_sentence']
        avg_word_length = stats['avg_word_length']
        
        # Simple readability score based on sentence and word complexity
        if avg_words < 8 and avg_word_length < 4:
            return "Very Easy"
        elif avg_words < 12 and avg_word_length < 5:
            return "Easy"
        elif avg_words < 18 and avg_word_length < 6:
            return "Moderate"
        elif avg_words < 25 and avg_word_length < 7:
            return "Difficult"
        else:
            return "Very Difficult"
    
    def analyze_patterns(self):
        """Analyze writing patterns and habits"""
        patterns = {}
        text_lower = self.text.lower()
        
        # Time-related words
        time_words = ['morning', 'afternoon', 'evening', 'night', 'today', 'yesterday', 
                     'tomorrow', 'week', 'month', 'year', 'day', 'weekend']
        patterns['time_references'] = [word for word in time_words if word in text_lower]
        
        # Activity words
        activity_words = ['work', 'exercise', 'eat', 'sleep', 'travel', 'study', 'meet', 
                         'call', 'write', 'read', 'cook', 'shop', 'drive', 'walk']
        patterns['activities'] = [word for word in activity_words if word in text_lower]
        
        # Emotional indicators
        emotion_words = ['happy', 'sad', 'angry', 'excited', 'tired', 'stressed', 'calm', 
                        'worried', 'anxious', 'grateful', 'frustrated', 'content', 'lonely']
        patterns['emotions_mentioned'] = [word for word in emotion_words if word in text_lower]
        
        # Relationship words
        relationship_words = ['family', 'friend', 'colleague', 'partner', 'spouse', 'child', 
                             'parent', 'sibling', 'boss', 'neighbor']
        patterns['relationships'] = [word for word in relationship_words if word in text_lower]
        
        return patterns
    
    def generate_embeddings(self):
        """Generate text embeddings for similarity search"""
        try:
            if hasattr(self.ai_manager, 'embedding_model'):
                embeddings = self.ai_manager.embedding_model.encode(
                    self.text,
                    convert_to_tensor=False,
                    normalize_embeddings=True
                )
                return embeddings.tolist() if hasattr(embeddings, 'tolist') else list(embeddings)
        except Exception as e:
            logger.error(f"Embedding generation error: {e}")
        return []
    
    def generate_smart_suggestions(self, analysis):
        """Generate intelligent writing suggestions based on analysis"""
        suggestions = []
        
        sentiment = analysis.get('sentiment', {})
        emotions = analysis.get('emotions', {})
        stats = analysis.get('word_stats', {})
        patterns = analysis.get('patterns', {})
        
        # Sentiment-based suggestions
        if sentiment.get('label') == 'Negative':
            suggestions.append("Consider writing about something positive that happened today")
            suggestions.append("What's one thing you're grateful for right now?")
            suggestions.append("Try reflecting on lessons learned from challenging experiences")
        elif sentiment.get('label') == 'Positive':
            suggestions.append("Great positive energy! What contributed most to this good mood?")
            suggestions.append("Consider how you can maintain this positive outlook")
        
        # Length-based suggestions
        word_count = stats.get('word_count', 0)
        if word_count < 50:
            suggestions.append("Try expanding on your thoughts - what details can you add?")
            suggestions.append("What emotions are you feeling about today's events?")
        elif word_count > 300:
            suggestions.append("Great detailed entry! Consider highlighting the main themes")
            suggestions.append("What are the key takeaways from today?")
        
        # Emotion-based suggestions
        primary_emotion = emotions.get('primary', 'neutral')
        if primary_emotion in ['sadness', 'anger', 'fear']:
            suggestions.append("Remember to be kind to yourself - tomorrow is a new day")
            suggestions.append("What's one small step you could take to feel better?")
            suggestions.append("Consider reaching out to someone you trust")
        elif primary_emotion in ['joy', 'love']:
            suggestions.append("Wonderful! What can you do to share this positive energy?")
            suggestions.append("How can you remember this feeling for harder days?")
        
        # Pattern-based suggestions
        activities = patterns.get('activities', [])
        if 'work' in activities:
            suggestions.append("How's your work-life balance feeling lately?")
        if 'exercise' in activities:
            suggestions.append("Great that you're staying active! How did it make you feel?")
        if not activities:
            suggestions.append("Consider writing about your daily activities and routines")
        
        # Readability suggestions
        readability = analysis.get('readability', 'Unknown')
        if readability == 'Very Difficult':
            suggestions.append("Try using simpler sentences to make your thoughts clearer")
        elif readability == 'Very Easy':
            suggestions.append("Consider adding more detail and complexity to your reflections")
        
        # Return top 4 suggestions to avoid overwhelming
        return suggestions[:4]
    
    def basic_sentiment(self):
        """Fallback sentiment analysis using word lists"""
        positive_words = [
            'good', 'great', 'happy', 'excellent', 'amazing', 'wonderful', 'fantastic', 
            'love', 'beautiful', 'joy', 'excited', 'grateful', 'proud', 'accomplished',
            'successful', 'peaceful', 'content', 'blessed', 'thrilled', 'delighted'
        ]
        negative_words = [
            'bad', 'terrible', 'sad', 'awful', 'horrible', 'hate', 'disappointing', 
            'frustrated', 'angry', 'upset', 'worried', 'stressed', 'anxious', 'tired',
            'exhausted', 'overwhelmed', 'depressed', 'lonely', 'hurt', 'afraid'
        ]
        
        text_lower = self.text.lower()
        pos_count = sum(1 for word in positive_words if word in text_lower)
        neg_count = sum(1 for word in negative_words if word in text_lower)
        
        total_sentiment_words = pos_count + neg_count
        if total_sentiment_words == 0:
            return {'label': 'Neutral', 'confidence': 0.6, 'score': 0.5}
        
        if pos_count > neg_count:
            confidence = pos_count / (pos_count + neg_count)
            return {'label': 'Positive', 'confidence': confidence, 'score': 0.5 + confidence/2}
        elif neg_count > pos_count:
            confidence = neg_count / (pos_count + neg_count)
            return {'label': 'Negative', 'confidence': confidence, 'score': 0.5 - confidence/2}
        else:
            return {'label': 'Neutral', 'confidence': 0.7, 'score': 0.5}
    
    def fallback_analysis(self):
        """Fallback analysis when models fail"""
        return {
            'sentiment': self.basic_sentiment(),
            'emotions': {'primary': 'neutral', 'confidence': 0.5},
            'topics': self.extract_topics(),
            'word_stats': self.calculate_word_stats(),
            'readability': self.analyze_readability(),
            'patterns': self.analyze_patterns(),
            'suggestions': [
                'Keep writing regularly to build a meaningful record',
                'Reflect on your daily experiences and emotions',
                'Consider what you learned today',
                'Think about what you\'re grateful for'
            ],
            'embeddings': []
        }