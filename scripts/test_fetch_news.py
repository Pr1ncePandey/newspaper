"""Run with: npm test. Headlines are real ones that the script once got wrong."""

import unittest

import fetch_news as fn

CFG = fn.load_config()
IGNORE = fn.generic_names(CFG, ["Elevation Capital", "Peak XV", "Accel", "General Catalyst"])
SOURCES = {s["name"]: s for s in CFG["sources"]}


def same(a, b):
    stories = [{"_key": fn.normalise_title(t), "_ent": fn.entities(t, IGNORE), "_raiser": fn.raiser(t, IGNORE),
                "amount_usd_mn": fn.round_usd_mn(t, "", 88)} for t in (a, b)]
    return fn.same_story(stories[0], stories[1], {})


def bucket(title, summary, source):
    text = title + " " + summary
    story = {"title": title, "_text": text, "amount_usd_mn": fn.round_usd_mn(title, summary, 88),
             "hits": {g: fn.matches(text, words) for g, words in CFG["keywords"].items()}}
    return fn.classify(story, SOURCES[source], CFG)[0]


class Merging(unittest.TestCase):
    def test_shared_investor_is_not_the_same_story(self):
        self.assertFalse(same("ZFunds raises Rs 50 Cr led by Elevation Capital",
                              "Elevation Capital sells Rs 2,000 Cr stake in Paytm through block deal"))
        self.assertFalse(same("Navi raises additional $100 Mn from Elevation Capital and Prosus",
                              "ZFunds raises Rs 50 crore in round led by Elevation Capital"))
        self.assertFalse(same("Alpha Raises $10 Mn Led By Accel", "Beta Raises $10 Mn Led By Accel"))

    def test_same_round_worded_differently_is_merged(self):
        self.assertTrue(same("Oolka raises $45 Mn in Series B round led by Bessemer",
                             "Oolka raises $45 million in Bessemer-led round to scale AI personal finance agent"))
        self.assertTrue(same("TBX (formerly TransBnk) raises $30 Mn in Series C round",
                             "Banking infrastructure startup TBX raises $30 million led by Shravin Mittal’s Unbound"))


class Sorting(unittest.TestCase):
    def test_foreign_round_from_the_watchlist_is_not_indian(self):
        self.assertNotEqual(bucket("Ro secures up to $2B from General Catalyst to get more customers", "",
                                   "Watchlist · news searches"), "funding")
        self.assertEqual(bucket("Pune-based Ecozen raises $10 million in debt", "",
                                "Watchlist · news searches"), "funding")

    def test_keywords_match_whole_words(self):
        ai, policy = CFG["keywords"]["ai"], CFG["keywords"]["policy"]
        self.assertEqual(fn.matches("Disney imagines a magic new theme park", ai), [])
        self.assertEqual(fn.matches("Meta is training workers for a turbine plant", policy), [])
        for text in ("Europe debates AI's future", "AI-powered", "New LLMs are out", "AI: a guide"):
            self.assertTrue(fn.matches(text, ai), text)
        self.assertTrue(fn.matches("New regulations for layoffs", policy))


if __name__ == "__main__":
    unittest.main()
