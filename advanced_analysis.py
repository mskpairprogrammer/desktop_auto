from datetime import date
from prompts import get_gemini_quant_prompt
import os

def advanced_stock_analysis():
    """Loop through stocks and call Google API for HMM, GARCH(1,1), Z-Score, and fractal correlation analysis using up-to-date data."""
    from main import load_stock_symbols, GoogleAIAnalyzer
    symbols = load_stock_symbols()
    google_api_key = os.getenv('GOOGLE_AI_API_KEY')
    if not google_api_key:
        print("[ERROR] GOOGLE_AI_API_KEY not set in environment.")
        return
    analyzer = GoogleAIAnalyzer(google_api_key)
    today = date.today().isoformat()

    all_analysis_dir = os.getenv('ALL_ANALYSIS_DIR', os.path.join(os.path.expanduser("~"), "OneDrive", "Documents", "data", "all_analysis"))
    if not os.path.exists(all_analysis_dir):
        os.makedirs(all_analysis_dir, exist_ok=True)

    for symbol in symbols:
        print(f"\n===== {symbol} =====")
        prompt = get_gemini_quant_prompt(symbol, today)
        try:
            response = analyzer.analyze_screenshots([{"type": "text", "text": prompt}])
            result = response if response else "I am uncertain"
        except Exception as e:
            result = f"I don't know: Google AI call failed: {e}"
        print(result)
        with open(os.path.join(all_analysis_dir, f"{symbol}_quant_analysis.txt"), 'w', encoding='utf-8') as f:
            f.write(result)