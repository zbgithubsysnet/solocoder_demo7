import re
import langid
from langdetect import detect, DetectorFactory
from collections import defaultdict
from typing import List, Dict, Tuple

DetectorFactory.seed = 0

LANGUAGE_NAMES = {
    'en': 'English', 'zh': '中文', 'ja': '日本語', 'ko': '한국어',
    'fr': 'Français', 'de': 'Deutsch', 'es': 'Español', 'pt': 'Português',
    'it': 'Italiano', 'ru': 'Русский', 'ar': 'العربية', 'hi': 'हिन्दी',
    'bn': 'বাংলা', 'pa': 'ਪੰਜਾਬੀ', 'jv': 'Basa Jawa', 'ms': 'Bahasa Melayu',
    'ta': 'தமிழ்', 'vi': 'Tiếng Việt', 'tr': 'Türkçe', 'fa': 'فارسی',
    'pl': 'Polski', 'nl': 'Nederlands', 'he': 'עברית', 'th': 'ไทย',
    'cs': 'Čeština', 'sv': 'Svenska', 'da': 'Dansk', 'no': 'Norsk',
    'fi': 'Suomi', 'el': 'Ελληνικά', 'hu': 'Magyar', 'uk': 'Українська',
    'id': 'Bahasa Indonesia', 'ur': 'اردو', 'ml': 'മലയാളം', 'te': 'తెలుగు',
    'mr': 'मराठी', 'gu': 'ગુજરાતી', 'kn': 'ಕನ್ನಡ', 'sd': 'سنڌي',
    'am': 'አማርኛ', 'az': 'Azərbaycan', 'be': 'Беларуская', 'bg': 'Български',
    'bs': 'Bosanski', 'ca': 'Català', 'ceb': 'Cebuano', 'co': 'Corsu',
    'cy': 'Cymraeg', 'eo': 'Esperanto', 'et': 'Eesti', 'eu': 'Euskara',
    'ga': 'Gaeilge', 'gl': 'Galego', 'ha': 'Hausa', 'haw': 'Hawaiian',
    'hmn': 'Hmong', 'hr': 'Hrvatski', 'ht': 'Kreyòl Ayisyen', 'hy': 'Հայերեն',
    'ig': 'Igbo', 'is': 'Íslenska', 'ka': 'ქართული', 'kk': 'Қазақша',
    'km': 'ភាសាខ្មែរ', 'ku': 'Kurdî', 'ky': 'Кыргызча', 'la': 'Latina',
    'lb': 'Lëtzebuergesch', 'lo': 'ລາວ', 'lt': 'Lietuvių', 'lv': 'Latviešu',
    'mg': 'Malagasy', 'mi': 'Māori', 'mk': 'Македонски', 'ml': 'മലയാളം',
    'mn': 'Монгол', 'my': 'မြန်မာစာ', 'ne': 'नेपाली', 'ny': 'Nyanja',
    'or': 'ଓଡ଼ିଆ', 'ps': 'پښتو', 'ro': 'Română', 'rw': 'Kinyarwanda',
    'si': 'සිංහල', 'sk': 'Slovenčina', 'sl': 'Slovenščina', 'sm': 'Samoan',
    'sn': 'Shona', 'so': 'Soomaali', 'sq': 'Shqip', 'sr': 'Српски',
    'st': 'Sesotho', 'su': 'Sunda', 'sw': 'Kiswahili', 'tg': 'Тоҷикӣ',
    'tk': 'Türkmençe', 'tl': 'Filipino', 'ug': 'ئۇيغۇرچە', 'uz': 'Oʻzbekcha',
    'xh': 'isiXhosa', 'yi': 'ייִדיש', 'yo': 'Yorùbá', 'zu': 'isiZulu'
}

