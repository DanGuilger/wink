from wink.news.repeats import ENOUGH_TO_TELL, first_told

DAY = [
    ("Norvia bans phones in schools", "The parliament of Norvia voted to ban phones."),
    ("Lumen promises seven years of updates", "Lumen will update its phones for longer."),
    ("Tessel shows a fast battery", "The battery of Tessel charges in four minutes."),
    ("Harbor cranes learn to work in wind", "A new controller keeps the cranes at work."),
    ("Towns share one computer", "Eleven towns run their services on one machine."),
    ("Pocketwave radio returns", "The yellow radio is back after thirty years."),
]


def test_the_same_story_told_twice_points_to_the_first():
    again = ("Phones banned in Norvia schools", "Norvia voted to ban phones from its schools.")

    assert first_told([*DAY, again]) == [None] * len(DAY) + [0]


def test_two_stories_about_one_company_are_not_a_repeat():
    other = ("Lumen opens a store in Oakbridge", "The shop of Lumen has a repair bench.")

    assert first_told([*DAY, other])[-1] is None


def test_with_few_pages_nothing_is_called_a_repeat():
    assert first_told([DAY[0]] * (ENOUGH_TO_TELL - 1)) == [None] * (ENOUGH_TO_TELL - 1)
