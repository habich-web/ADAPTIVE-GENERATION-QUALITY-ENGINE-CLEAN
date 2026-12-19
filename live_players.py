"""Bounded synchronous engine-control contract; engine adapter supplied by caller."""
from dataclasses import dataclass
from typing import Protocol
from math import isfinite

@dataclass(frozen=True)
class Observation:
    x: float
    target_x: float
    grounded: bool
    obstacle: bool
    completed: bool = False
    dead: bool = False

@dataclass(frozen=True)
class Action:
    move: int = 0
    jump: bool = False
    interact: bool = False

class Engine(Protocol):
    def reset(self, seed: int) -> Observation: ...
    def step(self, action: Action) -> Observation: ...
    def stop(self) -> None: ...

def validate(o):
    if not isinstance(o, Observation) or any(type(v) not in (int,float) or not isfinite(v) for v in (o.x,o.target_x)):
        raise ValueError('invalid observation')
    if any(type(v) is not bool for v in (o.grounded,o.obstacle,o.completed,o.dead)) or (o.completed and o.dead):
        raise ValueError('invalid flags')
    return o

def run(engine: Engine, factory: str, seed: int, max_steps: int=600):
    if factory not in ('fps','platform') or type(seed) is not int or type(max_steps) is not int or not 1<=max_steps<=100000:
        raise ValueError('invalid run configuration')
    steps=jumps=0
    try:
        o=validate(engine.reset(seed))
        while not (o.completed or o.dead) and steps<max_steps:
            move=(o.target_x>o.x)-(o.target_x<o.x)
            action=Action(move, factory=='platform' and o.grounded and o.obstacle, factory=='fps' and o.obstacle)
            o=validate(engine.step(action)); steps+=1; jumps+=int(action.jump)
        return dict(status='completed' if o.completed else 'dead' if o.dead else 'budget_exhausted',steps=steps,jump_commands=jumps,seed=seed)
    finally:
        engine.stop()
