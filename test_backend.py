import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from language_detector import LanguageDetector

def test_language_detector():
    print("测试语言检测器...")
    detector = LanguageDetector()
    
    test_texts = [
        "你好，这是中文测试。",
        "Hello, this is an English test.",
        "こんにちは、これは日本語のテストです。",
        "안녕하세요, 이것은 한국어 테스트입니다.",
        "Bonjour, ceci est un test en français.",
        "你好 world, これは 混合 language 测试。"
    ]
    
    for i, text in enumerate(test_texts):
        print(f"\n=== 测试 {i+1} ===")
        print(f"原文: {text}")
        
        lang_code, lang_name = detector.detect_language(text)
        print(f"检测语言: {lang_name} ({lang_code})")
        
        word_results = detector.detect_word_level(text)
        print(f"词级识别结果:")
        for word_info in word_results[:5]:
            print(f"  {word_info['word']} -> {word_info['language_name']}")
        
        stats = detector.calculate_statistics(word_results)
        print(f"统计: 总词数 {stats['total_words']}")
        for lang_code, lang_stats in stats['languages'].items():
            print(f"  {lang_stats['name']}: {lang_stats['count']} ({lang_stats['percentage']}%)")
    
    print("\n=== 测试会议纪要生成 ===")
    segments = [
        {"text": "大家好，今天我们来讨论项目进度。", "timestamp": 0},
        {"text": "Hello everyone, let's discuss the project progress.", "timestamp": 1},
        {"text": "首先，让我们回顾一下上周的工作。", "timestamp": 2},
        {"text": "First, let's review the work from last week.", "timestamp": 3}
    ]
    
    summary = detector.generate_meeting_summary(segments)
    print(f"生成了 {len(summary['paragraphs'])} 个段落")
    for para in summary['paragraphs']:
        print(f"  [{para['language_name']}] {para['text'][:50]}...")
    
    print("\n所有测试完成!")

if __name__ == "__main__":
    test_language_detector()