class LanguageDetector:
    def __init__(self):
        langid.set_languages(['en', 'zh', 'ja', 'ko', 'fr', 'de', 'es', 'pt', 
                              'it', 'ru', 'ar', 'hi', 'vi', 'th', 'id', 'ms',
                              'tr', 'pl', 'nl', 'fa', 'he', 'cs', 'sv', 'da',
                              'no', 'fi', 'el', 'hu', 'uk', 'ur', 'bn', 'ta',
                              'te', 'mr', 'gu', 'kn', 'ml'])
    
    def detect_language(self, text: str) -> Tuple[str, str]:
        if not text or not text.strip():
            return 'unknown', 'Unknown'
        
        try:
            lang1, _ = langid.classify(text)
            try:
                lang2 = detect(text)
            except:
                lang2 = lang1
            
            if lang1 in ['zh', 'zh-cn', 'zh-tw'] or lang2 in ['zh', 'zh-cn', 'zh-tw']:
                final_lang = 'zh'
            elif lang1 == lang2:
                final_lang = lang1
            else:
                final_lang = lang1 if len(text.split()) > 3 else lang2
            
            return final_lang, LANGUAGE_NAMES.get(final_lang, final_lang)
        except Exception as e:
            return 'unknown', 'Unknown'
    
    def detect_word_level(self, text: str) -> List[Dict]:
        words = re.findall(r'\b\w+\b|\S', text)
        word_results = []
        
        current_segment = []
        for word in words:
            if re.match(r'[\u4e00-\u9fff]+', word):
                if current_segment:
                    self._process_segment(current_segment, word_results)
                    current_segment = []
                word_results.append({
                    'word': word,
                    'language_code': 'zh',
                    'language_name': '中文'
                })
            elif re.match(r'[\u3040-\u30ff\u31f0-\u31ff]+', word):
                if current_segment:
                    self._process_segment(current_segment, word_results)
                    current_segment = []
                word_results.append({
                    'word': word,
                    'language_code': 'ja',
                    'language_name': '日本語'
                })
            elif re.match(r'[\uac00-\ud7af]+', word):
                if current_segment:
                    self._process_segment(current_segment, word_results)
                    current_segment = []
                word_results.append({
                    'word': word,
                    'language_code': 'ko',
                    'language_name': '한국어'
                })
            elif re.match(r'[\u0600-\u06ff]+', word):
                if current_segment:
                    self._process_segment(current_segment, word_results)
                    current_segment = []
                word_results.append({
                    'word': word,
                    'language_code': 'ar',
                    'language_name': 'العربية'
                })
            elif re.match(r'[\u0400-\u04ff]+', word):
                if current_segment:
                    self._process_segment(current_segment, word_results)
                    current_segment = []
                word_results.append({
                    'word': word,
                    'language_code': 'ru',
                    'language_name': 'Русский'
                })
            elif re.match(r'[a-zA-Z]+', word):
                current_segment.append(word)
            else:
                if current_segment:
                    self._process_segment(current_segment, word_results)
                    current_segment = []
                word_results.append({
                    'word': word,
                    'language_code': 'unknown',
                    'language_name': 'Unknown'
                })
        
        if current_segment:
            self._process_segment(current_segment, word_results)
        
        return word_results
    
    def _process_segment(self, words: List[str], results: List[Dict]):
        segment_text = ' '.join(words)
        lang_code, lang_name = self.detect_language(segment_text)
        for word in words:
            results.append({
                'word': word,
                'language_code': lang_code,
                'language_name': lang_name
            })
    
    def calculate_statistics(self, word_results: List[Dict]) -> Dict:
        lang_count = defaultdict(int)
        total_words = 0
        
        for item in word_results:
            if item['language_code'] != 'unknown':
                lang_count[item['language_code']] += 1
                total_words += 1
        
        stats = {}
        for lang_code, count in lang_count.items():
            percentage = (count / total_words * 100) if total_words > 0 else 0
            stats[lang_code] = {
                'name': LANGUAGE_NAMES.get(lang_code, lang_code),
                'count': count,
                'percentage': round(percentage, 2)
            }
        
        return {
            'total_words': total_words,
            'languages': stats
        }
    
    def generate_meeting_summary(self, segments: List[Dict]) -> Dict:
        all_words = []
        for segment in segments:
            word_results = self.detect_word_level(segment.get('text', ''))
            all_words.extend(word_results)
        
        stats = self.calculate_statistics(all_words)
        
        paragraphs = []
        current_paragraph = []
        current_lang = None
        
        for segment in segments:
            text = segment.get('text', '')
            lang_code, lang_name = self.detect_language(text)
            
            if current_lang is None:
                current_lang = lang_code
            
            if lang_code != current_lang and current_paragraph:
                paragraphs.append({
                    'text': ' '.join(current_paragraph),
                    'language_code': current_lang,
                    'language_name': LANGUAGE_NAMES.get(current_lang, current_lang)
                })
                current_paragraph = []
                current_lang = lang_code
            
            current_paragraph.append(text)
        
        if current_paragraph:
            paragraphs.append({
                'text': ' '.join(current_paragraph),
                'language_code': current_lang,
                'language_name': LANGUAGE_NAMES.get(current_lang, current_lang)
            })
        
        return {
            'statistics': stats,
            'paragraphs': paragraphs
        }
