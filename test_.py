import math
import unittest

import anonymize_data
import bayesian_goty
import compute_bayesian_rating
import schulze_goty


class TestAnonymizeDataMethods(unittest.TestCase):
    @staticmethod
    def test_anonymize() -> None:
        example_filename = "data/anonymized_votes/steam_resetera_2017_goty_votes.csv"
        file_encoding = "cp1252"

        data = bayesian_goty.load_input(example_filename, file_encoding)

        # Assumption: the name of the author appears as the first token on each line of data
        author_name_token_index = 0

        anonymized_data = anonymize_data.anonymize(data, author_name_token_index)

        assert anonymized_data

    @staticmethod
    def test_anonymize_replaces_author_name() -> None:
        data = ["Alice;Game A;Game B;Game C;Game D;Game E"]

        anonymized_data = anonymize_data.anonymize(data, author_name_token_index=0)

        assert len(anonymized_data) == 1
        assert anonymized_data[0] != data[0]
        assert ";Game A;Game B;Game C;Game D;Game E" in anonymized_data[0]


class TestComputeBayesianRatingMethods(unittest.TestCase):
    @staticmethod
    def test_main() -> None:
        assert compute_bayesian_rating.main()

    @staticmethod
    def test_choose_prior_uses_mean_score_and_median_votes() -> None:
        observations = {
            "Game A": {"score": 1.0, "num_votes": 1},
            "Game B": {"score": 2.0, "num_votes": 2},
            "Game C": {"score": 10.0, "num_votes": 100},
        }

        prior = compute_bayesian_rating.choose_prior(observations)

        expected_score = (1.0 + 2.0 + 10.0) / 3
        expected_votes = 2
        assert math.isclose(prior["score"], expected_score)
        assert prior["num_votes"] == expected_votes

    @staticmethod
    def test_choose_prior_ignores_none_values() -> None:
        observations = {
            "Game A": {"score": 4.0, "num_votes": 10},
            "Game B": {"score": None, "num_votes": None},
        }

        prior = compute_bayesian_rating.choose_prior(observations)

        assert prior["score"] == observations["Game A"]["score"]
        assert prior["num_votes"] == observations["Game A"]["num_votes"]

    @staticmethod
    def test_compute_bayesian_score() -> None:
        prior = {"score": 0.7, "num_votes": 1000}
        game = {"score": 0.5, "num_votes": 100}

        result = compute_bayesian_rating.compute_bayesian_score(game, prior)

        expected = (
            prior["num_votes"] * prior["score"] + game["num_votes"] * game["score"]
        ) / (prior["num_votes"] + game["num_votes"])
        assert math.isclose(result, expected)

    @staticmethod
    def test_compute_bayesian_score_with_zero_votes() -> None:
        prior = {"score": 0.7, "num_votes": 1000}
        game = {"score": 0.5, "num_votes": 0}

        result = compute_bayesian_rating.compute_bayesian_score(game, prior)

        assert result == prior["score"]


class TestBayesianGotyMethods(unittest.TestCase):
    @staticmethod
    def test_main() -> None:
        assert bayesian_goty.main()

    @staticmethod
    def test_load_input_filters_comments_and_empty_lines() -> None:
        data = bayesian_goty.load_input("data/steam_resetera_2017_goty.txt")

        assert len(data) > 0
        assert all(not line.startswith("# ") for line in data)
        assert all(line for line in data)

    @staticmethod
    def test_parse_data() -> None:
        data = [
            "1 | Game A (Score: 30 | Votes: 10 | APS: 3.00 )",
            "2 | Game B (Score: 50 | Votes: 25 | APS: 2.00 )",
        ]

        observations = bayesian_goty.parse_data(data)

        votes_a = 10
        votes_b = 25
        assert "Game A" in observations
        assert observations["Game A"]["score"] == 30 / votes_a
        assert observations["Game A"]["num_votes"] == votes_a
        assert observations["Game B"]["score"] == 50 / votes_b
        assert observations["Game B"]["num_votes"] == votes_b

    @staticmethod
    def test_parse_data_with_pipe_in_name() -> None:
        data = ["1 | Game | Subtitle (Score: 10 | Votes: 5 | APS: 2.00 )"]

        observations = bayesian_goty.parse_data(data)

        assert "Game | Subtitle" in observations

    @staticmethod
    def test_compute_ranking_orders_by_bayesian_score() -> None:
        observations = {
            "Game A": {"score": 5.0, "num_votes": 1},
            "Game B": {"score": 3.5, "num_votes": 1000},
        }
        prior = {"score": 3.0, "num_votes": 100}

        ranking = bayesian_goty.compute_ranking(observations, prior)

        assert ranking[0] == "Game B"
        assert ranking[1] == "Game A"


