"""Offline regression tests for the profile statistics updater."""
import unittest
from update_profile_stats import START, END, render, replace_stats


def repository(identifier, stars, owner="example", private=False):
    return {"id": identifier, "name": f"repo-{identifier}",
            "owner": {"login": owner}, "private": private,
            "stargazers_count": stars,
            "html_url": f"https://github.com/{owner}/repo-{identifier}"}


class ProfileStatsTests(unittest.TestCase):
    def test_public_owned_repositories_only(self):
        block = render("example", [
            repository(1, 11), repository(2, 7),
            repository(3, 99, private=True), repository(4, 99, owner="other"),
        ])
        self.assertIn("[18](https://github.com/example?tab=repositories&sort=stargazers)", block)
        self.assertIn("[2](https://github.com/example?tab=repositories)", block)
        self.assertNotIn("Most-starred repository", block)
        self.assertNotIn("repo-1", block)

    def test_deterministic_and_preserves_surrounding_content(self):
        repos = [repository(1, 3), repository(2, 5)]
        block = render("example", repos)
        self.assertEqual(block, render("example", list(reversed(repos))))
        before = f"header\n{START}\nold\n{END}\nfooter\n"
        self.assertEqual(replace_stats(before, block), f"header\n{block}\nfooter\n")
        self.assertEqual(replace_stats(replace_stats(before, block), block),
                         replace_stats(before, block))

    def test_rejects_duplicate_repositories_and_missing_markers(self):
        with self.assertRaises(ValueError):
            render("example", [repository(1, 3), repository(1, 3)])
        with self.assertRaises(ValueError):
            replace_stats("no markers", "replacement")


if __name__ == "__main__":
    unittest.main()
