from functools import lru_cache
import json
import re
from pathlib import Path

TAXONOMY_PATH = Path(__file__).resolve().parents[3] / "data" / "taxonomy.json"


def alias_in_text(alias, text):
    pattern = r"(?<![a-z0-9_+#.])" + re.escape(alias) + r"(?![a-z0-9_+#]|\.[a-z0-9])"
    """True agar alias text mein ek alag lafz ke taur par maujood ho."""
    
    
    return re.search(pattern, text) is not None
@lru_cache(maxsize=1)

def load_taxonomy():
    with open(TAXONOMY_PATH, encoding="utf-8") as f:
        return json.load(f)


def extract_skills(text):
    text = text.lower()
    taxonomy = load_taxonomy()
    canonical = set()
    matched = set()
    for skill, aliases in taxonomy.items():
        for alias in aliases:
            if alias_in_text(alias, text):
                canonical.add(skill)
                matched.add(alias)
    return {
        "canonical_skills": sorted(canonical),
        "matched_aliases": sorted(matched),
    }
    
    
        
def test_rest_in_normal_sentence_does_not_match():
    result = extract_skills("I will do the rest of the work")
    assert result["canonical_skills"] == []
    
    
def test_skill_at_end_of_sentence_matches():
    result = extract_skills("I know Python.")
    assert "Python" in result["canonical_skills"]
    
    
def test_skill_at_end_of_sentence_matches():
    result = extract_skills("I know Python.")
    assert "python" in result["canonical_skills"]
    
    