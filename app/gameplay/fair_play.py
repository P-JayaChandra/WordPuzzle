"""Lightweight fair-play signals for impossible score and timing patterns."""
from __future__ import annotations
from dataclasses import dataclass
from statistics import median
from typing import Iterable

@dataclass(frozen=True)
class FairPlaySignal:
    code: str
    severity: str
    detail: str

@dataclass(frozen=True)
class RoundEvidence:
    score: int
    correct_answers: int
    elapsed_seconds: float
    hints_used: int
    expected_max_score: int
    answer_intervals: tuple[float,...] = ()

class FairPlayAnalyzer:
    def analyze(self, evidence: RoundEvidence) -> list[FairPlaySignal]:
        signals=[]
        if evidence.score<0 or evidence.correct_answers<0 or evidence.elapsed_seconds<0:
            return [FairPlaySignal("invalid_negative_metric","high","Round contains a negative metric")]
        if evidence.score>max(evidence.expected_max_score,0)*1.25:
            signals.append(FairPlaySignal("score_above_expected","high","Score exceeds the configured round ceiling"))
        if evidence.correct_answers>0 and evidence.elapsed_seconds<evidence.correct_answers*0.15:
            signals.append(FairPlaySignal("implausible_answer_rate","medium","Answer rate is unusually high"))
        intervals=[value for value in evidence.answer_intervals if value>=0]
        if len(intervals)>=5:
            center=median(intervals)
            if center<0.2:
                signals.append(FairPlaySignal("very_short_intervals","medium","Median answer interval is unusually short"))
            if max(intervals)>max(10,center*30):
                signals.append(FairPlaySignal("irregular_timing","low","Answer intervals vary significantly"))
        if evidence.hints_used>evidence.correct_answers+10:
            signals.append(FairPlaySignal("unusual_hint_count","low","Hint usage is unusually high"))
        return signals

def aggregate_signal_counts(rows: Iterable[Iterable[FairPlaySignal]]) -> dict[str,int]:
    result={}
    for signals in rows:
        for signal in signals:
            result[signal.code]=result.get(signal.code,0)+1
    return result
