from pathlib import Path
from unittest.mock import patch

import pytest
import tensorflow as tf

from hub.examples.image_retraining.label_image import get_labels, wiki

MODEL_DIR = Path(__file__).parents[1] / "hub" / "examples" / "image_retraining"
LABELS = (MODEL_DIR / "retrained_labels.txt").read_text().split()


def test_get_labels_returns_ranked_scores():
    image = next((MODEL_DIR / "test_data" / "jupiter").glob("*.jpg")).read_bytes()

    best, results = get_labels(image, str(MODEL_DIR))

    scores = [score for _, score in results]
    assert best == results[0][0]
    assert sorted(name for name, _ in results) == sorted(LABELS)
    assert scores == sorted(scores, reverse=True)
    assert sum(scores) == pytest.approx(1.0, abs=1e-4)


def test_get_labels_rejects_invalid_image():
    with pytest.raises(tf.errors.InvalidArgumentError):
        get_labels(b"not an image", str(MODEL_DIR))


@pytest.mark.parametrize("name, page, title_word, has_stats", [
    ("spiral", "spiral galaxy", "Galaxy", False),
    ("mars", "mars (planet)", "Planet", True),
    ("moon", "moon", "Moon", True),
])
@patch("wikipedia.WikipediaPage")
def test_wiki_looks_up_the_right_page(page_mock, name, page, title_word, has_stats):
    page_mock.return_value.summary = "fake summary"

    title, stats, summary = wiki(name, str(MODEL_DIR))

    page_mock.assert_called_once_with(title=page)
    assert title_word in title
    assert bool(stats) is has_stats
    assert summary == "fake summary"


@patch("wikipedia.WikipediaPage")
def test_wiki_unhandled_label(page_mock):
    assert wiki("asteroids", str(MODEL_DIR)) == (None, None, None)
    page_mock.assert_not_called()


def test_wiki_missing_dir(tmp_path):
    with pytest.raises(FileNotFoundError):
        wiki("mars", str(tmp_path))
