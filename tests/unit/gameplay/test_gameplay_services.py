import unittest
from datetime import date, datetime, timezone

from app.gameplay.session import GameSession, SessionStatus
from app.gameplay.scoring import ScoringPolicy, ScoreInput, grade_accuracy, ComboTracker
from app.gameplay.difficulty import SkillProfile, AdaptiveDifficulty
from app.gameplay.hints import Hint, HintPlan, HintState, HintTier
from app.gameplay.selection import PuzzleCandidate, PuzzleSelector
from app.gameplay.events import DomainEvent, EventJournal
from app.gameplay.achievements import default_achievements, AchievementProgress
from app.gameplay.daily import daily_identifier, deterministic_index
from app.gameplay.validation import PuzzlePayloadValidator
from app.gameplay.statistics import RoundRecord, summarize_rounds
from app.gameplay.matchmaking import QueueEntry, MatchmakingQueue, update_rating_pair
from app.gameplay.replay import ReplayLog
from app.gameplay.content_packs import ContentPack, PackAsset, PackRegistry
from app.gameplay.leaderboard import Leaderboard, LeaderboardEntry
from app.gameplay.word_grid import WordGridBuilder, locate_word
from app.gameplay.word_chain import WordGraph
from app.gameplay.letter_bag import can_form, LetterBag
from app.gameplay.practice import RecallCard, RecallQueue
from app.gameplay.quest_engine import build_daily_quest_set, QuestState
from app.gameplay.fair_play import FairPlayAnalyzer, RoundEvidence
from app.gameplay.seasons import Season, SeasonProgress
from app.gameplay.team_play import Team
from app.gameplay.imports import parse_word_csv
from app.gameplay.rate_limits import SlidingWindowLimiter

