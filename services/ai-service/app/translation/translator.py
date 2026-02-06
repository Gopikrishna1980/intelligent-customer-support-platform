"""
Multi-language Translation Service
Automatic detection and translation of tickets and responses
"""
from typing import Optional, List, Dict, Any
from enum import Enum
from googletrans import Translator, LANGUAGES
import logging
from functools import lru_cache

logger = logging.getLogger(__name__)


class Language(Enum):
    """Supported languages"""
    ENGLISH = "en"
    SPANISH = "es"
    FRENCH = "fr"
    GERMAN = "de"
    ITALIAN = "it"
    PORTUGUESE = "pt"
    RUSSIAN = "ru"
    JAPANESE = "ja"
    KOREAN = "ko"
    CHINESE_SIMPLIFIED = "zh-cn"
    CHINESE_TRADITIONAL = "zh-tw"
    ARABIC = "ar"
    HINDI = "hi"


class TranslationService:
    """
    Provides automatic language detection and translation for tickets.
    Supports real-time translation of customer messages and agent responses.
    """
    
    def __init__(self):
        self.translator = Translator()
        self.default_language = Language.ENGLISH
        
        # Cache for translated content to reduce API calls
        self._translation_cache: Dict[str, Dict[str, str]] = {}
    
    def detect_language(self, text: str) -> Optional[str]:
        """
        Detect the language of given text
        
        Args:
            text: Text to analyze
            
        Returns:
            Language code (e.g., 'en', 'es', 'fr') or None if detection fails
        """
        try:
            if not text or len(text.strip()) < 3:
                return None
            
            detection = self.translator.detect(text)
            detected_lang = detection.lang
            confidence = detection.confidence
            
            logger.info(f"Detected language: {detected_lang} (confidence: {confidence:.2f})")
            
            # Only return if confidence is high enough
            if confidence > 0.5:
                return detected_lang
            return None
            
        except Exception as e:
            logger.error(f"Language detection error: {str(e)}")
            return None
    
    def translate(
        self,
        text: str,
        target_lang: str,
        source_lang: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Translate text to target language
        
        Args:
            text: Text to translate
            target_lang: Target language code
            source_lang: Source language code (auto-detected if None)
            
        Returns:
            Dictionary with translation details
        """
        try:
            if not text or not text.strip():
                return {
                    'original': text,
                    'translated': text,
                    'source_lang': source_lang,
                    'target_lang': target_lang,
                    'detected_lang': None
                }
            
            # Check cache
            cache_key = f"{text}:{target_lang}"
            if cache_key in self._translation_cache:
                logger.debug("Returning cached translation")
                return self._translation_cache[cache_key]
            
            # Detect source language if not provided
            if not source_lang:
                source_lang = self.detect_language(text)
            
            # Skip translation if already in target language
            if source_lang == target_lang:
                return {
                    'original': text,
                    'translated': text,
                    'source_lang': source_lang,
                    'target_lang': target_lang,
                    'detected_lang': source_lang,
                    'skipped': True
                }
            
            # Translate
            translation = self.translator.translate(
                text,
                dest=target_lang,
                src=source_lang or 'auto'
            )
            
            result = {
                'original': text,
                'translated': translation.text,
                'source_lang': translation.src,
                'target_lang': target_lang,
                'detected_lang': translation.src,
                'pronunciation': translation.pronunciation if hasattr(translation, 'pronunciation') else None
            }
            
            # Cache result
            self._translation_cache[cache_key] = result
            
            logger.info(f"Translated from {translation.src} to {target_lang}")
            return result
            
        except Exception as e:
            logger.error(f"Translation error: {str(e)}")
            return {
                'original': text,
                'translated': text,
                'source_lang': source_lang,
                'target_lang': target_lang,
                'error': str(e)
            }
    
    def translate_ticket(
        self,
        ticket: Dict[str, Any],
        target_lang: str
    ) -> Dict[str, Any]:
        """
        Translate all text fields in a ticket
        
        Args:
            ticket: Ticket dictionary with title, description, etc.
            target_lang: Target language code
            
        Returns:
            Ticket with translated fields
        """
        translated_ticket = ticket.copy()
        
        # Translate title
        if 'title' in ticket:
            title_translation = self.translate(
                ticket['title'],
                target_lang
            )
            translated_ticket['title'] = title_translation['translated']
            translated_ticket['original_title'] = ticket['title']
            translated_ticket['title_lang'] = title_translation['detected_lang']
        
        # Translate description
        if 'description' in ticket:
            desc_translation = self.translate(
                ticket['description'],
                target_lang
            )
            translated_ticket['description'] = desc_translation['translated']
            translated_ticket['original_description'] = ticket['description']
            translated_ticket['description_lang'] = desc_translation['detected_lang']
        
        # Add translation metadata
        translated_ticket['translation'] = {
            'target_lang': target_lang,
            'translated': True,
            'timestamp': datetime.now().isoformat()
        }
        
        return translated_ticket
    
    def translate_conversation(
        self,
        messages: List[Dict[str, Any]],
        target_lang: str
    ) -> List[Dict[str, Any]]:
        """
        Translate all messages in a conversation
        
        Args:
            messages: List of message dictionaries with 'content' field
            target_lang: Target language code
            
        Returns:
            List of messages with translated content
        """
        translated_messages = []
        
        for message in messages:
            translated_msg = message.copy()
            
            if 'content' in message:
                translation = self.translate(
                    message['content'],
                    target_lang
                )
                translated_msg['content'] = translation['translated']
                translated_msg['original_content'] = message['content']
                translated_msg['content_lang'] = translation['detected_lang']
            
            translated_messages.append(translated_msg)
        
        return translated_messages
    
    def get_supported_languages(self) -> Dict[str, str]:
        """Get dictionary of supported language codes and names"""
        return LANGUAGES
    
    def is_supported(self, lang_code: str) -> bool:
        """Check if a language code is supported"""
        return lang_code in LANGUAGES
    
    @lru_cache(maxsize=1000)
    def get_language_name(self, lang_code: str) -> str:
        """Get language name from code"""
        return LANGUAGES.get(lang_code, lang_code.upper())
    
    def batch_translate(
        self,
        texts: List[str],
        target_lang: str,
        source_lang: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Translate multiple texts efficiently
        
        Args:
            texts: List of texts to translate
            target_lang: Target language code
            source_lang: Source language code (optional)
            
        Returns:
            List of translation results
        """
        results = []
        
        for text in texts:
            result = self.translate(text, target_lang, source_lang)
            results.append(result)
        
        return results
    
    def clear_cache(self):
        """Clear translation cache"""
        self._translation_cache.clear()
        logger.info("Translation cache cleared")


# Global translation service instance
translation_service = TranslationService()


# Example integration with ticket creation
"""
from app.translation.translator import translation_service

# When ticket is created
def create_ticket(title: str, description: str, user_lang: str = 'en'):
    # Detect customer's language
    detected_lang = translation_service.detect_language(title + ' ' + description)
    
    # Store original
    ticket = {
        'title': title,
        'description': description,
        'language': detected_lang or user_lang
    }
    
    # If not English, translate for agents
    if detected_lang != 'en':
        translated = translation_service.translate_ticket(ticket, 'en')
        ticket['title_en'] = translated['title']
        ticket['description_en'] = translated['description']
    
    return ticket

# When agent responds
def send_response(ticket_id: str, response: str, customer_lang: str):
    # Translate response to customer's language if needed
    if customer_lang != 'en':
        translation = translation_service.translate(
            response,
            target_lang=customer_lang
        )
        return translation['translated']
    return response
"""


# Example usage
if __name__ == "__main__":
    from datetime import datetime
    
    service = TranslationService()
    
    # Test language detection
    print("=== Language Detection ===")
    texts = [
        "Hello, I need help with my account",
        "Hola, necesito ayuda con mi cuenta",
        "Bonjour, j'ai besoin d'aide avec mon compte",
        "こんにちは、アカウントについて助けが必要です"
    ]
    
    for text in texts:
        lang = service.detect_language(text)
        lang_name = service.get_language_name(lang) if lang else "Unknown"
        print(f"{text[:30]}... -> {lang_name} ({lang})")
    
    # Test translation
    print("\n=== Translation ===")
    original = "I cannot access my account. The password reset link doesn't work."
    
    for lang_code in ['es', 'fr', 'de', 'ja']:
        result = service.translate(original, lang_code)
        print(f"\n{service.get_language_name(lang_code)}:")
        print(f"  {result['translated']}")
    
    # Test ticket translation
    print("\n=== Ticket Translation ===")
    ticket = {
        'title': "No puedo iniciar sesión",
        'description': "Cuando intento iniciar sesión, me dice que mi contraseña es incorrecta pero estoy seguro de que es correcta."
    }
    
    translated_ticket = service.translate_ticket(ticket, 'en')
    print(f"Original Title: {ticket['title']}")
    print(f"Translated Title: {translated_ticket['title']}")
    print(f"Original Description: {ticket['description']}")
    print(f"Translated Description: {translated_ticket['description']}")
    print(f"Detected Language: {translated_ticket['title_lang']}")
    
    # Test conversation translation
    print("\n=== Conversation Translation ===")
    messages = [
        {'sender': 'Customer', 'content': 'Bonjour, j\'ai un problème'},
        {'sender': 'Agent', 'content': 'Hello, how can I help you?'},
        {'sender': 'Customer', 'content': 'Mon paiement a échoué'}
    ]
    
    translated_conv = service.translate_conversation(messages, 'en')
    for msg in translated_conv:
        print(f"{msg['sender']}: {msg['content']}")
        if 'original_content' in msg:
            print(f"  (Original: {msg['original_content']})")
