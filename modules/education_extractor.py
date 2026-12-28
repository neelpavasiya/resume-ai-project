import re

def extract_education_indicators(text: str):
    patterns = [
        r"bachelor[^\n]{0,80}",
        r"master[^\n]{0,80}",
        r"b\.s\.?[^\n]{0,80}",
        r"m\.s\.?[^\n]{0,80}",
        r"bsc[^\n]{0,80}",
        r"msc[^\n]{0,80}",
        r"b\.tech[^\n]{0,80}",
        r"m\.tech[^\n]{0,80}"
    ]
    results = []
    for pattern in patterns:
        results.extend(re.findall(pattern, text, flags=re.IGNORECASE))
    return list(dict.fromkeys(results))[:10]