class TestSchulzeGotyMethods(unittest.TestCase):
    @staticmethod
    def test_main() -> None:
        assert schulze_goty.main()

    @staticmethod
    def test_parse_votes() -> None:
        data = [
            "Alice;Game A;Game B;Game C;Game D;Game E",
            "Bob;Game C;Game A;Game E;Game B;Game D",
        ]
        num_games = 5

        raw_votes = schulze_goty.parse_votes(data, num_games_per_voter=num_games)

        assert "Alice" in raw_votes
        assert raw_votes["Alice"][num_games] == "Game A"
        assert raw_votes["Alice"][1] == "Game E"
        assert raw_votes["Bob"][num_games] == "Game C"

    @staticmethod
    def test_normalize_votes() -> None:
        raw_votes = {
            "Alice": {
                5: "Game A",
                4: "Game B",
                3: "Unknown Game",
                2: "Game C",
                1: "Game D",
            },
        }
        matches = {
            "Game A": {"matched_appID": ["100"], "match_distance": [0]},
            "Game B": {"matched_appID": ["200"], "match_distance": [1]},
            "Game C": {"matched_appID": ["300"], "match_distance": [2]},
            "Game D": {"matched_appID": ["400"], "match_distance": [3]},
        }

        normalized_votes = schulze_goty.normalize_votes(raw_votes, matches)

        assert normalized_votes["Alice"]["ballots"][5] == "100"
        assert normalized_votes["Alice"]["ballots"][4] == "200"
        assert normalized_votes["Alice"]["ballots"][3] is None
        assert normalized_votes["Alice"]["distances"][5] == 0

    @staticmethod
    def test_get_hard_coded_app_id_dict() -> None:
        hard_coded_dict = schulze_goty.get_hard_coded_app_id_dict()

        assert hard_coded_dict["PUBG"] == "578080"
        assert hard_coded_dict["Hellblade"] == "414340"
        assert len(hard_coded_dict) > 0

    @staticmethod
    def test_check_database_of_problematic_game_names() -> None:
        assert schulze_goty.check_database_of_problematic_game_names("PUBG") is True
        assert (
            schulze_goty.check_database_of_problematic_game_names("Unknown Game")
            is False
        )

    @staticmethod
    def test_find_hard_coded_app_id() -> None:
        assert schulze_goty.find_hard_coded_app_id("Wolfenstein II") == "612880"

    @staticmethod
    def test_adapt_votes_format_for_schulze_computations() -> None:
        normalized_votes = {
            "Alice": {
                "ballots": {5: "100", 4: "200", 3: None, 2: "300", 1: "400"},
                "distances": {5: 0, 4: 1, 3: None, 2: 2, 1: 3},
            },
        }

        candidate_names, weighted_ranks = (
            schulze_goty.adapt_votes_format_for_schulze_computations(
                normalized_votes,
            )
        )

        assert set(candidate_names) == {"100", "200", "300", "400"}
        assert len(weighted_ranks) == 1
        ranking, weight = weighted_ranks[0]
        assert weight == 1
        assert ranking[0] == ["400"]
        assert ranking[1] == ["300"]
        assert ranking[2] == ["200"]
        assert ranking[3] == ["100"]
        assert set(ranking[4]) == set()


if __name__ == "__main__":
    unittest.main()
