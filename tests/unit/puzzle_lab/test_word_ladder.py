import random
from app.puzzle_lab.word_ladder import Ladder, WordLadderGame, WordLadderSolver

WORDS = ["COLD", "CORD", "CARD", "WARD", "WARM", "WORD", "WORM", "BOLD"]


def test_shortest_path_and_neighbor_index():
    solver = WordLadderSolver(WORDS)
    assert solver.shortest_path("cold", "warm") == ["COLD", "CORD", "CARD", "WARD", "WARM"]
    assert "CORD" in solver.neighbors("COLD")
    assert solver.shortest_path("CAT", "DOG") is None
    assert solver.shortest_path("COLD", "COLD") == ["COLD"]


def test_ladder_factory_is_seeded():
    solver = WordLadderSolver(WORDS)
    first = solver.make_ladder(min_moves=1, max_moves=5, rng=random.Random(9))
    second = solver.make_ladder(min_moves=1, max_moves=5, rng=random.Random(9))
    assert first == second
    assert first is not None


def test_word_ladder_game_validates_moves_and_hides_solution():
    ladder = Ladder("COLD", "WARM", ("COLD", "CORD", "CARD", "WARD", "WARM"))
    game = WordLadderGame(ladder)
    assert "optimal_path" not in game.public_state()
    assert not game.submit("WARM").ok  # must change one letter from COLD
    assert game.submit("CORD").ok
    assert game.submit("CARD").ok
    assert game.submit("WARD").ok
    result = game.submit("WARM")
    assert result.won and result.finished and result.score >= 100
    assert game.public_state()["optimal_path"] == list(ladder.solution)
    assert not game.submit("COLD").ok


def test_ladder_accepts_attached_alternative_vocabulary():
    ladder = Ladder("COLD", "WARM", ("COLD", "CORD", "CARD", "WARD", "WARM"))
    game = WordLadderGame(ladder)
    game.attach_vocabulary(WORDS)
    assert game.submit("BOLD").ok