class GameplayServicesTests(unittest.TestCase):
    def test_session_lifecycle(self):
        session=GameSession("p1","wordle","daily-1")
        session.transition(SessionStatus.ACTIVE)
        session.transition(SessionStatus.COMPLETED)
        self.assertEqual(session.status,SessionStatus.COMPLETED)
        with self.assertRaises(ValueError):
            session.transition(SessionStatus.ACTIVE)

    def test_scoring_and_accuracy(self):
        result=ScoringPolicy().calculate(ScoreInput(correct=4,incorrect=1,difficulty=3))
        self.assertGreater(result.total,0)
        self.assertEqual(str(grade_accuracy(9,1)),"90.0")
        combo=ComboTracker(); combo.record(True); combo.record(True)
        self.assertEqual(combo.peak,2)

    def test_adaptive_difficulty(self):
        profile=SkillProfile(observations=5,recent_accuracy=.95,recent_speed=.9)
        self.assertEqual(AdaptiveDifficulty().choose(profile,2).level,3)

    def test_hint_cost(self):
        hint=Hint(HintTier.NUDGE,"Try another vowel",5)
        state=HintState("puzzle")
        self.assertEqual(state.apply(hint,10),5)

    def test_deterministic_selection(self):
        items=[PuzzleCandidate("a","wordle",1),PuzzleCandidate("b","wordle",2)]
        selector=PuzzleSelector(items)
        self.assertEqual(selector.choose("same").puzzle_id,selector.choose("same").puzzle_id)

    def test_event_idempotency(self):
        journal=EventJournal()
        event=DomainEvent.create("round.completed","r1",{"score":10},event_id="e1")
        self.assertTrue(journal.append(event))
        self.assertFalse(journal.append(event))

    def test_achievement_award_once(self):
        progress=AchievementProgress()
        awarded=progress.evaluate(default_achievements(),{"rounds":1})
        self.assertEqual(len(awarded),1)
        self.assertEqual(progress.evaluate(default_achievements(),{"rounds":1}),[])

    def test_daily_identifier(self):
        self.assertEqual(daily_identifier("daily",date(2026,1,1)),daily_identifier("daily","2026-01-01"))
        self.assertLess(deterministic_index("secret","daily","2026-01-01",7),7)

    def test_payload_validation(self):
        result=PuzzlePayloadValidator().validate_multiple_choice({"question":"Pick one","options":["a","b"],"answer":1})
        self.assertTrue(result.valid)

    def test_statistics(self):
        report=summarize_rounds([RoundRecord("p","wordle",100,4,5,30,True)])
        self.assertEqual(report["players"],1)
        self.assertEqual(report["accuracy"],80)

    def test_matchmaking(self):
        queue=MatchmakingQueue(base_tolerance=200)
        now=datetime.now(timezone.utc)
        queue.enqueue(QueueEntry("a",1000,now))
        queue.enqueue(QueueEntry("b",1050,now))
        self.assertIsNotNone(queue.find_match("a",now))
        self.assertEqual(sum(update_rating_pair(1000,1000,1)),2000)

    def test_replay(self):
        log=ReplayLog(); log.record("add",{"value":3})
        restored=ReplayLog.from_json(log.export_json())
        self.assertEqual(restored.apply(0,{"add":lambda state,payload:state+payload["value"]}),3)

    def test_content_pack_dependencies(self):
        registry=PackRegistry()
        base=ContentPack("base","1","1",())
        child=ContentPack("child","1","1",(),("base",))
        registry.register(base); registry.register(child)
        self.assertEqual([p.pack_id for p in registry.resolve_dependencies("child")],["base","child"])

    def test_leaderboard_ties(self):
        board=Leaderboard([LeaderboardEntry("a","A",100,"1"),LeaderboardEntry("b","B",100,"2")])
        self.assertEqual([row.competition_rank for row in board.ranked()],[1,1])

    def test_word_grid(self):
        builder=WordGridBuilder(8,seed=2)
        grid,placements=builder.build(["python"])
        self.assertEqual(len(grid),8)
        self.assertTrue(placements)

    def test_word_chain(self):
        graph=WordGraph(["cat","cot","cog","dog"])
        self.assertEqual(graph.shortest_path("cat","dog"),["cat","cot","cog","dog"])

    def test_letter_bag(self):
        self.assertTrue(can_form("listen","silent"))
        self.assertGreater(LetterBag(seed=1).score("quiz"),0)

    def test_recall_queue(self):
        card=RecallCard("c","prompt","answer",date(2020,1,1))
        queue=RecallQueue([card])
        self.assertEqual(len(queue.due(date(2020,1,2))),1)
        queue.review("c",5,date(2020,1,2))
        self.assertGreater(card.due_date,date(2020,1,2))

    def test_quest_claim(self):
        quest=build_daily_quest_set("2026-01-01")[0]
        state=QuestState(quest.quest_id)
        state.update("rounds",3)
        self.assertEqual(state.claim(quest),(45,10))

    def test_fair_play_signal(self):
        signals=FairPlayAnalyzer().analyze(RoundEvidence(1000,10,1,0,100))
        self.assertTrue(any(item.code=="score_above_expected" for item in signals))

    def test_season_tier(self):
        season=Season("s","Season",date(2026,1,1),date(2026,12,31),(100,200,300))
        progress=SeasonProgress("s"); progress.add_points(220)
        self.assertEqual(season.tier_for(progress.points),2)
        self.assertTrue(progress.claim_tier(season,2))

    def test_team_contribution(self):
        team=Team("t","Team","owner")
        self.assertTrue(team.add_member("member"))
        team.contribute("member",15)
        self.assertEqual(team.total_contribution,15)

    def test_import_csv(self):
        report=parse_word_csv("word,definition,category,difficulty\napple,Fruit,food,1")
        self.assertEqual(len(report.accepted),1)

    def test_rate_limit(self):
        limiter=SlidingWindowLimiter(1,60)
        now=datetime.now(timezone.utc)
        self.assertTrue(limiter.check("player",now).allowed)
        self.assertFalse(limiter.check("player",now).allowed)

if __name__=="__main__":
    unittest.main()
