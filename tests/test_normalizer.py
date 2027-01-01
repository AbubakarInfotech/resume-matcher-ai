from src.matcher.taxonomy.normalizer import extract_skills


def test_go_does_not_match_google():
    result = extract_skills("I use Google Sheets every day")
    assert "go" not in result["canonical_skills"]


def test_tfidf_does_not_match_tensorflow():
    result = extract_skills("We use TF-IDF for ranking")
    assert result["canonical_skills"] == []


def test_cpp_matches_with_plus_signs():
    result = extract_skills("I know C++ and Python")
    assert "cpp" in result["canonical_skills"]


def test_empty_text_returns_nothing():
    result = extract_skills("")
    assert result["canonical_skills"] == []
    assert result["matched_aliases"] == []


def test_duplicates_are_counted_once():
    result = extract_skills("Python python PYTHON")
    assert result["canonical_skills"] == ["python"]


def test_nodejs_with_dot_matches():
    result = extract_skills("Experienced in Node.js")
    assert "nodejs" in result["canonical_skills"]


def test_sklearn_alias_matches():
    result = extract_skills("I use sklearn for models")
    assert "scikit-learn" in result["canonical_skills"]


def test_scikit_learn_with_hyphen_matches():
    result = extract_skills("Built models with scikit-learn")
    assert "scikit-learn" in result["canonical_skills"]


def test_scikit_learn_with_space_matches():
    result = extract_skills("Built models with scikit learn")
    assert "scikit-learn" in result["canonical_skills"]


def test_go_as_a_word_matches():
    result = extract_skills("I write Go and SQL")
    assert "go" in result["canonical_skills"]


def test_going_does_not_match_go():
    result = extract_skills("I am going to Google")
    assert result["canonical_skills"] == []


def test_golang_alias_matches():
    result = extract_skills("Backend in Golang")
    assert "go" in result["canonical_skills"]


def test_punctuation_separated_skills_are_sorted():
    result = extract_skills("python, pandas; numpy")
    assert result["canonical_skills"] == ["numpy", "pandas", "python"]



def test_pd_inside_a_word_does_not_match_pandas():
    result = extract_skills("I updated the module")
    assert result["canonical_skills"] == []


def test_cpp_inside_a_word_does_not_match():
    result = extract_skills("abc++ code")
    assert result["canonical_skills"] == []

def test_skill_at_end_of_sentence_matches():
    result = extract_skills("I know Python.")
    assert "python" in result["canonical_skills"]

def test_common_words_do_not_match_short_skill_aliases():
    result = extract_skills(
        "Google Analytics, React, good communication"
    )

    assert result["canonical_skills"] == ["react"]
    assert "go" not in result["canonical_skills"]
    assert "r" not in result["canonical_skills"]
    assert "c" not in result["canonical_skills"]
